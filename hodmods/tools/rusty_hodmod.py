"""Builds Rusty as a .hodmod (version 1) for HoD Tools 0.7.3 or later: Rustea Sprincul, C-Lab's Rusty (PC-98), on
the tools' Julius character host (host:julius, DLC 11). Nothing of the game or of Rusty is carried: her body art, her
sub-weapon art and her sounds are made on the player's PC by the Mod Loader from their own Rusty hard-disk image
(rom-sprite / rom-sound, pc98-hdi source), and her moves are Julius's own (the host keeps his
code native), with her own whip (a p_wpe0 made from her disk) and no whip hold. Her menu art is cut from Dana's portrait
(rusty_v1/rusty_menu_art.png, carried as Nathan's is). Her four sub-weapons are item slots run by a Lua script (rusty_v1/rusty.lua).

    python -I rusty_hodmod.py         write hodmods/rusty/ and pack hodmods/out/rusty.hodmod

The native CVHDmods Rusty (mods/rusty, a compiled module of her own) is where every number here comes from: her frame
picks per Julius body slot (rusty.py SLOTS), her text, her sub-weapon rows and art (rusty_subweapons.py) and her sound
picks (config/rusty_audio.json). What v1 does not have, against the native build:
  * a diagonal strand's hit is one box that walks along it (rom-sprite gives a frame one box) instead of five at once;
  * the shake and the grey palette of slots 41 / 42 (turned to stone);
  * Time Slow's own faster whip slots: the engine's attack_speed modifier scales her body and the whip together.
New built-file hashes are zeros until `hodtools build-hashes` fills them (the mod must be Added with its files taken).
"""
import io
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402

SRC = os.path.join(HERE, "rusty_v1")
MID = "rusty"
VERSION = 2
MOD_UUID = "e399d2d4-635f-4876-8357-7db8b13cba20"
CHAR_UUID = "900586b1-dcf0-42ee-bbf3-e66b1a2429fe"
PKG_UUID = "1555d294-b440-4f90-88b5-5f01976b94b8"
ITEM_UUID = {"chappy": "bfa3fa36-9965-4edf-a5b6-6829c666a0b4", "hourglass": "f415c1b8-2317-4652-92e3-ada5ba81e41f",
             "mind-slasher": "07d0e597-6df1-422c-96a4-7d12c22c0920",
             "shadow-dance": "633957a2-c813-4690-87c0-30a5c097cc75"}
PKG, BUILT_PACKAGE, SEAT = "rusty", 23, 14
DEF = "data/player/player_test%d.def" % SEAT
WEAPON_INDEX = 0xA4                   # her native weapon index (item 0xD7): kept so old saves keep her whip
LANGS = ("de", "en", "es", "fr", "it", "ja")
ZERO = "0" * 64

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
WHIP_PAGES = 8
BODY_PAGES = 8                        # f_rusty.csr, f_rusty_1.csr ... (what hodtools 0.7.0 packs from her disk)
# Her palette file (carried: colour numbers only). Rows 0-7 are the costumes, as every HoD character's: her colours by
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


def colour_file():
    def rgb(x):
        return tuple(int(x[i:i + 2], 16) >> 3 for i in (0, 2, 4))
    rows = []
    for c in COSTUMES:
        row = list(BASE_COLOURS)
        if c:
            row[2:6], row[11], row[12] = c[0].split(), c[1], c[2]
        rows.append([rgb(x) for x in row])
    rows += [rows[0]] * (256 - len(rows))
    for r, x in FLAT_ROWS.items():
        rows[r] = [(0, 0, 0)] + [rgb(x)] * 15
    head = bytearray(32)
    head[0:2], head[8], head[31] = b"\x03\x74", 6, 2
    return bytes(head) + b"".join(bytes((b, g, r, 0)) for row in rows for r, g, b in row)


COLOUR_PATH = "files/packages/rusty/data/opd/player/chost/c_rusty.col"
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
        frames.append({"src": src, "frame": n, "trim": True, "ops": ops, "box": BODY_BOXES.get(f, False)})
    at = {f: i for i, f in enumerate(order)}
    anim_set = {}
    for slot, spec in SLOTS.items():
        ticks = JULIUS_TICKS[slot] if slot < len(JULIUS_TICKS) else [60]
        anim_set[str(slot)] = [[at[f], t] for f, t in steps_for(spec, ticks)]
    return {"opd": "p_rusty.opd", "pages": "f_rusty", "col": "c_rusty.col", "to": "package:data/opd/player/chost/",
            "pack": "rows", "frames": frames, "palettes": [{"src": "p0"}], "rest": 0,
            "template": {"opd": JULIUS + "p_juli.opd", "csr": JULIUS + "f_juli00.csr", "col": JULIUS + "c_juli.col"},
            "anims": {"count": max(SLOTS) + 1, "default": [[0, 8]], "set": anim_set, "head": "own", "tail": 0}}


