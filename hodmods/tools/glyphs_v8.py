"""Builds the drop-in glyphs mod (version 8) from the shipped one: hodmods/glyphs/ is rewritten from scratch.

    python -I glyphs_v8.py          write hodmods/glyphs/ and pack hodmods/out/glyphs.hodmod

Changes against the shipped version 7 (user decisions: docs/SHANOA_GLYPHS_PORT.md, BUG_NOTES_RESEARCH.md):
  * Arma Custos halved: str_level1 10 -> 5, str_max 25 -> 12.5, missing_hp_bonus 1.5 -> 0.75 (pair x1.5 kept).
  * The OoE ROM is required; Refectio's drawn stand-in art (files/refectio_gen_*.png, art-own-*) is gone.
  * Four new OoE glyphs for Shanoa as behaviour scripts (files/behaviour/ooe-glyphs.lua): weapons Arcus, Ascia and
    Scutum (rows cloned from Dextro Custos, dlc:04) and the spell Umbra (cloned from Luminatio, dlc:07), with OoE's
    art 1:1 from the player's ROM (rom-sprite), Dana's chest drops, and Shanoa's weapon gate raised from 138 to 163
    (five one-byte code writes in harmonyrecomp_dllShanoa.dll, SHANOA_GLYPHS_PORT.md section 7).
  * Cubus is left out: a block players stand on needs terrain the behaviour API can't make (a proxy hook).

Built-file hashes (rom-sprite outputs, chest results) can't be computed without the Mod Loader's own recipes: they are
PENDING (zeros) until a first Start, then copied from the files the Mod Loader built (a later step; until then the
Mod Loader lists the mod as "potential", not "compatible").
"""
import copy
import hashlib
import json
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402

WORK = os.path.join(dropin.WORK, "glyphs")
# The three weapon glyphs need Shanoa's weapon gate (five host-module-func writes in dllShanoa), and the 0.6.0-
# SUPERALPHA Mod Loader refuses them: "shanoa-weapon-glyphs/w83251310: function 83251310 not found in its library"
# (2026-12-01), although the library's function map has it. User decision 2026-12-01: ship v8 without them; True puts
# Arcus, Ascia and Scutum back whole (items, art, chests, gate) once the loader can patch the library.
WEAPONS = False
PENDING = "0" * 64
# (outputs as the Mod Loader built them at the 2026-12-01 15:17 Start, Umbra at its tested glyph 10, on the stock
# stage00_07_set.dat; the art matched two earlier runs byte for byte)
TESTED = {"art-c_umx00.col": "61532db083cf167b02a51fe17661bb9f849a7c493aea1f6bd16b4dd54e11165f",
          "art-f_umx00.csr": "de91fa77ab830b2cb837c7561cc85ee11d075183090ec545cd23de1be16fe11a",
          "art-p_umx00.opd": "f3c10819b55273a575cd2a52c2190b61bc3779cbe62d72b4233301cf9977a1bf",
          "chest-umbra-ch5-gold": "adec5e32ecec790107fb321a3f16c12ee8fbc2d62c9773579b832565eb965731"}
LANGS = ("de", "en", "es", "fr", "it", "ja")

# ---- the new items -------------------------------------------------------------------------------------------------
DEXTRO = {"from": "dlc:04/data/item/weaponset_dlc04.dat",
          "from_sha256": "5ca2539174e59afd94f5a171d3ffb7fec0416c38486c051858d003120ab3f91b", "row": 0,
          "check": [[56, "u32", 32], [6, "u16", 1], [4, "u16", 110], [32, "u16", 9], [34, "u16", 54]]}
LUMINATIO = {"from": "dlc:07/data/item/glyphset_dlc07.dat",
             "from_sha256": "87b2afc710b7d977493ed16b2fbe682ac1391fbfe22c87441f622d910eb7a1e9", "row": 0,
             "check": [[4, "u32", 0], [8, "u32", 0], [46, "u32", 32], [50, "u16", 26], [56, "u16", 111]]}


