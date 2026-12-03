"""glyphs v11: the title "Shanoa: New Glyphs", its texts and the Chapter 7 chests, on the v10 working copy.

    python -I glyphs_v11.py         apply to hodmods/glyphs/ and pack hodmods/out/glyphs.hodmod

Refectio: Chapter 7 Normal gold, Chapter 7 Hard purple and gold (not Normal purple). Arma Custos: in no official stage;
a custom stage's developer places it (item c58f9173-ee07-5a2e-a167-3384b99ca4fb, its item slot stays).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402
from glyphs_v10 import read_work  # noqa: E402

WORK = os.path.join(dropin.WORK, "glyphs")
ARMA = "c58f9173-ee07-5a2e-a167-3384b99ca4fb"
OLD = "Found in chests of Chapters 1, 2, 5, 6 and 7."
NEW = "Found in chests of Chapters 1, 2, 5, 6 and 7, but Arma Custos only where a custom stage puts it."
# (hodtools 0.7.0 on the stock stage files; Hard gold is made on the file Hard purple changed)
HASHES = {"chests-normal-boss": "e4cd025db194d7fe861c2b419eb4f2284b94ad205d7a505cac25c2e52d7964c4",
          "chests-hard-boss": "ad46c3cb665481e98cffbcfd2c33069d35d8c0c864bbd14f10ed995722eecc52"}

if __name__ == "__main__":
    m, files = read_work(WORK)
    assert m["version"] == 10
    m["version"], m["title"] = 11, "Shanoa: New Glyphs"
    m["warning"] = ("Saves that hold any of these glyphs may not load right once this mod is off. Your saves are backed "
                    "up each time you turn it on.")
    m["made_with"] = {"tool": "glyphs_v11.py (update)", "version": "11"}
    assert m["summary"].count(OLD) == 1
    m["summary"] = m["summary"].replace(OLD, NEW).replace("; scripts in the HoD proxy's behaviour engine run them.", ".")
    ov = {o["id"]: o for o in m["overlays"]}
    purple = ov["chests-normal-purple"]
    m["overlays"].remove(purple)
    ov["chests-normal-boss"]["expect_sha256"] = purple["expect_sha256"]
    for oid, sha in HASHES.items():
        add = ov[oid]["build"]["params"]["add"]
        keep = [a for a in add if a[1] != {"item": ARMA}]
        assert len(add) == 2 and len(keep) == 1
        ov[oid]["build"]["params"]["add"], ov[oid]["sha256"] = keep, sha
    dropin.write_work(WORK, m, files)
    sys.exit(dropin.main(["pack", "glyphs"]))