# ---- her whip: p_wpa9's nine clips and 15 steps (rusty.py whip_sprite); each step is one of her PAGE1 strands at her hand
WP = "opd/weapon/wp/"
WHIP_SPRITES = 0xFFFFFFE0             # (p_wpe0; p_wpa9 is 0xA9)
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
# her boot's: the game's own kick hits and bounces with the second. The rom-sprite recipe gives a frame one, so the
# package carries its own p_body.opd: the one the recipe makes, plus these boxes (no pictures are in it). It is read
# from the loader's conversion on this PC, and must be the one this recipe makes (both hashes below).
# The dive kicks' boxes lie as Soma's: her body's up on her chest, her boots' over both legs and a little below them
# (Julius's own body boxes, at his feet, let the enemy she kicks touch her).
KICK_BOOTS = {77: (0, -24, 34, 30), 74: (-10, -26, 30, 34), SLIDE: (11, -14, 28, 15)}
KICK_BODY = {77: (-10, -42, 11, 16), 74: (-4, -46, 8, 16)}
LAYOUT_PATH = "files/packages/rusty/data/opd/player/chost/p_body.opd"
LAYOUT_RECIPE, LAYOUT_SHA = "130ed5be87ae44055b8fa8cfd83656a6f9f03405f562ecaebf378e48bb25dd3c", "ca978f3a92d1ffaa8ae6cd80e6230bf5a935ffa4b7e7c77adf8e3f985d5e09a0"
GAME = os.environ.get("HOD_GAME", "D:/Games/Emulators/Recomps/Castlevania - Harmony of Despair (World) (XBLA)")
LAYOUTS = "/HoD Editor Files/tools/modloader/loader_data/hodmods/rusty-RESOURCES-*/out/*/files/p_rusty.opd"


def layout_file():
    import glob
    recipe = dropin.sha(json.dumps(body_sprite(), sort_keys=True).encode())
    found = {dropin.sha(open(f, "rb").read()): f for f in glob.glob(glob.escape(GAME) + LAYOUTS)}
    if recipe != LAYOUT_RECIPE or LAYOUT_SHA not in found:
        sys.exit("her body recipe (%s) or its p_rusty.opd is not the one this builder knows; converted here: %s"
                 % (recipe, found))
    sys.path.insert(0, os.path.join(HERE, "..", "..", "core", "tools"))
    import hodsprite
    sp = hodsprite.read_opd(found[LAYOUT_SHA])
    order = body_order()
    for f, box in KICK_BOOTS.items():
        frame = sp.frames[order.index(f)]
        assert len(frame.hitboxes) == 1
        frame.hitboxes = [KICK_BODY.get(f, frame.hitboxes[0]), box]
    return hodsprite.write_opd(None, sp)


MIDDLE_SHIFT = 3       # (a script's p.y is the body box's centre; drawn 3 px low without it: stand 2331.5 on the floor 2352)
STAND_MIDDLE = -23.5 + MIDDLE_SHIFT   # (12 px above the crouch's, log 2026-12-03)


def middle(f):
    b = KICK_BODY.get(f) or BODY_BOXES.get(f)
    return (b[0] + b[2] / 2, b[1] + b[3] / 2 + MIDDLE_SHIFT) if b else (0, STAND_MIDDLE)


# ---- her sub-weapon art: PAGE2 (star, hourglass, small burst) and PAGE1 (Chappy the owl) ----------------------------
ART_FRAMES = [("star", "disc", 51), ("hourglass", "p2", 8)] + [("burst", "p2", k) for k in (40, 41, 42, 43)] + \
    [("owl_flap", "p1", k) for k in (17, 18, 19, 20)] + [("owl_swoop", "p1", k) for k in (25, 26, 27)]


ART_FOLDER = "data/opd/skill/rsw/"     # (hod.sprite reads the game's files, so her sub-weapon art is new game files)
ART_FILES = ("p_rsw.opd", "f_rsw.csr", "c_rsw00.col")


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
           "whip": sheet("PAGE1.TBL", black=13, origin="top-left", scale=SCALE_BODY),
           "disc": sheet("PAGE2.TBL", black=13, origin="center", scale=SCALE_DISC)}
    return {"rom": "PC98-RUSTY", "sources": src, "sprites": [body_sprite(), whip_sprite()]}