def weapon(uid, key, index, element, atk1, atkmax, text):
    # WEPN: +4 attack motion 110 (the Custos), +14 element, +32/+34 ATK at mastery 1 / max, +48 icon 137 (the
    # Custos icon), +52 price 0, +56 permission 0x20 (Shanoa), +148 rarity 2. Text: the loader's (item slots).
    # (Item-slot offsets are 4 to 153: +0-3 "belongs to the row before", Mod Loader 2026-12-01. The port spec's
    #  [2, "u16", 0] was a table-row habit; Dextro Custos's +2 is 0 already.)
    return dict(id=key, kind="weapon", tested_index=index, **copy.deepcopy(DEXTRO),
                set=[[4, "u16", 110], [14, "u16", element], [32, "u16", atk1], [34, "u16", atkmax],
                     [48, "u16", 137], [52, "u32", 0], [56, "u32", 32], [148, "u16", 2]],
                text=text, uuid=uid)


def glyph(uid, key, index, element, p1, pmax, mp, rarity, text):
    # GLYP (as Refectio's row): +16 element, +32/+34 power at level 1 / max, +40 MP, +60 rarity.
    return dict(id=key, kind="glyph", tested_index=index, **copy.deepcopy(LUMINATIO),
                set=[[16, "u16", element], [32, "u16", p1], [34, "u16", pmax], [40, "u16", mp], [60, "u16", rarity]],
                text=text, uuid=uid)


TEXT = {
    "arcus": {"en": ["Arcus", "Draws a bow and looses an arrow\nstraight ahead."],
              "de": ["Arcus", "Spannt einen Bogen und schießt\neinen Pfeil geradeaus."],
              "es": ["Arcus", "Tensa un arco y dispara una\nflecha hacia delante."],
              "fr": ["Arcus", "Bande un arc et décoche une\nflèche droit devant."],
              "it": ["Arcus", "Tende un arco e scocca una\nfreccia in avanti."],
              "ja": ["アルクス", "ゆみを ひき まえに\nやを はなつ"]},
    "ascia": {"en": ["Ascia", "Tosses a spinning axe\nin an arc."],
              "de": ["Ascia", "Wirft eine wirbelnde Axt\nim Bogen."],
              "es": ["Ascia", "Lanza un hacha giratoria\nen arco."],
              "fr": ["Ascia", "Lance une hache tournoyante\nen arc de cercle."],
              "it": ["Ascia", "Lancia un'ascia rotante\nad arco."],
              "ja": ["アスキア", "かいてんする おのを\nほうぶつせんに なげる"]},
    "scutum": {"en": ["Scutum", "Raises a shield overhead."],
               "de": ["Scutum", "Hebt einen Schild über\nden Kopf."],
               "es": ["Scutum", "Alza un escudo sobre\nla cabeza."],
               "fr": ["Scutum", "Lève un bouclier au-dessus\nde la tête."],
               "it": ["Scutum", "Alza uno scudo sopra\nla testa."],
               "ja": ["スクトゥム", "たてを ずじょうに\nかかげる"]},
    "umbra": {"en": ["Umbra", "Releases a soul of darkness\nthat seeks out enemies."],
              "de": ["Umbra", "Entlässt eine Seele der\nDunkelheit, die Feinde jagt."],
              "es": ["Umbra", "Libera un alma de oscuridad\nque persigue enemigos."],
              "fr": ["Umbra", "Libère une âme de ténèbres\nqui traque les ennemis."],
              "it": ["Umbra", "Libera un'anima d'oscurità\nche insegue i nemici."],
              "ja": ["ウンブラ", "てきを おいかける\nやみの たましいを はなつ"]},
}
NEW_ITEMS = [
    weapon("c7840d2d-89ac-4b42-89fa-7197bf3989d8", "arcus", 161, 4, 6, 48, TEXT["arcus"]),
    weapon("319993d1-82b8-4114-90ff-65c449f0be0a", "ascia", 162, 1, 10, 64, TEXT["ascia"]),
    weapon("b77aca21-878b-46b5-8593-488a6c77c681", "scutum", 163, 2, 0, 0, TEXT["scutum"]),
    glyph("b2f37301-3306-4e2a-b51e-333585b78046", "umbra", 10, 128, 8, 64, 18, 3, TEXT["umbra"]),
]
UID = {i["id"]: i["uuid"] for i in NEW_ITEMS}
# (Cubus, when the proxy can make terrain: uuid 6ac77b74-279c-4c9d-96bc-002f8482296b, glyph 11, power 4-32, 10 MP.)

