"""Fit the AI mesh of a scene to the walkways of wall props (after replacing walls with sco_replace.py).

    python sco_aimesh.py <module folder> <file.sco> <prop regex> [--min-z 8] [--offset 0.4]
                         [--reach 3] [--png out.png] [--dry-run]

Floor of a prop: the upward-facing polygons of its collision body (bo_<prop>) at the lowest top
level above half its height (within 0.25 m), e.g. the walkway behind the crenellations; parapet
and merlon tops are higher and excluded. Every AI mesh vertex higher than --min-z that lies on or
within --reach metres (horizontally) of such a floor (and within 3 m in height) is moved onto the
nearest floor point, 0.25 m inside the edge, at floor height + --offset. Raised vertices farther
away but still within 6 m of a wall are "in the air" (e.g. the roof of a removed gatehouse).
Faces lying completely above --min-z are deleted if they collapse (less than 20 % of their area
left and under 1 m2) or contain a vertex in the air; then unused edges and vertices go too. Faces
that reach below --min-z (stairs, ramps, ladders) are never deleted, only their upper ends move.
Backs the file up to <module>/sco_backups/<scene>/ first.
--png draws the result from above: floors green, AI mesh red, moved vertices yellow, deleted faces
blue, vertices left in the air (too far from a floor) magenta.
"""
import math
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(os.path.dirname(HERE), "scene_props"),    # brfany (puts brf_tool on the path)
           os.path.join(os.path.dirname(HERE), "map_icons")):     # render (previews)
    if _p not in sys.path:
        sys.path.insert(1, _p)
import brfany  # noqa: E402,F401
import brf_tool  # noqa: E402
from sco_replace import backup, read_sco, write_sco  # noqa: E402


# --- AI mesh (first block after the objects) -------------------------------------------------------

def read_ai(tail):
    size, nv = struct.unpack_from("<II", tail, 0)
    o = 8
    verts = [list(struct.unpack_from("<3f", tail, o + 12 * i)) for i in range(nv)]
    o += 12 * nv
    ne, = struct.unpack_from("<I", tail, o); o += 4
    edges = [list(struct.unpack_from("<5i", tail, o + 20 * i)) for i in range(ne)]
    o += 20 * ne
    nf, = struct.unpack_from("<I", tail, o); o += 4
    faces = []
    for _ in range(nf):
        n, = struct.unpack_from("<I", tail, o)
        vs = list(struct.unpack_from(f"<{n}I", tail, o + 4))
        es = list(struct.unpack_from(f"<{n}I", tail, o + 4 + 4 * n))
        extra = tail[o + 4 + 8 * n:o + 12 + 8 * n]
        if extra[:4] != b"\x01\x00\x00\x00":
            raise SystemExit("unknown AI face layout")
        faces.append([vs, es, extra])
        o += 12 + 8 * n
    if o != size + 4:
        raise SystemExit(f"AI mesh size mismatch ({o} != {size + 4})")
    return verts, edges, faces, tail[o:]


def write_ai(verts, edges, faces, rest):
    body = [struct.pack("<I", len(verts))] + [struct.pack("<3f", *v) for v in verts]
    body += [struct.pack("<I", len(edges))] + [struct.pack("<5i", *e) for e in edges]
    body.append(struct.pack("<I", len(faces)))
    for vs, es, extra in faces:
        body += [struct.pack("<I", len(vs)), struct.pack(f"<{len(vs)}I", *vs),
                 struct.pack(f"<{len(es)}I", *es), extra]
    body = b"".join(body)
    return struct.pack("<I", len(body)) + body + rest


def compact(verts, edges, faces):
    """Drop edges and vertices no face uses; renumber."""
    used_e = sorted({e for f in faces for e in f[1]})
    used_v = sorted({v for f in faces for v in f[0]})
    emap = {e: i for i, e in enumerate(used_e)}
    vmap = {v: i for i, v in enumerate(used_v)}
    nedges = []
    for e in used_e:
        x = list(edges[e])
        x[1], x[2] = vmap[x[1]], vmap[x[2]]
        # the faces of an edge are recomputed by the engine on loading (as the builders write them)
        x[0], x[3], x[4] = -1, -1, -1
        nedges.append(x)
    nfaces = [[[vmap[v] for v in vs], [emap[e] for e in es], extra] for vs, es, extra in faces]
    return [verts[v] for v in used_v], nedges, nfaces