def art_recipe():
    src = {"p1": sheet("PAGE1.TBL", black=13, origin="center", scale=SCALE_ART),
           "p2": sheet("PAGE2.TBL", black=13, origin="center", scale=SCALE_ART),
           # the star disc, 64 x 32 wide-pixel cells made a round 40 px (rusty_subweapons.py BOMB_DISC_D)
           "disc": sheet("PAGE2.TBL", black=13, origin="center", scale=SCALE_DISC)}
    return {"rom": "PC98-RUSTY", "sources": src, "sprites": [art_sprite()]}


# ---- her sounds (config/rusty_audio.json: GAMES 0 Bomber, 1 Shield, 2 Hourglass, 3 death; CLEAR 0 "Yatta!") --------
CUES = [("RUSTY_MIND_SLASHER", "GAMES.PPS", 0), ("RUSTY_SHADOW", "GAMES.PPS", 1), ("RUSTY_HOURGLASS", "GAMES.PPS", 2),
        ("RUSTY_DEATH", "GAMES.PPS", 3), ("RUSTY_YATTA", "CLEAR.PPS", 0)]


BANK = "SE_RUSTY"


def sounds_of(cues):
    return {c.lower(): {"format": "pc98-pps", "pps": pps, "index": i, "seconds": 4} for c, pps, i in cues}


def sound_recipe():
    """Her voice bank: only "Yatta!" at the character select (Julius's cue name, as the host renames it for her seat)."""
    yatta = [c for c in CUES if c[0] == "RUSTY_YATTA"]
    return {"rom": "PC98-RUSTY", "rate": 22050, "channels": 1, "trim": True, "fade": True, "sounds": sounds_of(yatta),
            "banks": [{"name": "VX_CH", "to": "package:data/sound/", "twin": {"name": "VXJ_CH", "cues": "vxj"},
                       "category": 7, "volume": 68, "peak": 29000,
                       "cues": [{"name": "VX_C%d_SELECT" % SEAT, "sound": "rusty_yatta"}]}]}


def effect_recipe():
    """SE_RUSTY: what rusty.lua plays (a new game file it loads with hod.sound_bank), as the Familiars' working bank is built."""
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
# (rusty_subweapons.py SUBS: element, MP, ATK, text)
SUBS = [
    ("chappy", 20, 0x01, 12, (8, 40), {
        "en": ("Chappy", "An owl swoops on\nnearby enemies."), "de": ("Chappy", "Eine Eule stößt auf\nnahe Feinde herab."),
        "fr": ("Chappy", "Une chouette fond sur\nles ennemis proches."),
        "es": ("Chappy", "Un búho se lanza sobre\nlos enemigos cercanos."),
        "it": ("Chappy", "Un gufo piomba sui\nnemici vicini."), "ja": ("チャッピー", "フクロウが近くの敵に\n襲いかかる。")}),
    ("hourglass", 21, 0x00, 50, (0, 0), {
        "en": ("Hourglass", "Quickens your steps\nfor a short time."),
        "de": ("Sanduhr", "Beschleunigt deine\nSchritte für kurze Zeit."),
        "fr": ("Sablier", "Accélère tes pas\npendant un moment."),
        "es": ("Reloj de arena", "Acelera tus pasos\ndurante un tiempo."),
        "it": ("Clessidra", "Accelera i tuoi passi\nper breve tempo."), "ja": ("砂時計", "しばらくの間\n足が速くなる。")}),
    ("mind-slasher", 22, 0x01, 30, (14, 56), {
        "en": ("Mind Slasher", "Star discs spiral out\nfrom you, cutting all."),
        "de": ("Mind Slasher", "Sternscheiben kreisen\nspiralförmig aus dir."),
        "fr": ("Mind Slasher", "Des disques étoilés\njaillissent en spirale."),
        "es": ("Mind Slasher", "Discos estelares salen\nde ti en espiral."),
        "it": ("Mind Slasher", "Dischi stellati escono\nda te a spirale."),
        "ja": ("マインドスラッシャー", "星の円盤が\n渦を描いて広がる。")}),
    ("shadow-dance", 23, 0x00, 90, (0, 0), {
        "en": ("Shadow Dance", "Your shadows dance with\nyou; nothing can hurt you."),
        "de": ("Shadow Dance", "Deine Schatten tanzen\nmit; nichts verletzt dich."),
        "fr": ("Shadow Dance", "Tes ombres dansent avec\ntoi : rien ne te blesse."),
        "es": ("Shadow Dance", "Tus sombras danzan\ncontigo: nada te hiere."),
        "it": ("Shadow Dance", "Le tue ombre danzano\ncon te: nulla ti ferisce."),
        "ja": ("シャドウダンス", "分身と舞い\nしばらく無敵になる。")}),
]
# Who may use them: the row's mask (+0x22) is set to 0 and "characters" names her, so the loader puts in the bit of
# whatever seat she gets on each start (HoD Tools 0.7.2 or later). Each row's icon word (+0x1A) names its own cell of
# the sub sheet, drawn from her disk by the rom-icon overlay (ICONS).
ICON_CELL = {"chappy": 48, "hourglass": 49, "mind-slasher": 50, "shadow-dance": 51}
ICON_FRAME = {"chappy": 9, "hourglass": 8, "mind-slasher": 6, "shadow-dance": 7}     # (PAGE2.TBL: her pickups)
SUB_SHEET = ("data/gimmick/icon/icon00_sub.dds", "6ff8a31bec04bee0b9a616c7552efe7cc4c418eaf26093e513e48dba68407750")
JAVELIN = ("dlc:02/data/item/subweaponset_dlc02.dat", "d9e27fc7511818d8a4c92ff5eaba899b20338450cab8ac5a8552aeb067dc8020")