# ---- the art (rom-sprite, the player's OoE ROM, 1:1) ---------------------------------------------------------------
# so/sc2 files and the effect table's palette blocks, read from the USA ROM (YR9E) on 2026-12-01 (ooe_glyph_art.py's
# effect_entry): {stem: (so sha256, sc2 sha256, palette offset, palette count, palette block sha256, frames)}
OOE = {
    "rap03": ("e52f82e6af15453e0200fa1c0a1876cafe6ffbcb801eeee34f4e15b6716ea962",
              "0a946078eea4b5adf4b5e2ce9453ac6d494529ee35f9d2ab343387838e1b0834", 0xD944C, 1,
              "0f2f454015d93645e9ad1eb8ea4fb6a900888e567950e3647137e80dbdf67e9f", 17),
    "rap04": ("a8f04ab3f36ec19c676b624204c028a7b2b79e7c306cddef07081a89c4ad68bd",
              "29f1d0b5c2fdd080aef8e3ae70e77ca8b2db3a3006ce46e7dbc20bd72aec8ace", 0xD9470, 1,
              "426da5f93cd65f823aa2a89341c6c628a8aa913ee1f141cc03724e866e7e494d", 3),
    "raw16": ("ee1b63d7973b64fee55b358a40ab79d0cee69c4c908444fe41b9db68bc7d9d0e",
              "ad357c95d3d1ecaee0d19dca1d848012c7920c73094c31b092745acf8c579845", 0xDA8A0, 1,
              "479d292ccc3dde85a583a30d101c4d17b67ee4cd477382d5e836eb3681e561a7", 4),   # (the first 4: the spark)
    "rap09": ("31b1db305d499c2a5524233f533a2e64c86e6e7a84434682d59afb21fe0397be",
              "c5256c808e0cb53160c10412e0a561a684578ee8aaef793796cbc5435524eda6", 0xD9524, 1,
              "442bc8f8434464202ccfad5d3e10aee55f5dfae76983b3f60b36252e3cbfbe66", 3),
    "ram08": ("973b9e949c6dc0f67712b613a9521829b1a685a6dcade9e283753db46906aa22",
              "729ad394809da363c48e07f6630ff50a18f3498cc42bd886fd4849ca50f9003d", 0xD9978, 2,
              "6f00bb23ff2b05d8ac490d0c1ccd6020aa6c385aebc853fdb0b220aa671da3d3", 14),
}
TEMPLATE = {"opd": "opd/skill/ram/p_ram0a.opd", "csr": "opd/skill/ram/f_ram0a.csr", "col": "opd/skill/ram/c_ram0a.col"}
# one recipe per glyph: {glyph: [(folder, stem of the HoD files, OoE stem), ...]}
ART = {"arcus": [("arx", "arx00", "rap03")], "ascia": [("asx", "asx00", "rap04"), ("asx", "asx01", "raw16")],
       "scutum": [("scx", "scx00", "rap09")], "umbra": [("umx", "umx00", "ram08")]}
# sprites with y-flipped parts: "pack pages keeps x flips only" (the Mod Loader, 2026-12-01), so these use rows mode.
# (rap03, the bow: its lower limb is the upper one flipped vertically; the other four have x flips at most.)
ROWS = {"rap03"}
# pages-mode sprites with x-flipped parts also list the page mirrored (as Refectio's recipe): "an x-flipped part of
# rap09 page 0, which pack pages does not list" (the Mod Loader, 2026-12-01). The mirror is a second page file.
MIRROR = {"rap09"}


