"""Rusty (PC-98, C-Lab 1993) as HoD character 13, built on JULIUS (user, 2026-11-28: "use Julius as a
base instead of Simon": his up/diagonal whips, Magnes whip swing and hold-Up pose come for free).
Test copy only. The Simon-based version is kept as rusty_simon.py.

  python modding/tools/rusty.py package   build the package folder (modding/build/rusty/package)
  python modding/tools/rusty.py module    rebase + patch Julius's module as dllRusty, list it for codegen
  python modding/tools/rusty.py codegen   rexglue codegen for dllRusty (after `module`)
  python modding/tools/rusty.py build     build harmonyrecomp_dllRusty.dll
     (then: rebuild_recomp.py ON POISONWORM and poison_worm.py install-exe when the module registry changes)
  python modding/tools/rusty.py install   package 23 into the test copy + host modules + sub-weapon bits
  python modding/tools/rusty.py grant     TEST: her whip into the test save (backed up)
  python modding/tools/rusty.py preview   PNG of the whip animations as the game will compose them

Identity: character ID 13, package 23, content id 'RU' 0017. Module: Julius's dllJulius.dll
(base 0x832D0000) rebased to 0x83750000; his character-ID function (li r3,4; blr, +0x116D8, only
referenced by his vtables) answers 13; strings patched: body sprite rusty/p_rusty, whip sprite
p_wpe0 (his module draws the whip itself from a hard-coded path), voice banks VX_RUSTY/VXJ_RUSTY
(rusty_audio.py builds them with his cue names).

Art: everything from the player's own disk image ("rusty_hdi" in hodmods.local.json, or HOD_RUSTY_HDI) through
mods/rusty/tools/rusty_extract.py, option D scale (Shanoa's idle height, x0.72),
right-facing set 39-77, nearest-neighbour. Julius's frames are her size (48 px), so his hit boxes
are kept 1:1, his animation steps (count, ticks, tails = the timing events) are kept and only the
pictures change, except where a slot lists its own steps.

Whip: weapon 0xA4 (item 0xD7) cloned from Julius's whip row 0x7B, Rusty only (mask 0x1000). Its
sprite p_wpe0 keeps p_wpa9's 9 clips (standing, crouching, jump, up, diagonal up, jump up, jump
diagonal up, jump diagonal down, jump down) and their 15 steps; each step draws one of her strands
at her hand in the body frame showing at that moment.
"""
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'hodmods.json').is_file()) / 'core' / 'tools')); import hodpaths  # noqa: E402  hod-mods tool bootstrap
import datetime, hashlib, json, math, shutil, struct, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import poison_worm as pw
import poison_worm_module as pm
from hodsprite import read_opd, write_opd, read_csr, write_csr, read_col, write_col, Part, Texture, Frame, clone

ROOT = pw.ROOT
SRC = ROOT / '.setup/package/src'
JULIUS = SRC / 'assets/dlc/6B3288174B104C3F6DAB3745EFD926FAE1633C9158'
WP_DIR = ROOT / 'assets/data/opd/weapon/wp'
# The player's own disk image (nothing from it is in this repository).
HDI = Path(__import__('os').environ.get('HOD_RUSTY_HDI') or hodpaths.local_setting('rusty_hdi')
           or hodpaths.GAME.parent / 'Rusty (C-Lab).hdi')
EXTRACT = hodpaths.tool('rusty_extract.py').parent
BUILD = hodpaths.legacy('modding/build/rusty')
PKG = BUILD / 'package'

PACKAGE, CHAR_ID, OLD_PKG, OLD_ID = 23, 13, 11, 4
CONTENT_ID = '0' * 30 + '5255' + '00' + f'{PACKAGE:04X}' + '58'          # 'RU', 42 characters
MODULE, BASE = 'dllRusty', 0x83750000
J_BASE = 0x832D0000
DELTA = BASE - J_BASE
GUEST = 'data/player/dllrusty.dll'
CODEGEN_COPY = SRC / f'assets/dlc/{CONTENT_ID}/data/player/{MODULE}.dll'
ID_FUNC = 0x832E16D8 + DELTA                                              # Julius: li r3,4; blr
MOTION_TABLE = 0x832D22B8 + DELTA
WEAPON_INDEX = 0xA4
WEAPON_ITEM = WEAPON_INDEX + 0x33
SUB_BASE_ITEM = 0x60F                                            # sub-weapon item base (821D4878)
SUB_ITEMS = tuple(SUB_BASE_ITEM + 20 + i for i in range(4))      # hers: 0x623-0x626, rows 20-23
J_WHIP_INDEX = 0x7B                                                       # Julius's whip (item 0xAE)
WSPRITE = 0xE0
MASK = 1 << (CHAR_ID - 1)
SCALE_X, SCALE_Y = 0.72, 46 / 45                                         # option D
LANGS = ('de', 'en', 'es', 'fr', 'it', 'ja')

NAME = 'Rusty'                                                           # short name (menu card)
FULL_NAME = 'Rustea Sprincul'                                            # character select (user, 2026-11-28)
BIO = {
    'en': 'A vampire hunter of\nthe whip, who stormed\nthe castle alone.',
    'de': 'Eine Vampirjägerin mit\nder Peitsche, die das\nSchloss allein stürmte.',
    'fr': 'Chasseuse de vampires\nau fouet, partie seule\nà l\'assaut du château.',
    'es': 'Cazavampiros del látigo\nque asaltó el castillo\nella sola.',
    'it': 'Cacciatrice di vampiri\ncon la frusta, che assaltò\nil castello da sola.',
    'ja': '鞭を操るヴァンパイアハンター。\nたった一人で城に挑んだ。',
}
WHIP_NAME = {'en': "Rusty's Whip", 'de': 'Rustys Peitsche', 'fr': 'Fouet de Rusty', 'es': 'Látigo de Rusty',
             'it': 'Frusta di Rusty', 'ja': 'ラスティの鞭'}
WHIP_DESC = {'en': 'The whip Rusty carried\ninto the castle.', 'de': 'Die Peitsche, mit der\nRusty ins Schloss zog.',
             'fr': 'Le fouet que Rusty\nemporta au château.', 'es': 'El látigo que Rusty\nllevó al castillo.',
             'it': 'La frusta che Rusty\nportò nel castello.', 'ja': 'ラスティが城へ携えた鞭。'}

