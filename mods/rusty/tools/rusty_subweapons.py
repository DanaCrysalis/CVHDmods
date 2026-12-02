"""Rusty's own sub-weapons (user, 2026-11-27): Wing (the owl) and the Hourglass.

  Wing       sub-weapon 20  the owl leaves her hand, homes on the nearest enemy, swoops
                            through it, circles back for more passes, then flies away.
  Hourglass  sub-weapon 21  user's choice: it SPEEDS HER UP for a while instead of slowing
                            enemies (her own hourglass icon floats over her while it lasts).

Both are DLC sub-weapons made the way HoD's own are (Javelin, package 02; the 8-bit DLC's
Knife/Axe/Cross/Holy Water): a SWPN row in package 23 plus one shot module whose info block
says category 1 (sub-weapon) and ID = the row's global index. Modules are the 8-bit DLC's
R. Zombie soul rebased, as the Shanoa glyphs (shanoa_glyphs.py); behaviour is
src/rusty_wing_module.cpp and src/rusty_hourglass_module.cpp over src/shanoa_glyph_shot.h.

The haste itself is in Rusty's own module (src/rusty_haste.cpp in harmonyrecomp_dllRusty):
her two native readers of the boots speed (Simon's 836DC9A0 / 836D7C50, here +0x1C9A0 /
+0x17C50; Nathan's DssSpeedScope uses the same pair) add HASTE_BOOTS to the boots value while
the Hourglass shot keeps the process variable HARMONY_RUSTY_HASTE_<player> fresh.

Art: from the player's disk image only (PAGE1 17-20 owl flap, 25 swoop, 26-27 wings spread,
all facing right; PAGE2 8 the hourglass pickup). Aspect-corrected like her body (height x46/45,
width /1.2) but without the body's extra slimming.

Indexes: SWPN base 0-11, Javelin 12, 8-bit DLC 13-16, package 16 17-19 -> Rusty 20-23
(items 0x60F + index = 0x623-0x626).

  Bomber     sub-weapon 22  ("Mind Slasher") eight energy orbs burst out of her in a growing
                            ring; every orb has an attack box (src/rusty_bomber_module.cpp).
  Shield     sub-weapon 23  ("Shadow Dance") invincible for a while: the exe's player-hit
                            transaction 8244BF10 drops hits while HARMONY_RUSTY_SHIELD_<owner> is
                            fresh (shield_rod::Incoming, which both exe overrides call); a blue
                            star disc (PAGE2 51) glows at her feet (src/rusty_shield_module.cpp). Text: package 23 groups 13/14, entries 0/1.

  python modding/tools/rusty_subweapons.py module    rebase + patch both modules, list them for codegen
  python modding/tools/rusty_subweapons.py codegen   rexglue codegen for both (+ dllRusty's call rewrite)
  python modding/tools/rusty_subweapons.py build     build both + harmonyrecomp_dllRusty (then rebuild the exe)
  python modding/tools/rusty_subweapons.py grant     TEST: both owned, Wing on B, Hourglass on Up+B (save backed up)
  python modding/tools/rusty_subweapons.py preview   PNG of the owl and the hourglass sprites
  (rusty.py package adds the table, text, art and module copies; rusty.py install installs it all)
"""
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'hodmods.json').is_file()) / 'core' / 'tools')); import hodpaths  # noqa: E402  hod-mods tool bootstrap
import shutil
import struct
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import poison_worm as pw
import poison_worm_module as pm
import cerberus_soul as cs

ROOT = pw.ROOT
SRC = pm.SRC
BUILD = hodpaths.legacy('modding/build/rusty_subweapons')
FIRST_INDEX = 20
SUB_ITEMS = 0x60F
SUB_CATEGORY = 1                                    # shot info block category of sub-weapons
JAVELIN = SRC / 'assets/dlc/9CF520072EB8FA1F1BFFAE7F2C4CC375043CDA9658/data/item/subweaponset_dlc02.dat'
TEMPLATE_DIR = ROOT / 'assets/data/opd/skill/ram'   # HoD's own skill sprite container (ooe_glyph_art)
TEMPLATE_ID = 'ram0a'
ART_SY = 46 / 45                                    # her body's height scale (option D)
ART_SX = ART_SY / 1.2                               # aspect only (the body's extra x0.845 slimming is hers alone)
HASTE_BOOTS = 60.0                                  # added to the boots value: walk x1.6 (src/rusty_haste.cpp)