def item_slots():
    out = []
    for key, index, element, mp, (lo, hi), text in SUBS:
        out.append({"uuid": ITEM_UUID[key], "id": key, "kind": "subweapon", "tested_index": index,
                    "from": JAVELIN[0], "from_sha256": JAVELIN[1], "row": 0,
                    "set": [[0x08, "u32", element], [0x0E, "u16", lo], [0x10, "u16", hi], [0x14, "u16", mp],
                            [0x1A, "u16", ICON_CELL[key]], [0x22, "u32", 0]],
                    "characters": [{"character": CHAR_UUID}],
                    "text": {lang: list(text[lang]) for lang in LANGS}})
    return out


def item_ref(key):
    """The item's id at its tested index (0x60F + 20-23): a def-clone takes numbers only (HoD Tools 0.7.0), and the
    loader gives an item its tested index whenever it is free."""
    return 0x60F + next(index for k, index, *_ in SUBS if k == key)


# ---- her menu art: Dana's portrait, laid out like Julius's (his DLC's data/menu/*03.dds) ---------------------------
PORTRAIT = "files/rusty/rusty_menu_art.png"
MENU_CROPS = {"select": [0, 0, 1, 1], "panel": [0.24, 0.09, 0.82, 0.52], "face": [0.39, 0.19, 0.69, 0.48]}