# ---- her pictures ----------------------------------------------------------------------------
# Pseudo frame ids: < 1000 PAGE0 (right-facing set 39-77, 78-87 front/back); SLIDE_FRAME = 77 turned
# flatter (user: a low slide); 3000 + k = KIME k (her level-clear twirl); 4000 = hanging from the
# whip (body 76, origin at her raised hand, as Julius's swing frames 43-45 hang from theirs).
SLIDE_FRAME, SLIDE_SOURCE, SLIDE_TURN = 1077, 77, 24
HANG_FRAME, HANG_SOURCE = 4000, 76
TWIRL = [(3000 + k, 5) for k in range(16)] + [(3016, 70)]
POSE = 3000
WALK = [(40, 4), (41, 4), (42, 4), (43, 6), (44, 4), (45, 4), (46, 4), (39, 6)]   # user's pick B

# Whip poses: her body frame at each of Julius's 12 body steps (3,3,2,2,2,2,1,1,1,4,4,6 ticks).
STD = [64, 64, 64, 65, 65, 65, 66, 66, 66, 66, 66, 66]          # raise behind, overhead, lash
CROUCH = [60, 60, 60, 60, 60, 60, 61, 61, 61, 61, 61, 61]
JUMP = [67, 67, 67, 68, 68, 68, 69, 69, 69, 69, 69, 69]          # her feet-together set
# Diagonal lashes (user, 2026-11-28: "move just her arm diagonally"): her horizontal-lash frames
# with the outstretched arm cut out and turned 45 degrees about the shoulder. Pseudo frame id ->
# (source frame, shoulder (x, y from the feet), arm band (y from, y to), degrees counter-clockwise).
ARM_TURNS = {5066: (66, (7, -36), (-38, -32), 45), 5069: (69, (6, -35), (-38, -32), 45),
             6069: (69, (6, -35), (-38, -32), -45)}
DIAG_STD = STD[:6] + [5066] * 6
DIAG_JUMP_UP = JUMP[:6] + [5069] * 6
DIAG_JUMP_DOWN = JUMP[:6] + [6069] * 6
UP_STD = [78, 78, 79, 79, 80, 80, 81, 81, 81, 81, 81, 81]        # the user's capture: turn, trail, rise, arm up
JUMP_UP = [67, 67, 67, 68, 68, 68, 76, 76, 76, 76, 76, 76]

# Julius's 49 body slots. A list of frames = keep his steps, spread these pictures over them;
# ('own', [(frame, ticks), ...]) = her own steps (tails from his steps by index).
SLOTS = {
    0: [39], 1: ('own', WALK), 2: [40], 3: [78], 4: [39],
    5: [50], 6: [50], 7: [50, 39],
    8: [47], 9: [49, 48], 10: [47], 11: [47], 12: [50, 39], 13: [50, 39],
    14: STD, 15: [66, 39], 16: CROUCH, 17: [61, 50], 18: JUMP, 19: [66],
    20: [58], 21: [SLIDE_FRAME], 22: [63, 64, 66], 23: [67, 68, 69],
    24: [79], 25: [79], 26: [70], 27: [71], 28: [71], 29: [77],
    30: [POSE], 31: [77], 32: [74], 33: ('own', WALK),
    34: UP_STD, 35: DIAG_STD, 36: JUMP_UP, 37: DIAG_JUMP_UP, 38: DIAG_JUMP_DOWN, 39: JUMP,
    40: [81], 41: [39], 42: [39],
    43: [HANG_FRAME], 44: [HANG_FRAME], 45: [HANG_FRAME],
    46: [78], 47: [79], 48: [81],
}
TWIRL_SLOT, POSE_SLOT = 49, 50                                   # added slots (src/rusty_voice.cpp)
EXTRA = {TWIRL_SLOT: ('own', TWIRL), POSE_SLOT: ('own', [(POSE, 60)])}
EXTRA_MODEL = 0                                                  # his 'stay' for their header/tails
KICKS = (21, 29, 31, 32)                                         # box 0 = hurt, box 1 = attack on her boot
STONE = (41, 42)

# ---- the whip -------------------------------------------------------------------------------
# Her hand in each whip pose (x from the origin, y up from the feet, scaled frames), read off
# gridded renders, and each strand's handle end (pixel in the cropped, scaled strand).
WHIP_HAND = {64: (-12, -38), 65: (-14, -42), 66: (25, -36), 60: (-19, -36), 61: (17, -25),
             67: (-12, -37), 68: (-14, -44), 69: (22, -35), 76: (1, -64),
             78: (8, -26), 79: (9, -24), 80: (18, -28), 81: (5, -60)}
WHIP_HANDLE = {0: (21, 15), 1: (42, 14), 2: (33, 20), 3: (0, 3), 4: (18, 3), 5: (35, 16),
               12: (0, 0), 13: (0, 0), 14: (0, 38), 15: (11, 46), 16: (1, 63)}
# Turned strands: (source strand, degrees counter-clockwise).
TURNED = {'DU': (3, 45), 'DD': (3, -45), 'D': (16, 180)}
WHIP_FLOOR = {12, 13}                                            # lying on the floor beside her hand
WHIP_HITS = {2: 'front', 3: 'all', 15: 'up', 16: 'up', 'DU': 'all', 'DD': 'all', 'D': 'all'}
# Strand at each of p_wpa9's 15 steps per clip (step 0 is his blank lead-in), clip -> body slot.
_H = [None, 4, 4, 5, 5, 5, 2, 2, 2, 3, 3, 3, 3, 3, 3]
WHIP_CLIPS = {
    0: (14, _H),
    1: (16, [None, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3, 3]),
    2: (18, _H),
    3: (34, [None, None, None, 12, 13, 14, 14, 15, 15, 16, 16, 16, 16, 16, 16]),
    4: (35, [None, 4, 4, 5, 5, 5, 14, 14, 14] + ['DU'] * 6),
    5: (36, [None, 5, 5, 5, 5, 5, 15, 15, 15, 16, 16, 16, 16, 16, 16]),
    6: (37, [None, 4, 4, 5, 5, 5, 14, 14, 14] + ['DU'] * 6),
    7: (38, [None, 4, 4, 5, 5, 5, 2, 2, 2] + ['DD'] * 6),
    8: (39, [None, 4, 4, 5, 5, 5] + ['D'] * 9),
}