# 2026-11-29, why the Hourglass and the Shield were cast for free: the row fields below were
# CROSSED, not the game refusing to charge non-damaging sub-weapons. The SWPN row is
# +0x0E ATK min, +0x10 ATK max, **+0x14 the MP cost** - read that way HoD's own twelve rows come
# out as 4-24 MP 6, 8-64 MP 12, 4-32 MP 5 and so on, which is exactly their stats. The packer was
# putting `mp` in +0x0E and `atk[0]` in +0x14, so the Hourglass and the Shield (atk 0-0) had an MP
# cost of 0 - free - while Chappy charged 8 and Mind Slasher 14, their atk minima, instead of the
# 12 and 30 meant for them. Proved by giving the two atk 1-1 and watching them charge exactly 1
# (log 127). The attack attributes (0x02 / 0x22) and the element had nothing to do with it and are
# back as they were. Everything the native path gives comes for free now, the Astral Ring included
# - with one equipped every sub-weapon cost 0 MP in log 126.
# key, module, base, index, attack attributes (li r8; the 8-bit Knife/Axe modules use 0x22),
# All four use 0x22 since 2026-11-29: with 0x02 the game treated the Hourglass and the Shield as
# non-damaging and skipped its own MP handling for them, so they were cast for free - and when
# the modules charged the MP themselves (rusty_haste_guest.h ChargeMp) the cost ignored the
# Astral Ring and the cast animation still played with too little MP (user). 0x22 puts them back
# on the native path that Chappy and Mind Slasher use; neither makes an attack box, so their
# 0-0 ATK never reaches anything.
# sprite folder, row: element, MP, ATK min/max, icon
SUBS = [
    dict(key='wing', module='dllshotSubRustyWing', base=0x85D00000, index=20, attack=0x22, stem='rwing',
         element=0x01, mp=12, atk=(8, 40), icon=48, pickup=9,
         text={'en': ('Chappy', 'An owl swoops on\nnearby enemies.'),
               'de': ('Chappy', 'Eine Eule stößt auf\nnahe Feinde herab.'),
               'fr': ('Chappy', 'Une chouette fond sur\nles ennemis proches.'),
               'es': ('Chappy', 'Un búho se lanza sobre\nlos enemigos cercanos.'),
               'it': ('Chappy', 'Un gufo piomba sui\nnemici vicini.'),
               'ja': ('チャッピー', 'フクロウが近くの敵に\n襲いかかる。')}),
    dict(key='hourglass', module='dllshotSubRustyHour', base=0x85D80000, index=21, attack=0x02, stem='rhour',
         element=0x00, mp=50, atk=(0, 0), icon=49, pickup=8,
         text={'en': ('Hourglass', 'Quickens your steps\nfor a short time.'),
               'de': ('Sanduhr', 'Beschleunigt deine\nSchritte für kurze Zeit.'),
               'fr': ('Sablier', 'Accélère tes pas\npendant un moment.'),
               'es': ('Reloj de arena', 'Acelera tus pasos\ndurante un tiempo.'),
               'it': ('Clessidra', 'Accelera i tuoi passi\nper breve tempo.'),
               'ja': ('砂時計', 'しばらくの間\n足が速くなる。')}),
    dict(key='bomber', module='dllshotSubRustyBomb', base=0x85E00000, index=22, attack=0x22, stem='rbomb',
         element=0x01, mp=30, atk=(14, 56), icon=50, pickup=6,
         text={'en': ('Mind Slasher', 'Star discs spiral out\nfrom you, cutting all.'),
               'de': ('Mind Slasher', 'Sternscheiben kreisen\nspiralförmig aus dir.'),
               'fr': ('Mind Slasher', "Des disques étoilés\njaillissent en spirale."),
               'es': ('Mind Slasher', 'Discos estelares salen\nde ti en espiral.'),
               'it': ('Mind Slasher', 'Dischi stellati escono\nda te a spirale.'),
               'ja': ('マインドスラッシャー', '星の円盤が\n渦を描いて広がる。')}),
    dict(key='shield', module='dllshotSubRustyShld', base=0x85E80000, index=23, attack=0x02, stem='rshld',
         element=0x00, mp=70, atk=(0, 0), icon=51, pickup=7,
         text={'en': ('Shadow Dance', 'Your shadows dance with\nyou; nothing can hurt you.'),
               'de': ('Shadow Dance', 'Deine Schatten tanzen\nmit; nichts verletzt dich.'),
               'fr': ('Shadow Dance', 'Tes ombres dansent avec\ntoi : rien ne te blesse.'),
               'es': ('Shadow Dance', 'Tus sombras danzan\ncontigo: nada te hiere.'),
               'it': ('Shadow Dance', 'Le tue ombre danzano\ncon te: nulla ti ferisce.'),
               'ja': ('シャドウダンス', '分身と舞い\nしばらく無敵になる。')}),
]
LANGS = ('de', 'en', 'es', 'fr', 'it', 'ja')
NAME_GROUP, DESC_GROUP = 13, 14

