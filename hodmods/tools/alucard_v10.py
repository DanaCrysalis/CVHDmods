"""Builds the combined Alucard mod (Shield Rod and Familiars) version 10, in place in hodmods/familiars/.

    python -I alucard_v10.py        merge hodmods/shield-rod/ (v7) into hodmods/familiars/ (v9) and pack it

It keeps the familiars' id and uuid (the tools' record of Dana's mods allows no other), so it is an update of Familiars,
and every item uuid of both mods, so saved cards and rods stay valid. It conflicts with the separate Shield Rod mod.
The rod's settings are the behaviour data "rod-settings": one mod has one set of data names.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402
from glyphs_v10 import read_work  # noqa: E402

WORK = os.path.join(dropin.WORK, "familiars")
ROD = os.path.join(dropin.WORK, "shield-rod")
TITLE = "Alucard: Shield Rod and Familiars"
SUMMARY = ("By Dana (Discord: danacrysalis), CVHDmods, ported with permission. Symphony of the Night's Shield Rod and five "
           "familiar cards for Alucard. Rod: guard with a shield and press the rod's button to cast that shield's spell; "
           "rarely in Chapter 8 Hard's boss chest. Cards go in the Enchanted row; more copies make the familiar stronger. "
           "The Bat, Ghost and Imp drop theirs; Faerie and Sword are in Chapter 7 and 8 Hard's purple chests. Art and "
           "sounds come from your own SotN USA disc. Needs the Pyramid Map Pack and One Who is Many DLC.")
WARNING = ("Saves that hold the Shield Rod or a familiar card may not load right once this mod is off. Your saves are "
           "backed up each time you turn it on.")


def change(m, files, r, rod_files):
    assert (m["version"], r["version"]) == (9, 7), "needs familiars v9 and shield-rod v7"
    m["version"], m["title"], m["summary"], m["warning"] = 10, TITLE, SUMMARY, WARNING
    m["made_with"] = {"tool": "alucard_v10.py (familiars + shield-rod)", "version": "10"}
    m["conflicts_with"] = [{"uuid": r["uuid"], "name": "Shield Rod (the separate mod)"}]
    ids = {o["id"] for o in m["overlays"]}
    assert not ids & {o["id"] for o in r["overlays"]}
    for key in ("needs", "touches", "overlays", "item_slots"):
        m[key] = m[key] + [x for x in r[key] if x not in m[key]]
    chest = next(o for o in m["overlays"] if o["id"] == "chest")   # (made on the file chests-sword already changed)
    chest["expect_sha256"] = next(o for o in m["overlays"] if o["id"] == "chests-sword")["sha256"]
    chest["sha256"] = "81b3f5fd9e67e64dee6175a169fa4ba25a734ed88d817dc324c9ccc6ffa15506"
    assert m["resources"]["sources"] == r["resources"]["sources"]
    have = {f["name"]: f for f in m["resources"]["files"]}
    for f in r["resources"]["files"]:
        assert have.get(f["name"], f) == f, f["name"]
        if f["name"] not in have:
            m["resources"]["files"].append(f)
    b, rb = m["behaviour"], r["behaviour"]
    assert set(rb["data"]) == {"settings"}
    files["files/behaviour/rod-settings.json"] = rod_files.pop(rb["data"]["settings"])
    for n, data in rod_files.items():
        if n.endswith(".lua"):
            old = b'hod.data("settings")'
            assert data.count(old) == 1
            data = data.replace(old, b'hod.data("rod-settings")')
        assert n not in files or files[n] == data, n
        files[n] = data
    b["scripts"] += rb["scripts"]
    b["items"].update(rb["items"])
    b["data"]["rod-settings"] = "files/behaviour/rod-settings.json"
    b["bins"] = dict(b.get("bins", {}), **rb["bins"])
    b["rows"] = b.get("rows", []) + rb["rows"]


def build(argv):
    if argv:
        print(__doc__)
        return 2
    m, files = read_work(WORK)
    change(m, files, *read_work(ROD))
    dropin.write_work(WORK, m, files)
    return dropin.main(["pack", "familiars"])


if __name__ == "__main__":
    sys.exit(build(sys.argv[1:]))
