"""Builds the Nathan mod version 10: version 9 (nathan_v9.py) plus Card Swap back in his Y slot and a summon that
covers the whole view.

    python -I nathan_v10.py           apply the v10 changes to the v9 working copy in hodmods/nathan/, then pack it

Dana's bug notes: "summon AoE is too small" ("the whole visible area, or at least 2x"). Uranus's summons struck only
their art's particle boxes. v10 adds, on each visible tick of a summon, one strike over this machine's view
(hod.camera, HoD Tools after 0.6.1; without it a 640 x 360 box round him), at dss.json "summon_view_power" times the
pair's own power (default 0.5, a first pick to tune), each enemy once every 12 ticks (its own strike key 3; the
particles use 0-2 since v12: hod.strike takes keys 0-3 only). The particle hits stay. Black Dog's view strike heals nothing and gives no aura (only its
particles do), and Pluto's (a == 8) summon still strikes nothing.
Card Swap (as the tools' own nathan v9 of HoD Tools 0.7.0 makes it, tools/make_hodmods.py nathan_host_package): the
host package's weapon table gets one "utility" row after the Hunter Whip (table-row "utility": 1, weapon 0x96 = item
0xC9: no attack, stats or sprites, an item that only fills a slot), named by index 1 of text groups 0 and 1, and the
def-clone starts him with it in word 1 ("equip_1"). A seat that already played him gets it once at Start from the Mod
Loader itself (hodlib/charsave.py START_GRANTS, keyed by his character uuid). Y stays the script's (native_off
"weapon_y"): the item does nothing there.
Like v9, it needs HoD Tools after 0.6.1 (0.7.0 for Card Swap). Not tried in the game.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402
import nathan_v8  # noqa: E402
import glyphs_v10  # noqa: E402  (read_work)
from hodmod_dropin import replace_once as rep  # noqa: E402

DIR = nathan_v8.DIR
VIEW_POWER = 0.5
PKG = "nathan-host"
TABLE, DEF = "data/item/weaponset_dlc18.dat", "data/player/player_test13.def"
WHIP_ITEM, CARD_SWAP_ITEM = 0xC8, 0xC9      # (weapons 0x95 and 0x96: item = weapon + 0x33)
CARD_SWAP_TEXT = ("Card Swap", "Hold Y to show equipped cards.\nLeft/Right: Action Card.\nUp/Down: Attribute Card.")


def change_dss_json(d):
    assert "summon_view_power" not in d and "whip_row" in d
    out = {}
    for k, v in d.items():
        out[k] = v
        if k == "whip_row":
            out["summon_view_power"] = VIEW_POWER
    return out


def change_dss_lua(t):
    return rep(t, """\
  local power, elem = magic(p, s, URANUS_POWER[a + 1]), S.mercury_elements[a + 1]
  local live = {}
""", """\
  local power, elem = magic(p, s, URANUS_POWER[a + 1]), S.mercury_elements[a + 1]
  -- the whole view too (Dana's bug notes: the summon's area was too small): this machine's camera, else 640 x 360
  -- round him; dss.json summon_view_power x the pair's power, each enemy once in 12 ticks (its own strike key 3:
  -- hod.strike takes keys 0-3 only, and a key out of range raises, which turns the whole mod off; particles 0-2)
  local vp = tonumber(S.summon_view_power) or 0
  if vp > 0 then
    local x0, y0, x1, y1
    if hod.camera then x0, y0, x1, y1 = hod.camera() end
    if not (x0 and y1) then x0, y0, x1, y1 = (p.x or sm.x) - 320, (p.y or sm.y) - 180, (p.x or sm.x) + 320, (p.y or sm.y) + 180 end
    local hw, hh = min(4096, (x1 - x0) * .5), min(4096, (y1 - y0) * .5)
    summon_strike(p, (x0 + x1) * .5, (y0 + y1) * .5, hw, hh, power * vp, elem, 3)
  end
  local live = {}
""", "summon view strike")


def add_card_swap(man):
    pk = [k for k in man["packages"] if k["id"] == PKG]
    assert len(pk) == 1, PKG
    make = pk[0]["make"]
    row = make[TABLE]["params"]
    assert row["first"] == WHIP_ITEM - 0x33 and "utility" not in row, row
    row["utility"] = 1
    fields = make[DEF]["params"]["fields"]
    assert fields["weapon"] == WHIP_ITEM and "equip_1" not in fields, fields
    fields["equip_1"] = CARD_SWAP_ITEM
    for path, mk in make.items():
        if mk.get("kind") != "text-bank":
            continue
        strings = mk["params"]["strings"]
        for group, text in ((0, CARD_SWAP_TEXT[0]), (1, CARD_SWAP_TEXT[1])):
            at = [i for i, s in enumerate(strings) if s[0] == group]
            assert len(at) == 1, (path, group, at)          # (the whip's: index 0, so Card Swap is index 1)
            strings.insert(at[0] + 1, [group, {"text": text}])


def change(man, files):
    assert man["version"] == 9, "nathan is version %s: this builder takes version 9" % man["version"]
    man["version"] = 10
    man["made_with"] = {"tool": "nathan_v10.py (update)", "version": "10"}
    add_card_swap(man)
    dss = json.loads(files[DIR + "dss.json"])
    files[DIR + "dss.json"] = (json.dumps(change_dss_json(dss), indent=1) + "\n").encode()
    files[DIR + "dss.lua"] = change_dss_lua(files[DIR + "dss.lua"].decode("utf-8")).encode("utf-8")


def build(argv):
    if argv:
        print(__doc__)
        return 2
    d = os.path.join(dropin.WORK, "nathan")
    man, files = glyphs_v10.read_work(d)
    change(man, files)
    dropin.write_work(d, man, files)
    print("nathan v10 written to", d)
    return dropin.main(["pack", "nathan"])


if __name__ == "__main__":
    sys.exit(build(sys.argv[1:]))