# Menu icons (SWPN +0x1A = a cell of the 'sub' icon sheet: 0 Knife, 1 Axe, 2 Holy Water, 3 Cross,
# 28 Javelin, 80 Nathan's card, 81 the familiar card). The game uses the four sheets
# (data/item/icon/iconNN_item/_sub/_armor/_weapon.dds) of the HIGHEST-numbered DLC package that has
# them (nathan_card_icons.py, 82595678), so package 23 carries copies of the sheets in force without
# it (today the familiars' package 21, which keep Nathan's card) plus her four icons. Each icon is
# her own pickup (PAGE2 6 flame = Bomber, 7 star = Shield, 8 hourglass, 9 wing): the 20-px middle of
# the 32x16 crest, nearest-neighbour to 16x15 (whole crests are unreadable at 16 px).
ICON_SHEETS = ('item', 'sub', 'armor', 'weapon')
ICON_CROP = (6, 26)
ICON_SIZE = (16, 15)

# Owl frames (PAGE1, facing right) and animations: 0 flap, 1 swoop, 2 wings spread (no box), 3 blank.
OWL_FLAP, OWL_SWOOP, OWL_SPREAD = (17, 18, 19, 20), 25, (26, 27)
HOURGLASS_ICON = ('PAGE2', 8)
# Bomber ("Mind Slasher", from the user's video capture, 2026-11-28): eight discs round her,
# alternating her blue star disc (PAGE2 51) and its silhouette in flat white (the PC-98 game draws
# the disc's mask in one colour). They start stacked on her (the opening swirl) and spiral outward,
# turning clockwise, until well off screen; the ring stays centred on her and moves with her.
# The disc is drawn round (the capture shows circles; the raw 64x32 is a PC-98 half-height disc).
BOMB_DISC = 51
BOMB_DISC_D = 40                                    # disc diameter (px): ~0.85 of her height, as in the capture
BOMB_ORBS = 8
BOMB_STEP_TICKS, BOMB_STEPS = 2, 64                 # 64 ring positions, 2 ticks each (~2.1 s)
BOMB_R0, BOMB_DR = 0.0, 6.0                         # radius at the first step, growth per step (px): 378 px at the end
BOMB_SPIN = 0.05                                    # clockwise turn per step (radians)
BOMB_BOX = 28                                       # square attack box inside each disc
# Shield ("Shadow Dance", from the user's capture, 2026-11-28): flat blue afterimages of her trailing
# her moves. The sprite rshld is her own body sprite (same frames and animations, her textures)
# with flat palettes: 0 light blue (the near image), 1 dark blue (the far one); the module plays
# whichever animation she played a few ticks earlier, where she was then (src/rusty_shield_module.cpp).
SHIELD_COLOURS = ((18, 21, 30), (9, 12, 25))           # 5-bit RGB, read off the capture
SHIELD_SLOTS = 60                                      # her animation slots: 49 Julius's + twirl +
                                                       # pose + the 9 hasted whip copies
                                                       # (rusty.py FAST_SLOT); the blank one follows


def sprite_path(s): return f"data/skill/{s['stem']}/p_{s['stem']}.opd"
def guest(s): return f"dll/shot/{s['module'].lower()}.dll"
def item_of(s): return SUB_ITEMS + s['index']


def codegen_copy(s):
    import rusty
    return SRC / f"assets/dlc/{rusty.CONTENT_ID}/dll/shot/{s['module']}.dll"


