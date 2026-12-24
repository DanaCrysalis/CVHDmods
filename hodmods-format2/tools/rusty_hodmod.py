"""Builds Rusty as a .hodmod of format 2 (version 3): Rustea Sprincul, C-Lab's Rusty (PC-98), a character of her own on
Julius's moves (DLC 11). Nothing of the game or of Rusty is carried: her body art, her whip, her sub-weapon art and her
sounds are made on the player's PC by the Mod Loader from their own Rusty hard-disk image (rom-sprite / rom-sound,
pc98-hdi source), and her moves are Julius's own (the host keeps his code native), with no whip hold. Her menu art is cut
from Dana's portrait (hodmods/tools/rusty_v1/rusty_menu_art.png, carried as Nathan's is). Her four sub-weapons are items run by a Lua
script (rusty/rusty.lua). The version for today's HoD Tools is hodmods/tools/rusty_hodmod.py.

    python -I rusty_hodmod.py         write hodmods-format2/rusty/ and pack hodmods-format2/out/rusty.hodmod

Format 2 names everything by id, uuid or game:<kind>/<name>: no item numbers, seats, packages, icon cells or text ids are
in here any more. Every uuid is the one version 2 had, so what players own and have mastered stays theirs.

The native CVHDmods Rusty (mods/rusty, a compiled module of her own) is where every number here comes from: her frame
picks per Julius body slot (rusty.py SLOTS), her text, her sub-weapon rows and art (rusty_subweapons.py) and her sound
picks (config/rusty_audio.json). What this one does not have, against the native build:
  * the shake and the grey palette of slots 41 / 42 (turned to stone);
  * Time Slow's own faster whip slots: the engine's attack_speed modifier scales her body and the whip together.
"""
import hashlib
import io
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)                                        # hodmods-format2
SRC = os.path.join(HERE, "rusty")                                   # the script, its settings, her armour list
V1 = os.path.join(WORK, "..", "hodmods", "tools", "rusty_v1")       # what is the same in both versions: her portrait, her motions
MID = "rusty"
VERSION = 3
MOD_UUID = "e399d2d4-635f-4876-8357-7db8b13cba20"
CHAR_UUID = "900586b1-dcf0-42ee-bbf3-e66b1a2429fe"
ITEM_UUID = {"chappy": "bfa3fa36-9965-4edf-a5b6-6829c666a0b4", "hourglass": "f415c1b8-2317-4652-92e3-ada5ba81e41f",
             "mind-slasher": "07d0e597-6df1-422c-96a4-7d12c22c0920",
             "shadow-dance": "633957a2-c813-4690-87c0-30a5c097cc75"}
# Her whip had no uuid of its own in version 2: this is the one the Mod Loader gave it then (saves hold it).
WHIP_UUID = "36e442ee-6aea-5806-924e-4c8e3de17329"
LANGS = ("de", "en", "es", "fr", "it", "ja")

# ---- her disk ------------------------------------------------------------------------------------------------------
JO_EXE = {"jpn": "25c21c494bb8b7eb1f6664ba13d34ea4042a6ee3a9596169b72e6df3d9b6b111",
          "en": "94a543108e0770ad92ead333334672bdfe851569d5fcac4119db123ac8596804"}
DISK = {"PAGE0.TBL": "17e630cafe100037264659d5ec8dd3c1d0c2eaf4d74cf0afe8f495678c862f93",
        "PAGE0.DAT": "62f422a691d8ab6f4ff2be031e62e5114dee2baf3e46ef97b81394baf27c1109",
        "PAGE1.TBL": "21a23b261fa31084995750a2813828495f8102f26408c96e0630ed75a8032798",
        "PAGE1.DAT": "1c9e8a4472806611bb89cd640a580ca48d06e1e90758a4c42dfd2fdff20e9777",
        "PAGE2.TBL": "5077db2b3dbc248e44708b1c76ff2b9092c0e5bf4c80da421100241a62f24395",
        "PAGE2.DAT": "68a7c8a7d5a35a543346a7748806ac55e57100d6029742fe9d54254140c4758a",
        "KIME.TBL": "e2c2111a7edc7beade0ec7c18a36857f9cb5603c2a04bb978a4f4ef4f2760983",
        "KIME.DAT": "2ab4b77289aea11fa01974c75c4ec64c23fa8fb99174d408858c4115e1f0dcec",
        "BG1.RGB": "9c6933fb2b5a72e30445b8367f579bb8b9915f10681edc020faca829ba0e522f",
        "GAMES.PPS": "72ed52b8406170190d18d7aed1fa1c611b1b9512016548ad9ccbb6372fdacf8f",
        "CLEAR.PPS": "57183306136cab953564ac80d157b61aaa1d5dd16297b9d5838795fb274a71ef"}


