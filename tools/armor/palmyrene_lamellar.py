"""Palmyrene officer's armour: lamellar cuirass with shoulder pieces, knotted cord, lappets and two tiers of pteruges over
a long-sleeved tunic and trousers.

    python palmyrene_lamellar.py <Resource folder with the source BRFs> <out.brf> [levels of detail, e.g. 0]

Shape of the body, sleeves and trousers from palmyran_lamellar_armor, moved to the sheet of palmyrene_cloth_tex.py. New: lamellae
(lamellar.py), shoulder pieces, sash, everything on the pteruges sheet. Cloak and arm guards as in musculata_statue.py.
"""
import os
import sys

import numpy as np

import lamellar as L
import musculata_statue as M
import palmyrene_cloth_tex as C
import pteruges as K
import skin as S
from simplify import simplify
from skin import unit

SOURCE, HEM = "palmyran_lamellar_armor", .533                    # row of the old picture where the cuirass ends
U0, U1, ROW, BEND = .0065, .7535, .0345, .87                    # its left and right edge, height of a row, bend of the straps
KNEE = .056                                                       # tips of the lappets below the edge


def source(src, ext=""):
    k = S.Skin.from_brf(src[SOURCE + ext]); k.col[:] = 1
    c, z = k.uv[k.tris].mean(1), k.pos[k.tris][..., 2]
    trunk = (c[:, 0] < .76) & (c[:, 1] > .33)
    guards = (c[:, 0] > .88) & (c[:, 1] > .6)
    s, v = L.split(k.keep(trunk), k.keep(trunk).uv[:, 1].copy(), HEM)
    up = v[s.tris].mean(1) > HEM
    body, skirt = s.keep(up), s.keep(~up)
    u = k.uv[k.tris]
    inside = (u[..., 0].min(1) > .56) & (u[..., 0].max(1) < .716) & (u[..., 1].max(1) < .11) & (z.max(1) < .76)   # old inner side of the skirt, replaced
    return body, k.keep(~trunk & ~guards & ~inside), skirt


def cuirass(body):
    """Thickness of the armour and weights that keep its lower edge with the straps."""
    b = body.copy()
    P = np.round(b.pos, 4); _, inv = np.unique(P, axis=0, return_inverse=True); inv = inv.ravel()
    n = np.zeros((inv.max() + 1, 3)); np.add.at(n, inv, b.nrm); n = unit(n)[inv]
    b.pos += n * (.007 * K.smooth(1.60 - b.pos[:, 2], .0, .06))[:, None]          # thickness of the armour, none at the neck
    low = (1 - K.smooth(b.pos[:, 2], 1.0, 1.09))[:, None]             # the lower edge goes with the straps
    b.w = b.w * (1 - low) + np.array([K.skirt_weights(p, .8) for p in b.pos]) * low
    return b


def hem(body):
    """Function angle -> point and normal of the lower edge."""
    p = body.pos[body.rim() & (body.pos[:, 2] < 1.1)]
    a = np.degrees(np.arctan2(p[:, 0], p[:, 1])); o = np.argsort(a); a, p = a[o], p[o]
    a, i = np.unique(a.round(2), return_index=True); p = p[i]
    r = np.hypot(p[:, 0], p[:, 1])

    def rim(q, back=0.0):
        f = lambda x: np.array([(np.interp(x, a, r, period=360) - back) * np.sin(np.radians(x)), (np.interp(x, a, r, period=360) - back) * np.cos(np.radians(x)), np.interp(x, a, p[:, 2], period=360)])
        t = f(q + 4) - f(q - 4)
        n = unit(np.array([-t[1], t[0], 0])); c = f(q)
        return c, n if n @ [c[0], c[1], 0] > 0 else -n
    return rim


