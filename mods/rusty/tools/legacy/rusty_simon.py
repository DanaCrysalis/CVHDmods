"""Rusty (PC-98, C-Lab 1993) as HoD character 13: a test prototype cloned from Simon (8-bit),
the way Nathan was (user, 2026-11-27). Test copy only.

  python modding/tools/rusty.py package   build the package folder (modding/build/rusty/package)
  python modding/tools/rusty.py module    rebase + patch Simon's module as dllRusty, list it for codegen
  python modding/tools/rusty.py codegen   rexglue codegen for dllRusty, merged into the shared lists
  python modding/tools/rusty.py build     build harmonyrecomp_dllRusty.dll
     (then: rebuild_recomp.py ON POISONWORM  and  poison_worm.py install-exe, because the exe's
      module registry must list dllrusty)
  python modding/tools/rusty.py install   package 23 into the test copy + host module + sub-weapon bits
  python modding/tools/rusty.py grant     TEST: her whip into the test save (backed up)
  python modding/tools/rusty.py preview   PNG of every body/whip frame as the game will compose it

Identity: character ID 13 (IDs 12-15 are free; Nathan is 12), package 23, content id
'RU' 0017. Module: Simon's dllSimon.dll rebased to 0x83750000 (the free 0x90000 player slot after
Nathan's 0x836C0000), character ID 13 through vtable entries 143/144 (a new `li r3,13; blr` in the
same zero padding Nathan's copy uses, image +0x24018), sprite path rusty/p_rusty. Voice banks stay
Simon's (VX_CIMON) for now.

Art: everything from the player's own disk image ("rusty_hdi" in hodmods.local.json, or HOD_RUSTY_HDI) through
mods/rusty/tools/rusty_extract.py, scaled like the user's option D
(height of Shanoa's idle, width x0.72), right-facing frame set 39-77, nearest-neighbour.
The PC-98 game's own hotspots are not decoded yet (JO.EXE): feet = lowest pixel, X = torso centre.

Whip: weapon 0xA4 (item 0xD7), Rusty only (mask 0x1000), drawn by weapon sprite 0xE0 (p_wpe0) made
from her own whip strands (PAGE1 6-9), placed at her hand in the attack poses, hitboxes on the
strands. Sub-weapons: Simon's base set (SWPN rows 0-5) gets her bit in the test copy's base table.
"""
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'hodmods.json').is_file()) / 'core' / 'tools')); import hodpaths  # noqa: E402  hod-mods tool bootstrap
import datetime, hashlib, json, shutil, struct, sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import poison_worm as pw
import poison_worm_module as pm
from hodsprite import read_opd, write_opd, read_csr, write_csr, read_col, write_col, Part, Texture, clone

ROOT = pw.ROOT
SRC = ROOT / '.setup/package/src'
SIMON = SRC / 'assets/dlc/2DFBA40020122B64483033DAAF9ABDCA3D88E1CB58'
# The player's own disk image (nothing from it is in this repository).
HDI = Path(__import__('os').environ.get('HOD_RUSTY_HDI') or hodpaths.local_setting('rusty_hdi')
           or hodpaths.GAME.parent / 'Rusty (C-Lab).hdi')
EXTRACT = hodpaths.tool('rusty_extract.py').parent
BUILD = hodpaths.legacy('modding/build/rusty')
PKG = BUILD / 'package'

PACKAGE, CHAR_ID, OLD_PKG, OLD_ID = 23, 13, 15, 10
CONTENT_ID = '0' * 30 + '5255' + '00' + f'{PACKAGE:04X}' + '58'          # 'RU', 42 characters
MODULE, BASE = 'dllRusty', 0x83750000
GUEST = 'data/player/dllrusty.dll'
CODEGEN_COPY = SRC / f'assets/dlc/{CONTENT_ID}/data/player/{MODULE}.dll'
ID_FUNC = BASE + 0x24018                                                  # zero padding in .text (as Nathan's copy)
VTABLE_143_144 = (BASE + 0x2B24, BASE + 0x2B28)
SIMON_ID_FUNC = BASE + 0x11150                                            # li r3,10; blr (Simon's answer)
WEAPON_INDEX = 0xA4
WEAPON_ITEM = WEAPON_INDEX + 0x33
WSPRITE = 0xE0
MASK = 1 << (CHAR_ID - 1)
SCALE_X, SCALE_Y = 0.72, 46 / 45                                         # option D
HIT_SCALE = 46 / 31                                                       # Rusty idle / Simon idle height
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

