"""A small AI mesh for generated scenes: a balanced quadtree of squares over the walkable ground.

The vector builder of tools/aimesh (6 m grid, outlines of props) makes 27,000 vertices on a
1 km scene, and the game's AI mesh editor crashes on that ("max number of vertices").  A generated
scene has no props, so the mesh only has to keep soldiers out of deep water and off cliffs: big
squares where the ground is flat, small ones where it bends.

    * the scene minus the 8 m border is divided into cells of about one terrain face;
    * a cell is walkable if the ground in it is not deeper than 1 m under the water and not steeper
      than 45 degrees;
    * squares of 2^k x 2^k cells (up to --ai-max-cell metres) are used wherever all their cells are
      walkable and the ground stays within `tol` of the square's own surface and the square is flat;
    * neighbouring squares differ by at most one level, so a side has at most one extra point (the
      midpoint of the finer side) and a square becomes a quad, three triangles or two quads;
    * every vertex lies 0.25 m above the ground, as in meshes made in the game's editor.

Faces have 3 or 4 vertices, are convex and counter-clockwise; no edge has more than two faces and
the mesh is one connected piece (smaller leftovers are dropped and reported).
"""
import math

import numpy as np

import paths  # noqa: F401  (tools/aimesh on the path)
import aimesh_common as C
import terraingen

OFFSET = C.OFFSET            # AI vertices above the ground
TOL = 0.6                    # a square may be this far from the ground (the AI's step height)
TWIST = 0.5                  # a quad's fourth corner may be this far off the plane of the other three
MIN_PART = 100.0             # leftover pieces smaller than this (m2) are dropped


TOLS = (0.6, 0.8, 1.0, 1.25, 1.5, 1.8, 2.2, 2.7, 3.3)   # tried in turn until the vertex budget is met


def build(module, sco_path, code, water_level=None, max_cell=32.0, budget=7500, tol=None,
          verbose=True, flags=C.SF_GENERATE):
    """Quadtree AI mesh of a generated scene.  Returns {'verts', 'faces', 'errors', 'info'};
    verts are (x, y, z) tuples, faces lists of vertex indices (counter-clockwise).  Nothing is
    written.

    The game's AI mesh editor crashes on meshes with too many vertices (the 500 m battle scenes that
    open have 6,600-7,700), so with `budget` the finest tolerance of TOLS that stays within it is
    used (how far a square may lie from the ground, metres); `tol` fixes it instead.
    """
    terr = terraingen.Terrain(code)
    terr.apply_sco(sco_path)
    tried = [tol] if tol else list(TOLS)
    res = None
    for t in tried:
        res = _mesh(terr, water_level, max_cell, t, verbose=False)
        if not tol and res["info"]["verts"] <= budget:
            break
    if not tol and res["info"]["verts"] > budget:
        res["errors"].append(f"the AI mesh has {res['info']['verts']} vertices at the coarsest "
                             f"tolerance ({tried[-1]} m), over the budget of {budget}")
    if verbose:
        i = res["info"]
        lvl = ", ".join(f"{(1 << L) * i['cell'][0]:.0f} m x{n}" for L, n in i["levels"].items())
        print(f"AI quadtree: {i['verts']} vertices, {i['faces']} faces, squares may lie {i['tol']:g} m "
              f"off the ground; {lvl}; walkable {i['walk_area']:.0f} m2")
    return res