def package():
    pkg_byte = BUILT_PACKAGE * 4 << 24
    fields = {"weapon": WEAPON_INDEX + 0x33,
              # (her text in groups 6 / 7 / 8, as the native build found: +0x08 the select name, +0x0C the bio,
              # +0x10 the short name; groups 0 / 1 are the whip's)
              "name_text": pkg_byte | 6 << 16, "title_text": pkg_byte | 7 << 16, "bio_text": pkg_byte | 8 << 16,
              # her four skills, equipped from the start (the game grants one copy of each: its init, 82224C80, adds a
              # copy only when fewer are owned than the def's slots use, so a def can't give two)
              "item_0": item_ref("chappy"), "item_1": item_ref("hourglass"),
              "item_2": item_ref("mind-slasher"), "item_3": item_ref("shadow-dance"),
              # the whip's ATK grows with her four sub-weapons' mastery (the vampire hunters' collection list)
              "collection_count": 4,
              "collection_0": item_ref("chappy"), "collection_1": item_ref("hourglass"),
              "collection_2": item_ref("mind-slasher"), "collection_3": item_ref("shadow-dance"),
              "collection_4": 0, "collection_5": 0}
    make = {DEF: {"kind": "def-clone", "params": {"from": {"host": "julius"}, "seat": SEAT, "fields": fields,
                                                  "text_ids": [8, 12, 16]}},
            "data/item/weaponset_dlc%02d.dat" % BUILT_PACKAGE: {
                "kind": "table-row", "params": {"from": {"host": "julius"}, "seat": SEAT, "first": WEAPON_INDEX,
                                                    "sprites": WHIP_SPRITES}}}
    for lang in LANGS:
        make["data/text/textres%02d_%s.txrc" % (BUILT_PACKAGE, lang)] = {"kind": "text-bank", "params": {
            "lang": lang, "groups": 17, "strings": [
                [0, {"text": WHIP_NAME[lang]}], [1, {"text": WHIP_DESC[lang]}], [6, {"text": FULL_NAME}],
                [7, {"text": BIO[lang]}], [8, {"text": NAME}]]}}
    art = {"kind": "rom-sprite", "params": body_recipe()}
    body = "data/opd/player/chost/"
    make[body + "p_rusty_made.opd"] = dict(art, take="p_rusty.opd")
    for k in range(BODY_PAGES):
        name = "f_rusty.csr" if k == 0 else "f_rusty_%d.csr" % k
        make[body + name] = dict(art, take=name)
    for name in ["p_wpe0.opd", "c_wpe0.col"] + ["f_wpe0.csr" if k == 0 else "f_wpe0_%d.csr" % k for k in range(WHIP_PAGES)]:
        make["data/" + WP + name] = dict(art, take=name)
    # (every file the recipe makes has to be taken; the palette and the layout read in game are the carried ones, COLOUR_PATH and LAYOUT_PATH)
    make[body + "c_rusty_made.col"] = dict(art, take="c_rusty.col")
    make["data/menu/"] = {"kind": "character-menu-art", "params": {
        "files": {"portrait.png": PORTRAIT}, "reference": "dlc:11", "slot": 3, "seat": SEAT, "crops": MENU_CROPS}}
    snd = {"kind": "rom-sound", "params": sound_recipe()}
    for bank in ("VX_CH", "VXJ_CH"):
        for ext in (".xsb", ".xwb"):
            make["data/sound/" + bank + ext] = dict(snd, take=bank + ext)
    return {"id": PKG, "uuid": PKG_UUID, "title": "Rusty", "built_package": BUILT_PACKAGE, "max_package": 63,
            "seat_names": True, "make": make}


# ---- her armour: Shanoa's (the rows with her bit 0x20, not Julius's 0x8; Dana, 2026-12-03). Guardset only: her
# sub-weapons are her own
ARMOUR = [("data/player/guardset.dat", None, 181, "e00ba6c3ec5caa1380858296be9e2baa33a43014d3d1d1a98611df8d6c6a9050"),
          ("dlc:02/data/item/guardset_dlc02.dat", "02", 4,
           "ac17aea3fb0b7c494a7475994d0490d97b359ca18719bfc3f8ebb6077b495ce8"),
          ("dlc:03/data/item/guardset_dlc03.dat", "03", 4,
           "8d2b336d302d6d8ca1dcd7771fbbeba56f417b5d16826523056690c6468b2f7c"),
          ("dlc:04/data/item/guardset_dlc04.dat", "04", 1,
           "d5892061df4a6c842443b04ec9dd4a57780e6d1e30eb63070cb9c0b6540aec72"),
          ("dlc:07/data/item/guardset_dlc07.dat", "07", 2,
           "f76b6f71a39c0ded5ae3ddf2f3c7092beda34b7ae69b5f77a61104fc4041cb02")]


