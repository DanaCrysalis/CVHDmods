"""Extract Rusty's sprites from the player's own PC-98 HDI and aspect-correct them.

    python -I rusty_extract.py "Rusty (C-Lab).hdi" OUTDIR [--match shanoa|alucard|richter|yoko|<px>|raw]
                               [--pixel-aspect 1.2] [--banks PAGE0,PAGE1,PAGE2] [--palette BG1.RGB]

Everything is read from the disk image; nothing from the game ships with this script.

Pipeline
  HDI (Anex86 header) -> PC-98 partition table -> FAT12 -> RUSTY\\*.TBL/.DAT/.RGB
  -> LZSS ("LZ\\x1A" + u32 size, Okumura layout, zero-filled window at 0xFEE)
  -> frames (1bpp mask, 1 = opaque, then 4 bitplanes; index = b0 | b1<<1 | b2<<2 | b3<<3)
  -> aspect correction -> indexed PNGs (index 0 = transparent) + frames.json + preview sheets.

PC-98 640x400 is shown on a 4:3 screen, so every pixel is 1.2x taller than wide; the raw
frames look squashed. --match scales her so the idle frame stands as tall as a full-size HoD
character, with width scaled 1/1.2 relative to height to correct the aspect. Default shanoa
(46 px): height ~x1.02, width ~x0.85. Scaling is nearest-neighbour only, so every output
pixel is still one of Rusty's palette indices (what a HoD .col palette part needs). Repeated
or dropped lines are counted from the feet (rows) and the centre (columns), so the same body
lines are affected in every frame and animations don't shimmer.
"""
import argparse, json, os, struct, sys
from PIL import Image