def art_recipe(glyph_key):
    sources, sprites = {}, []
    for folder, name, stem in ART[glyph_key]:
        _, _, at, count, _, frames = OOE[stem]
        sources[stem] = {"format": "ooe-sprite", "sprite": "so/p_%s.dat" % stem, "texture": "sc2/f_%s.dat" % stem,
                         "palettes": {"at": "0x%X" % at, "size": 4 + 32 * count, "skip": 4}}
        if stem in ROWS:
            # rows mode: each frame drawn into its own image (its parts' x AND y flips applied, as Arma Custos's
            # recipe), packed on 128x128 pages; rap03's 17 frames are ~7,800 px, one page
            sprites.append({"opd": "p_%s.opd" % name, "pages": "f_%s" % name, "col": "c_%s.col" % name,
                            "to": "file:data/opd/skill/%s/" % folder, "pack": "rows",
                            "palettes": [{"src": stem, "index": k, "clear0": True} for k in range(count)],
                            "frames": [{"src": stem, "frame": k, "flips": False, "trim": True}
                                       for k in range(frames)]})
            continue
        sprites.append({"opd": "p_%s.opd" % name, "pages": "f_%s" % name, "col": "c_%s.col" % name,
                        "to": "file:data/opd/skill/%s/" % folder,
                        "pack": {"pages": [{"src": stem}] + ([{"src": stem, "mirror": True}] if stem in MIRROR else [])},
                        "palettes": [{"src": stem, "index": k} for k in range(count)],
                        "frames": [{"src": stem, "frame": k} for k in range(frames)]})
    return {"rom": "YR9E", "sources": sources, "template": TEMPLATE, "sprites": sprites}


# The player's own OoE ROM (only for the flip check): HOD_OOE_ROM, else "ooe_rom" in hodmods.local.json.
def _ooe_rom():
    local = os.path.join(os.path.dirname(dropin.WORK), "hodmods.local.json")
    cfg = json.load(open(local, encoding="utf-8")) if os.path.isfile(local) else {}
    return os.environ.get("HOD_OOE_ROM") or cfg.get("ooe_rom") or ""


OOE_ROM = _ooe_rom()


def verify_flips(art_keys):
    """pages mode keeps x flips only: refuse a pages-mode sprite with a y-flipped part (needs the ROM; skipped
    without it). Part flags as ooe_glyph_art.read_sprite: +0xD bit 1 = vertical."""
    if not os.path.exists(OOE_ROM):
        print("note: no OoE ROM at %s: the flip check is skipped" % OOE_ROM)
        return
    import struct
    repo = os.path.dirname(dropin.WORK)
    sys.path[:0] = [os.path.join(repo, "mods", "glyphs", "tools"), os.path.join(repo, "core", "tools")]
    from ndsfs import NDS
    import ooe_glyph_art
    rom = NDS(OOE_ROM)
    for g in art_keys:
        for _, _, stem in ART[g]:
            if stem in ROWS:
                continue
            frames, _ = ooe_glyph_art.read_sprite(rom.read("so/p_%s.dat" % stem))
            xflip = False
            for k, (_, prt) in enumerate(frames):
                if any(p[7] & 1 for p in prt):
                    raise dropin.Bad("%s frame %d has a y-flipped part: put %s in ROWS" % (stem, k, stem))
                xflip = xflip or any(p[7] & 2 for p in prt)
            if xflip != (stem in MIRROR):
                raise dropin.Bad("%s: x-flipped parts %s, but MIRROR %s it" % (stem, "found" if xflip else "none",
                                                                        "lacks" if xflip else "has"))
    print("flip check: no pages-mode y flips; mirrored pages exactly where x flips are")


def art_overlays(glyph_key):
    params = art_recipe(glyph_key)
    out = []
    for folder, name, stem in ART[glyph_key]:
        pages = ["f_%s.csr" % name] + (["f_%s_1.csr" % name] if stem in MIRROR else [])   # (the mirror: page 1)
        for f in ["c_%s.col" % name] + pages + ["p_%s.opd" % name]:
            out.append({"id": "art-%s" % f, "target": "data/opd/skill/%s/%s" % (folder, f), "new": True,
                        "build": {"kind": "rom-sprite", "params": copy.deepcopy(params), "output": f},
                        "sha256": TESTED.get("art-%s" % f, PENDING)})
    return out


