"""Updates of the HoD Tools' built-in mods (nathan, glyphs, shield-rod, familiars).

Since HoD Tools 0.6.1 an update of a built-in mod is added with the Mod Loader's **Add** like any mod (reference
11.1): same uuid and id, a higher version, every other uuid of the shipped manifest kept (items, packages,
characters), and nothing built-in-only the shipped version doesn't already do (tools/modloader/mods/shipped.json
`privileged`). The tools' own file is never replaced any more (a copy over it gets the same rules anyway).

    python -I hodmod_dropin.py base <id>       unpack the shipped mod into hodmods/<id>/ (keeps a pristine copy)
    python -I hodmod_dropin.py pack <id>       check hodmods/<id>/ and write hodmods/out/<id>.hodmod (the file to Add)
    python -I hodmod_dropin.py check <file>    check any .hodmod with the same rules
    python -I hodmod_dropin.py install <id>    (0.6.1) says how to Add the update; puts back a tools file we replaced
    python -I hodmod_dropin.py restore <id>    put the shipped file back

The checks are a re-implementation of docs/HODMOD_REFERENCE_FOR_AI.md (0.6.1-SUPERALPHA): the tools ship no Python
source, so the loader's own parser can't run here. The Mod Loader stays the final judge. Recipe result hashes
(`sha256` of a built overlay) are not recomputed here.
"""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)  # hodmods/: the working copies hodmods/<id>/, _shipped/ and out/ (both not committed)


def _loader_game():
    """The game folder whose HoD Tools hold the shipped built-ins: HOD_LOADER_GAME_DIR, else
    "loader_game_dir" (or "game_dir") in the repo's hodmods.local.json, else the repo's parent folder."""
    if os.environ.get("HOD_LOADER_GAME_DIR"):
        return os.environ["HOD_LOADER_GAME_DIR"]
    local = os.path.join(os.path.dirname(WORK), "hodmods.local.json")
    if os.path.isfile(local):
        with open(local, encoding="utf-8") as f:
            cfg = json.load(f)
        if cfg.get("loader_game_dir") or cfg.get("game_dir"):
            return cfg.get("loader_game_dir") or cfg["game_dir"]
    return os.path.dirname(os.path.dirname(WORK))


GAME = _loader_game()
MODS = os.path.join(GAME, "HoD Editor Files", "tools", "modloader", "mods")
SHIPPED = os.path.join(WORK, "_shipped")
OUT = os.path.join(WORK, "out")

MAX_ZIP, MAX_UNPACKED, MAX_ENTRIES = 64 << 20, 128 << 20, 256   # (256 files since HoD Tools 0.7.0)
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
TARGET_RE = re.compile(r"^(dlc:\d\d/)?data/[A-Za-z0-9_\-./]{1,200}$")
CAPS = {"memory-patch", "file-overlay", "sprite-edit", "table-edit", "resources", "sotn-convert", "ooe-convert",
        "cotm-convert", "pc98-convert", "packages", "code-patch", "stage-time", "survival-arena", "collision-shapes", "nathan-dss",
        "card-icon", "item-slots", "behaviour"}
# needs only a built-in may have; an update may name one only when shipped.json lists it as "needs:<name>"
# (the tools' hodlib/shippedmods.py CODE: code-patch, stage-time, survival-arena and every proxy feature but behaviour)
BUILTIN_NEEDS = {"code-patch", "stage-time", "survival-arena", "collision-shapes", "nathan-dss", "card-icon",
                 "hidden-warp", "kinds", "gimmick-tags", "menu-icons"}
