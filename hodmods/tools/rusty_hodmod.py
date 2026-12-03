"""Builds Rusty as a .hodmod (version 1) for HoD Tools 0.7.0 or later: Rustea Sprincul, C-Lab's Rusty (PC-98), on
the tools' Julius character host (host:julius, DLC 11). Nothing of the game or of Rusty is carried: her body art, her
sub-weapon art and her sounds are made on the player's PC by the Mod Loader from their own Rusty hard-disk image
(rom-sprite / rom-sound, pc98-hdi source), and her whip, moves and hit boxes are Julius's own (the host keeps his
code native). Her four sub-weapons are item slots run by a Lua script (rusty_v1/rusty.lua).

    python -I rusty_hodmod.py         write hodmods/rusty/ and pack hodmods/out/rusty.hodmod

The native CVHDmods Rusty (mods/rusty, a compiled module of her own) is where every number here comes from: her frame
picks per Julius body slot (rusty.py SLOTS), her text, her sub-weapon rows and art (rusty_subweapons.py) and her sound
picks (config/rusty_audio.json). What v1 does not have, against the native build:
  * Julius's whip art (p_wpa9): the host's whip art is a fixed path in his module and a weapon row only changes ids;
  * her dive-kick attack box: rom-sprite gives a frame one box (her hurt box), so the kick hits with Julius's code
    only where his own boxes would;
  * the arm-turned diagonal lashes, the hanging frame's hand origin, the shake of slot 42 (plain frames instead);
  * her four sub-weapon icons (they show Javelin's) and her menu portraits (no character-menu-art: it takes a carried
    PNG, and the mod carries no art);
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
VERSION = 1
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

SLIDE, KIME = "slide", 3000           # pseudo frames: 77 turned 24 degrees (a low slide); 3000 + k = KIME frame k
WALK = [(40, 4), (41, 4), (42, 4), (43, 6), (44, 4), (45, 4), (46, 4), (39, 6)]
STD = [64, 64, 64, 65, 65, 65, 66, 66, 66, 66, 66, 66]
CROUCH = [60] * 6 + [61] * 6
JUMP = [67, 67, 67, 68, 68, 68, 69, 69, 69, 69, 69, 69]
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
    34: UP_STD, 35: STD, 36: JUMP_UP, 37: JUMP, 38: JUMP, 39: JUMP,
    40: [81], 41: [39], 42: [39],
    43: [76], 44: [76], 45: [76],
    46: [78], 47: [79], 48: [81],
    49: ("own", [(KIME + k, 5) for k in range(16)] + [(KIME + 16, 70)]),     # her level-clear twirl (not played yet)
    50: ("own", [(KIME, 60)]),                                                  # her pose
}
BODY_PAGES = 9                        # f_rusty.csr, f_rusty_1.csr ... (what hodtools 0.7.0 packs from her disk)
SCALE_BODY = {"mode": "factor", "x": 0.72, "y": 46 / 45}        # rusty.py option D (= match shanoa, slim 0.845)
SCALE_ART = {"mode": "factor", "x": 46 / 45 / 1.2, "y": 46 / 45}   # rusty_subweapons.py: aspect only
JULIUS = "dlc:11/data/opd/player/julius/"


def steps_for(spec, ticks):
    if isinstance(spec, tuple):
        return list(spec[1])
    n = len(ticks)
    return [(spec[min(len(spec) - 1, j * len(spec) // n)], ticks[j]) for j in range(n)]


def body_sprite():
    used = []
    for spec in SLOTS.values():
        for f, _ in steps_for(spec, [1]) if isinstance(spec, tuple) else [(f, 0) for f in spec]:
            if f not in used:
                used.append(f)
    order = sorted(f for f in used if isinstance(f, int) and f < KIME) + [SLIDE] + \
        sorted(f for f in used if isinstance(f, int) and f >= KIME)
    frames = []
    for f in order:
        if f == SLIDE:
            frames.append({"src": "p0", "frame": 77, "ops": [["rotate", 24]]})
        elif f >= KIME:
            frames.append({"src": "kime", "frame": f - KIME})
        else:
            frames.append({"src": "p0", "frame": f})
    at = {f: i for i, f in enumerate(order)}
    anim_set = {}
    for slot, spec in SLOTS.items():
        ticks = JULIUS_TICKS[slot] if slot < len(JULIUS_TICKS) else [60]
        anim_set[str(slot)] = [[at[f], t] for f, t in steps_for(spec, ticks)]
    return {"opd": "p_rusty.opd", "pages": "f_rusty", "col": "c_rusty.col", "to": "package:data/opd/player/chost/",
            "pack": "rows", "frames": frames, "palettes": [{"src": "p0"}],
            "template": {"opd": JULIUS + "p_juli.opd", "csr": JULIUS + "f_juli00.csr", "col": JULIUS + "c_juli.col"},
            "boxes": {"inset": [6, 4], "min": 8},
            "anims": {"count": max(SLOTS) + 1, "default": [[0, 8]], "set": anim_set, "head": "own", "tail": 0}}


# ---- her sub-weapon art: PAGE2 (star, hourglass, small burst) and PAGE1 (Chappy the owl) ----------------------------
ART_FRAMES = [("star", "p2", 51), ("hourglass", "p2", 8)] + [("burst", "p2", k) for k in (40, 41, 42, 43)] + \
    [("owl_flap", "p1", k) for k in (17, 18, 19, 20)] + [("owl_swoop", "p1", k) for k in (25, 26, 27)]


def art_sprite():
    return {"opd": "p_rsw.opd", "pages": "f_rsw", "col": "c_rsw00.col", "to": "package:data/rusty/", "pack": "rows",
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


def sprite_recipe():
    src = {"p0": {"format": "pc98-tbl", "tbl": "PAGE0.TBL", "rgb": "BG1.RGB", "black": 1, "origin": "game",
                  "exe": "JO.EXE", "scale": SCALE_BODY},
           "kime": {"format": "pc98-tbl", "tbl": "KIME.TBL", "rgb": "BG1.RGB", "black": 1, "scale": SCALE_BODY},
           "p1": {"format": "pc98-tbl", "tbl": "PAGE1.TBL", "rgb": "BG1.RGB", "black": 13, "origin": "center",
                  "scale": SCALE_ART},
           "p2": {"format": "pc98-tbl", "tbl": "PAGE2.TBL", "rgb": "BG1.RGB", "black": 13, "origin": "center",
                  "scale": SCALE_ART}}
    return {"rom": "PC98-RUSTY", "sources": src, "sprites": [body_sprite(), art_sprite()]}


# ---- her sounds (config/rusty_audio.json: GAMES 0 Bomber, 1 Shield, 2 Hourglass, 3 death; CLEAR 0 "Yatta!") --------
CUES = [("RUSTY_MIND_SLASHER", "GAMES.PPS", 0), ("RUSTY_SHADOW", "GAMES.PPS", 1), ("RUSTY_HOURGLASS", "GAMES.PPS", 2),
        ("RUSTY_DEATH", "GAMES.PPS", 3), ("RUSTY_YATTA", "CLEAR.PPS", 0)]


def sound_recipe():
    sounds = {c.lower(): {"format": "pc98-pps", "pps": pps, "index": i, "seconds": 4} for c, pps, i in CUES}
    return {"rom": "PC98-RUSTY", "rate": 22050, "channels": 1, "trim": True, "fade": True, "sounds": sounds,
            "banks": [{"name": "VX_CH", "to": "package:data/sound/", "twin": {"name": "VXJ_CH", "cues": "same"},
                       "category": 7, "volume": 90, "peak": 29000,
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
    ("shadow-dance", 23, 0x00, 70, (0, 0), {
        "en": ("Shadow Dance", "Your shadows dance with\nyou; nothing can hurt you."),
        "de": ("Shadow Dance", "Deine Schatten tanzen\nmit; nichts verletzt dich."),
        "fr": ("Shadow Dance", "Tes ombres dansent avec\ntoi : rien ne te blesse."),
        "es": ("Shadow Dance", "Tus sombras danzan\ncontigo: nada te hiere."),
        "it": ("Shadow Dance", "Le tue ombre danzano\ncon te: nulla ti ferisce."),
        "ja": ("シャドウダンス", "分身と舞い\nしばらく無敵になる。")}),
]
# The sub-weapon mask (+0x22): item_slots refuses a character reference in a sub-weapon row (HoD Tools 0.7.0:
# "a number"), so her rows open to every new-character seat, 12-15 (bits 11-14), wherever the loader seats her.
NEW_SEATS_MASK = sum(1 << (seat - 1) for seat in (12, 13, 14, 15))
JAVELIN = ("dlc:02/data/item/subweaponset_dlc02.dat", "d9e27fc7511818d8a4c92ff5eaba899b20338450cab8ac5a8552aeb067dc8020")


def item_slots():
    out = []
    for key, index, element, mp, (lo, hi), text in SUBS:
        out.append({"uuid": ITEM_UUID[key], "id": key, "kind": "subweapon", "tested_index": index,
                    "from": JAVELIN[0], "from_sha256": JAVELIN[1], "row": 0,
                    "set": [[0x08, "u32", element], [0x0E, "u16", lo], [0x10, "u16", hi], [0x14, "u16", mp],
                            [0x22, "u32", NEW_SEATS_MASK]],
                    "text": {lang: list(text[lang]) for lang in LANGS}})
    return out


def item_ref(key):
    """The item's id at its tested index (0x60F + 20-23): a def-clone takes numbers only (HoD Tools 0.7.0), and the
    loader gives an item its tested index whenever it is free."""
    return 0x60F + next(index for k, index, *_ in SUBS if k == key)


def package():
    pkg_byte = BUILT_PACKAGE * 4 << 24
    fields = {"weapon": WEAPON_INDEX + 0x33,
              # (her text in groups 6 / 7 / 8, as the native build found: +0x08 the select name, +0x0C the bio,
              # +0x10 the short name; groups 0 / 1 are the whip's)
              "name_text": pkg_byte | 6 << 16, "title_text": pkg_byte | 7 << 16, "bio_text": pkg_byte | 8 << 16,
              "item_0": item_ref("chappy"),
              # the whip's ATK grows with her four sub-weapons' mastery (the vampire hunters' collection list)
              "collection_count": 4,
              "collection_0": item_ref("chappy"), "collection_1": item_ref("hourglass"),
              "collection_2": item_ref("mind-slasher"), "collection_3": item_ref("shadow-dance"),
              "collection_4": 0, "collection_5": 0}
    make = {DEF: {"kind": "def-clone", "params": {"from": {"host": "julius"}, "seat": SEAT, "fields": fields,
                                                  "text_ids": [8, 12, 16]}},
            "data/item/weaponset_dlc%02d.dat" % BUILT_PACKAGE: {
                "kind": "table-row", "params": {"from": {"host": "julius"}, "seat": SEAT, "first": WEAPON_INDEX}}}
    for lang in LANGS:
        make["data/text/textres%02d_%s.txrc" % (BUILT_PACKAGE, lang)] = {"kind": "text-bank", "params": {
            "lang": lang, "groups": 17, "strings": [
                [0, {"text": WHIP_NAME[lang]}], [1, {"text": WHIP_DESC[lang]}], [6, {"text": FULL_NAME}],
                [7, {"text": BIO[lang]}], [8, {"text": NAME}]]}}
    art = {"kind": "rom-sprite", "params": sprite_recipe()}
    body = "data/opd/player/chost/"
    make[body + "p_body.opd"] = dict(art, take="p_rusty.opd")
    for k in range(BODY_PAGES):
        name = "f_rusty.csr" if k == 0 else "f_rusty_%d.csr" % k
        make[body + name] = dict(art, take=name)
    make[body + "c_rusty.col"] = dict(art, take="c_rusty.col")
    for name in ("p_rsw.opd", "f_rsw.csr", "c_rsw00.col"):
        make["data/rusty/" + name] = dict(art, take=name)
    snd = {"kind": "rom-sound", "params": sound_recipe()}
    for bank in ("VX_CH", "VXJ_CH"):
        for ext in (".xsb", ".xwb"):
            make["data/sound/" + bank + ext] = dict(snd, take=bank + ext)
    return {"id": PKG, "uuid": PKG_UUID, "title": "Rusty", "built_package": BUILT_PACKAGE, "max_package": 63,
            "seat_names": True, "make": make}


# ---- her armour: Julius's bit 0x8 rows (the template's equipment bits, guardset only: her sub-weapons are her own) --
ARMOUR = [("data/player/guardset.dat", None, 150, "e00ba6c3ec5caa1380858296be9e2baa33a43014d3d1d1a98611df8d6c6a9050"),
          ("dlc:02/data/item/guardset_dlc02.dat", "02", 5,
           "ac17aea3fb0b7c494a7475994d0490d97b359ca18719bfc3f8ebb6077b495ce8"),
          ("dlc:03/data/item/guardset_dlc03.dat", "03", 4,
           "8d2b336d302d6d8ca1dcd7771fbbeba56f417b5d16826523056690c6468b2f7c"),
          ("dlc:04/data/item/guardset_dlc04.dat", "04", 5,
           "d5892061df4a6c842443b04ec9dd4a57780e6d1e30eb63070cb9c0b6540aec72"),
          ("dlc:07/data/item/guardset_dlc07.dat", "07", 5,
           "f76b6f71a39c0ded5ae3ddf2f3c7092beda34b7ae69b5f77a61104fc4041cb02")]


def overlays():
    out = []
    for target, dlc, rows, expect in ARMOUR:
        o = {"id": "host-equip-bits-guardset" + ("-dlc" + dlc if dlc else ""), "target": target,
             "build": {"kind": "table-bits", "params": {
                 "magic": "GURD", "version": 1, "size": 78, "offset": 0x14, "type": "u32", "test": 0x8,
                 "set": {"character": CHAR_UUID, "as": "bit"}, "expect_rows": rows}},
             "expect_sha256": expect, "sha256": ZERO}
        if dlc:
            o["enabled_if"] = "dlc.%s=installed" % dlc
        out.append(o)
    return out


def settings():
    s = json.load(open(os.path.join(SRC, "settings.json"), encoding="utf-8"))
    s["frames"] = art_frames()
    return s


def manifest():
    return {
        "format": "hodmod", "format_version": 1, "uuid": MOD_UUID, "id": MID, "version": VERSION,
        "title": "Rusty (PC-98)",
        "summary": "By Dana (Discord: danacrysalis), CVHDmods. Rustea Sprincul from C-Lab's Rusty (PC-98) as a new "
                   "character on the Julius character host: Julius's whip in every direction, her own body art and "
                   "sounds, and her four sub-weapons (Chappy, Hourglass, Mind Slasher, Shadow Dance) as Lua scripts. "
                   "Her art and sounds are made on your machine from your own Rusty hard-disk image (the Japanese "
                   "release or the English patch). Needs Julius's DLC and HoD Tools 0.7.0 or later.",
        "author": "Dana (danacrysalis)",
        "made_with": {"tool": "rusty_hodmod.py", "version": str(VERSION)},
        "online": "safe", "backup": ["saves"],
        "warning": "Saves that hold Rusty, her whip or her sub-weapons may not load right once this mod is off. "
                   "Your saves are backed up each time you turn it on.",
        "needs": ["packages", "resources", "pc98-convert", "file-overlay", "table-edit", "item-slots", "behaviour"],
        "touches": ["rusty-weapon-index-164"],
        "builds": [{"name": "wrexxial-v0.6.0", "family": "wrexxial", "tested": False}],
        "resources": resources(),
        "packages": [package()],
        "characters": [{"uuid": CHAR_UUID, "name": "Rusty", "seat": SEAT, "package": PKG, "def": DEF}],
        "item_slots": item_slots(),
        "overlays": overlays(),
        "behaviour": {
            "api": 1, "families": ["wrexxial"],
            "scripts": [{"id": "rusty", "lua": "files/behaviour/rusty/rusty.lua"}],
            "data": {"settings": "files/behaviour/rusty/settings.json"},
            "items": {k: {"item": u} for k, u in ITEM_UUID.items()},
            "characters": {"rusty": {"character": CHAR_UUID, "host": "julius", "scripts": ["rusty"]}}},
    }


def build(argv):
    if argv:
        print(__doc__)
        return 2
    man = manifest()
    files = {"files/behaviour/rusty/rusty.lua": open(os.path.join(SRC, "rusty.lua"), "rb").read(),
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
