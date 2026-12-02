"""Move Alucard's familiar cards in the save from the CVHDmods numbers (souls 111-115, items 0x6E2-0x6E6) to the
HoD Tools Familiars mod's numbers (souls 119-123: item_slots.json / the save's numbers.json). Copies, equipment words
of every character, nothing else. Backs the save up first; refuses if a target soul is already in use.

    python -I familiar_save_remap.py <savedata.dat> <backup folder>
"""
import os
import shutil
import struct
import sys
import time

INV, EQUIP, SOUL_BASE = 0x3E8, 0x28, 0x673
MOVES = {111: 119, 112: 120, 113: 121, 114: 122, 115: 123}   # Bat, Ghost, Faerie, Demon, Sword


def main(save, backups):
    d = bytearray(open(save, "rb").read())
    assert len(d) == 0x3B00, "not a savedata.dat"
    for new in MOVES.values():
        if d[INV + SOUL_BASE + new]:
            raise SystemExit("soul %d is already in use (%#x): nothing changed" % (new, d[INV + SOUL_BASE + new]))
    os.makedirs(backups, exist_ok=True)
    keep = os.path.join(backups, "savedata_before_familiar_remap_%s.dat" % time.strftime("%Y%m%d_%H%M%S"))
    shutil.copy2(save, keep)
    for old, new in MOVES.items():
        a, b = INV + SOUL_BASE + old, INV + SOUL_BASE + new
        if d[a]:
            print("soul %d -> %d: %#04x (%d copies)" % (old, new, d[a], d[a] >> 4))
        d[b], d[a] = d[a], 0
    items = {SOUL_BASE + o: SOUL_BASE + n for o, n in MOVES.items()}
    for c in range(16):
        for w in range(15):
            o = EQUIP + (c * 15 + w) * 4
            v = struct.unpack_from(">I", d, o)[0]
            if v in items:
                struct.pack_into(">I", d, o, items[v])
                print("character %d word %d: item %#x -> %#x" % (c + 1, w, v, items[v]))
    tmp = save + ".tmp"
    open(tmp, "wb").write(d)
    os.replace(tmp, save)
    print("saved; backup:", keep)


if __name__ == "__main__":
    main(*sys.argv[1:3])
