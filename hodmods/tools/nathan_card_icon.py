"""Nathan v11: the DSS card icon from the player's own Circle of the Moon ROM (HoD Tools 0.7.3 or later).

Runs on the hodmods/nathan/ working copy in place (safe to run again):
  * every card row (soul kind, +0x34 the icon word) draws cell 80 of the sub sheet, not the game's stock soul icons;
  * a rom-icon overlay draws the dropped card, face-on, into that cell from the ROM the mod already takes (raw/cotm),
    with the addresses of CVHDmods mods/nathan/tools/nathan_card_icons.py (drop_sprite), as the tools' docs give them.

    python -I nathan_card_icon.py        then: hodmod_dropin.py pack nathan, hodtools build-hashes, hodtools check
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "..", "nathan", "hodmod.json")
CELL = 80
ICON_WORD = 0x34
SUB_SHEET = ("data/gimmick/icon/icon00_sub.dds", "6ff8a31bec04bee0b9a616c7552efe7cc4c418eaf26093e513e48dba68407750")
OVERLAY = {"id": "card-icon-sub-sheet", "target": SUB_SHEET[0],
           "build": {"kind": "rom-icon", "output": "icon00_sub.dds", "params": {"rom": "AAME", "sheet": "sub", "icons": [
               {"cell": CELL, "parts": "0x454140", "tiles": "0x4548A4", "tiles_size": 7104, "tile_base": 768,
                "palette": "0x453EC0"}]}},
           "expect_sha256": SUB_SHEET[1], "sha256": "0" * 64}


def main(argv):
    if argv:
        print(__doc__)
        return 2
    m = json.load(open(PATH, encoding="utf-8"))
    cards = 0
    for item in m["item_slots"]:
        if item["kind"] != "soul":
            continue
        sets = [s for s in item["set"] if s[0] != ICON_WORD]
        item["set"] = sorted(sets + [[ICON_WORD, "u16", CELL]], key=lambda s: s[0])
        cards += 1
    old = [o for o in m["overlays"] if o["id"] == OVERLAY["id"]]
    if old:
        old[0].update({k: v for k, v in OVERLAY.items() if k != "sha256"})
    else:
        m["overlays"].append(OVERLAY)
    with open(PATH, "w", encoding="utf-8", newline="") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("%d card rows -> cell %d; overlay %s" % (cards, CELL, OVERLAY["id"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