# ---------- disk image ----------
def read_hdi_files(path, want_dir='RUSTY'):
    f = open(path, 'rb')
    hdr = struct.unpack('<8I', f.read(32))
    hsize, bps, spt, heads = hdr[2], hdr[4], hdr[5], hdr[6]
    def rd(off, n):
        f.seek(off); return f.read(n)
    # PC-98 partition table: sector 1 of the disk, 32-byte entries
    pt = rd(hsize + bps, 32 * 16)
    part = None
    for i in range(16):
        e = pt[i * 32:(i + 1) * 32]
        if e[0] == 0 and e[1] == 0: continue
        ssec, shd, scyl = e[8], e[9], struct.unpack('<H', e[10:12])[0]
        part = hsize + ((scyl * heads + shd) * spt + ssec) * bps
        break
    assert part is not None, 'no PC-98 partition found'
    bs = rd(part, 64)
    sbps, spc, res, nf, nroot, tot, md, fsz = struct.unpack('<HBHBHHBH', bs[11:24])
    fat = rd(part + res * sbps, fsz * sbps)
    root = part + (res + nf * fsz) * sbps
    data = root + ((nroot * 32 + sbps - 1) // sbps) * sbps
    cs = spc * sbps
    def nxt(c):
        v = struct.unpack('<H', fat[c * 3 // 2:c * 3 // 2 + 2])[0]
        return (v >> 4) if c & 1 else (v & 0xFFF)
    def chain(c, size=None):
        out = bytearray()
        while 2 <= c < 0xFF0:
            out += rd(data + (c - 2) * cs, cs); c = nxt(c)
        return bytes(out) if size is None else bytes(out[:size])
    def entries(raw):
        for i in range(0, len(raw), 32):
            e = raw[i:i + 32]
            if not e or e[0] == 0: break
            if e[0] == 0xE5 or e[11] & 0x08: continue
            name = e[0:8].decode('ascii', 'replace').rstrip()
            ext = e[8:11].decode('ascii', 'replace').rstrip()
            yield (name + ('.' + ext if ext else '')), e[11], struct.unpack('<H', e[26:28])[0], struct.unpack('<I', e[28:32])[0]
    for name, attr, clus, size in entries(rd(root, nroot * 32)):
        if name.upper() == want_dir and attr & 0x10:
            return {n.upper(): chain(c, s) for n, a, c, s in entries(chain(clus)) if not a & 0x10}
    raise SystemExit(f'{want_dir} folder not found in {path}')

def unlz(b):
    if b[:3] != b'LZ\x1a': return b
    n = struct.unpack('<I', b[3:7])[0]
    win = bytearray(4096); r = 0xFEE; out = bytearray(); i = 7
    while len(out) < n:
        fl = b[i]; i += 1
        for bit in range(8):
            if len(out) >= n: break
            if fl >> bit & 1:
                c = b[i]; i += 1; out.append(c); win[r] = c; r = (r + 1) & 0xFFF
            else:
                lo, hi = b[i], b[i + 1]; i += 2
                off = lo | (hi & 0xF0) << 4
                for k in range((hi & 0xF) + 3):
                    c = win[(off + k) & 0xFFF]; out.append(c); win[r] = c; r = (r + 1) & 0xFFF
    assert len(out) == n
    return bytes(out)

# ---------- sprites ----------
def decode_bank(tbl, dat):
    """-> list of (meta, rows) with rows[y][x] = colour index 0-15 or None (transparent)."""
    count = struct.unpack('<H', tbl[:2])[0]
    frames = []
    for k in range(count):
        sx, sy, seg, so, w, h = struct.unpack('<6H', tbl[4 + k * 12:16 + k * 12])
        off = seg * 16 + so; bpr = (w + 7) // 8; ps = bpr * h
        assert off + ps * 5 <= len(dat), f'frame {k} runs past the data'
        rows = []
        for y in range(h):
            row = []
            for x in range(w):
                i, bit = y * bpr + x // 8, 7 - (x & 7)
                if dat[off + i] >> bit & 1:
                    row.append(sum(((dat[off + ps * (p + 1) + i] >> bit) & 1) << p for p in range(4)))
                else:
                    row.append(None)
            rows.append(row)
        frames.append(({'index': k, 'sheet_xy': [sx, sy], 'raw_size': [w, h]}, rows))
    return frames

def resample(rows, sx, sy):
    """Nearest-neighbour scale. Rows are counted from the bottom (feet) and columns from the
    centre, so every frame repeats or drops the same body lines: no shimmer in animation."""
    h = len(rows); w = len(rows[0]) if rows else 0
    if not h or not w: return rows
    H = max(1, round(h * sy)); W = max(1, round(w * sx))
    src_rows = [min(h - 1, int((j + 0.5) / sy)) for j in range(H)]            # j counted from the bottom
    c, C = w / 2, W / 2
    src_cols = [min(w - 1, max(0, int(c + (x + 0.5 - C) / sx))) for x in range(W)]
    return [[rows[h - 1 - src_rows[H - 1 - y]][xx] for xx in src_cols] for y in range(H)]

# Standing height (opaque pixels, first frame of animation 0) of HoD's full-size characters,
# measured from the game's own OPD sprites. Simon and Nathan (~30 px) are the small ones.
HOD_HEIGHTS = {'alucard': 48, 'shanoa': 46, 'richter': 44, 'yoko': 44}
RUSTY_IDLE = ('PAGE0', 0)   # 40 x 45 raw

def crop(rows):
    ys = [y for y, r in enumerate(rows) if any(v is not None for v in r)]
    if not ys: return rows, (0, 0)
    xs = [x for r in rows for x, v in enumerate(r) if v is not None]
    x0, x1, y0, y1 = min(xs), max(xs), ys[0], ys[-1]
    return [r[x0:x1 + 1] for r in rows[y0:y1 + 1]], (x0, y0)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('hdi'); ap.add_argument('out')
    ap.add_argument('--match', default='shanoa',
                    help='scale so the idle frame is as tall as this HoD character '
                         f'({", ".join(HOD_HEIGHTS)}), or a height in pixels, or "raw" (no scaling at all)')
    ap.add_argument('--pixel-aspect', type=float, default=1.2,
                    help='PC-98 pixel height/width (1.2 for 640x400 on a 4:3 screen)')
    ap.add_argument('--slim', type=float, default=1.0,
                    help='extra width factor on top of the aspect correction (art-direction choice, e.g. 0.85)')
    ap.add_argument('--banks', default='PAGE0,PAGE1,PAGE2')
    ap.add_argument('--palette', default='BG1.RGB')
    a = ap.parse_args()
    files = read_hdi_files(a.hdi)
    rgb = unlz(files[a.palette.upper()])
    pal16 = [list(rgb[i * 3:i * 3 + 3]) for i in range(16)]          # 4-bit R,G,B
    os.makedirs(a.out, exist_ok=True)
    if a.match == 'raw':
        sx = sy = 1.0
    else:
        target = HOD_HEIGHTS[a.match.lower()] if a.match.lower() in HOD_HEIGHTS else int(a.match)
        bank, k = RUSTY_IDLE
        idle = decode_bank(unlz(files[bank + '.TBL']), unlz(files[bank + '.DAT']))[k][1]
        idle_h = sum(1 for r in idle if any(v is not None for v in r))
        sy = target / idle_h
        sx = sy / a.pixel_aspect
    sx *= a.slim
    report = {'source': os.path.basename(a.hdi), 'match': a.match, 'scale_x': sx, 'scale_y': sy,
              'pixel_aspect': a.pixel_aspect, 'palette_file': a.palette.upper(),
              'note': 'PC-98 640x400 on 4:3: pixels are 1.2x taller than wide; nearest-neighbour only, '
                      'rows anchored at the feet, columns at the centre',
              'banks': {}}
    print(f'scale x {sx:.3f}, y {sy:.3f}')
    for bank in a.banks.upper().split(','):
        frames = decode_bank(unlz(files[bank + '.TBL']), unlz(files[bank + '.DAT']))
        used = sorted({v for _, rows in frames for r in rows for v in r if v is not None})
        # output palette: index 0 transparent, then the colours this bank uses, in order
        remap = {v: i + 1 for i, v in enumerate(used)}
        out_pal = [[0, 0, 0]] + [[c * 17 for c in pal16[v]] for v in used]
        flat = [c for col in out_pal for c in col] + [0] * (768 - 3 * len(out_pal))
        bdir = os.path.join(a.out, bank); os.makedirs(bdir, exist_ok=True)
        metas, imgs = [], []
        for meta, rows in frames:
            if (sx, sy) != (1.0, 1.0): rows = resample(rows, sx, sy)
            h = len(rows); w = len(rows[0]) if rows else 0
            im = Image.new('P', (max(w, 1), max(h, 1)), 0); im.putpalette(flat)
            im.info['transparency'] = 0
            px = im.load()
            for y, r in enumerate(rows):
                for x, v in enumerate(r):
                    if v is not None: px[x, y] = remap[v]
            name = f'{bank}_{meta["index"]:03d}.png'
            im.save(os.path.join(bdir, name), transparency=0)
            meta.update(file=f'{bank}/{name}', size=[w, h],
                        origin_guess=[w // 2, h])   # bottom-centre; true hotspots are in JO.EXE (not yet found)
            metas.append(meta); imgs.append(im)
        report['banks'][bank] = {'frames': metas, 'source_indices_used': used,
                                 'palette_rgb8': out_pal, 'palette_rgb4_source': [pal16[v] for v in used]}
        # preview sheet: frames bottom-aligned per row, 3x zoom
        cols = 12; cw = max(i.width for i in imgs) + 6; chh = max(i.height for i in imgs) + 6
        sheet = Image.new('RGB', (cols * cw, ((len(imgs) + cols - 1) // cols) * chh), (38, 38, 58))
        for n, i in enumerate(imgs):
            rgba = i.convert('RGBA')
            sheet.paste(rgba, ((n % cols) * cw + 3, (n // cols) * chh + chh - 3 - i.height), rgba)
        sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(os.path.join(a.out, f'{bank}_preview.png'))
        print(f'{bank}: {len(metas)} frames, {len(used)} colours')
    json.dump(report, open(os.path.join(a.out, 'frames.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
