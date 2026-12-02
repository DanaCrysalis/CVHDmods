"""Rusty's sounds from the player's own PC-98 disk image: an XACT bank SE_RUSTY for her sub-weapons.

  python modding/tools/rusty_audio.py listen    every clip as a WAV + modding/build/rusty_audio/listen/listen.html
  python modding/tools/rusty_audio.py build     SE_RUSTY.xsb/.xwb + src/rusty_audio.h from modding/rusty_audio.json
  python modding/tools/rusty_audio.py install   build, then copy the bank into the game's sound folders

Sources on the disk (RUSTY\\, LZSS like the art):
  GAMES.PPS  5 effects      PMD PPS banks: 14 x (u16 offset, u16 length, u8 tone, u8 volume), then
  EC.PPS     7 effects      4-bit samples, two a byte, high nibble first (checked: the smoother order)
  CLEAR.PPS  1 effect
  DRUMS.PPS  10 (EC's first 5 + music drums; not offered)
  VOICES.PPL 72 voice clips; VOICES.PPT = 72 x (u16 start / 16, u16 length in bytes)
Samples are decoded linearly around their mean (the data sits around 7-8, as linear 4-bit PCM). The
playback rates are NOT certain: the voices' pitch (180-250 Hz) suggests 8 kHz; PMD's PPS is often
16 kHz. Both are settings in modding/rusty_audio.json ("rates"); listen.html has each clip at the
configured rate plus a few at the other one, so the user can judge by ear.

The bank (as SE_FAMILIAR, build_familiar_audio.py): simple sounds in the player effects category 9
with the native distance curves (build_shield_audio.RPC_BLOCK), complex cues limited to one
instance, mono 22050 Hz PCM16, one gain for all clips (loudest peak -1 dBFS). It goes in
assets/data/sound (the test copy and the setup copy), because the native queue the modules use
(82590680 with a D:\\data\\sound path, as SE_SHIELDROD / SE_FAMILIAR) reads the base asset mount.
"""
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'hodmods.json').is_file()) / 'core' / 'tools')); import hodpaths  # noqa: E402  hod-mods tool bootstrap
import json
import shutil
import struct
import sys
import wave
from pathlib import Path

import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import poison_worm as pw

ROOT = pw.ROOT
CONFIG = hodpaths.legacy('modding/rusty_audio.json')
OUT = hodpaths.legacy('modding/build/rusty_audio')
HEADER = ROOT / '.setup/package/src/src/rusty_audio.h'
TARGETS = (ROOT / 'assets/data/sound', ROOT / '.setup/package/src/assets/data/sound')
BANK = 'SE_RUSTY'
RATE = 22050
PEAK = 29000
EFFECT_CATEGORY = 9
PPS_BANKS = ('GAMES', 'EC', 'CLEAR')

DEFAULT_CONFIG = {
    "_note": "cue -> [source, clip, volume byte]; source GAMES / EC / CLEAR (PPS effects) or VOICES. "
             "Edit, then: rusty_audio.py install (no code rebuild needed unless cue names change).",
    "rates": {"PPS": 16000, "VOICES": 8000},
    "cues": {
        "SE_RUSTY_HOURGLASS": ["GAMES", 2, 68],
        "SE_RUSTY_BOMBER": ["GAMES", 0, 68],
        "SE_RUSTY_SHIELD": ["GAMES", 1, 68],
        "SE_RUSTY_DEATH": ["GAMES", 3, 68],
        "SE_RUSTY_YATTA": ["CLEAR", 0, 68],
    },
}