# The whip, from the user's capture of the original (2026-11-28): she raises the whip behind her
# (body 64, strand 4 hanging to the floor), swings it overhead (65, strand 5), brings the arm
# forward with the loop above her (66, strand 2) and lashes it straight out (66, strand 3).
# PAGE1 strands 0-5 face RIGHT (strand 3's tip hook is at its right end); 6-11 mirror them;
# 12-16 are the upward whip. Steps: (body frame, ticks, strand); 21 ticks in all, as Simon's.
WHIP = (
    [(64, 4, 4), (65, 4, 5), (66, 4, 2), (66, 9, 3)],                    # standing
    [(60, 4, 0), (60, 4, 1), (61, 4, 2), (61, 9, 3)],                    # crouching
    # Upward whip (Up held + attack; user's capture, 2026-11-28): she turns (78), the whip trails
    # on the floor (79 + strands 12, 13), rises beside her (80 + 14), coils over her raised arm
    # (81 + 15) and lashes straight up (81 + 16). Body slot UP_WHIP_SLOT, weapon clip 2.
    [(78, 3, None), (79, 3, 12), (79, 3, 13), (80, 4, 14), (81, 4, 15), (81, 10, 16)],
)
UP_WHIP_SLOT = 28

# Whip swing from a Magnes point (user, 2026-11-28; src/rusty_swing.cpp): she hangs from her raised
# arm (body 76) with the whip straight up to the point, pre-rotated for SWING_ANGLES (degrees,
# positive = she is right of the point) and SWING_ROPES (whip length, px). Slot
# SWING_SLOT0 + rope * len(SWING_ANGLES) + angle; pseudo frame ids 2000 + that index.
SWING_POSE, SWING_HAND = 76, (1, -64)
SWING_ANGLES = (-60, -40, -20, 0, 20, 40, 60)
SWING_ROPES = (16, 36, 56)                             # a frame must fit a 128 px page
SWING_SLOT0 = 29
SWING_SLOTS = {SWING_SLOT0 + k: 2000 + k for k in range(len(SWING_ANGLES) * len(SWING_ROPES))}

# Victory twirl (user, 2026-11-28: hold Up a while, as Charlotte's and Yoko's hold-Up action, and
# say "Yatta!"): her level-clear spin, the KIME bank 0-16 (pseudo frame ids 3000 + k), the last
# pose held. Slot TWIRL_SLOT, played by src/rusty_voice.cpp.
TWIRL_SLOT = 50
TWIRL = [(3000 + k, 5) for k in range(16)] + [(3016, 70)]
POSE_SLOT = 51                                       # the hold-Up pose before the twirl (KIME 0, facing front)
# Hand in each whip pose (x from the origin, y up from the feet, scaled frames) and each
# strand's handle end (pixel in the cropped, scaled strand). Read off gridded renders.
WHIP_HAND = {64: (-12, -38), 65: (-14, -42), 66: (25, -36), 60: (-19, -36), 61: (17, -25),
             78: (8, -26), 79: (9, -24), 80: (18, -28), 81: (5, -60)}
WHIP_HANDLE = {0: (21, 15), 1: (42, 14), 2: (33, 20), 3: (0, 3), 4: (18, 3), 5: (35, 16),
               12: (0, 0), 13: (0, 0), 14: (0, 38), 15: (11, 46), 16: (1, 63)}
WHIP_FLOOR = {12, 13}                                  # lying on the floor beside her hand
# Damage only while the whip is in front of her: the arc's front half and the lash.
WHIP_HITS = {2: 'front', 3: 'all', 15: 'up', 16: 'up'}

# Her slide: frame 77 (a diagonal lunge) turned SLIDE_TURN degrees towards the floor, so it reads
# as a low slide through small passages (user, 2026-11-28). Pseudo frame id SLIDE_FRAME.
SLIDE_FRAME, SLIDE_SOURCE, SLIDE_TURN = 1077, 77, 24