def resources():
    files = [{"name": "raw/rusty/JO.EXE", "from": "rusty", "get": {"path": "JO.EXE"}, "sha256": dict(JO_EXE)}]
    files += [{"name": "raw/rusty/" + n, "from": "rusty", "get": {"path": n}, "sha256": h} for n, h in DISK.items()]
    return {"sources": [{
        "id": "rusty", "label": "Rusty (PC-98) hard-disk image", "kind": "pc98-hdi", "required": True,
        "hint": "Your own Rusty hard-disk image (.hdi or .nhd, or a .zip holding it): the Japanese release or the "
                "English patch.",
        "accept": [{"id": "jpn", "label": "Japanese release (folder RUSTY)", "game_code": "PC98-RUSTY",
                    "folder": "RUSTY", "files": {"JO.EXE": JO_EXE["jpn"]}},
                   {"id": "en", "label": "English patch", "game_code": "PC98-RUSTY",
                    "files": {"JO.EXE": JO_EXE["en"]}}]}],
        "files": files}


# ---- her body: PAGE0 (right-facing set) + KIME, on Julius's 49 body slots ---------------------------------------
# Julius's step ticks per animation (dlc:11 p_juli.opd, read 2026-12-02): a slot given as a list of her frames keeps
# his steps and spreads her pictures over them (rusty.py steps_for), so every motion lasts as long as his.
JULIUS_TICKS = [
    [8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 31], [3, 3, 5, 3, 3, 3, 3, 5, 3, 3], [4, 4], [3, 3, 3, 3], [3, 3, 3, 3], [3],
    [3, 3, 3, 3], [2, 2, 3, 3, 3], [3, 3, 3], [4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3], [3, 3, 3], [1, 1],
    [3, 3, 3, 3], [3, 3, 3], [3, 3, 2, 2, 2, 2, 1, 1, 1, 4, 4, 6], [4, 2, 2], [3, 3, 2, 2, 2, 2, 1, 1, 1, 3, 4, 6],
    [4, 2, 2], [3, 3, 2, 2, 2, 2, 1, 1, 1, 3, 4, 6], [4, 2, 2], [31, 4, 4, 4], [3] * 9,
    [1, 1, 1, 1, 1, 1, 1, 4, 4, 4, 2, 2, 2], [1, 1, 1, 1, 1, 6, 6, 6], [4, 4], [3, 3], [1], [1], [160], [3] * 9,
    [6, 10, 4], [3, 3], [3, 3], [4] * 14, [3, 3, 2, 2, 2, 2, 1, 1, 1, 4, 4, 6], [3, 3, 2, 2, 2, 2, 1, 1, 1, 4, 4, 6],
    [3, 3, 2, 2, 2, 1, 2, 1, 1, 3, 4, 6], [3, 3, 2, 2, 2, 2, 1, 1, 1, 4, 4, 6], [3, 3, 2, 2, 2, 2, 1, 1, 1, 3, 4, 6],
    [3, 3, 2, 2, 2, 2, 1, 1, 1, 3, 4, 6], [2, 2, 2, 2], [1], [2, 2, 2], [1], [1], [1], [4, 4, 4, 4, 4],
    [2, 2, 3, 2, 2, 2, 4, 4, 4], [3] * 9]
assert len(JULIUS_TICKS) == 49

# The diagonal lashes' turned arm (rusty.py ARM_TURNS): frame, shoulder, the arm's height band, degrees up. A frame is
# one picture here, so it is cut: the body left of the shoulder is the animation's frame, and rusty.lua draws the rest
# (below the arm, above it, and the arm turned about the shoulder) whenever that frame shows.
ARMS = {"arm66u": (66, (7, -36), (-38, -32), 45), "arm69u": (69, (6, -35), (-38, -32), 45),
        "arm69d": (69, (6, -35), (-38, -32), -45)}
ARM_PIECES = ("left", "low", "high", "arm")
SLIDE, HANG, KIME = "slide", "hang", 3000           # pseudo frames: 77 turned 24 degrees (a low slide); 3000 + k = KIME frame k
WALK = [(40, 4), (41, 4), (42, 4), (43, 6), (44, 4), (45, 4), (46, 4), (39, 6)]
STD = [64, 64, 64, 65, 65, 65, 66, 66, 66, 66, 66, 66]
CROUCH = [60] * 6 + [61] * 6
JUMP = [67, 67, 67, 68, 68, 68, 69, 69, 69, 69, 69, 69]
DIAG_STD, DIAG_UP, DIAG_DOWN = STD[:6] + ["arm66u"] * 6, JUMP[:6] + ["arm69u"] * 6, JUMP[:6] + ["arm69d"] * 6
UP_STD = [78, 78, 79, 79, 80, 80, 81, 81, 81, 81, 81, 81]
JUMP_UP = [67, 67, 67, 68, 68, 68, 76, 76, 76, 76, 76, 76]
SLOTS = {
    0: [39], 1: ("own", WALK), 2: [40], 3: [78], 4: [39],
    5: [50], 6: [50], 7: [50, 39],
    8: [47], 9: [49, 48], 10: [47], 11: [47], 12: [50, 39], 13: [50, 39],
    14: STD, 15: [66, 39], 16: CROUCH, 17: [61, 50], 18: JUMP, 19: [66],
    20: [58], 21: [SLIDE], 22: [63, 64, 66], 23: [67, 68, 69],
    24: [79], 25: [79], 26: [70], 27: [71], 28: [71], 29: [77],
    30: [KIME], 31: [77], 32: [74], 33: ("own", WALK),
    34: UP_STD, 35: DIAG_STD, 36: JUMP_UP, 37: DIAG_UP, 38: DIAG_DOWN, 39: JUMP,
    40: [81], 41: [39], 42: [39],
    43: [HANG], 44: [HANG], 45: [HANG],                              # 76 with its origin at her raised hand
    46: [78], 47: [79], 48: [81],
    49: ("own", [(KIME + k, 5) for k in range(16)] + [(KIME + 16, 70)]),     # her level-clear twirl (rusty.lua, motions.json)
    50: ("own", [(KIME, 60)]),                                                  # her pose
}
# Her palettes (colour numbers only). Rows 0-7 are the costumes, as every HoD character's: her colours by
# index are 1 outline, 2-5 outfit dark to light, 6-10 skin, 11-12 hair light and dark, 13-15 small details. Rows 8-239
# repeat row 0; the last ones are the flat colours rusty.lua draws her shadows and the white discs with.
BASE_COLOURS = ("000000 000000 203088 4060b8 7098d8 98b8f8 401000 703010 985030 b87050 c89870 98b820 207040 001030 "
                "700000 c8d8d8").split()