# Hourglass haste: faster whip and casts (user, 2026-12-01: "Nathan has a DSS ability that makes
# his whip attack far faster, shouldn't this be the method to follow?"). It is - HoD makes an
# attack faster by playing a SHORTER animation, never by scaling a clock: Nathan's Mercury whip
# repoints motions 187-192 at other slots every frame (nathan_dss_guest.h Animations,
# kMercurySlots) and an animation's length is simply the sum of its step ticks. Julius's whip body
# steps are 3,3,2,2,2,2,1,1,1,4,4,6 = 31 ticks, which is exactly the 31 frames her whip measured.
# So every whip body slot and every whip clip gets a copy with its ticks divided by HASTE_SCALE,
# and src/rusty_voice.cpp points her motion table (and the clip picker 8244A250) at the copies
# while the haste lasts. Both sides are scaled by the same factor, so the strand stays in her hand.
HASTE_SCALE = 1.6
FAST_SLOT_BASE = 51                                              # 0-48 Julius's, 49 twirl, 50 pose
FAST_CLIP_BASE = 9                                               # p_wpe0 has nine clips of its own
WHIP_BODY_SLOTS = tuple(dict.fromkeys(slot for slot, _ in WHIP_CLIPS.values()))
FAST_SLOT = {slot: FAST_SLOT_BASE + i for i, slot in enumerate(WHIP_BODY_SLOTS)}
FAST_CLIP = {clip: FAST_CLIP_BASE + i for i, clip in enumerate(WHIP_CLIPS)}
FAST_MODEL = {fast: orig for orig, fast in FAST_SLOT.items()}    # header and tails come from these


def fast_ticks(ticks):
    """A step's ticks under the haste; never 0, or the step would be skipped entirely."""
    return max(1, round(ticks / HASTE_SCALE))


def fast_body_specs(tpl):
    """slot -> ('own', [(frame, ticks)]) for the hasted copies of her whip body slots."""
    out = {}
    for orig, fast in FAST_SLOT.items():
        steps = steps_for(SLOTS[orig], tpl.anims[orig].steps)
        out[fast] = ('own', [(fi, fast_ticks(d)) for fi, d, _ in steps])
    return out


# ------------------------------------------------------------------------- helpers ----
def extractor():
    sys.path.insert(0, str(EXTRACT))
    import rusty_extract
    return rusty_extract


def stamp(): return datetime.datetime.now().strftime('%Y%m%d_%H%M%S')


def backup_file(path, tag):
    dest = hodpaths.legacy('modding/backups') / f'rusty_{tag}_{stamp()}'
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest / Path(path).name)
    return dest


def frames_from_hdi():
    """{bank: (frames, colour map)}: each frame = (rows of 4-bit source indices or None)."""
    rx = extractor()
    files = rx.read_hdi_files(str(HDI))
    rgb = rx.unlz(files['BG1.RGB'])
    pal16 = [tuple(rgb[i * 3:i * 3 + 3]) for i in range(16)]
    out = {}
    for bank in ('PAGE0', 'PAGE1', 'KIME'):
        frames = rx.decode_bank(rx.unlz(files[bank + '.TBL']), rx.unlz(files[bank + '.DAT']))
        out[bank] = [rx.resample(rows, SCALE_X, SCALE_Y) for _, rows in frames]
    return out, pal16


def crop(rows):
    ys = [y for y, r in enumerate(rows) if any(v is not None for v in r)]
    xs = [x for r in rows for x, v in enumerate(r) if v is not None]
    x0, x1, y0, y1 = min(xs), max(xs), ys[0], ys[-1]
    return [r[x0:x1 + 1] for r in rows[y0:y1 + 1]]


def torso_x(rows):
    """Horizontal anchor: centre of the opaque pixels between 25% and 60% of the height."""
    h = len(rows)
    xs = [x for y in range(int(h * 0.25), max(int(h * 0.6), int(h * 0.25) + 1)) for x, v in enumerate(rows[y]) if v is not None]
    return round(sum(xs) / len(xs)) if xs else len(rows[0]) // 2


def palette_of(rows_list):
    used = sorted({v for rows in rows_list for r in rows for v in r if v is not None})
    assert len(used) <= 15, f'{len(used)} colours do not fit a 4-bit page'
    return used, {v: i + 1 for i, v in enumerate(used)}


def to5(c): return tuple(round(v * 31 / 15) for v in c)


def pack(sizes, page=128):
    """Shelf packer: [(page, x, y)] for each (w, h), and the page count."""
    order = sorted(range(len(sizes)), key=lambda i: -sizes[i][1])
    pos = [None] * len(sizes); pg = 0; x = y = shelf = 0
    for i in order:
        w, h = sizes[i]
        assert w <= page and h <= page, f'image {i} {w}x{h} exceeds a page'
        if x + w > page: x, y, shelf = 0, y + shelf, 0
        if y + h > page: pg += 1; x = y = shelf = 0
        pos[i] = (pg, x, y); x += w; shelf = max(shelf, h)
    return pos, pg + 1


def write_pages(images, remap, out_dir, stem, csr_header):
    """images: list of rows (source indices). Returns positions and texture list."""
    sizes = [(len(r[0]), len(r)) for r in images]
    pos, npages = pack(sizes)
    pages = [[0] * 16384 for _ in range(npages)]
    for rows, (pg, gx, gy) in zip(images, pos):
        for y, r in enumerate(rows):
            for x, v in enumerate(r):
                if v is not None:
                    pages[pg][(gy + y) * 128 + gx + x] = remap[v]
    textures = []
    for i, px in enumerate(pages):
        name = f'{stem}{i:02d}.csr' if npages > 1 or stem.startswith('f_rusty') else f'{stem}.csr'
        write_csr(out_dir / name, csr_header, 128, 128, px)
        textures.append(Texture(name))
    return pos, textures


def turned(rows, degrees):
    """Rows of colour indices rotated counter-clockwise (nearest neighbour, canvas grown)."""
    from PIL import Image
    h, w = len(rows), len(rows[0])
    im = Image.new('L', (w, h), 0)
    im.putdata([0 if v is None else v + 1 for r in rows for v in r])
    im = im.rotate(degrees, resample=Image.NEAREST, expand=True)
    px = list(im.getdata()); W = im.width
    return [[None if px[y * W + x] == 0 else px[y * W + x] - 1 for x in range(W)] for y in range(im.height)]


KICK_SLOTS = (7, 8, 9)


