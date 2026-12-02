"""Rusty (character 13) wears Shanoa's defensive gear (user, 2026-11-28: "give her the defensive
gear selection of Shanoa (not offensive)"). Test copy only.

  python modding/tools/rusty_equipment.py          show what would change
  python modding/tools/rusty_equipment.py install  apply (backups in modding/backups/rusty_equipment_*)

Every armour/accessory row (GURD tables, 78-byte rows, permission mask at +0x14, bit ID-1) that
Shanoa (ID 2, bit 0x2) may equip gets Rusty's bit (0x1000) as well; nothing else changes.
Weapons are left alone (she keeps her whip), as are sub-weapons (hers only).

Tables: the base guardset.dat (the test copy's assets and the setup copy) and every DLC
guardset_dlcNN.dat the test copy has extracted under userdata (where the game reads them).
"""
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(next(p for p in _pl.Path(__file__).resolve().parents if (p / 'hodmods.json').is_file()) / 'core' / 'tools')); import hodpaths  # noqa: E402  hod-mods tool bootstrap
import datetime
import shutil
import struct
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import poison_worm as pw

ROOT = pw.ROOT
SHANOA, RUSTY = 0x2, 0x1000
ROW, MASK_AT = 78, 0x14


def tables():
    yield ROOT / 'assets/data/player/guardset.dat'
    yield ROOT / '.setup/package/src/assets/data/player/guardset.dat'
    yield from sorted((ROOT / 'userdata').rglob('guardset_dlc*.dat'))


def plan(path):
    data = bytearray(path.read_bytes())
    assert data[:4] == b'GURD', path
    count, first = struct.unpack_from('>II', data, 8)
    assert len(data) >= 16 + count * ROW, path
    rows = []
    for i in range(count):
        at = 16 + i * ROW + MASK_AT
        mask = struct.unpack_from('>I', data, at)[0]
        if mask & SHANOA and not mask & RUSTY:
            struct.pack_into('>I', data, at, mask | RUSTY)
            rows.append(first + i)
    return data, rows


def main(install):
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    backup = hodpaths.legacy('modding/backups') / f'rusty_equipment_{stamp}'
    total = 0
    for path in tables():
        if not path.is_file():
            continue
        data, rows = plan(path)
        print(f'{path.relative_to(ROOT)}: {len(rows)} rows' + (f' ({", ".join(hex(r) for r in rows[:12])}{" ..." if len(rows) > 12 else ""})' if rows else ''))
        total += len(rows)
        if install and rows:
            dest = backup / path.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
            path.write_bytes(bytes(data))
    print(('Installed' if install else 'Would change'), total, 'rows' + (f'; backups in {backup}' if install and total else ''))


if __name__ == '__main__':
    import hod_musicpack as mp
    install = len(sys.argv) > 1 and sys.argv[1] == 'install'
    if install:
        pw.require(not mp.game_running(), 'Close HarmonyRecomp first')
    main(install)
