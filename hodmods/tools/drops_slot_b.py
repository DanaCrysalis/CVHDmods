"""Moves the enemy card drops from slot A to slot B: Nathan v11 (on v10) and the combined Alucard mod v11 (on v10).

    python -I drops_slot_b.py       apply to hodmods/nathan/ and hodmods/familiars/ and pack both

The game (82242F18) rolls slot B before A, and an empty B that wins ends the roll with nothing, so with high luck an item
in A of an enemy whose B is empty can't drop. enemy-drops fills A first, so a placeholder goes into A before the card:
EMPTY is category 17, past the last real category; its word in the game's category table (821D4878 + 4 x 17) is 0, so
the code is item 0, which the drop roll, the Compendium (823F7C40, 823F82A0, 823F8DC8, 823F8EA8) and the seen test
(823F9370) all take for an empty slot. Enemies that already have an item in B (A holds the card) stay as they are.
"""
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402
from glyphs_v10 import read_work  # noqa: E402

EMPTY, EMPTY_RATE = 0x110000, 50           # (50: the rate the stock rows have in an empty A)
MOVE = {"nathan": ["ya_skl", "sf_une", "fu_sg", "honeb", "syoku", "ent", "grasha", "harpy"],
        "familiars": ["armc02", "sf_bor", "imp"]}
# results of hodtools 0.7.0 on the stock EnemyParam.dat: after the placeholders (Nathan's own overlay), after the cards
HASHES = {"nathan": ("fac0f60063467f751aa0150557157f0a7bcd44cc7b1aeaf704079aa86ed16b0f",
                     "9b88ae47354d50a81bfa5b13f478da1fd035b2e73a2ba0220c023d96e6336903"),
          "familiars": (None, "e075a46ac11f2e1edc96bd2c424778f92d75e9c9ce95601b2500f50e9912ab03")}


def change(mid, m):
    assert m["version"] == 10, (mid, m["version"])
    m["version"] = 11
    m["made_with"] = {"tool": "drops_slot_b.py (update)", "version": "11"}
    at = [i for i, o in enumerate(m["overlays"]) if o["build"]["kind"] == "enemy-drops"
          and o["target"] == "data/enemy/enemyparam.dat"]
    assert len(at) == 1
    cards = m["overlays"][at[0]]
    assert set(MOVE[mid]) <= {d[0] for d in cards["build"]["params"]["drops"]}
    empties = [[e, EMPTY, EMPTY_RATE] for e in MOVE[mid]]
    first_sha, cards["sha256"] = HASHES[mid]
    if first_sha is None:                  # (one recipe holds 16 drops, one mod 64 overlays: Alucard's fit in one recipe)
        cards["build"]["params"]["drops"][:0] = empties
        return
    first = copy.deepcopy(cards)           # (Nathan's 8 + 15 don't)
    first["id"] = "drops-slot-a-empty"
    first["build"]["params"]["drops"] = empties
    first["sha256"] = cards["expect_sha256"] = first_sha
    m["overlays"].insert(at[0], first)


if __name__ == "__main__":
    for mid in MOVE:
        d = os.path.join(dropin.WORK, mid)
        m, files = read_work(d)
        change(mid, m)
        dropin.write_work(d, m, files)
        dropin.main(["pack", mid])