def foot_box(rows, ox):
    """Attack box on the leading (rightmost) boot: the opaque pixels in the lowest 40% of the
    frame that lie in its front half, as (x, y, w, h) from the origin."""
    h = len(rows); w = len(rows[0])
    pts = [(x, y) for y in range(int(h * 0.6), h) for x, v in enumerate(rows[y]) if v is not None and x >= w // 2]
    if not pts:
        pts = [(x, y) for y in range(h) for x, v in enumerate(rows[y]) if v is not None and x >= w // 2]
    x0 = min(p[0] for p in pts); x1 = max(p[0] for p in pts); y0 = min(p[1] for p in pts); y1 = max(p[1] for p in pts)
    return (x0 - ox, y0 - h, x1 - x0 + 2, y1 - y0 + 2)


def hand(rows, ox):
    """Front hand in body coordinates (x right of origin, y up from feet negative): the rightmost
    opaque pixel in the top 70% of the frame."""
    h = len(rows)
    best = max(((x, y) for y in range(int(h * 0.7)) for x, v in enumerate(rows[y]) if v is not None), key=lambda t: (t[0], -t[1]))
    return best[0] - ox, best[1] - h



def turned_point(rows, degrees, pt):
    """Where pixel pt (x, y) of rows lands after turned(rows, degrees) (PIL rotate, expand)."""
    h, w = len(rows), len(rows[0])
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    corners = [(-w / 2, -h / 2), (w / 2, -h / 2), (-w / 2, h / 2), (w / 2, h / 2)]
    rot = [(x * c + y * s, -x * s + y * c) for x, y in corners]
    W = math.ceil(max(p[0] for p in rot) - min(p[0] for p in rot) - 1e-9)
    H = math.ceil(max(p[1] for p in rot) - min(p[1] for p in rot) - 1e-9)
    x, y = pt[0] + 0.5 - w / 2, pt[1] + 0.5 - h / 2
    return (round(x * c + y * s + W / 2 - 0.5), round(-x * s + y * c + H / 2 - 0.5))


def frame_ids():
    ids = set()
    for spec in list(SLOTS.values()) + list(EXTRA.values()):
        ids.update(f for f, _ in spec[1]) if isinstance(spec, tuple) else ids.update(spec)
    return sorted(ids)


def arm_point(pt, src, deg):
    """pt turned deg counter-clockwise (screen: y down) about the shoulder of ARM_TURNS entry src."""
    (sx, sy), a = src, math.radians(deg)
    dx, dy = pt[0] - sx, pt[1] - sy
    return (round(sx + dx * math.cos(a) + dy * math.sin(a)), round(sy - dx * math.sin(a) + dy * math.cos(a)))


def arm_turned(banks, frame, shoulder, band, deg):
    """(rows, origin x, origin y) of `frame` with the arm (pixels right of the shoulder inside the
    height band) turned deg about the shoulder; coordinates as body_frames (feet at the origin)."""
    rows = crop(banks['PAGE0'][frame]); h, w = len(rows), len(rows[0]); ox = torso_x(rows)
    sx, sy = shoulder
    arm, body = {}, {}
    for y, r in enumerate(rows):
        for x, v in enumerate(r):
            if v is None: continue
            X, Y = x - ox, y - h
            (arm if X >= sx and band[0] <= Y <= band[1] else body)[(X, Y)] = v
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    turned_px = dict(body)
    reach = max(abs(X - sx) + abs(Y - sy) for X, Y in arm) + 2
    for Y in range(sy - reach, sy + reach + 1):            # inverse mapping: no holes
        for X in range(sx - reach, sx + reach + 1):
            dx, dy = X - sx, Y - sy
            src = (round(sx + dx * c - dy * s), round(sy + dx * s + dy * c))
            if src in arm: turned_px[(X, Y)] = arm[src]
    xs = [p[0] for p in turned_px]; ys = [p[1] for p in turned_px]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    out = [[turned_px.get((X, Y)) for X in range(x0, x1 + 1)] for Y in range(y0, y1 + 1)]
    return out, -x0, -y0


def body_frames(banks):
    """{frame id: (cropped rows, origin x, origin y from the top)}."""
    out = {}
    for i in frame_ids():
        if i == HANG_FRAME:                               # origin at her raised hand (the top)
            rows = crop(banks['PAGE0'][HANG_SOURCE])
            top = next(y for y, r in enumerate(rows) if any(v is not None for v in r))
            hx = [x for x, v in enumerate(rows[top]) if v is not None]
            out[i] = (rows, round(sum(hx) / len(hx)), top + 2)
            continue
        if i in ARM_TURNS:
            out[i] = arm_turned(banks, *ARM_TURNS[i])
            continue
        if i >= 3000:
            rows = crop(banks['KIME'][i - 3000])
        elif i == SLIDE_FRAME:
            rows = crop(turned(banks['PAGE0'][SLIDE_SOURCE], SLIDE_TURN))
        else:
            rows = crop(banks['PAGE0'][i])
        out[i] = (rows, torso_x(rows), len(rows))
    return out


def steps_for(spec, tsteps):
    """[(frame, ticks, tail)] for a slot spec over Julius's steps."""
    if isinstance(spec, tuple):
        return [(f, d, tsteps[min(j, len(tsteps) - 1)][2]) for j, (f, d) in enumerate(spec[1])]
    n = len(tsteps)
    if len(spec) == n:
        return [(spec[j], tsteps[j][1], tsteps[j][2]) for j in range(n)]
    return [(spec[min(len(spec) - 1, j * len(spec) // n)], tsteps[j][1], tsteps[j][2]) for j in range(n)]


# ------------------------------------------------------------------------- package ----
def clone_julius():
    shutil.rmtree(PKG, ignore_errors=True)
    for f in sorted(JULIUS.rglob('*')):
        if not f.is_file() or f.name == '.extracted':
            continue
        rel = f.relative_to(JULIUS); parts = rel.parts
        if parts[:2] in (('data', 'sound'),) or parts[:4] == ('data', 'opd', 'player', 'julius') or rel.name == 'dllJulius.dll':
            continue
        name = rel.name.replace(f'package{OLD_PKG:02d}', f'package{PACKAGE:02d}').replace(f'textres{OLD_PKG:02d}', f'textres{PACKAGE:02d}')
        for prefix in ('chara_SEL', 'g_face', 'ui_chara', 'ui_face'):
            name = name.replace(f'{prefix}{OLD_ID - 1:02d}', f'{prefix}{CHAR_ID - 1:02d}')
        name = name.replace('credit11_def', f'credit{PACKAGE}_def') if name.startswith('credit') else name
        if name == 'player_julius.def':
            name = 'player_rusty.def'
        target = PKG / Path(*parts[:-1]) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = bytearray(f.read_bytes())
        if name == 'player_rusty.def':
            assert struct.unpack_from('>I', data, 4)[0] == OLD_ID
            struct.pack_into('>I', data, 4, CHAR_ID)
            # Name, biography, short name: Julius's text has them in groups 0/1/2; hers keeps the whip's
            # name/description in 0/1 (the weapon row's text) and the names in 6/7/8 (test 1: the
            # select screen showed the whip's name and "Julius").
            for off, group in ((0x08, 6), (0x0C, 7), (0x10, 8)):
                tid = struct.unpack_from('>H', data, off)[0]
                assert tid >> 8 == OLD_PKG * 4, hex(tid)
                struct.pack_into('>H', data, off, (PACKAGE * 4) << 8 | group)
            assert data[0x6C:0x7C].rstrip(b'\0') == b'Julius' and data[0x7C:0x8C].rstrip(b'\0') == b'julius/p_juli'
            data[0x6C:0x7C] = MODULE[3:].encode().ljust(16, b'\0')                  # 'Rusty' -> dllRusty.dll
            data[0x7C:0x8C] = b'rusty/p_rusty'.ljust(16, b'\0')
            assert struct.unpack_from('>I', data, 0x30)[0] == 0xAE                   # Julius's whip
            struct.pack_into('>I', data, 0x30, WEAPON_ITEM)
            # Whip ATK scaling (user, 2026-12-01: "have the whip scale up on the 4 skills mastery
            # levels, like the vampire hunters do with their base subweapons"). That IS the native
            # mechanism: weapon ATK 8245D178 = base + (max - base) * collection / total over the
            # collection list in this record - mode byte +0x8C (2 = mastery levels, every vampire
            # hunter), count +0x8D, item IDs from +0x90 - and 8244D4E8 picks the whip's hit level
            # from the same total through 824702F0 (level 2 at 20, level 3 when complete). Julius
            # lists the six base sub-weapons 0x60F-0x614, which Rusty cannot even equip (her mask
            # takes rows 0-5 away from her, see rusty_subweapons.py), so his list left her whip at
            # its base ATK for good. Hers lists her own four instead.
            assert data[0x8C] == 2 and data[0x8D] == 6, (data[0x8C], data[0x8D])
            assert list(struct.unpack_from('>6I', data, 0x90)) == [SUB_BASE_ITEM + i for i in range(6)]
            data[0x8D] = len(SUB_ITEMS)
            for i, item in enumerate(SUB_ITEMS):
                struct.pack_into('>I', data, 0x90 + 4 * i, item)
            data[0x90 + 4 * len(SUB_ITEMS):0x90 + 4 * 6] = bytes(4 * (6 - len(SUB_ITEMS)))
        target.write_bytes(bytes(data))


def text():
    from txrc import decode, encode
    for lang in LANGS:
        f = PKG / f'data/text/textres{PACKAGE:02d}_{lang}.txrc'
        doc = decode(f.read_bytes()); g = doc['sections'][0]
        while len(g) < 9: g.append([])
        for i in (0, 1, 6, 7, 8):
            if not g[i]: g[i].append('')
        g[0][0], g[1][0] = WHIP_NAME[lang], WHIP_DESC[lang]
        g[2][:] = []                                    # Julius's short name
        g[6][0], g[7][0], g[8][0] = FULL_NAME, BIO[lang], NAME
        f.write_bytes(encode(doc))


def body_sprite(banks, pal16):
    src = JULIUS / 'data/opd/player/julius'
    tpl = read_opd(src / 'p_juli.opd')
    csr_header = read_csr(src / tpl.textures[0].name)[0]
    col_header, _ = read_col(src / tpl.palette)
    frames = body_frames(banks)
    used, remap = palette_of([f[0] for f in frames.values()])
    out = PKG / 'data/opd/player/rusty'; out.mkdir(parents=True, exist_ok=True)
    order = sorted(frames)
    pos, textures = write_pages([frames[i][0] for i in order], remap, out, 'f_rusty', csr_header)
    where = dict(zip(order, pos))
    sp = clone(tpl); sp.frames = []; sp.textures = textures; sp.palette = 'c_rusty.col'
    stone_pals = set()
    report = []
    fast_specs = fast_body_specs(tpl)
    for slot, spec in list(SLOTS.items()) + list(EXTRA.items()) + sorted(fast_specs.items()):
        model = FAST_MODEL.get(slot, slot if slot < len(tpl.anims) else EXTRA_MODEL)
        if slot >= len(sp.anims):
            sp.anims.append(clone(tpl.anims[model]))
        tsteps = tpl.anims[model].steps
        new = []
        for j, (fi, delay, tail) in enumerate(steps_for(spec, tsteps)):
            tframe = tpl.frames[tsteps[min(j, len(tsteps) - 1)][0]]
            frame = clone(tframe)
            rows, ox, oy = frames[fi]; h, w = len(rows), len(rows[0])
            pg, gx, gy = where[fi]
            pal = (tframe.parts[0].flags >> 8) & 0xFF if (slot in STONE and tframe.parts) else 0
            if pal: stone_pals.add(pal)
            shake = (0, 1, 0, -1)[j % 4] if slot == 42 else 0
            frame.parts = [Part(-ox + shake, -oy, pg, gx, gy, w, h, pal << 8)]
            if slot in KICKS and len(frame.hitboxes) >= 2:
                frame.hitboxes = [frame.hitboxes[0], foot_box(rows, ox)]
            new.append([len(sp.frames), delay, tail]); sp.frames.append(frame)
        sp.anims[slot].steps = new
        report.append({'slot': slot, 'frames': [s[0] for s in steps_for(spec, tsteps)]})
    colours = [(0, 0, 0, 0)] + [to5(pal16[v]) + (0,) for v in used]
    colours += [(0, 0, 0, 0)] * (16 - len(colours))
    grey = [colours[0]] + [(round((r * 299 + g * 587 + b * 114) / 1000),) * 3 + (0,) for r, g, b, _ in colours[1:]]
    pals = [colours if p < 16 else [(0, 0, 0, 0)] * 16 for p in range(256)]
    for p in stone_pals:
        pals[p] = grey
    write_col(out / sp.palette, col_header, pals)
    write_opd(out / 'p_rusty.opd', sp)
    return frames, report, sp


def strands_art(banks):
    """{key: (rows, handle)} for every strand the clips use, the turned ones included."""
    keys = {k for _, seq in WHIP_CLIPS.values() for k in seq if k is not None}
    out = {}
    # The chain link: Julius's code draws whip frames 0 and 1 (p_wpa9: two 8x8 pieces, used by no
    # clip) one after another along the whip to a Magnes point while he swings, and for the held
    # whip (test: no line to the point). Hers: a short piece of her straight strand.
    # A 4 px square in her whip's bright colour: the links are drawn about 4 px apart, so they merge
    # into a solid line (user, test 3: a two-colour 7 px blob read as a chain of beads).
    _, pal16 = frames_from_hdi()
    used = {v for r in crop(banks['PAGE1'][3]) for v in r if v is not None}
    bright = max(used, key=lambda v: sum(pal16[v]))
    out['LINK'] = ([[bright] * 4 for _ in range(4)], (2, 2))
    for k in keys:
        if k in TURNED:
            src, deg = TURNED[k]
            raw = crop(banks['PAGE1'][src])
            rows = turned(raw, deg)
            hx, hy = turned_point(raw, deg, WHIP_HANDLE[src])
            ys = [y for y, r in enumerate(rows) if any(v is not None for v in r)]
            xs = [x for r in rows for x, v in enumerate(r) if v is not None]
            x0, y0 = min(xs), ys[0]
            out[k] = ([r[x0:max(xs) + 1] for r in rows[y0:ys[-1] + 1]], (hx - x0, hy - y0))
        else:
            out[k] = (crop(banks['PAGE1'][k]), WHIP_HANDLE[k])
    return out


def whip_sprite(banks, pal16, body_sp):
    """p_wpe0: p_wpa9's 9 clips and their steps; each step = her strand at her hand."""
    WHIP_HAND.update({k: arm_point(WHIP_HAND[f], sh, d) for k, (f, sh, _, d) in ARM_TURNS.items()})
    tpl = read_opd(WP_DIR / 'p_wpa9.opd')
    csr_header = read_csr(WP_DIR / tpl.textures[0].name)[0]
    col_header, _ = read_col(WP_DIR / tpl.palette)
    art = strands_art(banks)
    keys = sorted(art, key=str)
    used, remap = palette_of([art[k][0] for k in keys])
    out = PKG / 'data/opd/weapon/wp'; out.mkdir(parents=True, exist_ok=True)
    stem = f'wp{WSPRITE:02x}'
    pos, textures = write_pages([art[k][0] for k in keys], remap, out, f'f_{stem}', csr_header)
    where = dict(zip(keys, pos))
    sp = clone(tpl); sp.textures = textures; sp.palette = f'c_{stem}.col'
    head = tpl.frames[0].head
    sp.frames = []
    placed = []
    for _ in range(2):                                    # frames 0 and 1: the chain link, centred
        rows, (ux, uy) = art['LINK']; pg, gx, gy = where['LINK']
        sp.frames.append(Frame(head=head, hitboxes=[], parts=[Part(-ux, -uy, pg, gx, gy, len(rows[0]), len(rows), 0)]))
    body_frames_of = {}                                   # body slot -> [(start tick, her frame)]
    for slot in list(WHIP_BODY_SLOTS) + [FAST_SLOT[s] for s in WHIP_BODY_SLOTS]:
        t, starts = 0, []
        for fi, d, _ in [(st[0], st[1], st[2]) for st in body_sp.anims[slot].steps]:
            starts.append((t, fi)); t += d
        body_frames_of[slot] = starts
    # The hasted copies (FAST_CLIP) run the same strands over the matching fast body slot, with
    # their ticks divided the same way, so the strand stays in her hand.
    clips = [(clip, slot, seq, False) for clip, (slot, seq) in WHIP_CLIPS.items()]
    clips += [(FAST_CLIP[clip], FAST_SLOT[slot], seq, True) for clip, (slot, seq) in WHIP_CLIPS.items()]
    for clip, slot, seq, is_fast in clips:
        model = FAST_MODEL.get(slot, slot)
        tsteps = tpl.anims[next(c for c, (s0, _) in WHIP_CLIPS.items() if s0 == model)].steps
        assert len(tsteps) == len(seq), (clip, len(tsteps))
        if clip >= len(sp.anims):
            sp.anims.append(clone(sp.anims[clip - FAST_CLIP_BASE]))
        new, t = [], 0
        for k, (st, key) in enumerate(zip(tsteps, seq)):
            j = max(i for i, (s0, _) in enumerate(body_frames_of[slot]) if s0 <= t)
            her = SLOTS[FAST_MODEL.get(slot, slot)][j]    # her picture in the body step showing now
            f = Frame(head=head, hitboxes=[], parts=[])
            if key is not None:
                rows, (ux, uy) = art[key]; w, h = len(rows[0]), len(rows)
                hx, hy = WHIP_HAND[her]
                x, y = hx - ux, (-h if key in WHIP_FLOOR else hy - uy)
                pg, gx, gy = where[key]
                f.parts = [Part(x, y, pg, gx, gy, w, h, 0)]
                hits = WHIP_HITS.get(key)
                if key in ('DU', 'DD'):                      # a row of small boxes along the diagonal
                    n = 5; bs = max(8, w // n + 4)
                    f.hitboxes = [(round(x + (i + 0.5) * w / n - bs / 2),
                                   round((y + h - (i + 0.5) * h / n if key == 'DU' else y + (i + 0.5) * h / n) - bs / 2), bs, bs)
                                  for i in range(n)]
                elif hits == 'all':
                    f.hitboxes = [(x, y - 3, w, h + 6)]
                elif hits == 'front':
                    f.hitboxes = [(max(x, hx), y, x + w - max(x, hx), h)]
                elif hits == 'up':
                    f.hitboxes = [(x - 4, y, w + 8, h - 6)]
                placed.append({'clip': clip, 'step': k, 'body': her, 'strand': str(key), 'part': (x, y, w, h)})
            ticks = fast_ticks(st[1]) if is_fast else st[1]
            new.append([len(sp.frames), ticks, st[2]]); sp.frames.append(f)
            t += ticks
        sp.anims[clip].steps = new
    colours = [(0, 0, 0, 0)] + [to5(pal16[v]) + (0,) for v in used]
    colours += [(0, 0, 0, 0)] * (16 - len(colours))
    write_col(out / sp.palette, col_header, [colours] * 16 + [[(0, 0, 0, 0)] * 16 for _ in range(240)])
    write_opd(out / f'p_{stem}.opd', sp)
    return placed


def weapon_table():
    t = (ROOT / 'assets/data/player/weaponset.dat').read_bytes()
    magic, version, count, first = struct.unpack_from('>4sIII', t, 0)
    assert magic == b'WEPN' and first == 0
    row = bytearray(t[16 + J_WHIP_INDEX * 150:16 + (J_WHIP_INDEX + 1) * 150])
    assert struct.unpack_from('>I', row, 0x38)[0] & (1 << (OLD_ID - 1)), 'row 0x7B is not Julius\'s whip'
    struct.pack_into('>I', row, 0x38, MASK)
    row[0x54:0x94] = b'\xff' * 0x40
    at = 0x54 + 4 * (CHAR_ID - 1)
    row[at:at + 4] = bytes((0xFF, 0xFF, 0xFF, WSPRITE))
    struct.pack_into('>II', row, 0x3C, 0, 0)
    out = PKG / f'data/item/weaponset_dlc{PACKAGE:02d}.dat'; out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(b'WEPN' + struct.pack('>III', version, 1, WEAPON_INDEX) + bytes(row) + t[-4:])


def package():
    pw.require(HDI.is_file(), f'Rusty disk image not found: {HDI}')
    BUILD.mkdir(parents=True, exist_ok=True)
    clone_julius(); print('1. cloned Julius as character 13, package 23')
    text(); print('2. name, biography and whip text')
    banks, pal16 = frames_from_hdi()
    body, report, sp = body_sprite(banks, pal16); print(f'3. body sprite: {len(body)} pictures in {len(sp.anims)} animations')
    placed = whip_sprite(banks, pal16, sp); print(f'4. whip sprite p_wpe0: 9 clips')
    weapon_table(); print(f'5. weapon {WEAPON_INDEX:#x} (item {WEAPON_ITEM:#x}), mask {MASK:#x}')
    import rusty_subweapons
    rusty_subweapons.add_to_package(PKG, PACKAGE); print('5b. her own sub-weapons (rusty_subweapons.py)')
    import rusty_audio
    rusty_audio.add_voice_to_package(PKG); print('5c. voice banks VX_RUSTY / VXJ_RUSTY (rusty_audio.py)')
    module_file = BUILD / f'{MODULE}.dll'
    if module_file.is_file():
        (PKG / 'data/player').mkdir(parents=True, exist_ok=True)
        shutil.copyfile(module_file, PKG / f'data/player/{MODULE}.dll'); print('6. code module added')
    else:
        print('6. no code module yet (run: rusty.py module)')
    (BUILD / 'report.json').write_text(json.dumps({'slots': report, 'whip': placed}, indent=1), encoding='utf-8')
    print('Package folder:', PKG)


# -------------------------------------------------------------------------- module ----
def module():
    import xexpatchstr, xexpatchword
    BUILD.mkdir(parents=True, exist_ok=True)
    out = BUILD / f'{MODULE}.dll'
    pm.run(sys.executable, TOOLS / 'xexrebase.py', JULIUS / 'data/player/dllJulius.dll', out, f'{BASE:08X}',
           f'{MODULE}.dll', cwd=TOOLS)
    xexpatchword.patch(out, ID_FUNC, 0x38600004, 0x38600000 | CHAR_ID)          # li r3,4 -> li r3,13
    xexpatchstr.patch(out, 'data/opd/player/julius/p_juli.opd', 'data/opd/player/rusty/p_rusty.opd')
    xexpatchstr.patch(out, 'data/opd/weapon/wp/p_wpa9.opd', f'data/opd/weapon/wp/p_wp{WSPRITE:02x}.opd')
    xexpatchstr.patch(out, '\\data\\sound\\VX_JULIUS', '\\data\\sound\\VX_RUSTY')
    xexpatchstr.patch(out, '\\data\\sound\\VXJ_JULIUS', '\\data\\sound\\VXJ_RUSTY')
    CODEGEN_COPY.parent.mkdir(parents=True, exist_ok=True)
    info = CODEGEN_COPY.parents[2] / '000info'; info.mkdir(exist_ok=True)
    (info / f'package{PACKAGE:02d}.dat').write_bytes(b'PackageInfo\r\n')
    shutil.copyfile(out, CODEGEN_COPY)
    text_ = pm.MANIFEST.read_text(encoding='utf-8')
    if f'guest_path = "{GUEST}"' not in text_:
        pm.backup_shared()
        pm.MANIFEST.write_text(text_.rstrip('\n') + '\n' + f'\n[[modules]]\nguest_path = "{GUEST}"\n'
                               f'file_path = "{CODEGEN_COPY.relative_to(SRC).as_posix()}"\n'
                               f'out_directory_path = "generated/{MODULE.lower()}"\n', encoding='utf-8')
        print('Listed', GUEST, 'in', pm.MANIFEST.name)
    print(f'Module ready: {out} (Julius rebased to {BASE:08X}, ID {CHAR_ID})')


def codegen():
    pm.backup_shared()
    before = pm.TARGETS.read_text(encoding='utf-8'); before_reg = pm.REGISTRY.read_text(encoding='utf-8')
    pm.run(ROOT / '.setup/package/sdk/bin/rexglue.exe', 'codegen', pm.MANIFEST, '--target', MODULE)
    merged = pm.merge_targets(before, pm.TARGETS.read_text(encoding='utf-8')); pm.TARGETS.write_text(merged, encoding='utf-8')
    reg = pm.merge_registry(before_reg, pm.REGISTRY.read_text(encoding='utf-8')); pm.REGISTRY.write_text(reg, encoding='utf-8')
    gen = SRC / f'generated/{MODULE.lower()}'
    found = any(f'{ID_FUNC:08X}' in p.read_text(errors='ignore').upper() for p in gen.glob('*.cpp'))
    print(f'{merged.count("add_library(")} targets, {len(pm.registry_entries(reg))} modules; '
          f'ID function {ID_FUNC:08X} {"present" if found else "NOT FOUND"} in generated code')
    pw.require(found, 'codegen did not pick up the character-ID function')


def build():
    pm.build_target(f'harmonyrecomp_{MODULE}')


# ------------------------------------------------------------------------- install ----
def subweapon_bits():
    path = pw.TEST / 'assets/data/player/subweaponset.dat'
    t = bytearray(path.read_bytes())
    assert t[:4] == b'SWPN'
    changed = []
    # User, 2026-11-28: she uses only her own four (rusty_subweapons.py), not Simon's base set, so
    # her bit is taken OFF every base row (an earlier build had put it on rows 0-5).
    count = struct.unpack_from('>I', t, 8)[0]
    for k in range(count):
        at = 16 + k * 70 + 0x22
        m = struct.unpack_from('>I', t, at)[0]
        if m & MASK:
            struct.pack_into('>I', t, at, m & ~MASK); changed.append(k)
    if changed:
        backup_file(path, 'subweaponset')
        path.write_bytes(bytes(t))
    print(f'Base sub-weapon rows {changed or "(none had it)"}: character {CHAR_ID} removed')


def install():
    import hod_musicpack as mp
    test = pw.test_root(); pw.game_closed()
    host = pm.BUILD_DIR / f'harmonyrecomp_{MODULE}.dll'
    pw.require(host.is_file(), f'No {host.name}; run rusty.py build first')
    exe = (test / 'harmonyrecomp.exe').read_bytes()
    pw.require(MODULE.lower().encode() in exe,
               'The installed exe does not register dllrusty: rebuild_recomp.py ON POISONWORM, then poison_worm.py install-exe')
    pw.require((PKG / f'data/player/{MODULE}.dll').is_file(), 'Package has no module: run rusty.py module, then package')
    import rusty_subweapons as rsw
    shots = rsw.host_modules()
    for s, b in zip(rsw.SUBS, shots):
        pw.require(b.is_file(), f'No {b.name}; run rusty_subweapons.py build first')
        pw.require(s['module'].lower().encode() in exe,
                   f"The installed exe does not register {s['module']}: rebuild_recomp.py ON POISONWORM, then poison_worm.py install-exe")
    stfs = mp.write_stfs(PKG, BUILD / CONTENT_ID, 'Rusty', PACKAGE)
    listed = test / 'dlc_packages.txt'
    backup_file(listed, 'dlc_packages')
    shutil.copyfile(BUILD / CONTENT_ID, test / 'dlc' / CONTENT_ID)
    content = test / 'userdata/0000000000000000/58410A7A'
    for p in (content / '00000002' / CONTENT_ID, content / 'Headers/00000002' / f'{CONTENT_ID}.header'):
        if p.is_dir(): shutil.rmtree(p)
        elif p.exists(): p.unlink()
    mp.set_listed(listed, CONTENT_ID, f'{CONTENT_ID}\tpackage{PACKAGE:02d}', True)
    shutil.copyfile(host, test / host.name)
    # Her whip sprite: Julius's module loads its whip from a hard-coded data/opd/weapon/wp path that is
    # read from the base assets (test 1: no whip at all with it only in her package), so the sprite
    # goes there too (both copies), as her SE_RUSTY bank does.
    src = PKG / 'data/opd/weapon/wp'
    for root in (test / 'assets', SRC / 'assets'):
        dest = root / 'data/opd/weapon/wp'
        for f in src.glob(f'*wp{WSPRITE:02x}*'):
            shutil.copyfile(f, dest / f.name)
    for b in shots:
        shutil.copyfile(b, test / b.name)
    subweapon_bits()
    print(f'Installed in {test}: package {PACKAGE} ({CONTENT_ID}) and {host.name}')


def save_path():
    return pw.TEST / 'userdata/B13EBABEBABEBABE/58410A7A/00000001/dchd_savedata/savedata.dat'


def grant():
    import hod_musicpack as mp
    pw.require(not mp.game_running(), 'Close HarmonyRecomp before editing the save')
    save = save_path(); old = save.read_bytes(); data = bytearray(old)
    inv = 0x3E8 + WEAPON_ITEM
    data[inv] = (max(1, data[inv] >> 4) << 4) | (data[inv] & 15) | 3
    rusty_at = 0x28 + (CHAR_ID - 1) * 60
    if struct.unpack_from('>I', data, rusty_at)[0] != WEAPON_ITEM:
        struct.pack_into('>I', data, rusty_at, WEAPON_ITEM)
    dest = backup_file(save, 'save')
    save.write_bytes(bytes(data))
    print(f'Whip item {WEAPON_ITEM:#x} owned and equipped; Rusty record '
          f'{[hex(struct.unpack_from(">I", data, rusty_at + 4 * s)[0]) for s in range(15)]}; backup {dest}')


# ------------------------------------------------------------------------- preview ----
def preview():
    """One row per whip clip: body + whip at every step, as the game composes them."""
    from hodsprite import render_frame
    from PIL import Image, ImageDraw
    body = read_opd(PKG / 'data/opd/player/rusty/p_rusty.opd')
    whip = read_opd(PKG / f'data/opd/weapon/wp/p_wp{WSPRITE:02x}.opd')
    Z, cw, ch = 2, 150, 170
    rows = list(WHIP_CLIPS.items())
    sheet = Image.new('RGBA', (15 * cw * Z, len(rows) * ch * Z), (38, 38, 58, 255))
    d = ImageDraw.Draw(sheet)
    for r, (clip, (slot, _)) in enumerate(rows):
        bsteps = body.anims[slot].steps; wsteps = whip.anims[clip].steps
        starts, t = [], 0
        for st in bsteps: starts.append(t); t += st[1]
        t = 0
        for k, ws in enumerate(wsteps):
            j = max(i for i, s0 in enumerate(starts) if s0 <= t)
            cx, cy = k * cw * Z + 70 * Z, r * ch * Z + 140 * Z
            for sp, fi, base in ((body, bsteps[j][0], PKG / 'data/opd/player/rusty'), (whip, ws[0], PKG / 'data/opd/weapon/wp')):
                f = sp.frames[fi]
                if not f.parts: continue
                im = render_frame(sp, fi, base)
                x0 = min(p.x for p in f.parts); y0 = min(p.y for p in f.parts)
                sheet.alpha_composite(im.resize((im.width * Z, im.height * Z), Image.NEAREST), (cx + x0 * Z, cy + y0 * Z))
                if sp is whip:
                    for hx, hy, hw, hh in f.hitboxes:
                        d.rectangle((cx + hx * Z, cy + hy * Z, cx + (hx + hw) * Z, cy + (hy + hh) * Z), outline=(255, 60, 60, 255))
            d.text((cx - 60 * Z, cy - 130 * Z), f'clip {clip} step {k}', fill=(255, 255, 0, 255))
            t += ws[1]
    out = BUILD / 'whip_preview.png'; sheet.save(out); print('Preview:', out)


if __name__ == '__main__':
    actions = {'package': package, 'module': module, 'codegen': codegen, 'build': build, 'install': install,
               'grant': grant, 'preview': preview}
    pw.require(len(sys.argv) == 2 and sys.argv[1] in actions, __doc__)
    actions[sys.argv[1]]()