# ----------------------------------------------------------------------------- module -----
def module():
    import xexpatchstr, xexpatchword
    BUILD.mkdir(parents=True, exist_ok=True)
    text = pm.MANIFEST.read_text(encoding='utf-8')
    entries = []
    for s in SUBS:
        out = BUILD / f"{s['module']}.dll"
        pm.run(sys.executable, TOOLS / 'xexrebase.py', cs.TEMPLATE_DLL, out, f"{s['base']:08X}", f"{s['module']}.dll", cwd=TOOLS)
        pw.require(len(sprite_path(s)) <= len(cs.TEMPLATE_STRING), 'sprite path too long')
        xexpatchstr.patch(out, cs.TEMPLATE_STRING, sprite_path(s))
        xexpatchstr.patch(out, *pm.FC_COMMON)
        at = lambda a: a - cs.TEMPLATE_BASE + s['base']
        xexpatchword.patch(out, at(cs.INFO_CATEGORY), 0x39400000, 0x39400000 | SUB_CATEGORY)
        xexpatchword.patch(out, at(cs.INFO_ID), 0x39600000 | cs.TEMPLATE_SOUL_INDEX, 0x39600000 | s['index'])
        xexpatchword.patch(out, at(cs.INFO_ATTACK), 0x39000042, 0x39000000 | s['attack'])
        copy = codegen_copy(s)
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(out, copy)
        if f'guest_path = "{guest(s)}"' not in text:
            entries.append(f'\n[[modules]]\nguest_path = "{guest(s)}"\n'
                           f'file_path = "{copy.relative_to(SRC).as_posix()}"\n'
                           f'out_directory_path = "generated/{s["module"].lower()}"\n')
        print(f"  {s['module']}: base {s['base']:08X}, category {SUB_CATEGORY}, ID {s['index']}, sprite {sprite_path(s)}")
    if entries:
        pm.backup_shared()
        pm.MANIFEST.write_text(text.rstrip('\n') + '\n' + ''.join(entries), encoding='utf-8')
        print(f'Listed {len(entries)} modules in {pm.MANIFEST.name}')


def codegen():
    for s in SUBS:
        if (SRC / f"generated/{s['module'].lower()}/sources.cmake").is_file() and '--all' not in sys.argv:
            print(f"{s['module']}: already generated (codegen --all redoes it)")
            continue
        pm.backup_shared()
        before = pm.TARGETS.read_text(encoding='utf-8')
        before_registry = pm.REGISTRY.read_text(encoding='utf-8')
        pm.run(ROOT / '.setup/package/sdk/bin/rexglue.exe', 'codegen', pm.MANIFEST, '--target', s['module'])
        merged = pm.merge_targets(before, pm.TARGETS.read_text(encoding='utf-8'))
        pm.TARGETS.write_text(merged, encoding='utf-8')
        registry = pm.merge_registry(before_registry, pm.REGISTRY.read_text(encoding='utf-8'))
        pm.REGISTRY.write_text(registry, encoding='utf-8')
        gen = SRC / f"generated/{s['module'].lower()}"
        update = f"{s['base'] + 0x11D38:08X}"
        found = any(update in p.read_text(errors='ignore').upper() for p in gen.glob('*.cpp'))
        print(f"{s['module']}: {merged.count('add_library(')} targets, {len(pm.registry_entries(registry))} modules; "
              f"update {update} {'present' if found else 'NOT FOUND'}")
        pw.require(found, 'codegen did not produce the update function')


def build():
    for s in SUBS:
        pm.build_target(f"harmonyrecomp_{s['module']}")
    pm.build_target('harmonyrecomp_dllRusty')                    # src/rusty_haste.cpp


# ------------------------------------------------------------------------------ data -----
def table_bytes():
    t = JAVELIN.read_bytes()
    magic, version, count, first = struct.unpack_from('>4sIII', t, 0)
    assert magic == b'SWPN' and count == 1 and first == 12
    tpl = t[16:16 + 70]
    import rusty
    rows = b''
    for k, s in enumerate(SUBS):
        assert s['index'] == FIRST_INDEX + k
        r = bytearray(tpl)
        struct.pack_into('>I', r, 0x08, s['element'])
        # +0x0E ATK min, +0x10 ATK max, +0x14 the MP cost (2026-11-29; these were crossed, which
        # is the whole reason the Hourglass and the Shield were free - see the note at SUBS).
        struct.pack_into('>H', r, 0x0E, s['atk'][0])
        struct.pack_into('>H', r, 0x10, s['atk'][1])
        struct.pack_into('>H', r, 0x14, s['mp'])
        struct.pack_into('>H', r, 0x1A, s['icon'])
        struct.pack_into('>I', r, 0x22, rusty.MASK)
        struct.pack_into('>II', r, 0x26, k, k)                   # name / description: groups 13 / 14
        rows += bytes(r)
    return b'SWPN' + struct.pack('>III', version, len(SUBS), FIRST_INDEX) + rows + t[16 + 70:]


def add_text(pkg, package):
    from txrc import decode, encode
    for lang in LANGS:
        f = pkg / f'data/text/textres{package:02d}_{lang}.txrc'
        doc = decode(f.read_bytes())
        g = doc['sections'][0]
        while len(g) <= DESC_GROUP: g.append([])          # Julius's text has fewer groups than Simon's
        g[NAME_GROUP][:] = [s['text'][lang][0] for s in SUBS]
        g[DESC_GROUP][:] = [s['text'][lang][1] for s in SUBS]
        f.write_bytes(encode(doc))