# Simon's 28 body slots -> Rusty frames (right-facing set, PAGE0 index) and delays.
# Step counts may differ from Simon's; each step reuses Simon's step tail and frame head.
SLOTS = {
    0: [(39, 44)],                                                       # wait
    1: [(40, 4), (41, 4), (42, 4), (43, 6), (44, 4), (45, 4), (46, 4), (39, 6)],   # walk (user's pick B: strides held longer)
    2: [(50, 5)],                                                        # crouch
    3: [(50, 5), (39, 5)],                                               # stand up
    4: [(47, 29)],                                                       # jump
    5: [(49, 20), (48, 9)],                                              # fall
    6: [(39, 5), (50, 53)],                                              # land
    7: [(SLIDE_FRAME, 31)],                                              # slide (77 turned flatter)
    8: [(74, 31)],                                                       # kick
    9: [(77, 31)],                                                       # diagonal kick (leg out; 75 trails her feet)
    10: [(70, 44)],                                                      # damage
    11: [(71, 31)],                                                      # damage down
    12: [(71, 31)],                                                      # knocked flying
    13: [(39, 16)],                                                      # stone (grey palette)
    14: [(39, 4), (39, 4), (39, 4), (39, 4)],                            # stone shake
    15: [(72, 160)],                                                     # die
    16: [(f, d) for f, d, _ in WHIP[0]],                                 # whip (WHIP below)
    17: [(f, d) for f, d, _ in WHIP[1]],                                 # crouching whip
    18: [(63, 2), (64, 3), (66, 14)],                                    # sub-weapon
    19: [(59, 2), (60, 3), (61, 14)],                                    # crouching sub-weapon
    20: [(78, 20)],                                                      # union wait
    21: [(79, 25)],                                                      # union start
    22: [(81, 30)],                                                      # union loop
    23: [(39, 5), (50, 29)],                                             # land (rolling)
    24: [(58, 21)],                                                      # back dash
    25: [(39, 1)],
    26: [(66, 1)],                                                       # Simon's VK shot pose
    27: [(66, 4), (66, 4), (66, 5), (66, 3), (66, 3)],
    UP_WHIP_SLOT: [(f, d) for f, d, _ in WHIP[2]],                     # upward whip (new slot)
    **{slot: [(fid, 60)] for slot, fid in SWING_SLOTS.items()},         # swinging (new slots)
    TWIRL_SLOT: TWIRL,                                                 # victory twirl (new slot)
    POSE_SLOT: [(3000, 60)],                                           # hold-Up pose (new slot)
}
STONE_SLOTS = (13, 14)
STONE_PALETTE = 10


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