COSTUMES = [  # (outfit dark to light, hair light, hair dark)
    None,
    ("580810 a01820 d85048 f8a088", "e8c848", "906018"),     # red, blonde hair
    ("083818 187038 48a860 98e0a0", "d86830", "803010"),     # green, auburn hair
    ("301058 602890 9860c8 d0a8f8", "d0c0e8", "706890"),     # purple, lilac hair
    ("603800 a87010 e0b030 f8e890", "986030", "502010"),     # gold, brown hair
    ("701848 b84080 e880b0 f8c0d8", "5880d8", "283888"),     # pink, blue hair
    ("505868 8890a0 b8c0d0 e8f0f8", "e04840", "801820"),     # white, red hair
    ("101018 282830 484858 8888a0", "e8e0b0", "908050")]     # black, platinum hair
FLAT_ROWS = {240: "f8f8f8", 241: "90a8f0", 242: "4860c8", 243: "98b820"}    # white disc, Shadow Dance light and dark, her whip


def palettes():
    """The recipe's palette list, rows 0 to 243 (the rows after them repeat row 0: "rest")."""
    def shown(x):   # (the game keeps 5 bits of a colour: written so that the recipe's rounding ends on version 2's value)
        return "".join("%02x" % round((int(x[i:i + 2], 16) >> 3) * 255 / 31) for i in (0, 2, 4))

    def row(colours):
        return {"src": "p0", "set": {str(k): shown(x) for k, x in enumerate(colours) if k}}
    rows = []
    for c in COSTUMES:
        colours = list(BASE_COLOURS)
        if c:
            colours[2:6], colours[11], colours[12] = c[0].split(), c[1], c[2]
        rows.append(row(colours))
    return [row([x] * 16) if r in FLAT_ROWS else rows[r] if r < len(rows) else rows[0]
            for r in range(max(FLAT_ROWS) + 1) for x in [FLAT_ROWS.get(r)]]


SCALE_BODY = {"mode": "factor", "x": 0.72, "y": 46 / 45}        # rusty.py option D (= match shanoa, slim 0.845)
SCALE_DISC = {"mode": "factor", "x": 40 / 64, "y": 40 / 32}
SCALE_ART = {"mode": "factor", "x": 46 / 45 / 1.2, "y": 46 / 45}   # rusty_subweapons.py: aspect only
JULIUS = "dlc:11/data/opd/player/julius/"