def art_rows():
    """{'owl': {frame: rows}, 'icon': rows} as source colour indices (None = clear), and the palette."""
    import rusty
    rx = rusty.extractor()
    files = rx.read_hdi_files(str(rusty.HDI))
    rgb = rx.unlz(files['BG1.RGB'])
    pal16 = [tuple(rgb[i * 3:i * 3 + 3]) for i in range(16)]
    p1 = rx.decode_bank(rx.unlz(files['PAGE1.TBL']), rx.unlz(files['PAGE1.DAT']))
    p2 = rx.decode_bank(rx.unlz(files['PAGE2.TBL']), rx.unlz(files['PAGE2.DAT']))
    # Uncropped: PC-98 frames share a bottom-centre anchor, so the body does not bob between flaps.
    owl = {k: rx.resample(p1[k][1], ART_SX, ART_SY) for k in OWL_FLAP + (OWL_SWOOP,) + OWL_SPREAD}
    p2s = lambda k: rusty.crop(rx.resample(p2[k][1], ART_SX, ART_SY))
    icon = p2s(HOURGLASS_ICON[1])
    raw = p2[BOMB_DISC][1]
    star = rusty.crop(rx.resample(raw, BOMB_DISC_D / len(raw[0]), BOMB_DISC_D / len(raw)))
    used = {v for r in star for v in r if v is not None}
    white = max(used, key=lambda v: sum(pal16[v]))
    bomb = [star, [[None if v is None else white for v in r] for r in star]]
    return owl, icon, bomb, None, pal16


