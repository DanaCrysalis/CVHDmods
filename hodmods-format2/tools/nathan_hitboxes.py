"""Nathan, format 2: hit boxes fitted to what is drawn, for his whip (Mercury's whips too) and Mars's weapons.

The tools' art run gives each frame of his invisible whip (p_wpf0-2) one box around the whole lash: a diagonal or
S-shaped whip gets a box over the empty corner beside it, and a horizontal lash one reaching down to his knee. Mars's
blow struck one box per weapon frame, from the art run's bounds, which for the plain Mars weapon (mars_fire) are a box
round his body wherever the weapon is drawn. This tool measures the drawn pixels of the converted art (the Mod Loader's
own output from the player's ROM; read only, pinned by sha256) and writes:

  * files/nathan/whip_boxes.json: {whip frame: [[x, y, w, h], ...]}, up to 8 boxes along the lash in each frame: the
    Hunter Whip's "hit_boxes" in hodmod.json. The Mod Loader puts them into the whip's sprites (p_wpf0-2) when it makes
    them on the player's PC; the mod carries no sprite file (up to v13 it carried the three with the boxes in them).
  * dss.json "mars_boxes": {Mars effect frame: [[x, y, w, h], ...]}, which dss.lua strikes with one key a blow.

How a frame is measured: his own pixels, less his thick parts (whatever a 7 x 7 square fits inside, grown by 2) and
anything within his standing width below his head, keeping pieces of 8 pixels or more, plus every pixel of the
effect frame the art run draws with it (Mercury's elements; dss_art body.effects); then sliced along its longer side,
12 px a slice, each box at least 8 px thick. An old box with no drawn pixel under it is kept as it was.

    python -I nathan_hitboxes.py          then: hodtools pack and hodtools check
"""
import glob
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "core", "tools"))
sys.path.insert(0, os.path.join(REPO, "hodmods", "tools"))   # (hodmod_dropin: where the Mod Loader's made files are)
from hodsprite import read_opd, render_frame  # noqa: E402
import hodmod_dropin  # noqa: E402

WORK = os.path.join(HERE, "..", "nathan")
PINS = {"p_wpf0.opd": "d93146b3545daa22f281a7a0f864c7d6b082a1fb6c33ed4741ac17b6ac784961",
        "p_wpf1.opd": "39067aefaab856aebeb7c684338cd925df4b7c06e0a2fb1171f94bef452e53cf",
        "p_wpf2.opd": "74bd747b9862372df5796a43ef4cda53c6611270547cb15d957dcdfa98df6737",
        "p_nathan.opd": "56eb0cc729e7ac78beed5876121c40ea23d6ce76b390b98c58c78b5948afddda",
        "dss_art.json": "f1c428e132ed551f51b4853d83f5597563cebd6da5d05c1f9eecda0b4bb8a3b8"}
STEP, THICK, MAXB, R, PIECE, REACH = 12, 8, 8, 3, 8, 11


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def art_folder():
    root = os.path.join(hodmod_dropin._loader_game(), "HoD Editor Files", "tools", "modloader", "loader_data", "hodmods")
    for d in sorted(glob.glob(os.path.join(root, "nathan-RESOURCES-*", "out", "*", "files"))):
        if all(os.path.isfile(os.path.join(d, n)) and sha(os.path.join(d, n)) == h for n, h in PINS.items()):
            return d
    sys.exit("no converted Nathan art with the pinned hashes under %s (Add Nathan and take the ROM first)" % root)


class Art:
    def __init__(self, folder):
        self.folder = folder
        self.body = read_opd(os.path.join(folder, "p_nathan.opd"))
        self.art = json.load(open(os.path.join(folder, "dss_art.json"), encoding="utf-8"))
        self.cache = {}

    def pixels(self, i):
        if i not in self.cache:
            img = render_frame(self.body, i, self.folder)
            out = set()
            if img is not None:
                f = self.body.frames[i]
                x0, y0 = min(p.x for p in f.parts), min(p.y for p in f.parts)
                a = img.getchannel("A").load()
                out = {(x0 + x, y0 + y) for y in range(img.height) for x in range(img.width) if a[x, y]}
            self.cache[i] = out
        return self.cache[i]