def resources_files(stems):
    files = []
    for stem, (so, sc2, at, count, pal, _) in OOE.items():
        if stem not in stems:
            continue
        files.append({"name": "raw/ooe/so/p_%s.dat" % stem, "from": "ooe", "get": {"path": "so/p_%s.dat" % stem},
                      "sha256": so})
        files.append({"name": "raw/ooe/sc2/f_%s.dat" % stem, "from": "ooe", "get": {"path": "sc2/f_%s.dat" % stem},
                      "sha256": sc2})
        files.append({"name": "raw/ooe/palette_%X.bin" % at, "from": "ooe",
                      "get": {"offset": "0x%X" % at, "size": 4 + 32 * count}, "size": 4 + 32 * count, "sha256": pal})
    return files


# ---- drops: Dana's chest table (SHANOA_GLYPHS_PORT.md 4.5), weight 50 = 5% a chest ------------------------------
STAGE_SHA = {"stage00_00_set.dat": "ff6220cc3661f786d21bc621656e360326246d188f1a502e2372cb21f626d93b",
             "stage00_00_set_hard.dat": "9b88fd7f68dd96edf226808b02cd7c389696ebee313e31df0d64ba0045578104",
             "stage00_01_set.dat": "f9a47233db275d1c79c0aa992cfdbe40d8191f0dc5f610f190baae2d98ed55d9",
             "stage00_07_set.dat": "44fada47bcb60d973620cfcebe3c3d05cbc4f657d8fce5254edb03065e3346bd"}
CHESTS = [  # (overlay id, file, style, expect_chests, category, item)
    ("chest-arcus-ch1-gold", "stage00_00_set.dat", 4, 1, 3, "arcus"),
    ("chest-scutum-ch1-purple", "stage00_00_set.dat", 5, 2, 3, "scutum"),
    ("chest-scutum-ch1-hard-green", "stage00_00_set_hard.dat", 1, 2, 3, "scutum"),
    ("chest-ascia-ch2-gold", "stage00_01_set.dat", 4, 1, 3, "ascia"),
    ("chest-umbra-ch5-gold", "stage00_07_set.dat", 4, 1, 9, "umbra"),
]


def chest_overlays(keys):
    out, seen = [], {}
    for oid, f, style, n, cat, item in CHESTS:
        if item not in keys:
            continue
        o = {"id": oid, "target": "data/stage/" + f,
             "build": {"kind": "chest-items", "params": {"style": style, "expect_chests": n,
                                                        "add": [[cat, {"item": UID[item]}, 50]]}},
             "expect_sha256": seen.get(f, STAGE_SHA[f]), "sha256": TESTED.get(oid, PENDING)}
        seen[f] = o["sha256"]   # (a second overlay on one file starts from the first one's result)
        out.append(o)
    return out


# ---- Shanoa's weapon gate (SHANOA_GLYPHS_PORT.md 7; the patterns checked in this PC's dllShanoa, 2026-12-01) ------
def gate_group():
    sites = [("w83251310", "0x83251310", "3D 8A 00 00 00 0F 94 81 3E 01 00 00 0F 86", 1),
             ("w832513a8", "0x832513A8", "81 FA 8A 00 00 00 0F 94 81 3E 01 00 00 0F 97", 2),
             ("w83251680", "0x83251680", "3D 8A 00 00 00 0F 87 F0 01 00 00", 1),
             ("w832518d8", "0x832518D8", "3D 8A 00 00 00 0F 87 F0 01 00 00", 1),
             ("w83251ba0", "0x83251BA0", "3D 8A 00 00 00 0F 87 F0 01 00 00", 1)]
    return {"id": "shanoa-weapon-glyphs", "when": "early", "families": ["wrexxial"],
            "writes": [{"id": wid, "what": "Shanoa: weapons up to 163 are glyph-shot weapons (was 138)",
                        "target": {"kind": "host-module-func", "module": "dllshanoa.dll", "guest_func": func,
                                   "aob": aob, "offset": off},
                        "expect": "8A", "write": "A3"} for wid, func, aob, off in sites]}