def write_sprite(out_dir, stem, images, anims, boxes, pal16, origin=None, frames=None):
    """images: list of rows; anims: [[(frame, ticks), ...]], boxes: {frame: [(x, y, w, h)]} from the
    origin. By default frame k is image k drawn with its origin at origin(rows) (default: the image
    centre); frames = [([(image, x, y), ...], [boxes]), ...] places several images per frame
    (x, y = the image's top-left from the origin). A blank frame and animation are appended."""
    import hodsprite as hs
    import rusty
    tpl = hs.read_opd(TEMPLATE_DIR / f'p_{TEMPLATE_ID}.opd')
    csr_header, _, _, _, extra = hs.read_csr(TEMPLATE_DIR / f'f_{TEMPLATE_ID}.csr')
    col_header, _ = hs.read_col(TEMPLATE_DIR / f'c_{TEMPLATE_ID}.col')
    used, remap = rusty.palette_of(images)
    pos, npages = rusty.pack([(len(r[0]), len(r)) for r in images])
    pages = [[0] * 16384 for _ in range(npages)]
    for rows, (pg, gx, gy) in zip(images, pos):
        for y, r in enumerate(rows):
            for x, v in enumerate(r):
                if v is not None:
                    pages[pg][(gy + y) * 128 + gx + x] = remap[v]
    out_dir.mkdir(parents=True, exist_ok=True)
    sp = hs.clone(tpl)
    sp.palette = f'c_{stem}.col'
    sp.textures = []
    for i, px in enumerate(pages):
        name = f'f_{stem}{i:02d}.csr' if npages > 1 else f'f_{stem}.csr'
        hs.write_csr(out_dir / name, csr_header, 128, 128, px, extra)
        sp.textures.append(hs.Texture(name=name, w=128, h=128, flag=tpl.textures[0].flag))
    head = tpl.frames[0].head
    tail = tpl.frames[0].parts[0].tail
    sp.frames = []
    if frames is None:
        frames = []
        for k, rows in enumerate(images):
            ox, oy = origin(rows) if origin else (len(rows[0]) // 2, len(rows) // 2)
            frames.append(([(k, -ox, -oy)], list(boxes.get(k, []))))
    for placed, hit in frames:
        parts = []
        for k, x, y in placed:
            rows = images[k]; pg, gx, gy = pos[k]
            parts.append(hs.Part(round(x), round(y), pg, gx, gy, len(rows[0]), len(rows), 0, tail))
        sp.frames.append(hs.Frame(head=head, hitboxes=[tuple(round(v) for v in b) for b in hit], parts=parts))
    blank = len(sp.frames)
    sp.frames.append(hs.Frame(head=head, hitboxes=[], parts=[]))
    atpl = tpl.anims[0]
    stail = atpl.steps[0][2]
    sp.anims = [hs.Anim(head=atpl.head, steps=[[f, t, stail] for f, t in a]) for a in anims]
    sp.anims.append(hs.Anim(head=atpl.head, steps=[[blank, 60, stail]]))
    colours = [(0, 0, 0, 0)] + [rusty.to5(pal16[v]) + (0,) for v in used]
    colours += [(0, 0, 0, 0)] * (16 - len(colours))
    hs.write_col(out_dir / sp.palette, col_header, [colours] * 8 + [[(0, 0, 0, 0)] * 16 for _ in range(248)])
    hs.write_opd(out_dir / f'p_{stem}.opd', sp)
    back = hs.read_opd(out_dir / f'p_{stem}.opd')
    assert len(back.frames) == blank + 1 and len(back.anims) == len(anims) + 1
    return len(anims)                                            # the blank animation's index


OWL_ORIGIN_UP = 11                                   # origin this far above the frame bottom (the owl's middle)


def owl_origin(rows): return len(rows[0]) // 2, len(rows) - OWL_ORIGIN_UP


def body_box(rows, inset=0.2):
    """The opaque area shrunk by `inset` on each side, from the owl origin."""
    ox, oy = owl_origin(rows)
    ys = [y for y, r in enumerate(rows) if any(v is not None for v in r)]
    xs = [x for r in rows for x, v in enumerate(r) if v is not None]
    x0, x1, y0, y1 = min(xs), max(xs) + 1, ys[0], ys[-1] + 1
    dx, dy = round((x1 - x0) * inset), round((y1 - y0) * inset)
    return (x0 + dx - ox, y0 + dy - oy, x1 - x0 - 2 * dx, y1 - y0 - 2 * dy)


def shadow_sprite(out_dir, stem):
    """Her body sprite (rusty.py body_sprite, already in the package) as flat-blue silhouettes."""
    import hodsprite as hs
    import rusty
    body_dir = rusty.PKG / 'data/opd/player/rusty'
    body = hs.read_opd(body_dir / 'p_rusty.opd')
    assert len(body.anims) == SHIELD_SLOTS, len(body.anims)
    tpl = hs.read_opd(TEMPLATE_DIR / f'p_{TEMPLATE_ID}.opd')
    col_header, _ = hs.read_col(TEMPLATE_DIR / f'c_{TEMPLATE_ID}.col')
    out_dir.mkdir(parents=True, exist_ok=True)
    sp = hs.clone(tpl)
    sp.palette = f'c_{stem}.col'
    sp.textures = []
    for i, tex in enumerate(body.textures):
        name = f'f_{stem}{i:02d}.csr'
        shutil.copyfile(body_dir / tex.name, out_dir / name)
        sp.textures.append(hs.Texture(name=name, w=tex.w, h=tex.h, flag=tex.flag))
    sp.frames = []
    for f in body.frames:
        parts = [hs.Part(p.x, p.y, p.page, p.gx, p.gy, p.w, p.h, p.flags & ~0xFF00, p.tail) for p in f.parts]
        sp.frames.append(hs.Frame(head=f.head, hitboxes=[], parts=parts))
    blank = len(sp.frames)
    sp.frames.append(hs.Frame(head=tpl.frames[0].head, hitboxes=[], parts=[]))
    sp.anims = [hs.Anim(head=a.head, steps=[list(s) for s in a.steps]) for a in body.anims]
    stail = tpl.anims[0].steps[0][2]
    sp.anims.append(hs.Anim(head=tpl.anims[0].head, steps=[[blank, 60, stail]]))
    flat = [[(0, 0, 0, 0)] + [c + (0,)] * 15 for c in SHIELD_COLOURS]
    hs.write_col(out_dir / sp.palette, col_header, flat + [flat[0]] * 6 + [[(0, 0, 0, 0)] * 16 for _ in range(248)])
    hs.write_opd(out_dir / f'p_{stem}.opd', sp)
    back = hs.read_opd(out_dir / f'p_{stem}.opd')
    assert len(back.anims) == SHIELD_SLOTS + 1
    return SHIELD_SLOTS


def bomb_frames(bomb):
    """The Mind Slasher ring at every step: BOMB_ORBS discs, star and white alternating, at radius
    BOMB_R0 + BOMB_DR * n, turned BOMB_SPIN * n clockwise; a square box on each disc."""
    import math
    frames = []
    for n in range(BOMB_STEPS):
        r, turn = BOMB_R0 + BOMB_DR * n, BOMB_SPIN * n
        placed, hit = [], []
        for k in range(BOMB_ORBS):
            img = k % 2
            rows = bomb[img]; w, h = len(rows[0]), len(rows)
            a = turn + 2 * math.pi * k / BOMB_ORBS
            cx, cy = r * math.cos(a), r * math.sin(a)
            placed.append((img, cx - w / 2, cy - h / 2))
            hit.append((cx - BOMB_BOX / 2, cy - BOMB_BOX / 2, BOMB_BOX, BOMB_BOX))
        frames.append((placed, hit))
    return frames


def bomb_steps():
    # The last ring is held long past the shot's end, so the animation never wraps back to the
    # first frame (the discs stacked on her) before the shot is gone (user: flicker at the end).
    steps = [(n, BOMB_STEP_TICKS) for n in range(BOMB_STEPS)]
    steps[-1] = (BOMB_STEPS - 1, 120)
    return steps


def bomb_ticks(): return BOMB_STEPS * BOMB_STEP_TICKS          # the shot's life; the last step is held longer


def add_to_package(pkg, package):
    owl, icon, bomb, disc, pal16 = art_rows()
    order = list(OWL_FLAP) + [OWL_SWOOP] + list(OWL_SPREAD)
    images = [owl[k] for k in order]
    at = {k: i for i, k in enumerate(order)}
    boxes = {at[k]: [body_box(owl[k])] for k in OWL_FLAP + (OWL_SWOOP,)}       # talons and body; spread: none
    anims = [[(at[k], 4) for k in OWL_FLAP], [(at[OWL_SWOOP], 60)], [(at[k], 6) for k in OWL_SPREAD]]
    blank_owl = write_sprite(pkg / 'data/skill/rwing', 'rwing', images, anims, boxes, pal16, owl_origin)
    blank_icon = write_sprite(pkg / 'data/skill/rhour', 'rhour', [icon], [[(0, 60)]], {}, pal16)
    blank_bomb = write_sprite(pkg / 'data/skill/rbomb', 'rbomb', bomb,
                              [bomb_steps()], {}, pal16, frames=bomb_frames(bomb))
    blank_shadow = shadow_sprite(pkg / 'data/skill/rshld', 'rshld')
    assert (blank_owl, blank_icon, blank_bomb, blank_shadow) == (3, 1, 1, SHIELD_SLOTS), 'src/rusty_*_module.cpp expect these blank animations'
    out = pkg / f'data/item/subweaponset_dlc{package:02d}.dat'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(table_bytes())
    add_text(pkg, package)
    add_icons(pkg, package)
    shot = pkg / 'dll/shot'
    shot.mkdir(parents=True, exist_ok=True)
    have = 0
    for s in SUBS:
        dll = BUILD / f"{s['module']}.dll"
        if dll.is_file():
            shutil.copyfile(dll, shot / dll.name); have += 1
    print(f'   sub-weapons: Wing 20 / Hourglass 21 / Bomber 22 / Shield 23 table, text, art, {have}/{len(SUBS)} modules')
    pw.require(have == len(SUBS), 'sub-weapon modules missing: run rusty_subweapons.py module')


def icon_images():
    """{key: 16x15 RGBA} from her pickups."""
    import rusty
    from PIL import Image
    rx = rusty.extractor()
    files = rx.read_hdi_files(str(rusty.HDI))
    rgb = rx.unlz(files['BG1.RGB'])
    pal = [tuple(c * 17 for c in rgb[i * 3:i * 3 + 3]) for i in range(16)]
    p2 = rx.decode_bank(rx.unlz(files['PAGE2.TBL']), rx.unlz(files['PAGE2.DAT']))
    out = {}
    for s in SUBS:
        rows = p2[s['pickup']][1]
        im = Image.new('RGBA', (len(rows[0]), len(rows)), (0, 0, 0, 0))
        for y, r in enumerate(rows):
            for x, v in enumerate(r):
                if v is not None:
                    im.putpixel((x, y), pal[v] + (255,))
        out[s['key']] = im.crop((ICON_CROP[0], 0, ICON_CROP[1], im.height)).resize(ICON_SIZE, Image.NEAREST)
    return out


def sheets_in_force(package):
    """(package, {sheet: bytes}) of the icon sheets the game uses without `package`: the highest
    installed DLC package that ships all four, else the base sheets."""
    import re
    import hod_musicpack as mp
    best = None
    for f in sorted((pw.TEST / 'dlc').iterdir()):
        if not f.is_file() or f.stat().st_size > 64 << 20:
            continue
        try:
            files = mp.read_stfs(f, verify=False)
        except Exception:
            continue
        for name in files:
            m = re.fullmatch(r'data/item/icon/icon(\d\d)_sub\.dds', name)
            if not m or int(m[1]) == package:
                continue
            want = {s: f'data/item/icon/icon{m[1]}_{s}.dds' for s in ICON_SHEETS}
            if all(w in files for w in want.values()) and (not best or int(m[1]) > best[0]):
                best = (int(m[1]), {s: files[w] for s, w in want.items()})
    if best:
        return best
    base = ROOT / 'assets/data/gimmick/icon'
    return 0, {s: (base / f'icon00_{s}.dds').read_bytes() for s in ICON_SHEETS}


def add_icons(pkg, package):
    import nathan_card_icons as cards
    source, sheets = sheets_in_force(package)
    icons = icon_images()
    out = pkg / 'data/item/icon'
    out.mkdir(parents=True, exist_ok=True)
    for name, raw in sheets.items():
        data = bytearray(raw)
        width = struct.unpack_from('<I', data, 16)[0]
        if name == 'sub':
            for s in SUBS:
                pw.require(cards.cell_is_empty(data, width, s['icon']) or source == package,
                           f"sub sheet cell {s['icon']} is taken in package {source}")
                cards.put_icon(data, width, s['icon'], icons[s['key']])
        (out / f'icon{package:02d}_{name}.dds').write_bytes(bytes(data))
    print(f'   icons: sheets from package {source:02d} + her pickups in sub cells '
          f"{', '.join(str(s['icon']) for s in SUBS)}")
    return source


def host_modules():
    return [pm.BUILD_DIR / f"harmonyrecomp_{s['module']}.dll" for s in SUBS]


# ------------------------------------------------------------------------------ test -----
START_COUNT = 2


def grant():
    import datetime, rusty
    import hod_musicpack as mp
    pw.require(not mp.game_running(), 'Close HarmonyRecomp before editing the save')
    save = rusty.save_path(); old = save.read_bytes(); data = bytearray(old)
    pw.require(len(old) == cs.SAVE_SIZE, f'unexpected save size {len(old)}')
    for s in SUBS:
        a = cs.INVENTORY + item_of(s)
        data[a] = (START_COUNT << 4) | (data[a] & 15) | 3            # she starts with two of each (user)
    rec = 0x28 + (rusty.CHAR_ID - 1) * 60
    for slot, s in zip((8, 9, 10, 11), SUBS):                    # B, Up+B, Right+B, Down+B
        struct.pack_into('>I', data, rec + 4 * slot, item_of(s))
    dest = rusty.backup_file(save, 'save')
    save.write_bytes(bytes(data))
    print(f"{START_COUNT} each owned, equipped Wing / Hourglass / Bomber / Shield on B / Up+B / Right+B / Down+B; "
          f"Rusty record {[hex(struct.unpack_from('>I', data, rec + 4 * k)[0]) for k in range(15)]}; backup {dest}")


def preview():
    import rusty
    from hodsprite import read_opd, render_frame
    from PIL import Image, ImageDraw
    tiles = []
    for stem in ('rwing', 'rhour', 'rbomb', 'rshld'):
        d = rusty.PKG / f'data/skill/{stem}'
        sp = read_opd(d / f'p_{stem}.opd')
        for i in range(len(sp.frames) - 1):
            tiles.append((sp, i, d))
    Z = 2; cw = 270
    sheet = Image.new('RGBA', (len(tiles) * cw * Z, cw * Z), (38, 38, 58, 255))
    dr = ImageDraw.Draw(sheet)
    for n, (sp, i, d) in enumerate(tiles):
        im = render_frame(sp, i, d)
        f = sp.frames[i]
        cx, cy = n * cw * Z + cw * Z // 2, cw * Z // 2
        x0 = min(p.x for p in f.parts); y0 = min(p.y for p in f.parts)
        sheet.alpha_composite(im.resize((im.width * Z, im.height * Z), Image.NEAREST), (cx + x0 * Z, cy + y0 * Z))
        for hx, hy, hw, hh in f.hitboxes:
            dr.rectangle((cx + hx * Z, cy + hy * Z, cx + (hx + hw) * Z, cy + (hy + hh) * Z), outline=(255, 60, 60, 255))
    out = rusty.BUILD / 'subweapons_preview.png'
    sheet.save(out); print('Preview:', out)


if __name__ == '__main__':
    actions = {'module': module, 'codegen': codegen, 'build': build, 'grant': grant, 'preview': preview}
    pw.require(len(sys.argv) >= 2 and sys.argv[1] in actions, __doc__)
    actions[sys.argv[1]]()