# bodies of the game's CommonRes that block soldiers: half length, half depth, lowest and highest z
NATIVE = {"bo_barrier_20m": (10, .15, -2, 3), "bo_barrier_4m": (2, .02, -1.25, 1.25), "bo_barrier_box": (.25, .25, -.25, .25)}


# --- collision bodies -----------------------------------------------------------------------------

def _polys(r, out, parts=None):
    """Polygons of a body into out; with parts, also every solid piece: ("manifold", corner
    points, its polygons) or ("face", polygon, [polygon]) for single faces."""
    kind = r.tag()
    if kind == "composite":
        for _ in range(r.u32()):
            _polys(r, out, parts)
    elif kind == "sphere":
        r.skip(20)
    elif kind == "capsule":
        r.skip(32)
    elif kind == "face":
        n = r.u32()
        poly = [struct.unpack_from("<3f", r.d, r.p + 12 * i) for i in range(n)]
        out.append(poly)
        if parts is not None:
            parts.append(("face", poly, [poly]))
        r.skip(12 * n + 4)
    elif kind == "manifold":
        n = r.u32()
        pts = [struct.unpack_from("<3f", r.d, r.p + 12 * i) for i in range(n)]
        r.skip(12 * n)
        faces = []
        for _ in range(r.u32()):
            r.skip(8)
            m = r.u32()
            faces.append([pts[i] for i in struct.unpack_from(f"<{m}I", r.d, r.p)])
            r.skip(4 * m)
        out += faces
        if parts is not None:
            parts.append(("manifold", pts, faces))
    else:
        raise ValueError(kind)


def body_polys(module, names, parts=None):
    """{body name: polygons}; with a dict parts, also {body name: solid pieces} (see _polys)."""
    res, skip = {}, {"rfver ": lambda r: r.u32(), "texture": brf_tool.read_texture,
                     "shader": brf_tool.read_shader, "material": brf_tool.read_material,
                     "mesh": brf_tool.skip_mesh, "skeleton": brf_tool.skip_skeleton,
                     "skeleton_anim": brf_tool.skip_skeleton_anim}
    # module resources first, then the game's CommonRes (native bodies such as bobarrel)
    folders = [os.path.join(module, "Resource"),
               os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(module))), "CommonRes")]
    files = [os.path.join(d, f) for d in folders if os.path.isdir(d)
             for f in sorted(os.listdir(d)) if f.lower().endswith(".brf")]
    for path in files:
        f = os.path.basename(path)
        r = brf_tool.Reader(open(path, "rb").read(), path)
        try:
            while r.p < len(r.d):
                t = r.tag()
                if t == "end":
                    break
                if t != "body":
                    skip[t](r)
                    continue
                for _ in range(r.u32()):
                    name = r.tag()
                    out, pp = [], []
                    _polys(r, out, pp)
                    if name in names and name not in res:
                        res[name] = out
                        if parts is not None:
                            parts[name] = pp
        except Exception as e:  # unreadable BRF: skip, but say so
            print(f"warning: {f}: {e}")
    for name in set(names) & set(NATIVE):         # no game folder beside the module (cloud): CommonRes is missing
        if name not in res:
            (x, y, z0, z1) = NATIVE[name]
            pts = [(i * x, j * y, z) for z in (z0, z1) for j in (-1, 1) for i in (-1, 1)]
            res[name] = [[pts[i] for i in f] for f in ((4, 5, 7, 6), (0, 2, 3, 1), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
            if parts is not None:
                parts[name] = [("manifold", pts, res[name])]
    missing = sorted(set(names) - set(res) - {"0", "none"})
    if missing:
        print("WARNING: no collision body found, the AI mesh runs through these props: " + ", ".join(missing))
    return res


def normal(poly):
    a, b, c = poly[0], poly[1], poly[2]
    u = [b[k] - a[k] for k in range(3)]
    v = [c[k] - a[k] for k in range(3)]
    n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    ln = math.sqrt(sum(q * q for q in n))
    return [q / ln for q in n] if ln > 1e-9 else None


def floor_polys(polys):
    """Upward polygons at the lowest top level above half the body height."""
    zmax = max(p[2] for poly in polys for p in poly)
    zmin = min(p[2] for poly in polys for p in poly)
    ups = [poly for poly in polys if (normal(poly) or [0, 0, 0])[2] > 0.9]
    tops = [poly for poly in ups if sum(p[2] for p in poly) / len(poly) > (zmin + zmax) / 2]
    if not tops:
        return []
    low = min(sum(p[2] for p in poly) / len(poly) for poly in tops)
    return [poly for poly in tops if sum(p[2] for p in poly) / len(poly) <= low + 0.25]


# --- geometry -------------------------------------------------------------------------------------

def inside(x, y, poly):
    res = False
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            res = not res
    return res


def nearest_on(x, y, poly):
    best = None
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ll = dx * dx + dy * dy
        t = 0 if ll < 1e-12 else max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / ll))
        q = (a[0] + t * dx, a[1] + t * dy)
        d = math.hypot(q[0] - x, q[1] - y)
        if best is None or d < best[0]:
            best = (d, q)
    return best


