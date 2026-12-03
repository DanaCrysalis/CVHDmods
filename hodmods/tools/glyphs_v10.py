"""Builds the glyphs mod version 10 from the version 8 working copy (hodmods/glyphs/), in place.

    python -I glyphs_v10.py         apply the v10 changes to hodmods/glyphs/ (v8) and pack hodmods/out/glyphs.hodmod

Version 10 needs HoD Tools 0.7.0 or later (docs: HODMOD_REFERENCE_FOR_AI.md 11.2); keep v8 for 0.6.1. It is 10, not 9,
because the tools' own last glyphs (their FORMER record) is a version 9 that only opens the gate:
  * Arcus, Ascia and Scutum are back (glyphs_v8.py's items, art and chests, as WEAPONS = True built them), with
    "max_index": 163 on their item slots (Shanoa's weapon gate opens 139-163).
  * The weapon gate: "code-patch" in needs and the tools' own group shanoa-weapon-glyphs.json (glyphs_v10/) in groups,
    as it is: the loader matches each write by its target, expect and value. It replaces glyphs_v8.gate_group().
  * Cubus (glyph 11, uuid kept from the port spec): a falling, stacking block whose landed cell is solid terrain
    (hod.solid_box). OoE ram10 art 1:1 from the player's ROM; Chapter 6 gold chest, weight 50.
  * Lapiste (weapon 133) and Pneuma (134) leave the Chapter 5 and 6 gold chests (chest-items "remove"; Dana: "if
    possible"). Both still drop elsewhere (Ch3/Ch4 and Ch7, SHANOA_GLYPHS_PORT.md 4.5).
  * glyphs_v10/ooe-glyphs.lua and ooe-glyphs.json replace the v8 script and its settings.
The tools no longer ship the glyphs, so this builder starts from the v8 working copy, not from a shipped file. New
built-file hashes come from glyphs_v10/hashes.json: what `hodtools build-hashes` (HoD Tools 0.7.0) made from the USA
ROM on 2026-12-03 (the tools' check: "compatible, every hash matches"). Change an overlay and run build-hashes again.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402
import glyphs_v8 as v8  # noqa: E402

WORK = os.path.join(dropin.WORK, "glyphs")
SRC = os.path.join(HERE, "glyphs_v10")
PENDING = v8.PENDING
MAX_INDEX = 163                       # (the gate: weapons 139-163 fire glyph shots)
GATE = json.load(open(os.path.join(SRC, "shanoa-weapon-glyphs.json"), encoding="utf-8"))
REMOVE = [[3, 133], [3, 134]]         # (Lapiste, Pneuma)

CUBUS_TEXT = {"en": ["Cubus", "Drops a block that can be\nstood upon. Blocks stack."],
              "de": ["Cubus", "Lässt einen Block fallen, auf\ndem man stehen kann. Stapelbar."],
              "es": ["Cubus", "Suelta un bloque sobre el que\nse puede estar. Se apilan."],
              "fr": ["Cubus", "Lâche un bloc sur lequel on\npeut se tenir. Ils s'empilent."],
              "it": ["Cubus", "Fa cadere un blocco su cui\nsalire. Si impilano."],
              "ja": ["クブス", "のることのできる ブロックを\nおとす つみかさねられる"]}
CUBUS = v8.glyph("6ac77b74-279c-4c9d-96bc-002f8482296b", "cubus", 11, 2, 4, 32, 10, 2, CUBUS_TEXT)
# ram10, read from the USA ROM (YR9E) on 2026-12-03 as glyphs_v8.OOE: 21 frames, 2 palettes, no flipped parts
v8.OOE["ram10"] = ("5206bd7e80cec70f0912b6fb397c63bb16ea9c65bbeb648c868d39fa879d4a79",
                   "88fb3a9ce9e463b9c7569d34a1e40e90f5b239bc24f72572394b61c3f17e1604", 0xD9C18, 2,
                   "b7a62c320da9d7610f6747eb3748fa928585af0da8567f8145ddb7f7a15c4d44", 21)
v8.ART["cubus"] = [("cbx", "cbx00", "ram10")]
v8.STAGE_SHA["stage00_08_set.dat"] = "ffa88602758203c62fcc2e0b955ec8675d02da4c34357e3f0aa3fd973e1af705"
CUBUS_CHEST = ("chest-cubus-ch6-gold", "stage00_08_set.dat", 4, 1, 9, "cubus")

SUMMARY = ("By Dana (Discord: danacrysalis), CVHDmods, ported with permission. Seven Order of Ecclesia glyphs for "
           "Shanoa: Refectio heals over 20 s; Arma Custos raises STR for 60 s; Umbra sends a dark soul after enemies; "
           "Cubus drops blocks to stand on; the weapons Arcus (bow), Ascia (thrown axe) and Scutum (a shield that stops "
           "enemy shots). Found in chests of Chapters 1, 2, 5, 6 and 7. All art comes from your own OoE (USA) ROM; "
           "scripts in the HoD proxy's behaviour engine run them. Needs HoD Tools 0.7.0 or later, the Pyramid Map Pack, "
           "Legend of Fuma and DLC package 04.")


def change(m, files):
    assert m["version"] == 8, "glyphs is version %s: this builder takes version 8" % m["version"]
    m["version"] = 10
    m["made_with"] = {"tool": "glyphs_v10.py (update)", "version": "10"}
    m["summary"] = SUMMARY
    if "code-patch" not in m["needs"]:
        m["needs"] = m["needs"] + ["code-patch"]
    m["groups"] = [copy.deepcopy(GATE)]
    # items: the three weapons (pinned at 163 or below) and Cubus
    have = {i["id"] for i in m["item_slots"]}
    new = [copy.deepcopy(i) for i in v8.NEW_ITEMS if i["kind"] == "weapon"] + [CUBUS]
    for i in new:
        assert i["id"] not in have, i["id"]
        if i["kind"] == "weapon":
            i["max_index"] = MAX_INDEX
    m["item_slots"] += new
    keys = {i["id"] for i in new}
    for i in new:
        m["behaviour"]["items"][i["id"]] = {"item": i["uuid"]}
    v8.UID.update({i["id"]: i["uuid"] for i in new})
    # art: the player's ROM, 1:1
    art_keys = [g for g in v8.ART if g in keys]
    v8.verify_flips(art_keys)
    have_res = {f["name"] for f in m["resources"]["files"]}
    m["resources"]["files"] += [f for f in v8.resources_files({s for g in art_keys for _, _, s in v8.ART[g]})
                                if f["name"] not in have_res]
    overlays = m["overlays"]
    # chests: the weapons' (v8's table), then Ch5 gold loses Lapiste and Pneuma (the Umbra overlay), then Ch6 gold
    chests = v8.chest_overlays(keys)
    umbra = [o for o in overlays if o["id"] == "chest-umbra-ch5-gold"]
    assert len(umbra) == 1
    umbra[0]["build"]["params"]["remove"] = copy.deepcopy(REMOVE)
    umbra[0]["sha256"] = PENDING
    v8.CHESTS.append(CUBUS_CHEST)
    cubus = [o for o in v8.chest_overlays({"cubus"})]
    assert len(cubus) == 1
    cubus[0]["build"]["params"]["remove"] = copy.deepcopy(REMOVE)
    ids = {o["id"] for o in overlays}
    for o in chests + cubus:
        assert o["id"] not in ids, o["id"]
    m["overlays"] = overlays + chests + cubus + [o for g in art_keys for o in v8.art_overlays(g)]
    for n in ("ooe-glyphs.lua", "ooe-glyphs.json"):
        files["files/behaviour/" + n] = open(os.path.join(SRC, n), "rb").read()
    hashes = json.load(open(os.path.join(SRC, "hashes.json"), encoding="utf-8"))
    for o in m["overlays"]:
        o.update(hashes.get(o["id"], {}))


def read_work(d):
    m = json.load(open(os.path.join(d, "hodmod.json"), encoding="utf-8"))
    files = {}
    for root, _dirs, names in os.walk(d):
        for n in names:
            p = os.path.join(root, n)
            rel = os.path.relpath(p, d).replace(os.sep, "/")
            if rel != "hodmod.json":
                files[rel] = open(p, "rb").read()
    return m, files


def build(argv):
    if argv:
        print(__doc__)
        return 2
    m, files = read_work(WORK)
    change(m, files)
    dropin.write_work(WORK, m, files)
    pend = [o["id"] for o in m["overlays"] if o.get("sha256") == PENDING]
    print("glyphs v10 written to %s; %d overlay hashes still pending (hodtools build-hashes)" % (WORK, len(pend)))
    return dropin.main(["pack", "glyphs"])


if __name__ == "__main__":
    sys.exit(build(sys.argv[1:]))