def skirt(rim, lod):
    b, rng = S.Builder(), np.random.default_rng(5)
    top, knee = lambda a: rim(a)[0][2] - .004, lambda a: rim(a)[0][2] - KNEE
    n, cols = (24, 18, 18)[lod], (-1, 1)
    gap, out = ((-.016, -.004), (-.018, -.002), (-.016, .006))[lod]   # coarse straps need more room between the tiers
    weight = K.hanging(rim, KNEE, BEND)

    def place(a, z):                                              # straight from the edge to the bend
        e, (q, _) = rim(a, .003)[0], M.SKIRT.point(a, BEND)
        return e + (q - e) * np.clip((e[2] - z) / (e[2] - BEND), 0, 1)
    K.tier(b, M.SKIRT, n, knee, .722, gap, rng, shift=.5, columns=(-1, 1), steps=1, width=1.06, ao=(.35, .92), tuck=.005, bend=(BEND,) if lod < 2 else (), weight=weight, place=place, back=lod < 2)
    K.tier(b, M.SKIRT, n, top, .820, out, rng, columns=cols, steps=1, width=1.06, ao=(.35, .95), bend=(knee, BEND) if lod < 2 else (knee,), weight=weight, place=place, back=lod == 0)
    if lod < 2:
        K.ceiling(b, 12, lambda a, z: place(a, z) * [.98, .98, 1], lambda a: BEND, .30, weight)
    K.lappets(b, M.SKIRT, (26, 18, 14)[lod], lambda a: rim(a, .004), 1, [0, 4, 2, 6], 0, .014, weight, top=.12, down=-.004, reach=.050, ao=(.5, 1), detail=lod == 0, place=place, back=lod == 0)
    if lod < 2:
        ring = [rim(a, -.001) for a in np.arange(0, 360, (18, 30)[lod])]
        K.cord(b, [c + [0, 0, .002] for c, _ in ring], [n for _, n in ring], .0085, weight, .95, 2, closed=True, x0=992)
    return b.skin()


# lower end of a shoulder piece after the relief: depth, outer and inner edge as shares of the width from the outside
TONGUE = np.array([(0, 0, 1), (.17, .19, 1), (.44, .32, .97), (.71, .44, .91), (.88, .56, .83), (1, .67, .73)])
OUTER, INNER, STRAIGHT, TIP = .180, .084, -9, -31                 # sides on the chest, angles where the tongue begins and ends


