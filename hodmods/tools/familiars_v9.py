"""Builds the drop-in Familiars mod (version 9) from the shipped one: hodmods/familiars/ is rewritten from scratch.

    python -I familiars_v9.py       write hodmods/familiars/ and pack hodmods/out/familiars.hodmod

The Ghost card (bug_notes.txt, Alucard):
  * 25 % less damage at every level: ghost_power_l1 10 -> 7.5, ghost_power_max 40 -> 30.
  * It heals on every hit from level 1 (was only from 8 cards): at most 1 HP a hit at level 1 rising to 2 HP at level 9
    (the cap goes linearly from ghost_steal_l1 to ghost_steal_max over the levels and the heal is the hit's HP lost
    under the cap, rounded down, at least 1: so 1 HP at levels 1-8 and 2 HP at level 9).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402
from hodmod_dropin import replace_once as rep  # noqa: E402

DIR = "files/behaviour/familiars/"


def change_lua(t):
    t = rep(t, '{"ghost_steal_from", 0, 98, 7, true}, {"ghost_steal_max", 0, 999, 8},',
            '{"ghost_steal_from", 0, 98, 7, true}, {"ghost_steal_max", 0, 999, 8}, {"ghost_steal_l1", 0, 999, 8},',
            "settings range")
    t = rep(t, "                               amount = max(1, round(min(hp_lost, V.ghost_steal_max)))}",
            "                               amount = max(1, floor(min(hp_lost, ghost_steal_cap(f.copies))))}",
            "steal amount")
    t = rep(t, '-- ---- what a strike hit (the owner\'s machine: the hit event, queued)',
            "-- the Ghost's heal a hit at most: ghost_steal_l1 at one card to ghost_steal_max at max_copies (drop-in v9)\n"
            "local function ghost_steal_cap(copies)\n"
            "  local span = V.max_copies - 1\n"
            "  local k = span > 0 and (clamp(copies, 1, V.max_copies) - 1) / span or 1\n"
            "  return V.ghost_steal_l1 + (V.ghost_steal_max - V.ghost_steal_l1) * k\n"
            "end\n"
            '-- ---- what a strike hit (the owner\'s machine: the hit event, queued)', "cap helper")
    return t


def build():
    man, files, d = dropin.unpack_fresh("familiars")
    assert man["version"] == 8, "the shipped familiars is version %s: check this builder against it" % man["version"]
    man["version"] = 9
    man["made_with"] = {"tool": "familiars_v9.py (update)", "version": "9"}
    st = json.loads(files[DIR + "settings.json"])
    assert (st["ghost_power_l1"], st["ghost_power_max"], st["ghost_steal_from"]) == (10.0, 40.0, 7)
    st.update(ghost_power_l1=7.5, ghost_power_max=30.0, ghost_steal_from=0, ghost_steal_l1=1.0, ghost_steal_max=2.0)
    files[DIR + "settings.json"] = (json.dumps(st, indent=1) + "\n").encode()
    files[DIR + "main.lua"] = change_lua(files[DIR + "main.lua"].decode("utf-8")).encode("utf-8")
    dropin.write_work(d, man, files)
    print("familiars v9 written to", d)
    return dropin.main(["pack", "familiars"])


if __name__ == "__main__":
    sys.exit(build())