# HoD Tools 0.7.0 stopped shipping Dana's five mods. Its fixed record (hodlib/shippedmods.py FORMER, read from the tools'
# GitHub on 2026-12-03): a file with one of these ids AND its uuid keeps the tools' own rules, at any version, but never
# more built-in-only powers than listed (reference 11.2). A code write counts by its digest (_write_digest below).
FORMER = {
    "cotm-enemies": ("df6aba9f-4ba9-5eed-968b-bc070f0fe895", 4,
                     {"enemy-kit", "kit-recipe:cotm-bomber-art", "kit-recipe:cotm-cerberus-art",
                      "kit-recipe:cotm-voice-banks", "kit-recipe:cotm-worm-art"}),
    "familiars": ("8c2f6b14-9eed-5c18-b1d1-76cce0d910d0", 8, set()),
    "glyphs": ("9e10c84c-f890-58aa-b863-e1243c9c6b46", 9,
               {"code-write:1188f33c05b53772", "code-write:32b1507c65cd6d67", "code-write:6cd24529ba2fccb6",
                "code-write:6d3b5e634671805e", "code-write:e45a4b3fb7b9f507", "needs:code-patch"}),
    "nathan": ("bdfa65ec-5776-56e0-aff3-5faf57048e5b", 9, set()),
    "shield-rod": ("f1e44835-7d51-5ac2-8150-fc467dbe4b53", 7, set()),
}


def _write_digest(w):
    """The tools' code-write digest: sha256 of the parsed write's target, expect and values (hodmod.py parse_manifest
    + shippedmods.py _plain), first 16 hex digits. Only host-module-func targets are rebuilt here."""
    import hashlib

    def num(v):
        return int(v, 0) if isinstance(v, str) else v
    t = w["target"]
    if t.get("kind") != "host-module-func":
        raise Bad("%s: only host-module-func code writes are checked here" % w.get("id"))
    out = {"kind": t["kind"], "rva": {b: num(r) for b, r in (t.get("rva") or {}).items()}}
    a = t["aob"].replace(" ", "")
    out["aob"] = [None if a[i:i + 2] == "??" else int(a[i:i + 2], 16) for i in range(0, len(a), 2)]
    out["of"], out["occurrence"] = num(t.get("of", 1)), num(t.get("occurrence", 1))
    out["offset"], out["module"], out["guest_func"] = num(t.get("offset", 0)), t["module"].lower(), num(t["guest_func"])
    if isinstance(w.get("write"), dict):
        raise Bad("%s: conditional code writes are not checked here" % w.get("id"))
    key = {"target": out, "expect": bytes.fromhex(w["expect"].replace(" ", "")).hex(),
           "values": [[[], bytes.fromhex(w["write"].replace(" ", "")).hex()]]}
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def former_powers(man):
    """The built-in-only powers this checker can see: needs and code writes (not kits, characters or pins)."""
    out = {"needs:" + n for n in man.get("needs") or [] if n in BUILTIN_NEEDS}
    for g in man.get("groups") or []:
        for w in g.get("writes") or []:
            if str(w.get("target", {}).get("kind", "")).startswith("host-"):
                out.add("code-write:" + _write_digest(w))
    return out
TOP_TEXT = {"title": 80, "summary": 600, "author": 80, "warning": 600}
CTRL = re.compile(r"[\x00-\x1f\x7f]")