def guards(body, lod, kind, k, cloak=False):
    """Shoulder pieces after the Palmyrene reliefs: a broad strip of lamellae with a leather edge comes over the shoulder and ends
    in a curved tongue. Its ring is tied to a ring on the cuirass. Returns lamellae, leather and metal."""
    plates, edge, metal, w = [], S.Builder(), S.Builder(), S.Later(body)
    over = ([14, 42, 72, 102, 128, 156, 184], [20, 62, 108, 146, 184], [34, 78, 124, 184])[lod]
    over = [a for a in over if a < 130 or not cloak]                # nothing comes through the back of the cloak
    tongue = TONGUE[([0, 1, 2, 3, 4, 5], [0, 2, 4, 5], [0, 3, 5])[lod]][::-1]
    steps = [(STRAIGHT + (TIP - STRAIGHT) * t, f0, f1) for t, f0, f1 in tongue] + [(a, 0, 1) for a in over]
    centre = np.array([0, -.035, 1.40])

    def ground(side, f, a):
        """Point on the cuirass: share of the width from the outside and angle over the shoulder."""
        a = np.radians(a); q = np.sin(max(a, 0)) ** 2
        x = OUTER + (INNER - OUTER) * f + .004 * q * (1 - 2 * f)
        d = np.array([0, np.cos(a), np.sin(a)])
        for x in (x, x - .012, x - .024):                            # beside the armhole there is no cuirass
            t = S.rays(np.array([centre + [side * x, 0, 0]]), d[None], body)[0]
            if np.isfinite(t):
                break
        return centre + [side * (OUTER + (INNER - OUTER) * f), 0, 0] + d * (t if np.isfinite(t) else .13)
    for side in (-1, 1):
        F = np.array([[f0, (f0 + f1) / 2, f1] for _, f0, f1 in steps])
        G = np.array([[ground(side, f, a) for f in row] for (a, _, _), row in zip(steps, F)])
        flat_rows = len(tongue)
        G[flat_rows:-1] = .5 * G[flat_rows:-1] + .25 * (G[flat_rows - 1:-2] + G[flat_rows + 1:])
        q, tri, _ = S.closest(G.reshape(-1, 3), body)
        face = unit(np.cross(body.pos[body.tris[:, 1]] - body.pos[body.tris[:, 0]], body.pos[body.tris[:, 2]] - body.pos[body.tris[:, 0]]))
        N = unit(face[tri].reshape(G.shape) + .8 * unit((G - centre) * [0, 1, 1]))
        flat = S.push_out((G + N * .014).reshape(-1, 3), body, (.013, .014, .016)[lod]).reshape(G.shape)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(flat[:, 1], axis=0), axis=1))]
        V = s / .040
        b = S.Builder(); UV, g = [], []
        out = np.array([side, 0, 0])
        for i in range(len(steps)):
            g.append([b.vert(flat[i, j], unit(N[i, j] - out * (j - 1) * .3), (0, 0), (.86, 1, .86)[j], w) for j in range(3)])
            UV += [(6 * f, V[i]) for f in F[i]]
        b.grid(g); UV = np.array(UV)
        plates.append(L.lay(b.skin(), UV[:, 0], UV[:, 1], kind))
        if lod == 2:
            continue
        last = len(steps) - 1
        loop = [(i, 0) for i in range(last, -1, -1)] + [(i, 2) for i in range(last + 1)] + [(last, 1), (last, 0)]
        P = np.array([flat[q] for q in loop]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        ribbon(edge, k, P - [N[q] * .003 for q in loop], [N[q] for q in loop], .017, .0085, w, d / d[-1] * .98, 3, part=C.EDGE)
        # ring on the tongue, ring on the cuirass, a tie between them
        up = np.array([0, 0, 1.0])
        spot = [ground(side, .70, STRAIGHT + (TIP - STRAIGHT) * t) for t in (.50, 1.17)]
        n = [unit(face[S.closest([p], body)[1][0]] + [0, .3, 0]) for p in spot]
        spot = [spot[0] + n[0] * .016, spot[1] + n[1] * .004]
        for p, m, size in zip(spot, n, (.0140, .0130)):
            one = S.sample_weights([p], body)[0]
            K.ring(metal, p, m, up, size, .0045, one, (8, 6)[lod])
        ribbon(edge, k, [spot[0] - up * .008 + n[0] * .003, (spot[0] + spot[1]) / 2 + n[0] * .010, spot[1] + up * .008 + n[1] * .003], [n[0], n[0], n[1]], .009, .004, w, [.1, .15, .2], 3, part=C.EDGE)
    return S.join(plates), edge.skin() if lod < 2 else None, metal.skin() if lod < 2 else None


def armholes(body):
    """Braid around the armholes."""
    b, w = S.Builder(), S.Later(body)
    edge = body.rim() & (body.pos[:, 2] > 1.3) & (np.abs(body.pos[:, 0]) > .17)
    for side in (-1, 1):
        i = np.nonzero(edge & (body.pos[:, 0] * side > 0))[0]
        p = body.pos[i]; c = p.mean(0)
        a = np.arctan2(p[:, 1] - c[1], p[:, 2] - c[2]).round(3)
        _, k = np.unique(a, return_index=True)
        out = unit(p[k] - c) * .7 + np.array([side * .7, 0, 0])
        K.cord(b, p[k] - [side * .002, 0, 0], out, .008, w, .9, 2, closed=True, x0=992)
    return b.skin()


def column_uv(k, f, part, y):
    """Point in the column of variant k that repeats sideways: f 0..1 across, y 0..1 from the top of a part."""
    return np.stack(np.broadcast_arrays((C.COLUMN_X + .5 + f * (C.COLUMN_W - 1)) / 1024, 1 - (k * C.STRIP + part[0] + .5 + y * (part[1] - 1)) / 1024), -1)


def dress(cloth, k):
    """UVs of sleeves, trousers and small caps on the strip of variant k."""
    s = cloth.copy(); x, y = s.uv[:, 0] * 1024, (1 - s.uv[:, 1]) * 1024
    out = np.zeros_like(s.uv); done = np.zeros(len(x), bool)
    for (x0, y0, w, h), to in ((C.SLEEVE, 0), (C.TROUSERS, C.TROUSERS_X)):
        q = (x > x0 - 2) & (x < x0 + w + 2) & (y > y0 - 2) & (y < y0 + h + 2)
        out[q] = np.c_[(x[q] - x0 + to) / 1024, 1 - (y[q] - y0 + k * C.STRIP) / 1024]; done |= q
    r = ~done                                                       # caps that close sleeves and legs, inside of the skirt
    out[r] = column_uv(k, .3 + .4 * (x[r] % 100) / 100, C.PLAIN, .3 + .4 * (y[r] % 100) / 100)
    q = r & (x > 800)                                               # closes the trouser legs
    out[q] = np.c_[(C.TROUSERS_X + 100 + x[q] % 100) / 1024, 1 - (k * C.STRIP + 100 + y[q] % 100) / 1024]
    s.uv = out
    return s


def around(b, k, ang, point, zs, ys, part, weight, shade, flip=False, light=lambda a: 1):
    """Rows zs (functions of the angle) around the body with one part of the sheet, evenly laid along each quarter."""
    fine = np.arange(0, 361, 2.0); q = np.array([point(a, zs[-1](a)) for a in fine])
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; way = lambda a, s=way: np.interp(a, fine, s)
    A_ = np.r_[ang, 360 + ang[0]]
    for a0, a1 in zip(A_, A_[1:]):
        lo = a0 // 90 * 90
        rows = []
        for z, y, s in zip(zs, ys, shade):
            r = []
            for a in (a0, a1):
                zz = z(a); p = point(a, zz)
                t = point(a + 4, zz) - point(a - 4, zz); d = point(a, zz + .01) - point(a, zz - .01)
                n = unit(np.cross(d, t)); n = n if n @ [p[0], p[1], 0] > 0 else -n
                f = (way(a) - way(lo)) / (way(lo + 90) - way(lo))
                r.append(b.vert(p, -n if flip else n, column_uv(k, f, part, y), s * light(a), weight(p)))
            rows.append(r)
        b.grid(rows)


def tunic_skirt(old, edge_at, lod, k):
    """Skirt of the tunic in clean rings with the shape of the old one, inside the straps and with their weights. Its inner side is cut
    from it, so both share the hem."""
    b = S.Builder(); weight = K.hanging(edge_at, KNEE, BEND)
    q = old.pos[old.rim() & (old.pos[:, 2] < .72)]; f = np.degrees(np.arctan2(q[:, 0], q[:, 1])) % 360; o = np.argsort(f)
    hem = lambda a: np.interp(a % 360, f[o], q[o, 2], period=360)

    def point(a, z):
        d = np.array([np.sin(np.radians(a)), np.cos(np.radians(a)), 0])
        r = S.rays(np.array([[0, 0, max(z, hem(a) + .003)]]), d[None], old)[0]
        c = edge_at(a)[0]; t = np.clip((c[2] - z) / (c[2] - BEND), 0, 1)       # the lower straps run straight from the edge to their bend
        line = np.hypot(c[0], c[1]) * (1 - t) + (M.SKIRT.r(a, BEND) - .016) * t
        front, back = K.smooth(d[1], .3, .9), K.smooth(-d[1], .2, .8) * K.smooth(z, .80, .88)
        return d * min(r, min(line, M.SKIRT.r(a, max(z, .66)) - .016) - .024 - .012 * front - .020 * back) + [0, 0, z]
    ang = np.arange(0, 360, (22.5, 30, 30)[lod]); band = lambda a: hem(a) + .060
    rows = [lambda a: edge_at(a)[0][2] - KNEE + .012, lambda a: BEND, band]
    around(b, k, ang, point, rows, [.04, .25, .97], C.PLAIN, weight, [1, 1, 1])
    around(b, k, ang, point, [band, hem], [.02, .98], C.HEM, weight, [1, 1])
    s = b.skin()
    return S.join([s, S.lining(s, BEND)])


def ribbon(b, k, P, N, wide, thick, weight, u, cols=4, shade=1.0, part=C.SASH):
    """Gathered cloth along P: wide across, thick outwards. u: place in the picture of the sash, whole numbers are its seams."""
    P, N, u = np.array(P, float), np.array(N, float), np.asarray(u, float)
    wide, thick, shade = (np.broadcast_to(np.asarray(q, float), len(P)) for q in (wide, thick, shade))
    d = unit(np.gradient(P, axis=0)); N = unit(N - d * (N * d).sum(1)[:, None]); T = np.cross(d, N)
    q = np.linspace(-1, 1, cols) * np.pi / 2 * .98
    for i in range(len(P) - 1):
        base = np.floor(min(u[i], u[i + 1]) + 1e-6); pair = []
        for j in (i, i + 1):
            row = []
            for a in q:
                n = unit(N[j] * np.cos(a) / wide[j] + T[j] * np.sin(a) / (2 * thick[j]))
                p = P[j] + T[j] * np.sin(a) * wide[j] / 2 + N[j] * np.cos(a) * thick[j]
                row.append(b.vert(p, n, column_uv(k, u[j] - base, part, .06 + .88 * (a / np.pi + .5)), shade[j] * (.62 + .38 * np.cos(a)), weight))
            pair.append(row)
        b.grid(pair)


def sash(body, k, lod):
    """Knotted sash (zona) of coloured cloth: two bights hang from the knot, the ends below it."""
    b, w = S.Builder(), S.Later(body)
    z0, front = 1.250, np.array([0, 1.0, 0])
    n = (16, 16, 12)[lod]                                          # four pieces for one length of the picture
    P, N = M.ring(body, z0, n)
    P, N = np.r_[P, P[:1]], np.r_[N, N[:1]]
    f = np.arange(n + 1) / n * 2 * np.pi
    P[:, 2] += -.006 * np.cos(f) + .003 * np.sin(3 * f)
    # the first and the last row meet behind the knot
    ribbon(b, k, P + N * (.001, .003, .006)[lod], N, np.r_[.030, .040 + .004 * np.sin(np.arange(n - 1) * 1.7), .030], .012, w, np.arange(n + 1) / 4, 3)
    if lod == 2:
        return b.skin()
    on = lambda x, z, out: M.front(body, x, z, out)
    for side in (-1, 1):
        # bight: out from the knot, round and back to it
        pts = [(.005, .005, .014), (.022, .004, .017), (.037, -.012, .016), (.041, -.036, .013), (.032, -.055, .011), (.019, -.047, .010), (.010, -.024, .012), (.003, -.004, .012)]
        few = range(8) if lod == 0 else [0, 2, 4, 6]
        pts, wide, dark = ([q[i] for i in few] for q in (pts, (.016, .023, .026, .026, .024, .020, .016, .013), (.7, 1, 1, 1, .9, .7, .55, .5)))
        ribbon(b, k, [on(side * x, z0 + z * (1.0 if side > 0 else 1.12), o) for x, z, o in pts], [front] * len(pts), wide, .009, w,
               .08 + np.linspace(0, .84, len(pts)), 3, dark)
        # end
        low = .104 if side > 0 else .088
        pts = [(.002, -.004, .012), (.010, -.030, .010), (.016, -.066, .007), (.020 + .004 * side, -low, .007)]
        ribbon(b, k, [on(side * x, z0 + z, o) for x, z, o in pts], [front] * 4, (.014, .020, .026, .032), (.007, .006, .005, .004), w, .1 + np.linspace(0, .5, 4), 3, (.55, .8, .95, 1))
    pts = [(0, .021, .006), (0, .013, .017), (0, -.008, .018), (0, -.020, .007)]
    ribbon(b, k, [on(x + .001, z0 + z, o) for x, z, o in pts], [unit([0, .5, 1]), unit([0, 1, .4]), unit([0, 1, -.3]), unit([0, .5, -1])], (.026, .032, .030, .022), .010, w, .2 + np.linspace(0, .3, 4), 4)
    return b.skin()


def fit_cloth(cloth, body):
    """The sleeves reach into the armholes."""
    p, rim = cloth.pos, cloth.rim()
    edge = body.pos[body.rim()]
    arm = rim & (p[:, 2] > 1.3) & (np.abs(p[:, 0]) < .26)
    hole = edge[edge[:, 2] > 1.3]
    q = hole[np.linalg.norm(p[arm][:, None] - hole[None], axis=2).argmin(1)]
    p[arm] = q - np.sign(q[:, :1]) * [.025, 0, 0]
    return cloth


def rows(body):
    """Row of the lamellae at every vertex: level around the waist, along the old picture at the hem and over the chest."""
    z, v = body.pos[:, 2], body.uv[:, 1]
    s = (z > 1.0) & (z < 1.40)
    level = np.polyval(np.polyfit(z[s], v[s], 3), z)
    k = K.smooth(z, 1.01, 1.05) * (1 - K.smooth(z, 1.31, 1.40))
    return (v + (level - v) * k - HEM) / ROW


def over_back(mantle, body, lod):
    """The upper part of the cloak lies on the shoulder blades and moves with them, or the cuirass comes through."""
    p = mantle.pos
    up = K.smooth(p[:, 2], 1.10, 1.32) * (p[:, 1] < -.02)
    q = S.push_out(p, body, (.030, .036, .046)[lod])
    move = up.copy(); move[:(13, 11, 7)[lod]] = 0                     # the first row is turned in at the neck and stays there
    p += (q - p) * move[:, None]
    w = S.sample_weights(p, body)
    mantle.w = mantle.w * (1 - .85 * up[:, None]) + w * .85 * up[:, None]
    return mantle


def base(src, ext, k, full=False, heavy=False):
    """Cuirass, edge and tunic of one level of detail."""
    body, cloth, tail = source(src, ext); lod = ("", ".lod1", ".lod2").index(ext)
    if not full:
        body, cloth = (simplify(q, f[lod], joints=j) for q, f, j in ((body, (.66, .80, 1), .012), (cloth, (.66, .76, 1) if heavy else (.55, .70, 1), .040)))
    body = cuirass(body)
    rim = hem(body)
    return body, rim, S.join([fit_cloth(dress(cloth, k), body), tunic_skirt(tail, rim, lod, k)])


def build(src, lod, k, plates, strips, cloak=False, heavy=False):
    ext = ("", ".lod1", ".lod2")[lod]
    get = lambda n: S.Skin.from_brf(src[n])
    body, rim, cloth = base(src, ext, k, heavy=heavy)              # under iron sleeves a coarser tunic comes through
    body0, _, cloth0 = base(src, "", k)
    strip, edge, metal = guards(body0, lod, strips, k, cloak)
    U = (body.uv[:, 0] - U0) / (U1 - U0) * L.PLATES[plates] * 3
    scales = S.join([L.lay(body, U, rows(body), plates), strip])
    solid, under, parts = S.join([body0, cloth0]), None, {}
    if heavy:                                                     # iron from below the straps on, the tunic only in the armhole
        cut = lambda s, x, far: s.keep((np.abs(s.pos[s.tris][..., 0]).max(1) > x) == far)
        parts["arms"], iron0 = cut(get(f"{M.ARMS}{ext}.1"), .285, True), cut(get(f"{M.ARMS}.1"), .20, True)
        under = S.join([body0, cut(cloth0, .215, False), iron0])
        parts["arms"] = simplify(parts["arms"], (.62, .75, 1)[lod], limit=.022)
        for x in (-.310, .310):                                   # no sleeves under the iron
            cloth, _ = L.split(cloth, cloth.pos[:, 0].copy(), x)
        cloth = cloth.keep(np.abs(cloth.centre()[:, 0]) < .310)
    straps = [skirt(rim, lod), M.shoulders(lod, solid, under, cloak)] + ([armholes(body), metal] if lod < 2 else [])
    if cloak:
        ground = S.join([solid, guards(body0, 0, strips, k, cloak)[0]])
        b = S.Builder(); M.mantle(b, lod, get(f"{M.CAPE}.1"))
        parts["cape"] = S.join([over_back(b.skin(), body0, lod), M.cloak(lod, ground, lambda x, z: M.front(body0, x, z, .030)[1])])
        straps.append(M.pin(lod, ground))
    parts.update(scales=scales, straps=S.join(straps))
    c = cloth.centre(); test = np.nonzero((c[:, 2] > 1.02) & (np.abs(c[:, 0]) < .30))[0]
    q = cloth.copy(); q.tris = q.tris[test]
    hidden = np.zeros(len(c), bool); hidden[test[~S.visible(q, S.join([cloth, *parts.values()]), 90)]] = True
    parts["cloth"] = S.join([cloth.keep(~hidden), sash(body if lod == 2 else body0, k, lod)] + ([edge] if edge else []))
    world = S.join(list(parts.values()))
    for name, dark in (("scales", .45), ("cloth", .60), ("straps", .55), ("cape", .35), ("arms", .30)):
        if name in parts:
            q = parts[name]; q.col = np.clip(q.col * (1 - dark * S.occlusion(q, world, n=24))[:, None] * 1.04, 0, 1)
    return parts


def look(k, plates, strips, cape=None, heavy=False):
    """k: strip of the cloth sheet, plates and strips: lamellae of the cuirass and of the shoulder pieces."""
    m = dict(scales="lamellar_acan", cloth="palmyrene_cloth", straps="pteruges_white")
    m.update(dict(cape=cape) if cape else {}, **(dict(arms="iron_simple") if heavy else {}))
    return dict(k=k, plates=plates, strips=strips, cloak=bool(cape), heavy=heavy), m


ARMOURS = {"palmyrene_lamellar_1": look(0, L.IRON, L.BRONZE, "cape_optio"),
           "palmyrene_lamellar_2": look(1, L.BRONZE, L.GILT, "cape_legio"),
           "palmyrene_lamellar_3": look(2, L.BRONZE, L.GILT),
           "palmyrene_lamellar_heavy_1": look(0, L.IRON, L.BRONZE, heavy=True),
           "palmyrene_lamellar_heavy_2": look(2, L.BRONZE, L.GILT, "cape_optio", True),
           "palmyrene_lamellar_heavy_3": look(1, L.BRONZE, L.GILT, "cape_legio", True)}


def meshes(job):
    res, name, lod = job
    shape, materials = ARMOURS[name]
    parts = build(M.sources(res), lod, **shape)
    ext = ("", ".lod1", ".lod2")[lod]
    return [parts[p].to_brf(name + ext + (f".{i}" if i else ""), m) for i, (p, m) in enumerate(materials.items())]


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    lods = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "012")]
    with ProcessPoolExecutor(4) as pool:
        ms = [m for part in pool.map(meshes, [(sys.argv[1], name, lod) for name in ARMOURS for lod in lods]) for m in part]
    with open(sys.argv[2], "wb") as f:
        f.write(S.brfmesh.write_brf([("rfver ", b"\1\0\0\0"), ("mesh", ms), ("end", b"")]))
    for m in ms:
        print(f"{m['name']:34s} {m['material']:18s} {len(m['tris'])} triangles {len(m['verts'])} vertices")