def cover(pts, budget):
    """Boxes (x, y, w, h) along the longer side, STEP px a slice, each at least THICK thick."""
    if not pts:
        return []
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    axis = 0 if max(xs) - min(xs) >= max(ys) - min(ys) else 1
    lo, hi = (min(xs), max(xs)) if axis == 0 else (min(ys), max(ys))
    n = max(1, min(budget, math.ceil((hi - lo + 1) / STEP)))
    size = (hi - lo + 1) / n
    out = []
    for k in range(n):
        a, b = lo + k * size, lo + (k + 1) * size
        seg = [p for p in pts if a <= p[axis] < b or (k == n - 1 and p[axis] == hi)]
        if not seg:
            continue
        x0, x1 = min(x for x, _ in seg), max(x for x, _ in seg) + 1
        y0, y1 = min(y for _, y in seg), max(y for _, y in seg) + 1
        if x1 - x0 < THICK:
            c = (x0 + x1) // 2
            x0, x1 = c - THICK // 2, c - THICK // 2 + THICK
        if y1 - y0 < THICK:
            c = (y0 + y1) // 2
            y0, y1 = c - THICK // 2, c - THICK // 2 + THICK
        out.append((x0, y0, x1 - x0, y1 - y0))
    return out


def pieces(pts, n):
    out, seen = set(), set()
    for p in pts:
        if p in seen:
            continue
        comp, todo = [], [p]
        seen.add(p)
        while todo:
            x, y = todo.pop()
            comp.append((x, y))
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    q = (x + i, y + j)
                    if q in pts and q not in seen:
                        seen.add(q)
                        todo.append(q)
        if len(comp) >= n:
            out.update(comp)
    return out


def thick(pts):
    core = {(x, y) for x, y in pts if all((x + i, y + j) in pts for i in range(-R, R + 1) for j in range(-R, R + 1))}
    return {(x + i, y + j) for x, y in core for i in range(-R - 2, R + 3) for j in range(-R - 2, R + 3)}


def whip_boxes(A, frame, old, edge):
    bx0, bx1, by0 = edge
    effects = A.art["body"]["effects"]
    e = effects[frame] if frame < len(effects) else 0
    eff = A.pixels(e) if e else set()
    own = A.pixels(frame)
    body = thick(own)
    lash = pieces({p for p in own if p not in body and (p[0] > bx1 or p[0] < bx0 or p[1] < by0)}, PIECE) | eff
    keep = [tuple(b) for b in old if not any(b[0] <= x < b[0] + b[2] and b[1] <= y < b[1] + b[3] for x, y in lash)]
    groups = [[p for p in lash if p[0] > bx1], [p for p in lash if p[0] < bx0], [p for p in lash if bx0 <= p[0] <= bx1]]
    groups = [g for g in groups if g and max(max(x for x, _ in g) - min(x for x, _ in g),
                                       max(y for _, y in g) - min(y for _, y in g)) >= REACH]
    out, left = [], MAXB - len(keep)
    for i, g in enumerate(groups):
        b = cover(g, max(1, left - (len(groups) - i - 1)))
        out += b
        left -= len(b)
    return (out + keep)[:MAXB]