class Bad(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


def text(where, s, n):
    if not isinstance(s, str) or len(s) > n or CTRL.search(s):
        raise Bad("%s: text of at most %d characters, no control characters (no newlines)" % (where, n))


def read_zip(data):
    if len(data) > MAX_ZIP:
        raise Bad("patch file too large")
    z = zipfile.ZipFile(io.BytesIO(data))
    infos = z.infolist()
    if len(infos) > MAX_ENTRIES:
        raise Bad("patch holds %d entries (64 at most)" % len(infos))
    if sum(i.file_size for i in infos) > MAX_UNPACKED:
        raise Bad("patch holds too much")
    files = {}
    for i in infos:
        n = i.filename
        if n.endswith("/"):
            continue
        if n != "hodmod.json" and (not n.startswith("files/") or ".." in n.split("/") or n.startswith("/")):
            raise Bad("patch holds a file outside files/: %s" % n)
        files[n] = z.read(n)
    if "hodmod.json" not in files:
        raise Bad("no hodmod.json inside")
    try:
        man = json.loads(files.pop("hodmod.json").decode("utf-8"))
    except Exception as e:
        raise Bad("hodmod.json is damaged (%s)" % e)
    return man, files


def uuids(man):
    """{(kind, entry id): uuid} of everything the tools key by uuid."""
    out = {("mod", man.get("id")): man.get("uuid")}
    for i in man.get("item_slots", []):
        out[("item", i.get("id"))] = i.get("uuid")
    for p in man.get("packages", []):
        out[("package", p.get("id"))] = p.get("uuid")
    for c in man.get("characters", []) or []:
        out[("character", c.get("name"))] = c.get("uuid")
    return out


def check(man, files):
    """Structural rules of the reference; returns a list of notes (raises Bad on a refusal)."""
    notes = []
    if man.get("format") != "hodmod" or man.get("format_version") != 1:
        raise Bad("not a .hodmod manifest (format hodmod, format_version 1)")
    if not ID_RE.match(str(man.get("id", ""))):
        raise Bad("id: lower-case letters, digits and -")
    v = man.get("version", 1)
    if not isinstance(v, int) or not 1 <= v <= 1000000:
        raise Bad("version: not a number from 1 to 1000000")
    for k, n in TOP_TEXT.items():
        if k in man:
            text(k, man[k], n)
    needs = man.get("needs")
    if not isinstance(needs, list) or not needs:
        raise Bad("needs: the list of Mod Loader functions the mod uses")
    for c in needs:
        if c not in CAPS:
            notes.append("needs %s, which this checker doesn't know (newer than the docs?)" % c)
    if man.get("online", "same-set") not in ("same-set", "local-only", "safe"):
        raise Bad("online is same-set, local-only or safe")
    for t in man.get("touches", []):
        text("touches", t, 80)
    # uuids: canonical and distinct
    seen = {}
    for (kind, eid), u in uuids(man).items():
        if not isinstance(u, str) or not UUID_RE.match(u):
            raise Bad("%s %s: uuid is not a canonical UUID (%r)" % (kind, eid, u))
        if u in seen:
            raise Bad("the mod: %s and %s have one uuid" % (seen[u], (kind, eid)))
        seen[u] = (kind, eid)
    # item slots: row offsets start at 4 ("+0x00-0x03 belongs to the row before (offsets are 4 to 153)" for a WEPN
    # row, the Mod Loader 2026-12-01)
    for it in man.get("item_slots", []):
        for key in ("check", "set", "fill"):
            for e in it.get(key, []):
                if isinstance(e, list) and e and isinstance(e[0], int) and e[0] < 4:
                    raise Bad("item %s: %s at +0x%02X belongs to the row before (offsets start at 4)"
                              % (it.get("id"), key, e[0]))
    for blk, cap in (("resources", "resources"), ("packages", "packages"), ("behaviour", "behaviour")):
        if (blk in man) != (cap in needs):
            raise Bad("needs %s and the %s block go together" % (cap, blk))
    optional = {s["id"] for s in man.get("resources", {}).get("sources", []) if s.get("required", True) is False}
    # overlays
    ovs = man.get("overlays", [])
    if len(ovs) > 64:
        raise Bad("overlays: 64 at most")
    if ovs and "file-overlay" not in needs:
        raise Bad("overlays: uses file-overlay without naming it in needs")
    ids = set()
    for o in ovs:
        oid = o.get("id", "")
        text("overlay id", oid, 40)
        if oid in ids:
            raise Bad("overlay %s: named twice" % oid)
        ids.add(oid)
        tgt = o.get("target", "")
        if not TARGET_RE.match(tgt) or any(p in ("", ".", "..") for p in tgt.split("/")[1:]):
            raise Bad("overlay %s: target %r is not a data/ or dlc:NN/data/ path" % (oid, tgt))
        if tgt.lower().rsplit(".", 1)[-1] in ("dll", "exe", "o", "aot"):
            raise Bad("overlay %s: a mod never hands the game native code" % oid)
        if ("file" in o) == ("build" in o):
            raise Bad("overlay %s: either a file it carries or a build recipe, one of the two" % oid)
        if not HEX64.match(o.get("sha256", "")):
            raise Bad("overlay %s: sha256 is 64 hex digits" % oid)
        if o.get("new"):
            if "expect_sha256" in o:
                raise Bad("overlay %s: a new file has no expect_sha256" % oid)
        elif not HEX64.match(o.get("expect_sha256", "")):
            raise Bad("overlay %s: expect_sha256 is 64 hex digits" % oid)
        if "file" in o:
            if tgt.startswith("dlc:"):
                raise Bad("overlay %s: an official DLC file is only made by a recipe" % oid)
            b = files.get(o["file"])
            if b is None:
                raise Bad("overlay %s: its file must be in the patch under files/" % oid)
            if sha(b) != o["sha256"].lower():
                raise Bad("overlay %s: its file does not match its sha256" % oid)
        for cond in filter(None, o.get("enabled_if", "").split(",")):
            k = cond.split("=")[0]
            if k.startswith("res.") and k[4:] not in optional:
                raise Bad("overlay %s: %s is not an optional resource source" % (oid, k))
        if len(o.get("enabled_if", "")) > 200:
            raise Bad("overlay %s: enabled_if is 200 characters at most" % oid)
    # packages
    pk = man.get("packages", [])
    if not 0 <= len(pk) <= 4:
        raise Bad("packages: 1 to 4")
    for p in pk:
        extra = set(p) - {"id", "uuid", "title", "built_package", "max_package", "add", "make", "player_module",
                          "seat_names"}
        if extra:
            raise Bad("package %s: unknown keys %s" % (p.get("id"), sorted(extra)))
        if not ID_RE.match(str(p.get("id", ""))):
            raise Bad("package id: lower-case letters, digits and -")
        bp = p.get("built_package")
        if not isinstance(bp, int) or not 1 <= bp <= 63:
            raise Bad("package %s: built_package 1-63" % p["id"])
        own = [n for n in files if n.startswith("files/packages/%s/" % p["id"])]
        for n in own + list(p.get("make", {})) + list(p.get("add", {})):
            for num in re.findall(r"(?:textres|_dlc|package|icon|bgm|enemyparam)(\d\d)", n.lower()):
                if int(num) != bp:
                    raise Bad("package %s: %s carries the number %s, not built_package %d" % (p["id"], n, num, bp))
            if re.search(r"(^|/)data/(stage/|map/|arc/stage)", n.lower()):
                raise Bad("package %s: no chapter files (%s)" % (p["id"], n))
    # behaviour files
    bh = man.get("behaviour")
    if bh:
        # names: lower-case letters, digits and -, up to 40 (the Mod Loader 2026-12-01: "behaviour.data: bad name
        # 'ooe_glyphs'"); held for data, bins, items, characters and script ids by every shipped mod
        for key in ("data", "bins", "items", "characters"):
            for n in (bh.get(key) or {}):
                if not ID_RE.match(n):
                    raise Bad("behaviour.%s: bad name %r (lower-case letters, digits and -, up to 40)" % (key, n))
        for sc in bh.get("scripts", []):
            if not ID_RE.match(str(sc.get("id", ""))):
                raise Bad("behaviour.scripts: bad id %r (lower-case letters, digits and -, up to 40)" % sc.get("id"))
        for s in bh.get("scripts", []):
            f = s.get("lua") or s.get("wasm")
            if f not in files:
                raise Bad("behaviour script %s: %s is not in the patch" % (s.get("id"), f))
            if s.get("lua") and len(files[f]) > 1 << 20:
                raise Bad("behaviour script %s: Lua text over 1 MB" % s.get("id"))
        total = 0
        for name, f in bh.get("data", {}).items():
            if isinstance(f, str):
                if f not in files:
                    raise Bad("behaviour data %s: %s is not in the patch" % (name, f))
                try:
                    json.loads(files[f].decode("utf-8"))
                except Exception as e:
                    raise Bad("behaviour data %s: not JSON (%s)" % (name, e))
                total += len(files[f])
        if total > 4 << 20:
            raise Bad("behaviour data: over 4 MB together")
    referenced = {o["file"] for o in ovs if "file" in o}
    if bh:
        referenced |= {s.get("lua") or s.get("wasm") for s in bh.get("scripts", [])}
        referenced |= {f for f in bh.get("data", {}).values() if isinstance(f, str)}
        referenced |= {f for f in bh.get("bins", {}).values() if isinstance(f, str)}
    blob = json.dumps(man)
    for n in files:
        if n not in referenced and n not in blob and not n.startswith("files/packages/"):
            notes.append("carried but never named: %s" % n)
    return notes


def replace_once(text, old, new, what):
    """text with `old` (which must occur exactly once) replaced: a builder's edit refuses when the shipped code moved."""
    n = text.count(old)
    if n != 1:
        raise Bad("%s: the shipped text to change occurs %d times (expected once): check the builder" % (what, n))
    return text.replace(old, new)


def unpack_fresh(mid):
    """(manifest, files) of the shipped mod, and an empty working folder hodmods/<mid>/ for a builder to fill."""
    man, files = read_zip(open(shipped_path(mid), "rb").read())
    d = os.path.join(WORK, mid)
    if os.path.exists(d):
        shutil.rmtree(d)
    return man, files, d


def write_work(d, man, files):
    for n, b in files.items():
        p = os.path.join(d, *n.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(b)
    with open(os.path.join(d, "hodmod.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(man, f, indent=1, ensure_ascii=False)


def shipped_path(mid):
    """The pristine shipped file: the backup when one was made, else the tools' file (copied as the backup)."""
    os.makedirs(SHIPPED, exist_ok=True)
    live = os.path.join(MODS, mid + ".hodmod")
    keep = os.path.join(SHIPPED, mid + ".hodmod")
    if not os.path.exists(keep):
        if not os.path.exists(live):
            raise Bad("no shipped %s.hodmod in %s" % (mid, MODS))
        shutil.copy2(live, keep)
    elif os.path.exists(live) and open(live, "rb").read() != open(keep, "rb").read():
        live_man, _ = read_zip(open(live, "rb").read())
        keep_man, _ = read_zip(open(keep, "rb").read())
        # (only a file the tools built: our own drop-ins carry another made_with tool and must never become the base;
        #  that mistake overwrote nathan's kept copy once, 2026-12-01)
        tool = str((live_man.get("made_with") or {}).get("tool", ""))
        if live_man.get("version", 1) >= keep_man.get("version", 1) and tool.startswith("make_hodmods"):
            print("note: the tools ship another %s (version %s, kept copy %s): taking it as the new base"
                  % (mid, live_man["version"], keep_man["version"]))
            shutil.copy2(live, keep)
    return keep


def cmd_base(mid):
    man, files = read_zip(open(shipped_path(mid), "rb").read())
    d = os.path.join(WORK, mid)
    if os.path.exists(d):
        raise Bad("%s exists already: move it away first (base never overwrites your work)" % d)
    for n, b in files.items():
        p = os.path.join(d, *n.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(b)
    with open(os.path.join(d, "hodmod.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(man, f, indent=1, ensure_ascii=False)
    print("%s version %s unpacked to %s (%d files)" % (mid, man.get("version"), d, len(files)))


def shipped_record(mid):
    """The tools' record of a built-in (shipped.json, 0.6.1): uuid, version, privileged; None on older tools."""
    p = os.path.join(MODS, "shipped.json")
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8")).get("mods", {}).get(mid)


def update_rules(mid, man):
    """Reference 11.1 / 11.2: what Add takes as an update of the built-in `mid`, or as Dana's own copy of a former one."""
    if mid in FORMER and shipped_record(mid) is None:
        uuid, last, allowed = FORMER[mid]
        if man.get("uuid") != uuid:
            raise Bad("uuid %s is not %s's %s: the tools would take it as another mod" % (man.get("uuid"), mid, uuid))
        extra = sorted(former_powers(man) - allowed)
        if extra:
            raise Bad("%s does what the version the tools last shipped (%d) didn't: %s" % (mid, last, ", ".join(extra)))
        print("note: %s keeps the tools' rules as Dana's mod (HoD Tools 0.7.0 record, last shipped v%d)" % (mid, last))
        return
    rec = shipped_record(mid)
    if rec is None:
        print("note: no shipped.json record for %s (tools older than 0.6.1?): update rules not checked" % mid)
        return
    if man.get("uuid") != rec.get("uuid"):
        raise Bad("uuid %s is not the shipped %s" % (man.get("uuid"), rec.get("uuid")))
    if man.get("version", 1) <= rec.get("version", 1):
        raise Bad("version %s: Add takes only a version above the shipped %s" % (man.get("version", 1), rec["version"]))
    priv = set(rec.get("privileged") or [])
    new = [n for n in man.get("needs") or [] if n in BUILTIN_NEEDS and "needs:" + n not in priv]
    if new:
        raise Bad("needs %s: built-in only, and the shipped %s doesn't have it, so Add refuses it as an update"
                  % (", ".join(new), mid))


def cmd_pack(mid):
    d = os.path.join(WORK, mid)
    man = json.load(open(os.path.join(d, "hodmod.json"), encoding="utf-8"))
    files = {}
    for root, _, names in os.walk(os.path.join(d, "files")):
        for n in names:
            p = os.path.join(root, n)
            files["files/" + os.path.relpath(p, os.path.join(d, "files")).replace(os.sep, "/")] = open(p, "rb").read()
    base, _ = read_zip(open(shipped_path(mid), "rb").read())
    if man.get("id") != base.get("id") or man.get("uuid") != base.get("uuid"):
        raise Bad("the id and uuid must stay the shipped ones (%s, %s)" % (base.get("id"), base.get("uuid")))
    if man.get("version", 1) <= base.get("version", 1):
        raise Bad("version %s: raise it above the shipped %s" % (man.get("version", 1), base.get("version", 1)))
    now = uuids(man)
    for key, u in uuids(base).items():
        if key in now and now[key] != u:
            raise Bad("%s %s: its uuid changed (%s, shipped %s): saves and other mods name it" % (key + (now[key], u)))
        if key not in now:
            print("warning: %s %s (shipped uuid %s) is gone: saves holding it may break" % (key + (u,)))
    update_rules(mid, man)
    notes = check(man, files)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("hodmod.json", json.dumps(man, indent=1, ensure_ascii=False).encode("utf-8"))
        for n in sorted(files):
            z.writestr(n, files[n])
    data = buf.getvalue()
    read_zip(data)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, mid + ".hodmod")
    open(out, "wb").write(data)
    for n in notes:
        print("note:", n)
    print("%s version %s -> %s (%d bytes, sha256 %s)" % (mid, man.get("version"), out, len(data), sha(data)))


def running():
    r = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True).stdout.lower()
    return [n for n in ("harmonyrecomp.exe", "hodtools.exe") if '"%s"' % n in r]


def cmd_install(mid):
    src = os.path.join(OUT, mid + ".hodmod")
    if not os.path.exists(src):
        raise Bad("pack %s first" % mid)
    live = os.path.join(MODS, mid + ".hodmod")
    if os.path.exists(live):
        tool = str((read_zip(open(live, "rb").read())[0].get("made_with") or {}).get("tool", ""))
        if not tool.startswith("make_hodmods"):
            busy = running()
            if busy:
                raise Bad("the tools' %s is one of our old drop-ins: close %s, then run install again"
                          % (mid, ", ".join(busy)))
            shutil.copy2(os.path.join(SHIPPED, mid + ".hodmod"), live)
            print("put the shipped %s back in the tools (an old drop-in was there)" % mid)
    print("Add %s in the Mod Loader (or drop it on the page): it shows as an update of the built-in %s" % (src, mid))


def cmd_restore(mid):
    busy = running()
    if busy:
        raise Bad("close %s first" % ", ".join(busy))
    keep = os.path.join(SHIPPED, mid + ".hodmod")
    if not os.path.exists(keep):
        raise Bad("no shipped copy of %s was kept" % mid)
    shutil.copy2(keep, os.path.join(MODS, mid + ".hodmod"))
    print("restored the shipped %s" % mid)


def main(argv):
    if len(argv) != 2 or argv[0] not in ("base", "pack", "check", "install", "restore"):
        print(__doc__)
        return 2
    try:
        if argv[0] == "check":
            man, files = read_zip(open(argv[1], "rb").read())
            for n in check(man, files):
                print("note:", n)
            print("%s version %s: no refusal found" % (man.get("id"), man.get("version")))
        else:
            globals()["cmd_" + argv[0]](argv[1])
    except Bad as e:
        print("refused:", e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