def _mesh(terr, water_level, max_cell, TOL, verbose=True):
    sx, sy = float(terr.size[0]), float(terr.size[1])
    face = float(terr.detail)
    water = float(water_level) if water_level is not None else -1e9
    B = C.BORDER
    ncx = max(1, int(round((sx - 2 * B) / face)))
    ncy = max(1, int(round((sy - 2 * B) / face)))
    cw, ch = (sx - 2 * B) / ncx, (sy - 2 * B) / ncy

    # heights on a lattice of half cells
    xs = B + np.arange(2 * ncx + 1) * cw / 2.0
    ys = B + np.arange(2 * ncy + 1) * ch / 2.0
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    H = terr.height(gx, gy)

    # walkable lattice points: not deep water, and not steeper than 45 degrees to any neighbour
    pt_ok = H >= water - C.WADE
    for ax, run in ((0, cw / 2.0), (1, ch / 2.0)):
        d = np.abs(np.diff(H, axis=ax)) / run
        bad = d > C.MAX_SLOPE
        if ax == 0:
            pt_ok[:-1, :] &= ~bad
            pt_ok[1:, :] &= ~bad
        else:
            pt_ok[:, :-1] &= ~bad
            pt_ok[:, 1:] &= ~bad
    # a cell is walkable if all nine of its lattice points are
    cell_ok = np.ones((ncx, ncy), bool)
    for a in range(3):
        for b in range(3):
            cell_ok &= pt_ok[a:a + 2 * ncx:2, b:b + 2 * ncy:2]

    maxL = max(0, int(math.floor(math.log2(max(max_cell / max(cw, ch), 1.0)) + 1e-9)))
    twist = max(TWIST, TOL)         # a quad may be twisted as far as it may lie off the ground

    def flat(i0, j0, s):
        """Is the square of s x s cells at (i0, j0) flat enough to be one quad?"""
        sub = H[2 * i0:2 * (i0 + s) + 1, 2 * j0:2 * (j0 + s) + 1]
        z00, z10, z01, z11 = sub[0, 0], sub[-1, 0], sub[0, -1], sub[-1, -1]
        if abs(z00 - z10 - z01 + z11) > twist:
            return False
        u = np.linspace(0.0, 1.0, sub.shape[0])[:, None]
        v = np.linspace(0.0, 1.0, sub.shape[1])[None, :]
        bil = z00 * (1 - u) * (1 - v) + z10 * u * (1 - v) + z01 * (1 - u) * v + z11 * u * v
        return float(np.abs(sub - bil).max()) <= TOL

    # ---- leaves, largest squares first ------------------------------------------------------------
    lev = np.full((ncx, ncy), -1, np.int8)
    for L in range(maxL, 0, -1):
        s = 1 << L
        for i0 in range(0, ncx - s + 1, s):
            for j0 in range(0, ncy - s + 1, s):
                if (lev[i0:i0 + s, j0:j0 + s] >= 0).any() or not cell_ok[i0:i0 + s, j0:j0 + s].all():
                    continue
                if flat(i0, j0, s):
                    lev[i0:i0 + s, j0:j0 + s] = L
    lev[(lev < 0) & cell_ok] = 0

    # ---- balance: neighbouring squares differ by at most one level ---------------------------------
    def leaves():
        out, seen = [], np.zeros((ncx, ncy), bool)
        ii, jj = np.nonzero((lev >= 0) & ~seen)
        for i0, j0 in zip(ii.tolist(), jj.tolist()):
            if seen[i0, j0]:
                continue
            L = int(lev[i0, j0])
            s = 1 << L
            seen[i0:i0 + s, j0:j0 + s] = True
            out.append((i0, j0, L))
        return out

    for _ in range(12):
        changed = 0
        for i0, j0, L in leaves():
            if L < 2:
                continue
            s = 1 << L
            nb = []
            if i0 > 0:
                nb.append(lev[i0 - 1, j0:j0 + s])
            if i0 + s < ncx:
                nb.append(lev[i0 + s, j0:j0 + s])
            if j0 > 0:
                nb.append(lev[i0:i0 + s, j0 - 1])
            if j0 + s < ncy:
                nb.append(lev[i0:i0 + s, j0 + s])
            low = min((int(v[v >= 0].min()) for v in nb if (v >= 0).any()), default=L)
            if low <= L - 2:
                lev[i0:i0 + s, j0:j0 + s] = L - 1
                changed += 1
        if not changed:
            break
    else:
        raise RuntimeError("quadtree balancing did not settle")
    lv = leaves()

    # ---- vertices and faces ------------------------------------------------------------------------
    nodes = set()
    for i0, j0, L in lv:
        s = 1 << L
        nodes.update(((i0, j0), (i0 + s, j0), (i0 + s, j0 + s), (i0, j0 + s)))
    verts, vid = [], {}

    def vertex(a, b):
        k = (a, b)
        if k not in vid:
            x, y = B + a * cw, B + b * ch
            z = float(terr.height(np.array([x]), np.array([y]))[0]) + OFFSET
            vid[k] = len(verts)
            verts.append((x, y, z))
        return vid[k]

    def at(x, y):
        return float(terr.height(np.array([x]), np.array([y]))[0]) + OFFSET

    faces = []
    for i0, j0, L in lv:
        s = 1 << L
        ring = [(i0, j0)]
        ring += [(a, j0) for a in range(i0 + 1, i0 + s) if (a, j0) in nodes]
        ring += [(i0 + s, j0)]
        ring += [(i0 + s, b) for b in range(j0 + 1, j0 + s) if (i0 + s, b) in nodes]
        ring += [(i0 + s, j0 + s)]
        ring += [(a, j0 + s) for a in range(i0 + s - 1, i0, -1) if (a, j0 + s) in nodes]
        ring += [(i0, j0 + s)]
        ring += [(i0, b) for b in range(j0 + s - 1, j0, -1) if (i0, b) in nodes]
        ids = [vertex(*p) for p in ring]
        h = len(ring) - 4
        if h == 0:
            z = [verts[k][2] for k in ids]
            if abs(z[0] - z[1] + z[2] - z[3]) <= twist:
                faces.append(ids)
            else:
                # twisted quad: two triangles along the diagonal whose midpoint is nearer the ground
                cx, cy = B + (i0 + s / 2.0) * cw, B + (j0 + s / 2.0) * ch
                zc = at(cx, cy)
                if abs((z[0] + z[2]) / 2 - zc) <= abs((z[1] + z[3]) / 2 - zc):
                    faces += [[ids[0], ids[1], ids[2]], [ids[0], ids[2], ids[3]]]
                else:
                    faces += [[ids[0], ids[1], ids[3]], [ids[1], ids[2], ids[3]]]
            continue
        corners = [k for k, p in enumerate(ring) if p in ((i0, j0), (i0 + s, j0), (i0 + s, j0 + s), (i0, j0 + s))]
        mids = [k for k in range(len(ring)) if k not in corners]
        if h == 1:
            m = mids[0]
            n = len(ids)
            faces += [[ids[m], ids[(m + 1) % n], ids[(m + 2) % n]],
                      [ids[m], ids[(m + 2) % n], ids[(m + 3) % n]],
                      [ids[m], ids[(m + 3) % n], ids[(m + 4) % n]]]
            continue
        if h == 2 and (mids[1] - mids[0]) == 3:
            # midpoints on opposite sides: two quads (the ring is c0 m c1 c2 m c3 or c0 c1 m c2 c3 m)
            a, b = mids
            n = len(ids)
            faces += [[ids[(a + k) % n] for k in range(4)], [ids[(b + k) % n] for k in range(4)]]
            continue
        # anything else: a fan round a point in the middle (counter-clockwise like the ring)
        cx, cy = B + (i0 + s / 2.0) * cw, B + (j0 + s / 2.0) * ch
        c = len(verts)
        verts.append((cx, cy, at(cx, cy)))
        for k in range(len(ids)):
            faces.append([c, ids[k], ids[(k + 1) % len(ids)]])

    # ---- checks, connected pieces ------------------------------------------------------------------
    errors = []
    edge_faces = {}
    for fi, f in enumerate(faces):
        if len(f) not in (3, 4):
            errors.append(f"face {fi} has {len(f)} vertices")
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            edge_faces.setdefault((min(a, b), max(a, b)), []).append(fi)
    over = [e for e, fs in edge_faces.items() if len(fs) > 2]
    if over:
        errors.append(f"{len(over)} edges have more than two faces")
    parent = list(range(len(faces)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for fs in edge_faces.values():
        for other in fs[1:]:
            parent[find(other)] = find(fs[0])

    def area(f):
        p = np.array([verts[k][:2] for k in f])
        return 0.5 * abs(float(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1))))
    groups = {}
    for fi, f in enumerate(faces):
        groups.setdefault(find(fi), []).append(fi)
    sizes = {r: sum(area(faces[i]) for i in m) for r, m in groups.items()}
    main = max(sizes, key=sizes.get) if sizes else None
    dropped = [(r, a) for r, a in sizes.items() if r != main]
    # a pocket cut off by a channel is harmless; a real part of the scene missing is not
    limit = max(MIN_PART, 0.01 * sizes.get(main, 0.0))
    big = [a for r, a in dropped if a >= limit]
    if big:
        errors.append(f"{len(big)} walkable pieces of {', '.join(f'{a:.0f}' for a in big)} m2 are not "
                      f"connected to the main mesh")
    elif dropped and verbose:
        print(f"AI quadtree: dropped {len(dropped)} walkable pocket(s) of "
              f"{sum(a for _, a in dropped):.0f} m2")
    keep = [fi for fi in range(len(faces)) if find(fi) == main] if main is not None else []
    used = sorted({v for fi in keep for v in faces[fi]})
    remap = {v: i for i, v in enumerate(used)}
    out_faces = [[remap[v] for v in faces[fi]] for fi in keep]
    out_verts = [verts[v] for v in used]

    area_total = sum(sizes.values())
    info = {"cells": int(cell_ok.sum()), "leaves": len(lv), "levels": {int(L): sum(1 for _, _, l in lv if l == L)
            for L in sorted({l for _, _, l in lv})}, "walk_area": float(sizes.get(main, 0.0)),
            "dropped": len(dropped), "dropped_area": float(sum(a for _, a in dropped)),
            "verts": len(out_verts), "faces": len(out_faces), "cell": (cw, ch), "area_total": area_total,
            "tol": TOL}
    return {"verts": out_verts, "faces": out_faces, "errors": errors, "info": info}