SUMMARY = ("By Dana (Discord: danacrysalis), CVHDmods, ported with permission. Six Order of Ecclesia glyphs for "
           "Shanoa: Refectio heals over 20 s; Arma Custos raises STR for 60 s; Umbra sends a dark soul after enemies; "
           "the weapons Arcus (bow), Ascia (thrown axe) and Scutum (a shield that stops enemy shots). Found in chests "
           "of Chapters 1, 2, 5 and 7. All art comes from your own OoE (USA) ROM; scripts in the HoD proxy's behaviour "
           "engine run them. Needs the Pyramid Map Pack, Legend of Fuma and DLC package 04.")
SUMMARY_NO_WEAPONS = ("By Dana (Discord: danacrysalis), CVHDmods, ported with permission. Three Order of Ecclesia "
                      "glyphs for Shanoa: Refectio heals over 20 s; Arma Custos raises STR for 60 s; Umbra sends a dark soul "
                      "after enemies. Found in chests of Chapters 5 and 7. All art comes from your own OoE (USA) ROM; scripts "
                      "in the HoD proxy's behaviour engine run them. Needs the Pyramid Map Pack and Legend of Fuma DLC.")
HINT = "Your own USA ROM (.nds, or a .zip holding it): every glyph's art is made from it."


def build():
    base, files = dropin.read_zip(open(dropin.shipped_path("glyphs"), "rb").read())
    m = copy.deepcopy(base)
    assert m["version"] == 7, "the shipped glyphs is version %s: check this builder against it" % m["version"]
    m["version"] = 8
    m["made_with"] = {"tool": "glyphs_v8.py (update)", "version": "8"}
    items = [i for i in NEW_ITEMS if WEAPONS or i["kind"] != "weapon"]
    keys = {i["id"] for i in items}
    art_keys = [g for g in ART if g in keys]
    verify_flips(art_keys)
    m["summary"] = SUMMARY if WEAPONS else SUMMARY_NO_WEAPONS
    if WEAPONS:
        m["needs"] = m["needs"] + ["code-patch"]
        m["groups"] = [gate_group()]
    # the ROM is required: no stand-in art, no res. conditions, no fallbacks
    src = m["resources"]["sources"][0]
    src["required"], src["hint"] = True, HINT
    m["resources"]["files"] += resources_files({stem for g in art_keys for _, _, stem in ART[g]})
    overlays = []
    for o in m["overlays"]:
        if o["id"].startswith("art-own-"):
            continue
        o.pop("enabled_if", None) if o.get("enabled_if", "").startswith("res.ooe") else None
        b = o.get("build", {})
        if b.get("kind") == "rom-sprite":
            b["params"].pop("fallback", None)
        overlays.append(o)
    m["overlays"] = overlays + chest_overlays(keys) + [o for g in art_keys for o in art_overlays(g)]
    files = {n: b for n, b in files.items() if not n.startswith("files/refectio_gen_")}
    # items, scripts, data
    m["item_slots"] += items
    bh = m["behaviour"]
    bh["scripts"].append({"id": "ooe-glyphs", "lua": "files/behaviour/ooe-glyphs.lua"})
    bh["data"]["ooe-glyphs"] = "files/behaviour/ooe-glyphs.json"
    for key, uid in UID.items():
        if key not in keys:
            continue
        bh["items"][key] = {"item": uid}
    s = json.loads(files["files/behaviour/settings.json"])
    s.update(str_level1=5, str_max=12.5, missing_hp_bonus=0.75)
    files["files/behaviour/settings.json"] = (json.dumps(s, indent=1, sort_keys=True) + "\n").encode()
    for n in ("ooe-glyphs.lua", "ooe-glyphs.json"):
        files["files/behaviour/" + n] = open(os.path.join(HERE, "glyphs_v8", n), "rb").read()
    # write the working copy
    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    for n, b in files.items():
        p = os.path.join(WORK, *n.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(b)
    with open(os.path.join(WORK, "hodmod.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(m, f, indent=1, ensure_ascii=False)
    pend = [o["id"] for o in m["overlays"] if o.get("sha256") == PENDING]
    print("glyphs v8 written to %s; %d overlay hashes pending a first Start" % (WORK, len(pend)))
    return dropin.main(["pack", "glyphs"])


if __name__ == "__main__":
    sys.exit(build())
