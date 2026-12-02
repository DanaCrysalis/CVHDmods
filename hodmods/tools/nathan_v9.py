"""Builds the drop-in Nathan mod (version 9): version 8 (nathan_v8.py) plus the host whip fix and Pluto + Unicorn's
sub-weapons, from HoD Tools.

    python -I nathan_v9.py            write hodmods/nathan/ from the shipped version (7) and pack hodmods/out/nathan.hodmod
    python -I nathan_v9.py --work     only the version 9 changes, on the version 8 working copy in hodmods/nathan/

A player's report (2026-12-02): the host Nathan swings Simon (8-bit)'s whip. The host package copied Simon's whip row
as it is (sprite ids 0xFFACABAA = p_wpaa-ac: Simon's visible chain and Simon's short hit clips, with that art copied in
by host-weapon-art), while Nathan's body frames draw his own whip: two whips, a short hit area, the card effects out of
place. The compiled Nathan's row named 0xFFF2F1F0 = p_wpf0-2, the invisible whip whose hit clips fit the drawn whip and
whose clips 2-32 are the card pairs' whip shapes. And dss.lua filtered hod.weapon_clip by row 0x91 (the compiled
package's whip row); the host row is 149 (0x95), so the pairs' whip shapes never switched on.
  manifest (package nathan-host)
    * the whip row (weaponset_dlc18.dat, row 149): "sprites": 0xFFF2F1F0 (a table-row key of HoD Tools after 0.6.1)
    * p_wpf0-2.opd, c_wpf0.col and f_wpf0.csr in his own package's data/opd/weapon/wp/ (the art run's weapon folder,
      taken like chost/): the game looks for a DLC row's weapon sprites in the package that holds the row. No
      host-weapon-art (Simon's whip art) any more
    * the art run keeps its weapon files in the package (no "weapon": "game"), and the five host-weapon-* new-file
      overlays go: a package holding the same paths made the Mod Loader call the mod incompatible
  data (dss.json)
    * "whip_row": 149, the whip row dss.lua's hod.weapon_clip filters by
  code (dss.lua)
    * hod.weapon_clip(p, clip, S.whip_row) (any row when it is missing or out of range)
    * no hod.sprite of p_wpf0: the game loads it for the whip, by name, which is what palette_of "p_wpf0" finds
    * Pluto + Unicorn: the attack answer is {cancel = true} (HoD Tools after 0.6.1; older tools ignore cancel and
      scale = 0 still leaves 1 damage), and his native sub-weapons' hits are cancelled too (hurt's 6th argument `by`)
Needs HoD Tools after 0.6.1: 0.6.1 refuses the row's "sprites" key, so this version can't be added there. Release it
with (or after) that tools release, and keep v8 for 0.6.1.
Not tried in the game: whip reach against a penned enemy, Mercury + Salamander's whip, one whip drawn.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402
import nathan_v8  # noqa: E402
from hodmod_dropin import replace_once as rep  # noqa: E402

DIR = nathan_v8.DIR
PKG = "nathan-host"
WHIP_ROW = 149                       # (the host package's whip row, weaponset_dlc18.dat "first")
WHIP_SPRITES = 0xFFF2F1F0            # (p_wpf0-2, the compiled Nathan's whip)
ROW = "data/item/weaponset_dlc18.dat"
ART_TAKES = ("data/opd/player/chost/p_body.opd", "data/opd/player/chost/")
WEAPON_FOLDER = "data/opd/weapon/wp/"
WEAPON_OVERLAYS = ["host-weapon-%s" % n for n in ("p-wpf0-opd", "p-wpf1-opd", "p-wpf2-opd", "c-wpf0-col", "f-wpf0-csr")]


def change_manifest(man):
    pkg = [p for p in man["packages"] if p["id"] == PKG]
    assert len(pkg) == 1, "no single %s package" % PKG
    make = pkg[0]["make"]
    row = make[ROW]
    assert row["kind"] == "table-row" and row["params"].get("first") == WHIP_ROW and "sprites" not in row["params"], row
    row["params"]["sprites"] = WHIP_SPRITES
    for rel in ART_TAKES:
        e = make[rel]
        assert e["kind"] == "cotm-nathan-art" and e["params"].get("weapon") == "game", (rel, e)
        del e["params"]["weapon"]
    art = man["behaviour"]["data"]["dss-art"]["build"]   # (the same art run: its dss_art.json doesn't change)
    assert art["kind"] == "cotm-nathan-art" and art["params"].get("weapon") == "game", art
    del art["params"]["weapon"]
    assert make[ART_TAKES[0]]["params"] == make[ART_TAKES[1]]["params"] == art["params"]
    assert make[WEAPON_FOLDER] == {"kind": "host-weapon-art", "params": {"host": "simon"}}, make[WEAPON_FOLDER]
    make[WEAPON_FOLDER] = {"kind": "cotm-nathan-art", "params": copy.deepcopy(make[ART_TAKES[0]]["params"]),
                           "take": WEAPON_FOLDER}
    keep = [o for o in man["overlays"] if o.get("id") not in WEAPON_OVERLAYS]
    assert len(man["overlays"]) - len(keep) == len(WEAPON_OVERLAYS), "the host-weapon-* overlays moved"
    man["overlays"] = keep


def change_dss_json(d):
    assert "whip_row" not in d and "mastery_bonus" in d
    out = {}
    for k, v in d.items():
        out[k] = v
        if k == "mastery_bonus":
            out["whip_row"] = WHIP_ROW
    return out


def change_dss_lua(t):
    t = rep(t, """\
  if clip ~= v.clip then   -- (the whip's row 0x91 only, as the compiled clip)
    v.clip = clip
    if clip then hod.weapon_clip(p, clip, 0x91) else hod.weapon_clip(p, nil) end
  end
""", """\
  if clip ~= v.clip then   -- (the Hunter Whip's row only, dss.json whip_row: his package's, as the compiled clip's
    v.clip = clip           -- 0x91 was the compiled package's; an older dss.json without it: any row)
    local row = S.whip_row
    if math.type(row) ~= "integer" or row < 0 or row > 65535 then row = nil end
    if clip then hod.weapon_clip(p, clip, row) else hod.weapon_clip(p, nil) end
  end
""", "weapon_clip row")
    t = rep(t, """\
-- Simon's weapons never load p_wpf0 for the host: it is loaded here as a mod sprite, which the proxy loads with each
-- stage once the mod serves it as a game file (with its palette c_wpf0.col and page beside it; the make_hodmods side
-- is still to come: until then the proxy logs "no art" for it and nothing changes); the game registers it by its name,
-- so palette_of's lookup finds it (until then the palette_of layers are skipped and the Skeleton's frames draw with
-- the body's own palette). Never drawn itself.
if DRAW_ON and hod.sprite and not pcall(hod.sprite, "data/opd/weapon/wp/p_wpf0.opd") then
  hod.log("warn", "dss: p_wpf0 can't be loaded as a mod sprite: the effect palette shows only if the game loads it")
end
""", """\
-- The game loads p_wpf0 itself: it is the Hunter Whip's sprite (his weapon row names p_wpf0-2, in his package, as the
-- compiled Nathan's), and it registers it by its name, so palette_of's lookup finds it (until it is loaded the
-- palette_of layers are skipped and the Skeleton's frames draw with the body's own palette). Never drawn itself.
""", "p_wpf0 mod sprite")
    t = rep(t, """\
  if on and s.action == PLUTO and s.attribute == 8 then return {scale = 0} end   -- (cancel is ignored: 1 damage)
""", """\
  -- (cancel drops the hit on HoD Tools after 0.6.1; older tools ignore it, and scale = 0 leaves 1 damage)
  if on and s.action == PLUTO and s.attribute == 8 then return {cancel = true, scale = 0} end
""", "Pluto + Unicorn attack")
    anchor = """\
  if s.shield then return {cancel = true} end
end, BY_CHARACTER)
"""
    t = rep(t, anchor, anchor + """
-- Pluto + Unicorn: his native sub-weapons' hits do nothing either. hurt's 6th argument `by` is the player behind the
-- source (HoD Tools after 0.6.1; nil before, so nothing changes there). No filter: an enemy target never matches the
-- character filter.
hod.on("hurt", function(target, source, amount, elements, status, by)
  if not by or by == target then return end
  local v = hod.vars(by)
  local s = v and v.dss
  if s and active_pair(by, s, PLUTO, 8) then return {cancel = true} end
end)
""", "Pluto + Unicorn sub-weapons")
    return t


def change(man, files):
    """The version 9 changes, in place, on version 8 (man, files)."""
    assert man["version"] == 8, "nathan is version %s: check this builder against it" % man["version"]
    man["version"] = 9
    man["made_with"] = {"tool": "nathan_v9.py (update)", "version": "9"}
    change_manifest(man)
    dss = json.loads(files[DIR + "dss.json"])
    files[DIR + "dss.json"] = (json.dumps(change_dss_json(dss), indent=1) + "\n").encode()
    files[DIR + "dss.lua"] = change_dss_lua(files[DIR + "dss.lua"].decode("utf-8")).encode("utf-8")


def read_work(d):
    """(manifest, files) of a working copy folder."""
    man = json.load(open(os.path.join(d, "hodmod.json"), encoding="utf-8"))
    files = {}
    for root, _dirs, names in os.walk(d):
        for n in names:
            p = os.path.join(root, n)
            rel = os.path.relpath(p, d).replace(os.sep, "/")
            if rel != "hodmod.json":
                files[rel] = open(p, "rb").read()
    return man, files


def build(argv):
    if argv == ["--work"]:
        d = os.path.join(dropin.WORK, "nathan")
        man, files = read_work(d)
        change(man, files)
        dropin.write_work(d, man, files)
        print("nathan v9 changes written to", d)
        return 0
    if argv:
        print(__doc__)
        return 2
    man, files, d = dropin.unpack_fresh("nathan")
    nathan_v8.change(man, files)
    change(man, files)
    dropin.write_work(d, man, files)
    print("nathan v9 written to", d)
    return dropin.main(["pack", "nathan"])


if __name__ == "__main__":
    sys.exit(build(sys.argv[1:]))