def height(x, y, poly):
    n = normal(poly)
    a = poly[0]
    return a[2] - (n[0] * (x - a[0]) + n[1] * (y - a[1])) / n[2]


def area2(pts):
    return abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                   for i in range(len(pts)))) / 2


# --- main -----------------------------------------------------------------------------------------

def main():
    args = sys.argv[1:]
    opt = {"--min-z": 8.0, "--offset": 0.4, "--reach": 3.0, "--png": None}
    dry = "--dry-run" in args
    args = [a for a in args if a != "--dry-run"]
    for k in list(opt):
        if k in args:
            i = args.index(k)
            opt[k] = args[i + 1] if k == "--png" else float(args[i + 1])
            del args[i:i + 2]
    module, sco, rx = args[0], args[1], re.compile(args[2])
    min_z, offset, reach, margin, near = opt["--min-z"], opt["--offset"], opt["--reach"], 0.25, 6.0

    start, objs, tail = read_sco(open(sco, "rb").read())
    props = [(i, ob) for i, ob in enumerate(objs) if ob["type"] == 0 and ob["name"].startswith("spr_")
             and rx.fullmatch(ob["name"][4:])]
    bodies = body_polys(module, {"bo_" + ob["name"][4:] for _, ob in props})
    floors = []  # (object index, world polygon)
    for i, ob in props:
        name = "bo_" + ob["name"][4:]
        if name not in bodies:
            print(f"warning: no body {name}")
            continue
        ax = [ob["rot"][0:3], ob["rot"][3:6], ob["rot"][6:9]]
        for poly in floor_polys(bodies[name]):
            floors.append((i, [[ob["pos"][j] + sum(ax[k][j] * ob["scale"][k] * p[k] for k in range(3))
                                for j in range(3)] for p in poly]))
    print(f"{len(props)} props, {len(floors)} floor polygons")

    verts, edges, faces, rest = read_ai(tail)
    old = [list(v) for v in verts]
    moved, stranded = set(), set()
    for vi, (x, y, z) in enumerate(verts):
        if z <= min_z:
            continue
        cands = [(i, p) for i, p in floors if abs(height(x, y, p) - z) < 3 or abs(p[0][2] - z) < 3]
        hit = next((p for _, p in cands if inside(x, y, p)), None)
        if hit is not None:
            verts[vi] = [x, y, height(x, y, hit) + offset]
            moved.add(vi)
            continue
        best = None
        for _, p in cands:
            d, q = nearest_on(x, y, p)
            if best is None or d < best[0]:
                best = (d, q, p)
        if best is None or best[0] > reach:
            # left in the air only if it is near a wall at all (not e.g. terrain on a hill)
            if any(inside(x, y, p) or nearest_on(x, y, p)[0] <= near for _, p in floors):
                stranded.add(vi)
            continue
        d, q, p = best
        ux, uy = (q[0] - x) / d, (q[1] - y) / d
        nx, ny = q[0] + ux * margin, q[1] + uy * margin
        if not inside(nx, ny, p):
            nx, ny = q
        verts[vi] = [nx, ny, height(nx, ny, p) + offset]
        moved.add(vi)

    keep, dropped = [], []
    for f in faces:
        vs = f[0]
        on_top = all(old[v][2] > min_z for v in vs)  # never touch ramps, stairs or ladders
        if on_top and any(v in stranded for v in vs):
            dropped.append(f)
            continue
        if on_top and any(v in moved for v in vs):
            a0 = area2([old[v] for v in vs])
            a1 = area2([verts[v] for v in vs])
            if a1 < 1.0 and a1 < 0.2 * a0:
                dropped.append(f)
                continue
        keep.append(f)
    print(f"AI mesh: {len(verts)} vertices, {len(faces)} faces")
    print(f"moved {len(moved)} vertices, deleted {len(dropped)} collapsed faces, "
          f"{len(stranded)} raised vertices too far from any floor (left as they are)")
    for v in sorted(stranded):
        print(f"   in the air: vertex {v} at ({old[v][0]:.1f}, {old[v][1]:.1f}, {old[v][2]:.1f})")

    if opt["--png"]:
        draw(opt["--png"], floors, verts, old, keep, dropped, moved, stranded, min_z)
    if dry:
        return
    verts2, edges2, faces2 = compact(verts, edges, keep)
    data = write_sco(start, objs, write_ai(verts2, edges2, faces2, rest))
    check = read_ai(read_sco(data)[2])
    assert len(check[0]) == len(verts2) and len(check[2]) == len(faces2) and check[3] == rest
    bak = backup(sco, "before_aimesh")
    open(sco, "wb").write(data)
    print(f"written {sco}: {len(verts2)} vertices, {len(faces2)} faces (backup {bak})")