def whip_owner(A, wp):
    """Each whip frame's body frame: anims 0/1 follow body slots 16/17 then their held loop (slot 25); 2 + 3a + pose
    follow Mercury's row (dss_art mercury_slots) then its held loop, as the art run lays them out. Checked tick by tick."""
    def steps(slot):
        return [(f, d) for f, d, *_ in A.body.anims[slot].steps]
    owner = {}
    for k in range(32):
        if k < 2:
            first, loop = 16 + k, 25
        else:
            row = A.art["mercury_slots"][(k - 2) // 3]
            pose = (k - 2) % 3
            first, loop = row[pose], row[5 if pose == 1 else 4]
        seq = steps(first)
        seq = seq + steps(loop) * ((len(wp.anims[k].steps) - len(seq)) // len(steps(loop)))
        ws = wp.anims[k].steps
        assert len(seq) == len(ws) and all(d == s[1] for (_, d), s in zip(seq, ws)), "whip anim %d" % k
        for (f, _), s in zip(seq, ws):
            assert owner.setdefault(s[0], f) == f, "whip frame %d" % s[0]
    return owner


def mars_frames(A):
    al, body, poses = A.art["all"], A.art["body"], A.art["poses"]

    def seq(n):
        sq = al["sequences"][n]
        return [al["poses"][sq[0] + i][0] for i in range(sq[1])]
    out = set()
    for a in range(1, 10):
        for phase in range(16):
            out.update(seq(al["fx"][30 + a - 10][phase]))
    for group in body["wind"]:
        for level in group:
            out.update(level)
    out.update(body["wind_charge"])
    for k in ("mars_fire0", "mars_fire1", "mars_fire2"):
        out.update(f for f, _ in poses[k])
    return sorted(out)


def main(argv):
    if argv:
        print(__doc__)
        return 2
    A = Art(art_folder())
    # the whip
    wp0 = read_opd(os.path.join(A.folder, "p_wpf0.opd"))
    owner = whip_owner(A, wp0)
    idle = A.pixels(A.body.anims[0].steps[0][0])
    edge = (min(x for x, _ in idle) - 3, max(x for x, _ in idle) + 3, min(y for _, y in idle) - 3)
    fitted = {}
    for wf, f in owner.items():
        if f not in fitted:
            fitted[f] = whip_boxes(A, f, wp0.frames[wf].hitboxes, edge)
    for k in (1, 2):
        sp = read_opd(os.path.join(A.folder, "p_wpf%d.opd" % k))
        assert [f.hitboxes for f in sp.frames] == [f.hitboxes for f in wp0.frames], "p_wpf%d differs from p_wpf0" % k
    table = {wf: [list(b) for b in fitted[f]] for wf, f in sorted(owner.items())
             if [tuple(b) for b in fitted[f]] != [tuple(b) for b in wp0.frames[wf].hitboxes]}
    old_area = sum(b[2] * b[3] for wf in owner for b in wp0.frames[wf].hitboxes)
    new_area = sum(b[2] * b[3] for f in owner.values() for b in fitted[f])
    with open(os.path.join(WORK, "files", "nathan", "whip_boxes.json"), "w", encoding="utf-8", newline="") as fh:
        fh.write("{\n" + ",\n".join(' "%d": %s' % (wf, json.dumps(b, separators=(",", ":"))) for wf, b in table.items()) + "\n}\n")

    # Mars
    marks = {}
    for f in mars_frames(A):
        pts = A.pixels(f)
        if pts:
            marks[str(f)] = [list(b) for b in cover(pts, MAXB)]
    dss_path = os.path.join(WORK, "files", "behaviour", "nathan_host", "dss.json")
    dss = json.load(open(dss_path, encoding="utf-8"))
    dss.pop("mars_boxes", None)   # (one line a frame, after the rest as json.dump writes it)
    text = json.dumps(dss, ensure_ascii=False, indent=1)
    rows = ",\n".join("  %s: %s" % (json.dumps(k), json.dumps(v, separators=(",", ":"))) for k, v in marks.items())
    text = text[:text.rindex("}")].rstrip() + ',\n "mars_boxes": {\n' + rows + "\n }\n}\n"
    assert json.loads(text)["mars_boxes"] == marks
    with open(dss_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    print("whip: %d frames over %d body frames, box area %d -> %d; Mars: %d frames" % (
        len(owner), len(fitted), old_area, new_area, len(marks)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