def config():
    if not CONFIG.is_file():
        CONFIG.write_text(json.dumps(DEFAULT_CONFIG, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return json.loads(CONFIG.read_text(encoding='utf-8'))


def disk_files():
    import rusty
    rx = rusty.extractor()
    files = rx.read_hdi_files(str(rusty.HDI))
    return {k: rx.unlz(v) for k, v in files.items() if k.endswith(('.PPS', '.PPL', '.PPT'))}


def nibbles(b):
    a = np.frombuffer(b, np.uint8)
    out = np.empty(len(a) * 2, np.float32)
    out[0::2] = a >> 4
    out[1::2] = a & 15
    return out - out.mean()


def clips():
    """{source: [float samples]} for every PPS effect and voice clip."""
    f = disk_files()
    out = {}
    for name in PPS_BANKS:
        b = f[f'{name}.PPS']
        out[name] = []
        for k in range(14):
            off, ln, _, _ = struct.unpack_from('<HHBB', b, k * 6)
            if ln:
                out[name].append(nibbles(b[off:off + ln]))
    t = f['VOICES.PPT']; v = f['VOICES.PPL']
    table = [struct.unpack_from('<H', t, i)[0] for i in range(0, len(t), 2)]
    out['VOICES'] = [nibbles(v[table[i] * 16:table[i] * 16 + table[i + 1]]) for i in range(0, len(table), 2)]
    return out


def rate_of(cfg, source): return cfg['rates']['VOICES' if source == 'VOICES' else 'PPS']


def resample(x, src, dst):
    n = max(1, int(round(len(x) * dst / src)))
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def write_wav(path, x, rate, gain):
    data = np.clip(np.round(x * gain), -32768, 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setparams((1, 2, rate, 0, 'NONE', 'not compressed'))
        w.writeframes(data.tobytes())


def listen():
    cfg = config(); allc = clips()
    d = OUT / 'listen'; shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    rows = []
    for source, xs in allc.items():
        r = rate_of(cfg, source)
        for k, x in enumerate(xs):
            gain = PEAK / max(1e-6, float(np.abs(x).max()))
            name = f'{source}_{k:02d}.wav'
            write_wav(d / name, x, r, gain)
            used = [c for c, (s, i, _) in cfg['cues'].items() if s == source and i == k]
            rows.append((source, k, len(x) / r, name, ', '.join(used)))
    # rate check: the first effect and three voices at the other rate
    other = []
    for source, k in (('GAMES', 0), ('VOICES', 0), ('VOICES', 4), ('VOICES', 9)):
        x = allc[source][k]; r = rate_of(cfg, source); alt = 8000 if r == 16000 else 16000
        name = f'{source}_{k:02d}_at_{alt // 1000}k.wav'
        write_wav(d / name, x, alt, PEAK / max(1e-6, float(np.abs(x).max())))
        other.append((source, k, r, alt, name))
    html = ['<!doctype html><meta charset="utf-8"><title>Rusty sounds</title>',
            '<style>body{font:14px system-ui;margin:16px;background:#1d1d27;color:#ddd}td{padding:3px 10px}'
            'audio{height:28px}b{color:#fc6}</style>',
            '<h1>Rusty: sounds from your disk image</h1>',
            f'<p>Rates now: effects {cfg["rates"]["PPS"]} Hz, voices {cfg["rates"]["VOICES"]} Hz '
            '(modding/rusty_audio.json). Cues in use are marked.</p><h2>Rate check</h2><table>']
    for source, k, r, alt, name in other:
        html.append(f'<tr><td>{source} {k}</td><td>at {r} Hz</td><td><audio controls src="{source}_{k:02d}.wav"></audio></td>'
                    f'<td>at {alt} Hz</td><td><audio controls src="{name}"></audio></td></tr>')
    html.append('</table><h2>All clips</h2><table>')
    for source, k, sec, name, used in rows:
        html.append(f'<tr><td>{source} {k}</td><td>{sec:.2f} s</td><td><audio controls preload="none" src="{name}"></audio></td>'
                    f'<td><b>{used}</b></td></tr>')
    html.append('</table>')
    (d / 'listen.html').write_text('\n'.join(html), encoding='utf-8')
    print(f'{len(rows)} clips ->', d / 'listen.html')


def soundbank(names, volumes, bank=BANK, waves=None):
    import build_shield_audio as sa
    n = len(names); size = 12 + len(sa.RPC_BLOCK)
    sound_offset = 202; cue_offset = sound_offset + n * size; hash_offset = cue_offset + n * 15
    index_offset = hash_offset + 32; name_offset = index_offset + n * 6
    sound = bytearray(); cue = bytearray(); indexes = bytearray(); strings = bytearray()
    for i, (label, volume) in enumerate(zip(names, volumes)):
        sound.extend(struct.pack('>BHBhBHHB', 2, EFFECT_CATEGORY, volume, 0, 255, size, waves[i] if waves else i, 0) + sa.RPC_BLOCK)
        cue.extend(struct.pack('>BIIBHHB', 4, sound_offset + i * size, 0xffffffff, 1, 0, 0, 2 << 3))
        indexes.extend(struct.pack('>IH', name_offset + len(strings), i + 1 if i < n - 1 else 0xffff))
        strings.extend(label.encode() + b'\0')
    head = bytearray(b'KBDS' + struct.pack('>HHH', 46, 43, 0) + bytes(8) + b'\x03')
    head.extend(struct.pack('>HHHHBHHH', 0, n, 0, 16, 1, n, 0, len(strings)))
    head.extend(struct.pack('>10I', 0xffffffff, cue_offset, name_offset, 0xffffffff, 0xffffffff, 0xffffffff, 138,
                            hash_offset, index_offset, sound_offset))
    head.extend(bank.encode().ljust(64, b'\0')); assert len(head) == 138
    return bytes(head + bank.encode().ljust(64, b'\0') + sound + cue + bytes(32) + indexes + strings)


def build():
    import cerberus_audio as ca
    assert ca.RATE == RATE
    cfg = config(); allc = clips()
    names = list(cfg['cues'])
    raw = []
    for c in names:
        source, k, _ = cfg['cues'][c]
        raw.append(resample(allc[source][k], rate_of(cfg, source), RATE))
    gain = PEAK / max(float(np.abs(x).max()) for x in raw)
    pcm = [ca.pcm16(x, gain) for x in raw]
    stage = OUT / 'data/sound'; stage.mkdir(parents=True, exist_ok=True)
    (stage / f'{BANK}.xwb').write_bytes(ca.wavebank(BANK, pcm))
    (stage / f'{BANK}.xsb').write_bytes(soundbank(names, [cfg['cues'][c][2] for c in names]))
    rows = [f'constexpr const char* k{"".join(w.title() for w in c.split("_")[2:])} = "{c}";' for c in names]
    HEADER.write_text('// Generated from the user\'s own Rusty disk image by modding/tools/rusty_audio.py.\n#pragma once\n'
                      'namespace harmony::rusty_audio {\n'
                      f'constexpr const char* kBankXsb = "D:\\\\data\\\\sound\\\\{BANK}.xsb";\n'
                      f'constexpr const char* kBankXwb = "D:\\\\data\\\\sound\\\\{BANK}.xwb";\n'
                      + '\n'.join(rows) + '\n}\n', encoding='utf-8', newline='\n')
    for c, x in zip(names, raw):
        print(f'  {c}: {cfg["cues"][c][0]} {cfg["cues"][c][1]}, {len(x) / RATE:.2f} s')
    print(f'Built {BANK} ({len(names)} cues, gain {20 * np.log10(gain):+.1f} dB) and {HEADER.name}')
    return [stage / f'{BANK}.xsb', stage / f'{BANK}.xwb']


def install():
    import hod_musicpack as mp
    pw.require(not mp.game_running(), 'Close HarmonyRecomp first')
    files = build()
    for target in TARGETS:
        target.mkdir(parents=True, exist_ok=True)
        for f in files:
            tmp = target / (f.name + '.new'); shutil.copyfile(f, tmp); tmp.replace(target / f.name)
    print('Installed', BANK, 'into', ', '.join(str(t) for t in TARGETS))


# Her voice banks (user, 2026-11-28: Rusty is built on Julius). His module plays its voice lines by
# cue name (VX_JUL_* / VXJ_JUL_*) from the bank at \data\sound\VX_JULIUS, patched to VX_RUSTY in her
# copy (rusty.py module). The PC-98 game has no voice for these moments, so every one of his cues is a
# short silence in her banks (her death sound and "Yatta!" come from SE_RUSTY, played by her module).
# The banks go in her package's data/sound, as his are in his.
JULIUS_SOUND = ROOT / '.setup/package/src/assets/dlc/6B3288174B104C3F6DAB3745EFD926FAE1633C9158/data/sound'


def julius_cues(xsb):
    import re
    return sorted({m.group(1).decode() for m in re.finditer(rb'(?<=\x00)(VXJ?_JUL[A-Z0-9_]*)(?=\x00)', xsb)})


def add_voice_to_package(pkg):
    import cerberus_audio as ca
    out = pkg / 'data/sound'; out.mkdir(parents=True, exist_ok=True)
    silence = [ca.pcm16(np.zeros(int(RATE * 0.05), np.float32), 1.0)]
    for src, bank in (('VX_JULIUS', 'VX_RUSTY'), ('VXJ_JULIUS', 'VXJ_RUSTY')):
        names = julius_cues((JULIUS_SOUND / f'{src}.xsb').read_bytes())
        assert len(names) > 50, (src, len(names))
        (out / f'{bank}.xwb').write_bytes(ca.wavebank(bank, silence))
        (out / f'{bank}.xsb').write_bytes(soundbank(names, [0] * len(names), bank, [0] * len(names)))
        print(f'   {bank}: {len(names)} of his cues, all silent')


if __name__ == '__main__':
    actions = {'listen': listen, 'build': build, 'install': install}
    pw.require(len(sys.argv) == 2 and sys.argv[1] in actions, __doc__)
    actions[sys.argv[1]]()