def overlays():
    out = []
    for target, dlc, rows, expect in ARMOUR:
        o = {"id": "host-equip-bits-guardset" + ("-dlc" + dlc if dlc else ""), "target": target,
             "build": {"kind": "table-bits", "params": {
                 "magic": "GURD", "version": 1, "size": 78, "offset": 0x14, "type": "u32", "test": 0x20,
                 "set": {"character": CHAR_UUID, "as": "bit"}, "expect_rows": rows}},
             "expect_sha256": expect, "sha256": ZERO}
        if dlc:
            o["enabled_if"] = "dlc.%s=installed" % dlc
        out.append(o)
    out.append({"id": "rusty-icons", "target": SUB_SHEET[0], "build": {"kind": "rom-icon", "output": "icon00_sub.dds",
                "params": {"rom": "PC98-RUSTY", "sheet": "sub", "icons": [
                    {"cell": ICON_CELL[k], "tbl": "PAGE2.TBL", "rgb": "BG1.RGB", "frame": ICON_FRAME[k], "crop": [6, 26],
                     "size": [16, 15]} for k, *_ in SUBS]}},
                "expect_sha256": SUB_SHEET[1], "sha256": ZERO})
    for recipe, kind, folder, names in (
            (art_recipe(), "rom-sprite", ART_FOLDER, ART_FILES),
            (effect_recipe(), "rom-sound", "data/sound/", (BANK + ".xsb", BANK + ".xwb"))):
        for n in names:
            out.append({"id": "rusty-" + n.lower(), "target": folder + n.lower(), "new": True,
                        "build": {"kind": kind, "params": recipe, "output": n}, "sha256": ZERO})
    return out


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
        "format": "hodmod", "format_version": 1, "uuid": MOD_UUID, "id": MID, "version": VERSION,
        "title": "Rusty (PC-98)",
        "summary": "By Dana (Discord: danacrysalis), CVHDmods. Rustea Sprincul from C-Lab's Rusty (PC-98) as a new "
                   "character on the Julius character host: her own whip in every direction, body art, "
                   "sounds and menu art, and her four sub-weapons (Chappy, Hourglass, Mind Slasher, Shadow Dance) as Lua scripts. "
                   "Her art and sounds are made on your machine from your own Rusty hard-disk image (the Japanese "
                   "release or the English patch). Needs Julius's DLC and HoD Tools 0.7.3 or later.",
        "author": "Dana (danacrysalis)",
        "made_with": {"tool": "rusty_hodmod.py", "version": str(VERSION)},
        "online": "safe", "backup": ["saves"],
        "warning": "Saves that hold Rusty, her whip or her sub-weapons may not load right once this mod is off. "
                   "Your saves are backed up each time you turn it on.",
        "needs": ["packages", "resources", "pc98-convert", "file-overlay", "table-edit", "item-slots", "behaviour"],
        "touches": ["rusty-weapon-index-164"],
        "builds": [{"name": "wrexxial-v0.6.0-2d977c2", "family": "wrexxial", "tested": False},
                   {"name": "wrexxial-v0.6.0", "family": "wrexxial", "tested": False}],
        "resources": resources(),
        "packages": [package()],
        "characters": [{"uuid": CHAR_UUID, "name": "Rusty", "seat": SEAT, "package": PKG, "def": DEF}],
        "item_slots": item_slots(),
        "overlays": overlays(),
        "behaviour": {
            "api": 1, "families": ["wrexxial"],
            "scripts": [{"id": "rusty", "lua": "files/behaviour/rusty/rusty.lua"}],
            "data": {"settings": "files/behaviour/rusty/settings.json", "motions": "files/behaviour/rusty/motions.json"},
            "items": {k: {"item": u} for k, u in ITEM_UUID.items()},
            "assets": {"sounds": [{"id": "se", "bank": "data/sound/" + BANK + ".xsb", "wave": "data/sound/" + BANK + ".xwb"}]},
            "characters": {"rusty": {"character": CHAR_UUID, "host": "julius", "scripts": ["rusty"],
                                     "motions": "motions",
                                     # ("Yatta!" on Character Select: HoD Tools 0.7.2 or later; the game leaves host seats silent)
                                     "select_voice": {"bank": "se", "cue": "RUSTY_YATTA"}}}},
    }


def build(argv):
    if argv:
        print(__doc__)
        return 2
    man = manifest()
    files = {COLOUR_PATH: colour_file(), LAYOUT_PATH: layout_file(),
             "files/behaviour/rusty/rusty.lua": open(os.path.join(SRC, "rusty.lua"), "rb").read(),
             PORTRAIT: open(os.path.join(SRC, "rusty_menu_art.png"), "rb").read(),
             "files/behaviour/rusty/motions.json": open(os.path.join(SRC, "motions.json"), "rb").read(),
             "files/behaviour/rusty/settings.json": (json.dumps(settings(), indent=1) + "\n").encode()}
    d = os.path.join(dropin.WORK, MID)
    dropin.write_work(d, man, files)
    for n in dropin.check(man, files):
        print("note:", n)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("hodmod.json", json.dumps(man, indent=1, ensure_ascii=False).encode("utf-8"))
        for n in sorted(files):
            z.writestr(n, files[n])
    data = buf.getvalue()
    dropin.read_zip(data)
    os.makedirs(dropin.OUT, exist_ok=True)
    out = os.path.join(dropin.OUT, MID + ".hodmod")
    open(out, "wb").write(data)
    print("%s version %d -> %s (%d bytes, sha256 %s)" % (MID, VERSION, out, len(data), dropin.sha(data)))
    return 0


if __name__ == "__main__":
    sys.exit(build(sys.argv[1:]))