def draw(path, floors, verts, old, keep, dropped, moved, stranded, min_z, scale=10):
    import numpy as np
    from render import png
    pts = [p for _, poly in floors for p in poly] + [old[v] for v in moved | stranded]
    x0, x1 = min(p[0] for p in pts) - 5, max(p[0] for p in pts) + 5
    y0, y1 = min(p[1] for p in pts) - 5, max(p[1] for p in pts) + 5
    w, h = int((x1 - x0) * scale), int((y1 - y0) * scale)
    img = np.full((h, w, 3), 30, np.uint8)

    def px(p):
        return (p[0] - x0) * scale, (y1 - p[1]) * scale

    def fill(poly, col):
        q = [px(p) for p in poly]
        ya, yb = max(int(min(c[1] for c in q)), 0), min(int(max(c[1] for c in q)) + 1, h)
        xa, xb = max(int(min(c[0] for c in q)), 0), min(int(max(c[0] for c in q)) + 1, w)
        for yy in range(ya, yb):
            for xx in range(xa, xb):
                if inside(xx + 0.5, yy + 0.5, q):
                    img[yy, xx] = col

    def line(a, b, col):
        (ax_, ay), (bx, by) = px(a), px(b)
        n = int(max(abs(bx - ax_), abs(by - ay), 1))
        for t in range(n + 1):
            xx, yy = int(ax_ + (bx - ax_) * t / n), int(ay + (by - ay) * t / n)
            if 0 <= xx < w and 0 <= yy < h:
                img[yy, xx] = col

    def dot(p, col):
        xx, yy = (int(c) for c in px(p))
        if 2 <= xx < w - 2 and 2 <= yy < h - 2:
            img[yy - 2:yy + 3, xx - 2:xx + 3] = col

    for _, poly in floors:
        fill(poly, (40, 120, 40))
    for vs, _, _ in dropped:
        for j in range(len(vs)):
            line(old[vs[j]], old[vs[(j + 1) % len(vs)]], (80, 120, 255))
    for vs, _, _ in keep:
        if max(verts[v][2] for v in vs) > min_z - 3:
            for j in range(len(vs)):
                line(verts[vs[j]], verts[vs[(j + 1) % len(vs)]], (255, 60, 60))
    for v in moved:
        dot(verts[v], (255, 230, 0))
    for v in stranded:
        dot(old[v], (255, 0, 255))
    png(path, img)
    print(f"preview {path}")


if __name__ == "__main__":
    main()