def swing_frame(banks, pal16, k):
    """(rows, origin x, origin y from the top) of swing frame k: body SWING_POSE hanging from the whip,
    turned about the Magnes point so her feet lie at angle a (y down: feet = point + L(sin a, cos a))."""
    import math
    from PIL import Image
    rope = SWING_ROPES[k // len(SWING_ANGLES)]; a = SWING_ANGLES[k % len(SWING_ANGLES)]
    body = crop(banks['PAGE0'][SWING_POSE]); bh = len(body); ox = torso_x(body)
    hx, hy = SWING_HAND
    colour = max({v for r in body for v in r if v is not None}, key=lambda v: pal16[v][0] + pal16[v][1] - 2 * pal16[v][2])
    c = rope + bh + 8                                                # canvas half size; the point at (c, c)
    im = Image.new('L', (2 * c + 1, 2 * c + 1), 0)
    fx, fy = c - hx, c + rope - hy                                   # feet: point - hand + (0, rope)
    for y, r in enumerate(body):
        for x, v in enumerate(r):
            if v is not None: im.putpixel((fx - ox + x, fy - bh + y), v + 1)
    for y in range(c, fy + hy + 1):                                  # the whip: point down to her hand
        for dx in (0, 1): im.putpixel((c + dx, y), colour + 1)
    im = im.rotate(a, resample=Image.NEAREST, center=(c, c))
    s, co = math.sin(math.radians(a)), math.cos(math.radians(a))
    vx, vy = fx - c, fy - c
    rfx, rfy = c + vx * co + vy * s, c - vx * s + vy * co             # feet after the turn
    px = list(im.getdata()); W = im.width
    rows = [[None if px[y * W + x] == 0 else px[y * W + x] - 1 for x in range(W)] for y in range(im.height)]
    ys = [y for y, r in enumerate(rows) if any(v is not None for v in r)]
    xs = [x for r in rows for x, v in enumerate(r) if v is not None]
    x0, y0 = min(xs), ys[0]
    rows = [r[x0:max(xs) + 1] for r in rows[y0:ys[-1] + 1]]
    return rows, round(rfx - x0), round(rfy - y0)


def body_frames(banks, pal16=None):
    """{frame id: (cropped rows, origin x[, origin y from the top])} for every frame the slots use."""
    need = sorted({f for steps in SLOTS.values() for f, _ in steps})
    out = {}
    for i in need:
        if i >= 3000:
            rows = crop(banks['KIME'][i - 3000])
            out[i] = (rows, torso_x(rows))
            continue
        if i >= 2000:
            out[i] = swing_frame(banks, pal16, i - 2000)
            continue
        rows = crop(turned(banks['PAGE0'][SLIDE_SOURCE], SLIDE_TURN) if i == SLIDE_FRAME else banks['PAGE0'][i])
        out[i] = (rows, torso_x(rows))
    return out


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


# ------------------------------------------------------------------------- package ----
def clone_simon():
    shutil.rmtree(PKG, ignore_errors=True)
    for f in sorted(SIMON.rglob('*')):
        if not f.is_file() or f.name == '.extracted':
            continue
        rel = f.relative_to(SIMON); parts = rel.parts
        if parts[:2] in (('data', 'item'), ('data', 'dll'), ('data', 'sound')) or parts[:3] == ('data', 'opd', 'weapon'):
            continue
        if parts[:4] == ('data', 'opd', 'player', 'simon') or rel.name == 'dllSimon.dll':
            continue
        name = rel.name.replace(f'package{OLD_PKG:02d}', f'package{PACKAGE:02d}').replace(f'textres{OLD_PKG:02d}', f'textres{PACKAGE:02d}')
        for prefix in ('chara_SEL', 'g_face', 'ui_chara', 'ui_face'):
            name = name.replace(f'{prefix}{OLD_ID - 1:02d}', f'{prefix}{CHAR_ID - 1:02d}')
        if name == 'player_simon.def':
            name = 'player_rusty.def'
        target = PKG / Path(*parts[:-1]) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = bytearray(f.read_bytes())
        if name == 'player_rusty.def':
            assert struct.unpack_from('>I', data, 4)[0] == OLD_ID
            struct.pack_into('>I', data, 4, CHAR_ID)
            for off in (0x08, 0x0C, 0x10):
                tid = struct.unpack_from('>H', data, off)[0]
                assert tid >> 8 == OLD_PKG * 4, hex(tid)
                struct.pack_into('>H', data, off, (PACKAGE * 4) << 8 | (tid & 0xFF))
            assert data[0x6C:0x7C].rstrip(b'\0') == b'Simon' and data[0x7C:0x8C].rstrip(b'\0') == b'simon/p_simon'
            data[0x6C:0x7C] = MODULE[3:].encode().ljust(16, b'\0')                  # 'Rusty' -> dllRusty.dll
            data[0x7C:0x8C] = b'rusty/p_rusty'.ljust(16, b'\0')
            assert struct.unpack_from('>I', data, 0x30)[0] == 0xC2                   # Simon's Vampire Killer
            struct.pack_into('>I', data, 0x30, WEAPON_ITEM)
        target.write_bytes(bytes(data))


def text():
    from txrc import decode, encode
    for lang in LANGS:
        f = PKG / f'data/text/textres{PACKAGE:02d}_{lang}.txrc'
        doc = decode(f.read_bytes()); g = doc['sections'][0]
        assert all(len(g[i]) == 1 for i in (0, 1, 6, 7, 8)), f
        g[0][0], g[1][0] = WHIP_NAME[lang], WHIP_DESC[lang]
        g[6][0], g[7][0], g[8][0] = FULL_NAME, BIO[lang], NAME
        f.write_bytes(encode(doc))


def body_sprite(banks, pal16):
    tpl = read_opd(SIMON / 'data/opd/player/simon/p_simon.opd')
    csr_header = read_csr(SIMON / 'data/opd/player/simon' / tpl.textures[0].name)[0]
    col_header, _ = read_col(SIMON / 'data/opd/player/simon' / tpl.palette)
    frames = body_frames(banks, pal16)
    used, remap = palette_of([f[0] for f in frames.values()])
    out = PKG / 'data/opd/player/rusty'; out.mkdir(parents=True, exist_ok=True)
    order = sorted(frames)
    pos, textures = write_pages([frames[i][0] for i in order], remap, out, 'f_rusty', csr_header)
    where = dict(zip(order, pos))
    sp = clone(tpl); sp.frames = []; sp.textures = textures; sp.palette = 'c_rusty.col'
    report = []
    for slot, steps in SLOTS.items():
        if slot >= len(sp.anims):                                  # a slot Simon lacks: modelled on his whip
            sp.anims.append(clone(tpl.anims[16]))                  # header kept (name 'attack')
        model = slot if slot < len(tpl.anims) else (16 if slot == UP_WHIP_SLOT else 0 if slot in (TWIRL_SLOT, POSE_SLOT) else 4)
        if slot >= len(tpl.anims): sp.anims[slot] = clone(tpl.anims[model])
        anim = sp.anims[slot]; tsteps = tpl.anims[model].steps; new = []
        for j, (fi, delay) in enumerate(steps):
            tstep = tsteps[min(j, len(tsteps) - 1)]
            frame = clone(tpl.frames[tstep[0]])
            rows, ox = frames[fi][:2]; h = len(rows); w = len(rows[0])
            oy = frames[fi][2] if len(frames[fi]) > 2 else h
            pg, gx, gy = where[fi]
            pal = STONE_PALETTE if slot in STONE_SLOTS else 0
            shake = (0, 1, 0, -1)[j % 4] if slot == 14 else 0
            frame.parts = [Part(-ox + shake, -oy, pg, gx, gy, w, h, pal << 8)]
            if slot in KICK_SLOTS and len(frame.hitboxes) >= 2:
                # Box 0 is the body (hurt) box, box 1 the attack: keep a scaled body box and put
                # the attack on her own leading foot (one box alone is read as a hurt box only).
                frame.hitboxes = [tuple(round(v * HIT_SCALE) for v in frame.hitboxes[0]), foot_box(rows, ox)]
            else:
                frame.hitboxes = [tuple(round(v * HIT_SCALE) for v in hb) for hb in frame.hitboxes]
            new.append([len(sp.frames), delay, tstep[2]]); sp.frames.append(frame)
        anim.steps = new
        report.append({'slot': slot, 'name': anim.head[1:1 + anim.head[0]].decode('ascii', 'replace'),
                       'frames': [f for f, _ in steps]})
    colours = [(0, 0, 0, 0)] + [to5(pal16[v]) + (0,) for v in used]
    colours += [(0, 0, 0, 0)] * (16 - len(colours))
    grey = [colours[0]] + [(round((r * 299 + g * 587 + b * 114) / 1000),) * 3 + (0,) for r, g, b, _ in colours[1:]]
    pals = [[(0, 0, 0, 0)] * 16 for _ in range(256)]
    for p in range(8):
        pals[p] = colours
    pals[STONE_PALETTE] = grey
    write_col(out / sp.palette, col_header, pals)
    write_opd(out / 'p_rusty.opd', sp)
    return frames, report


def whip_sprite(banks, pal16, body):
    """Weapon sprite p_wpe0: one frame per whip step (WHIP), the strand's handle on her hand."""
    tpl_dir = SIMON / 'data/opd/weapon/wp'
    tpl = read_opd(tpl_dir / 'p_wpaa.opd')
    csr_header = read_csr(tpl_dir / tpl.textures[0].name)[0]
    col_header, _ = read_col(tpl_dir / tpl.palette)
    keys = sorted({k for steps in WHIP for _, _, k in steps if k is not None})
    strands = {k: crop(banks['PAGE1'][k]) for k in keys}
    used, remap = palette_of(list(strands.values()))
    out = PKG / 'data/opd/weapon/wp'; out.mkdir(parents=True, exist_ok=True)
    stem = f'wp{WSPRITE:02x}'
    pos, textures = write_pages([strands[k] for k in keys], remap, out, f'f_{stem}', csr_header)
    where = dict(zip(keys, pos))
    sp = clone(tpl); sp.textures = textures; sp.palette = f'c_{stem}.col'
    frame_tpl = tpl.frames[0]; sp.frames = []
    placed = []
    for a, steps in enumerate(WHIP):
        new = []
        if a >= len(sp.anims):
            sp.anims.append(clone(tpl.anims[0]))
        tsteps = tpl.anims[min(a, len(tpl.anims) - 1)].steps
        for j, (fi, delay, k) in enumerate(steps):
            f = clone(frame_tpl)
            if k is None:
                f.parts = []; f.hitboxes = []
                new.append([len(sp.frames), delay, tsteps[0][2]]); sp.frames.append(f)
                continue
            rows = strands[k]; w, h = len(rows[0]), len(rows)
            hx, hy = WHIP_HAND[fi]; ux, uy = WHIP_HANDLE[k]
            x, y = hx - ux, (-h if k in WHIP_FLOOR else hy - uy)
            pg, gx, gy = where[k]
            f.parts = [Part(x, y, pg, gx, gy, w, h, 0)]
            hits = WHIP_HITS.get(k)
            if hits == 'all':
                f.hitboxes = [(x + 4, y - 4, w - 4, h + 8)]
            elif hits == 'up':
                f.hitboxes = [(x - 4, y, w + 8, h - 6)]
            elif hits == 'front':
                f.hitboxes = [(max(x, hx), y, x + w - max(x, hx), h)]
            else:
                f.hitboxes = []
            new.append([len(sp.frames), delay, tsteps[min(j, len(tsteps) - 1)][2]]); sp.frames.append(f)
            placed.append({'anim': a, 'step': j, 'body': fi, 'strand': k, 'part': (x, y, w, h), 'hitboxes': f.hitboxes})
        sp.anims[a].steps = new
    colours = [(0, 0, 0, 0)] + [to5(pal16[v]) + (0,) for v in used]
    colours += [(0, 0, 0, 0)] * (16 - len(colours))
    write_col(out / sp.palette, col_header, [colours] * 4 + [[(0, 0, 0, 0)] * 16 for _ in range(252)])
    write_opd(out / f'p_{stem}.opd', sp)
    return placed


def weapon_table():
    t = (SIMON / f'data/item/weaponset_dlc{OLD_PKG:02d}.dat').read_bytes()
    magic, version, count, first = struct.unpack_from('>4sIII', t, 0)
    assert magic == b'WEPN' and count == 1 and first == 0x8F
    row = bytearray(t[16:16 + 150])
    assert struct.unpack_from('>I', row, 0x38)[0] == 0x200
    struct.pack_into('>I', row, 0x38, MASK)
    row[0x54:0x94] = b'\xff' * 0x40
    at = 0x54 + 4 * (CHAR_ID - 1)
    row[at:at + 4] = bytes((0xFF, WSPRITE, WSPRITE, WSPRITE))
    struct.pack_into('>II', row, 0x3C, 0, 0)
    out = PKG / f'data/item/weaponset_dlc{PACKAGE:02d}.dat'; out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(b'WEPN' + struct.pack('>III', version, 1, WEAPON_INDEX) + bytes(row) + t[16 + 150:])


def package():
    pw.require(HDI.is_file(), f'Rusty disk image not found: {HDI}')
    BUILD.mkdir(parents=True, exist_ok=True)
    clone_simon(); print('1. cloned Simon (8-bit) as character 13, package 23')
    text(); print('2. name, biography and whip text')
    banks, pal16 = frames_from_hdi()
    body, report = body_sprite(banks, pal16); print(f'3. body sprite: {len(body)} frames from the HDI')
    placed = whip_sprite(banks, pal16, body); print('4. whip sprite p_wpe0')
    weapon_table(); print(f'5. weapon {WEAPON_INDEX:#x} (item {WEAPON_ITEM:#x}), mask {MASK:#x}')
    import rusty_subweapons
    rusty_subweapons.add_to_package(PKG, PACKAGE); print('5b. her own sub-weapons (rusty_subweapons.py)')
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
    pm.run(sys.executable, TOOLS / 'xexrebase.py', SIMON / 'data/player/dllSimon.dll', out, f'{BASE:08X}',
           f'{MODULE}.dll', cwd=TOOLS)
    xexpatchword.patch(out, ID_FUNC, 0x00000000, 0x38600000 | CHAR_ID)           # li r3,13
    xexpatchword.patch(out, ID_FUNC + 4, 0x00000000, 0x4E800020)                 # blr
    for entry in VTABLE_143_144:
        xexpatchword.patch(out, entry, SIMON_ID_FUNC, ID_FUNC)
    xexpatchstr.patch(out, 'data/opd/player/simon/p_simon.opd', 'data/opd/player/rusty/p_rusty.opd')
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
    print(f'Module ready: {out} (base {BASE:08X}, ID {CHAR_ID})')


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
    simon = [struct.unpack_from('>I', data, 0x28 + (OLD_ID - 1) * 60 + 4 * s)[0] for s in range(15)]
    rusty_at = 0x28 + (CHAR_ID - 1) * 60
    rusty = [struct.unpack_from('>I', data, rusty_at + 4 * s)[0] for s in range(15)]
    if 0xC2 in simon and not any(rusty):
        struct.pack_into('>I', data, rusty_at + 4 * simon.index(0xC2), WEAPON_ITEM)
    dest = backup_file(save, 'save')
    save.write_bytes(bytes(data))
    print(f'Whip item {WEAPON_ITEM:#x} owned; Simon record {simon}; Rusty record now '
          f'{[struct.unpack_from(">I", data, rusty_at + 4 * s)[0] for s in range(15)]}; backup {dest}')


# ------------------------------------------------------------------------- preview ----
def preview():
    from hodsprite import render_frame
    from PIL import Image, ImageDraw
    body = read_opd(PKG / 'data/opd/player/rusty/p_rusty.opd')
    whip = read_opd(PKG / f'data/opd/weapon/wp/p_wp{WSPRITE:02x}.opd')
    Z = 3; cw, ch = 200, 110
    tiles = []
    for slot, anim in enumerate(body.anims):
        for j, st in enumerate(anim.steps):
            w = None
            if slot in (16, 17):
                w = (whip, whip.anims[slot - 16].steps[j][0])
            tiles.append((f'{slot}.{j}', body, st[0], w))
    cols = 10
    sheet = Image.new('RGBA', (cols * cw * Z // 2, ((len(tiles) + cols - 1) // cols) * ch * Z // 2), (38, 38, 58, 255))
    d = ImageDraw.Draw(sheet)
    for n, (label, sp, fi, w) in enumerate(tiles):
        cx, cy = (n % cols) * cw * Z // 2 + 70 * Z // 2, (n // cols) * ch * Z // 2 + 90 * Z // 2
        layers = [(sp, fi, PKG / 'data/opd/player/rusty')]
        if w: layers.append((w[0], w[1], PKG / 'data/opd/weapon/wp'))
        for s, f, base in layers:
            im = render_frame(s, f, base)
            if im is None: continue
            x0 = min(p.x for p in s.frames[f].parts); y0 = min(p.y for p in s.frames[f].parts)
            g = im.resize((im.width * Z // 2, im.height * Z // 2), Image.NEAREST)
            sheet.alpha_composite(g, (cx + x0 * Z // 2, cy + y0 * Z // 2))
            for hx, hy, hw, hh in s.frames[f].hitboxes:
                d.rectangle((cx + hx * Z // 2, cy + hy * Z // 2, cx + (hx + hw) * Z // 2, cy + (hy + hh) * Z // 2), outline=(255, 60, 60, 255))
        d.line((cx - 30, cy, cx + 30, cy), fill=(90, 90, 120, 255)); d.text((cx - 100, cy - 125), label, fill=(255, 255, 0, 255))
    out = BUILD / 'preview.png'; sheet.save(out); print('Preview:', out)


if __name__ == '__main__':
    actions = {'package': package, 'module': module, 'codegen': codegen, 'build': build,
               'install': install, 'grant': grant, 'preview': preview}
    pw.require(len(sys.argv) == 2 and sys.argv[1] in actions, __doc__)
    actions[sys.argv[1]]()