def steps_for(spec, ticks):
    if isinstance(spec, tuple):
        return list(spec[1])
    n = len(ticks)
    return [(spec[min(len(spec) - 1, j * len(spec) // n)], ticks[j]) for j in range(n)]


# What puts each trimmed picture where the native build has it (rusty.py: feet on the ground line, torso centred).
BODY_MOVES = {
    39: (3, 0), 40: (3, 0), 41: (2, 0), 42: (3, 0), 43: (2, 0), 44: (3, 0), 45: (2, 0), 46: (2, 0), 47: (2, 0),
    48: (1, 0), 49: (-2, 0), 50: (1, 0), 58: (-1, 0), 61: (-3, 0), 63: (-1, 0), 64: (1, 0), 66: (6, 0),
    68: (1, 0), 69: (3, 0), 70: (2, 0), 71: (8, 0), 74: (4, 0), 76: (3, -17), 77: (-19, 1), 79: (1, 0),
    80: (3, 0), 81: (1, 0), KIME + 0: (1, 0), KIME + 1: (-4, 0), KIME + 2: (-4, 0), KIME + 4: (-1, 0),
    KIME + 5: (6, 0), KIME + 6: (8, 0), KIME + 7: (8, 0), KIME + 8: (10, 0), KIME + 9: (-2, 0),
    KIME + 10: (-6, 0), KIME + 11: (-2, 0), KIME + 12: (-1, 0), KIME + 13: (1, 0), KIME + 14: (3, 0),
    KIME + 15: (3, 0), KIME + 16: (-1, 0)}
SLIDE_OPS = [["rotate", -24], ["move", -9, 15]]
HANG_OPS = [["move", 2, 45]]
# The boxes Julius's own frames hold in those poses (the native build kept them); every other frame has none, as his.
CROUCH_BOX, LEAP_BOX = [-5, -21, 8, 19], [-8, -40, 8, 28]
BODY_BOXES = {50: CROUCH_BOX, 60: CROUCH_BOX, 61: CROUCH_BOX, 47: LEAP_BOX, 48: [-6, -40, 8, 28], 49: [-6, -40, 8, 28],
              67: LEAP_BOX, 74: [-4, -48, 8, 28], 77: [-1, -13, 11, 12], SLIDE: [-8, -16, 12, 13]}


def body_order():
    used = []
    for spec in SLOTS.values():
        for f, _ in steps_for(spec, [1]) if isinstance(spec, tuple) else [(f, 0) for f in spec]:
            if f not in used:
                used.append(f)
    order = sorted(f for f in used if isinstance(f, int) and f < KIME) + [SLIDE, HANG] + \
        sorted(f for f in used if isinstance(f, int) and f >= KIME)
    return order + [a + ("" if k == "left" else " " + k) for a in ARMS for k in ARM_PIECES] + ["disc", "line"]


def arm_ops(name):
    """(source frame, ops) of one piece of a turned-arm frame (its pixels where the native picture has them)."""
    a, _, piece = name.partition(" ")
    f, (sx, sy), (top, bottom), deg = ARMS[a]
    move = [["move"] + list(BODY_MOVES[f])] if f in BODY_MOVES else []
    crop = {"": [-32, -54, 32 + sx, 56], "low": [sx, bottom + 1, 34, 34], "high": [sx, -54, 34, 54 + top],
            "arm": [sx, top, 34, bottom + 1 - top]}[piece]
    ops = move + [["crop"] + crop]
    if piece == "arm":
        ops += [["move", -sx, -sy], ["rotate", -deg], ["move", sx + (1 if deg < 0 else 0), sy]]   # (the place that matches the native picture best)
    return f, ops


def arm_hand(name):
    import math
    f, (sx, sy), _, deg = ARMS[name]
    dx, dy, a = WHIP_HAND[f][0] - sx, WHIP_HAND[f][1] - sy, math.radians(deg)
    return (round(sx + dx * math.cos(a) + dy * math.sin(a)), round(sy - dx * math.sin(a) + dy * math.cos(a)))


def body_sprite():
    order = body_order()
    frames = []
    for f in order:
        if f == "disc":
            src, n, ops = "disc", 51, []
        elif f == "line":                  # a solid 4 x 4 square (flat row 243): the line to a Magnes point
            src, n, ops = "disc", 51, [["crop", -2, -2, 4, 4]]
        elif str(f).startswith("arm"):
            src, (n, ops) = "p0", arm_ops(f)
        elif f == SLIDE:
            src, n, ops = "p0", 77, SLIDE_OPS
        elif f == HANG:
            src, n, ops = "p0", 76, HANG_OPS
        else:
            src, n = ("kime", f - KIME) if f >= KIME else ("p0", f)
            ops = [["move"] + list(BODY_MOVES[f])] if f in BODY_MOVES else []
        frame = {"src": src, "frame": n, "trim": True, "ops": ops}
        if f in KICK_BOOTS:
            frame["boxes"] = [KICK_BODY.get(f, BODY_BOXES[f]), KICK_BOOTS[f]]
        else:
            frame["box"] = BODY_BOXES.get(f, False)
        frames.append(frame)
    at = {f: i for i, f in enumerate(order)}
    anim_set = {}
    for slot, spec in SLOTS.items():
        ticks = JULIUS_TICKS[slot] if slot < len(JULIUS_TICKS) else [60]
        anim_set[str(slot)] = [[at[f], t] for f, t in steps_for(spec, ticks)]
    return {"opd": "p_rusty.opd", "pages": "f_rusty", "col": "c_rusty.col", "to": "package:data/opd/player/chost/",
            "pack": "rows", "frames": frames, "palettes": palettes(), "rest": 0,
            "template": {"opd": JULIUS + "p_juli.opd", "csr": JULIUS + "f_juli00.csr", "col": JULIUS + "c_juli.col"},
            "anims": {"count": max(SLOTS) + 1, "default": [[0, 8]], "set": anim_set, "head": "own", "tail": 0}}


# ---- her whip: p_wpa9's nine clips and 15 steps (rusty.py whip_sprite); each step is one of her PAGE1 strands at her hand
WP = "opd/weapon/wp/"
WHIP_TICKS = {5: [3, 3, 2, 2, 2, 1, 2, 1, 1, 3, 2, 2, 2, 2, 2]}      # p_wpa9's, read 2026-12-03; clip -> its ticks
for _c in (0, 3, 4, 6):
    WHIP_TICKS[_c] = [3, 3, 2, 2, 2, 2, 1, 1, 1, 4, 2, 2, 2, 2, 2]
for _c in (1, 2, 7, 8):
    WHIP_TICKS[_c] = [3, 3, 2, 2, 2, 2, 1, 1, 1, 3, 2, 2, 2, 2, 2]
WHIP_HAND = {64: (-12, -38), 65: (-14, -42), 66: (25, -36), 60: (-19, -36), 61: (17, -25), 67: (-12, -37),
             68: (-14, -44), 69: (22, -35), 76: (1, -64), 78: (8, -26), 79: (9, -24), 80: (18, -28), 81: (5, -60)}
# strand: (its handle in the trimmed picture, the trimmed picture's corner in the scaled sheet cell, its size)
STRANDS = {0: ((21, 15), (4, 3), (23, 30)), 1: ((42, 14), (2, 3), (43, 27)), 2: ((33, 20), (2, 0), (54, 22)),
           3: ((0, 3), (0, 1), (91, 5)), 4: ((18, 3), (3, 3), (20, 46)), 5: ((35, 16), (1, 3), (36, 42)),
           12: ((0, 0), (0, 1), (32, 18)), 13: ((0, 0), (3, 0), (30, 25)), 14: ((0, 38), (1, 2), (27, 39)),
           15: ((11, 46), (3, 0), (13, 48)), 16: ((1, 63), (0, 1), (4, 64))}
WHIP_TURNED = {"DU": (3, -45), "DD": (3, 45), "D": (16, 180)}          # (source strand, degrees clockwise)
WHIP_FLOOR = (12, 13)
_H = [None, 4, 4, 5, 5, 5, 2, 2, 2, 3, 3, 3, 3, 3, 3]
WHIP_CLIPS = {
    0: (14, _H), 1: (16, [None, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3, 3]), 2: (18, _H),
    3: (34, [None, None, None, 12, 13, 14, 14, 15, 15, 16, 16, 16, 16, 16, 16]),
    4: (35, [None, 4, 4, 5, 5, 5, 14, 14, 14] + ["DU"] * 6),
    5: (36, [None, 5, 5, 5, 5, 5, 15, 15, 15, 16, 16, 16, 16, 16, 16]),
    6: (37, [None, 4, 4, 5, 5, 5, 14, 14, 14] + ["DU"] * 6),
    7: (38, [None, 4, 4, 5, 5, 5, 2, 2, 2] + ["DD"] * 6),
    8: (39, [None, 4, 4, 5, 5, 5] + ["D"] * 9)}
DIAGONAL_BOXES = 3                    # (one a step, walking out along a diagonal strand; its last steps cycle them)


def whip_frame(strand, hand, nth):
    """One whip frame: the strand at the hand, its hit box as the native build's (nth: which box of a diagonal)."""
    hx, hy = hand
    if strand in WHIP_TURNED:
        src, deg = WHIP_TURNED[strand]
        (ux, uy), (cx, cy), _ = STRANDS[src]
        ops = [["move", -(cx + ux), -(cy + uy)], ["rotate", deg], ["move", hx + 1, hy + 1]]
        if strand == "D":
            box = [hx - 2, hy - 4, 4, 68]
        else:
            step = 64 // DIAGONAL_BOXES
            at = nth % DIAGONAL_BOXES * step
            side = step + 10
            box = [hx + at - 5, hy - 5 + (at if strand == "DD" else -at - step), side, side]
        return {"src": "whip", "frame": src, "trim": True, "ops": ops, "box": box}
    (ux, uy), (cx, cy), (w, h) = STRANDS[strand]
    x, y = hx - ux, -h if strand in WHIP_FLOOR else hy - uy
    box = {2: [max(x, hx), y, x + w - max(x, hx), h], 3: [x, y - 3, w, h + 6], 15: [x - 4, y, w + 8, h - 6],
           16: [x - 4, y, w + 8, h - 6]}.get(strand, False)
    return {"src": "whip", "frame": strand, "trim": True, "ops": [["move", x - cx, y - cy]], "box": box}


def whip_sprite():
    # frames 0 and 1: the chain link Julius's code lines up along a Magnes swing, one pixel of her straight strand made a 4 x 4 square (they merge to a line)
    frames = [{"src": "whip", "frame": 3, "ops": [["crop", 20, 4, 1, 1], ["scale", 4], ["move", -82, -18]], "box": False}] * 2
    frames.append({"empty": True})
    anims = {}
    for clip, (slot, seq) in WHIP_CLIPS.items():
        starts, t = [], 0
        for f, d in steps_for(SLOTS[slot], JULIUS_TICKS[slot]):
            starts.append((t, f))
            t += d
        steps, t = [], 0
        for k, (strand, ticks) in enumerate(zip(seq, WHIP_TICKS[clip])):
            body = [f for s0, f in starts if s0 <= t][-1]
            hand = arm_hand(body) if body in ARMS else WHIP_HAND[body]
            fr = {"empty": True} if strand is None else whip_frame(strand, hand, k)
            if fr not in frames:
                frames.append(fr)
            steps.append([frames.index(fr), ticks])
            t += ticks
        anims[str(clip)] = steps
    return {"opd": "p_wpe0.opd", "pages": "f_wpe0", "col": "c_wpe0.col", "to": "package:data/" + WP, "pack": "rows",
            "frames": frames, "palettes": [{"src": "whip"}], "rest": 0,
            "template": {"opd": WP + "p_wpa9.opd", "csr": WP + "f_wpa9_00.csr", "col": WP + "c_wpa9.col"},
            "anims": {"count": len(WHIP_CLIPS), "default": [[2, 8]], "set": anims, "head": "own", "tail": 0}}


# ---- her kicks' boots (x, y from her feet, w, h). A kick frame holds two boxes, her body's and then
# her boot's: the game's own kick hits and bounces with the second.
# The dive kicks' boxes lie as Soma's: her body's up on her chest, her boots' over both legs and a little below them
# (Julius's own body boxes, at his feet, let the enemy she kicks touch her).
KICK_BOOTS = {77: [0, -24, 34, 30], 74: [-10, -26, 30, 34], SLIDE: [11, -14, 28, 15]}
KICK_BODY = {77: [-10, -42, 11, 16], 74: [-4, -46, 8, 16]}


MIDDLE_SHIFT = 3       # (a script's p.y is the body box's centre; drawn 3 px low without it: stand 2331.5 on the floor 2352)
STAND_MIDDLE = -23.5 + MIDDLE_SHIFT   # (12 px above the crouch's, log 2026-12-03)


def middle(f):
    b = KICK_BODY.get(f) or BODY_BOXES.get(f)
    return (b[0] + b[2] / 2, b[1] + b[3] / 2 + MIDDLE_SHIFT) if b else (0, STAND_MIDDLE)


# ---- her sub-weapon art: PAGE2 (star, hourglass, small burst) and PAGE1 (Chappy the owl) ----------------------------
ART_FRAMES = [("star", "disc", 51), ("hourglass", "p2", 8)] + [("burst", "p2", k) for k in (40, 41, 42, 43)] + \
    [("owl_flap", "p1", k) for k in (17, 18, 19, 20)] + [("owl_swoop", "p1", k) for k in (25, 26, 27)]


ART_FOLDER = "data/opd/skill/rsw/"


def art_sprite():
    return {"opd": "p_rsw.opd", "pages": "f_rsw", "col": "c_rsw00.col", "to": "file:" + ART_FOLDER, "pack": "rows",
            "frames": [{"src": s, "frame": f, "box": False} for _, s, f in ART_FRAMES],
            "palettes": [{"src": "p2"}],
            "template": {"opd": "opd/skill/rbc/p_rbc08.opd", "csr": "opd/skill/rbc/f_rbc08.csr",
                         "col": "opd/skill/rbc/c_rbc08.col"}}


def art_frames():
    out = {}
    for i, (k, _, _) in enumerate(ART_FRAMES):
        if k in ("star", "hourglass"):
            out[k] = i
        else:
            out.setdefault(k, []).append(i)
    return out


def sheet(tbl, **more):
    return dict({"format": "pc98-tbl", "tbl": tbl, "rgb": "BG1.RGB"}, **more)


def body_recipe():
    src = {"p0": sheet("PAGE0.TBL", black=1, origin="game", exe="JO.EXE", scale=SCALE_BODY),
           "kime": sheet("KIME.TBL", black=1, scale=SCALE_BODY),
           "disc": sheet("PAGE2.TBL", black=13, origin="center", scale=SCALE_DISC)}
    return {"rom": "PC98-RUSTY", "sources": src, "sprites": [body_sprite()]}


def whip_recipe():
    src = {"whip": sheet("PAGE1.TBL", black=13, origin="top-left", scale=SCALE_BODY)}
    return {"rom": "PC98-RUSTY", "sources": src, "sprites": [whip_sprite()]}


def art_recipe():
    src = {"p1": sheet("PAGE1.TBL", black=13, origin="center", scale=SCALE_ART),
           "p2": sheet("PAGE2.TBL", black=13, origin="center", scale=SCALE_ART),
           # the star disc, 64 x 32 wide-pixel cells made a round 40 px (rusty_subweapons.py BOMB_DISC_D)
           "disc": sheet("PAGE2.TBL", black=13, origin="center", scale=SCALE_DISC)}
    return {"rom": "PC98-RUSTY", "sources": src, "sprites": [art_sprite()]}


# ---- her sounds (config/rusty_audio.json: GAMES 0 Bomber, 1 Shield, 2 Hourglass, 3 death; CLEAR 0 "Yatta!") --------
CUES = [("RUSTY_MIND_SLASHER", "GAMES.PPS", 0), ("RUSTY_SHADOW", "GAMES.PPS", 1), ("RUSTY_HOURGLASS", "GAMES.PPS", 2),
        ("RUSTY_DEATH", "GAMES.PPS", 3), ("RUSTY_YATTA", "CLEAR.PPS", 0)]


BANK = "VX_RUSTY"


def sounds_of(cues):
    return {c.lower(): {"format": "pc98-pps", "pps": pps, "index": i, "seconds": 4} for c, pps, i in cues}


def effect_recipe():
    """What rusty.lua plays (hod.sound_bank); Character Select plays "Yatta!" from it."""
    return {"rom": "PC98-RUSTY", "rate": 44100, "channels": 2, "trim": True, "fade": True, "sounds": sounds_of(CUES),
            "banks": [{"name": BANK, "layout": "cvhd", "to": "file:data/sound/", "category": 9, "volume": 68, "peak": 29000,
                       "cues": [{"name": c, "sound": c.lower()} for c, _, _ in CUES]}]}


# ---- text -----------------------------------------------------------------------------------------------------------
NAME = "Rusty"
FULL_NAME = "Rustea Sprincul"
BIO = {
    "en": "A vampire hunter of\nthe whip, who stormed\nthe castle alone.",
    "de": "Eine Vampirjägerin mit\nder Peitsche, die das\nSchloss allein stürmte.",
    "fr": "Chasseuse de vampires\nau fouet, partie seule\nà l'assaut du château.",
    "es": "Cazavampiros del látigo\nque asaltó el castillo\nella sola.",
    "it": "Cacciatrice di vampiri\ncon la frusta, che assaltò\nil castello da sola.",
    "ja": "鞭を操るヴァンパイアハンター。\nたった一人で城に挑んだ。"}
WHIP_NAME = {"en": "Rusty's Whip", "de": "Rustys Peitsche", "fr": "Fouet de Rusty", "es": "Látigo de Rusty",
             "it": "Frusta di Rusty", "ja": "ラスティの鞭"}
WHIP_DESC = {"en": "The whip Rusty carried\ninto the castle.", "de": "Die Peitsche, mit der\nRusty ins Schloss zog.",
             "fr": "Le fouet que Rusty\nemporta au château.", "es": "El látigo que Rusty\nllevó al castillo.",
             "it": "La frusta che Rusty\nportò nel castello.", "ja": "ラスティが城へ携えた鞭。"}
# (rusty_subweapons.py SUBS: MP, ATK, text; an attack is a slash, the two without ATK have no element)
SUBS = [
    ("chappy", 12, (8, 40), {
        "en": ("Chappy", "An owl swoops on\nnearby enemies."), "de": ("Chappy", "Eine Eule stößt auf\nnahe Feinde herab."),
        "fr": ("Chappy", "Une chouette fond sur\nles ennemis proches."),
        "es": ("Chappy", "Un búho se lanza sobre\nlos enemigos cercanos."),
        "it": ("Chappy", "Un gufo piomba sui\nnemici vicini."), "ja": ("チャッピー", "フクロウが近くの敵に\n襲いかかる。")}),
    ("hourglass", 50, (0, 0), {
        "en": ("Hourglass", "Quickens your steps\nfor a short time."),
        "de": ("Sanduhr", "Beschleunigt deine\nSchritte für kurze Zeit."),
        "fr": ("Sablier", "Accélère tes pas\npendant un moment."),
        "es": ("Reloj de arena", "Acelera tus pasos\ndurante un tiempo."),
        "it": ("Clessidra", "Accelera i tuoi passi\nper breve tempo."), "ja": ("砂時計", "しばらくの間\n足が速くなる。")}),
    ("mind-slasher", 30, (14, 56), {
        "en": ("Mind Slasher", "Star discs spiral out\nfrom you, cutting all."),
        "de": ("Mind Slasher", "Sternscheiben kreisen\nspiralförmig aus dir."),
        "fr": ("Mind Slasher", "Des disques étoilés\njaillissent en spirale."),
        "es": ("Mind Slasher", "Discos estelares salen\nde ti en espiral."),
        "it": ("Mind Slasher", "Dischi stellati escono\nda te a spirale."),
        "ja": ("マインドスラッシャー", "星の円盤が\n渦を描いて広がる。")}),
    ("shadow-dance", 90, (0, 0), {
        "en": ("Shadow Dance", "Your shadows dance with\nyou; nothing can hurt you."),
        "de": ("Shadow Dance", "Deine Schatten tanzen\nmit; nichts verletzt dich."),
        "fr": ("Shadow Dance", "Tes ombres dansent avec\ntoi : rien ne te blesse."),
        "es": ("Shadow Dance", "Tus sombras danzan\ncontigo: nada te hiere."),
        "it": ("Shadow Dance", "Le tue ombre danzano\ncon te: nulla ti ferisce."),
        "ja": ("シャドウダンス", "分身と舞い\nしばらく無敵になる。")}),
]
ICON_FRAME = {"chappy": 9, "hourglass": 8, "mind-slasher": 6, "shadow-dance": 7}     # (PAGE2.TBL: her pickups, their icons)


def by_language(text):
    """A text of the manifest: only what differs from English, one string when nothing does."""
    more = {k: v for k, v in text.items() if v != text["en"]}
    return {"en": text["en"], **{k: more[k] for k in LANGS if k in more}} if more else text["en"]


def items():
    out = []
    for key, mp, (lo, hi), text in SUBS:
        out.append({"id": key, "uuid": ITEM_UUID[key], "kind": "subweapon", "copy_of": "game:subweapon/javelin",
                    "name": by_language({k: text[k][0] for k in LANGS}),
                    "description": by_language({k: text[k][1] for k in LANGS}), "icon": {"art": "icon-" + key},
                    "set": {"element": "slash" if lo else [], "power": lo, "power_max": hi, "mp": mp}})
    # (+0x98: the row's last word, 0 as in version 2's row)
    out.append({"id": "rustys-whip", "uuid": WHIP_UUID, "kind": "weapon", "copy_of": "game:weapon/vampire-killer",
                "name": by_language(WHIP_NAME), "description": by_language(WHIP_DESC), "art": {"art": "rustys-whip"},
                "set": {"+0x98": ["u16", 0]}})
    return out


# ---- her menu art: Dana's portrait, laid out like Julius's; the head in the HUD is "face" ---------------------------
PORTRAIT = "files/rusty/rusty_menu_art.png"
MENU_CROPS = {"select": [0, 0, 1, 1], "panel": [0.24, 0.09, 0.82, 0.52], "face": [0.39, 0.19, 0.69, 0.48]}


def character():
    subs = [k for k, *_ in SUBS]
    # (her armour: Shanoa's, the 192 pieces that have her bit and not Julius's; Dana, 2026-12-03)
    armour = json.load(open(os.path.join(SRC, "equips.json"), encoding="utf-8"))
    return {"id": MID, "uuid": CHAR_UUID, "name": NAME, "title": FULL_NAME, "bio": by_language(BIO), "host": "julius",
            # her four skills, equipped from the start (the game gives one copy of each; rusty.lua the second)
            "start": dict(main_hand="rustys-whip", **dict(zip(("skill", "skill_2", "skill_3", "skill_4"), subs))),
            # the whip's ATK grows with her four sub-weapons' mastery (the vampire hunters' collection list)
            "skill_list": subs,
            "equips": {"items": subs + ["rustys-whip"] + armour},
            "body": {"art": "body"},
            # (she makes no sound when she attacks or is hurt; "Yatta!" on Character Select)
            "voice": False, "select_voice": {"art": "bank-se", "cue": "RUSTY_YATTA"},
            "menu_art": PORTRAIT.rpartition("/")[0] + "/", "menu_like": "game:character/julius",
            "hud_icon": {"portrait": MENU_CROPS["face"]},
            "menu_boxes": {k: MENU_CROPS[k] for k in ("select", "panel")},
            "scripts": ["rusty"], "motions": "files/behaviour/rusty/motions.json"}


def art():
    return [{"id": "body", "kind": "rom-sprite", "params": body_recipe()},
            {"id": "rustys-whip", "kind": "rom-sprite", "params": whip_recipe()},
            {"id": "rsw", "kind": "rom-sprite", "params": art_recipe()},
            {"id": "bank-se", "kind": "rom-sound", "params": effect_recipe()}] + [
        {"id": "icon-" + k, "kind": "rom-icon", "params": {"rom": "PC98-RUSTY", "icons": [
            {"tbl": "PAGE2.TBL", "dat": "PAGE2.DAT", "rgb": "BG1.RGB", "frame": ICON_FRAME[k], "crop": [6, 26],
             "size": [16, 15]}]}} for k, *_ in SUBS]


def settings():
    s = json.load(open(os.path.join(SRC, "settings.json"), encoding="utf-8"))
    s["frames"] = art_frames()
    at = body_order().index
    s["twirl"].update(standing=[i for i, f in enumerate(body_order()) if isinstance(f, int) and f < KIME][:32], pose=at(KIME), frames=[at(KIME + k) for k in range(17)])
    s["disc_frame"] = at("disc")
    s["middles"] = {str(at(f)): middle(f) for f in BODY_BOXES}
    s["stand_middle"] = STAND_MIDDLE
    s["arms"] = {str(at(a)): [at(a + " " + k) for k in ARM_PIECES[1:]] for a in ARMS}
    return s


def manifest():
    return {
        "format": "hodmod", "format_version": 2, "uuid": MOD_UUID, "id": MID, "version": VERSION,
        "title": "Rusty (PC-98)",
        "summary": "By Dana (Discord: danacrysalis), CVHDmods. Rustea Sprincul from C-Lab's Rusty (PC-98) as a new "
                   "character on the Julius character host: her own whip in every direction, body art, "
                   "sounds and menu art, and her four sub-weapons (Chappy, Hourglass, Mind Slasher, Shadow Dance) as Lua scripts, "
                   "two copies of each from the start. Her art and sounds are made on your machine from your own Rusty hard-disk image (the Japanese "
                   "release or the English patch). Needs Julius's DLC.",
        "author": "Dana (danacrysalis)",
        "made_with": {"tool": "rusty_hodmod.py", "version": str(VERSION)},
        "resources": resources(),
        "items": items(),
        "characters": [character()],
        "scripts": [{"id": "rusty", "lua": "files/behaviour/rusty/rusty.lua"}],
        "data": {"settings": "files/behaviour/rusty/settings.json"},
        "sounds": [{"id": "se", "art": "bank-se"}],
        "sprites": [{"id": "rsw", "art": {"art": "rsw"}}],
        "art": art(),
    }


def build(argv):
    if argv:
        print(__doc__)
        return 2
    man = manifest()
    files = {"files/behaviour/rusty/rusty.lua": open(os.path.join(SRC, "rusty.lua"), "rb").read(),
             PORTRAIT: open(os.path.join(V1, "rusty_menu_art.png"), "rb").read(),
             "files/behaviour/rusty/motions.json": open(os.path.join(V1, "motions.json"), "rb").read(),
             "files/behaviour/rusty/settings.json": (json.dumps(settings(), indent=1) + "\n").encode()}
    text = json.dumps(man, indent=1, ensure_ascii=False)
    for n, b in dict(files, **{"hodmod.json": text.encode("utf-8")}).items():
        p = os.path.join(WORK, MID, *n.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(b)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("hodmod.json", text.encode("utf-8"))
        for n in sorted(files):
            z.writestr(n, files[n])
    data = buf.getvalue()
    os.makedirs(os.path.join(WORK, "out"), exist_ok=True)
    out = os.path.join(os.path.join(WORK, "out"), MID + ".hodmod")
    open(out, "wb").write(data)
    print("%s version %d -> %s (%d bytes, sha256 %s)" % (MID, VERSION, out, len(data), hashlib.sha256(data).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(build(sys.argv[1:]))
