"""Arabian lamellar armour: lamellar cuirass with a patterned border over a knee-length tunic and trousers, belt with a loose end,
sword strap and a cloak draped over the chest.

    python arab_lamellar.py <Resource folder with the source BRFs> <out.brf> [levels of detail, e.g. 0]

Body, sleeves and trousers as in palmyrene_lamellar.py, lamellae from lamellar.py, cloth and leather from arab_cloth_tex.py.
"""
import os
import sys

import numpy as np

import arab_cloth_tex as A
import lamellar as L
import musculata_statue as M
import palmyrene_lamellar as P
import pteruges as K
import skin as S
from simplify import simplify
from skin import unit

KNEE, BEND, HEM, TRIM = .088, .80, .555, .030                    # depth of the border, bend and lower end of the tunic, height of its trim
FLAP = (-10, 0)                                                  # angles of the trimmed edge in front


def angles(lod):
    """Columns around the body. The pictures repeat four times around it, so there is always a column at 0, 90, 180 and 270."""
    n = (20, 16, 12)[lod]
    a = [q for q in np.arange(n) * 360 / n if q == 0 or min(abs(q - f % 360) for f in FLAP) > 5]
    return np.array(sorted({*a, *(f % 360 for f in FLAP)}))


def shell(rim, lod):
    """Function (angle, z) -> point of the tunic under the border."""
    def place(a, z, off=0.0):
        e, q = rim(a)[0], M.SKIRT.point(a, BEND)[0]
        r0, r1 = np.hypot(*e[:2]) - .016, np.hypot(*q[:2]) - .014
        if z >= BEND:
            r = r0 + (r1 - r0) * np.clip((e[2] - z) / (e[2] - BEND), 0, 1)
        else:
            r = r1 + (M.SKIRT.r(a, max(z, .60)) + max(0, .60 - z) * .22 - .006 - r1) * K.smooth(BEND - z, 0, .16)
        q = np.radians(a)
        return np.array([(r + off) * np.sin(q), (r + off) * np.cos(q), z])
    return place


def tunic_skirt(rim, k, lod, weight):
    b = S.Builder(); ang = angles(lod); place = shell(rim, lod); hang = weight

    def weight(p):                                                # the trimmed edge keeps its width when the legs spread
        x = np.degrees(np.arctan2(p[0], p[1])); r = np.hypot(p[0], p[1]); c = np.radians(np.mean(FLAP))
        f = (FLAP[0] - 1 < x < FLAP[1] + 1) * K.smooth(-p[2], -rim(x)[0][2] + KNEE, -BEND)
        return hang(p) * (1 - f) + (hang((r * np.sin(c), r * np.cos(c), p[2])) * f if f else 0)
    rng = np.random.default_rng(4)
    fold = dict(zip(ang.round(3), np.where(np.arange(len(ang)) % 2 == 0, 1, -1) * rng.uniform(.5, 1, len(ang)) * (.018, .016, .010)[lod]))
    grid = np.r_[ang - 360, ang, ang + 360]; val = np.tile([fold[a] for a in ang.round(3)], 3)

    def point(a, z):                                              # folds get deeper towards the hem
        return place(a, z, np.interp(a, grid, val) * K.smooth(BEND + .06 - z, 0, .26))
    light = lambda a: .90 + .10 * np.clip(np.interp(a, grid, val) / .010, -1, 1)
    knee = lambda a: rim(a)[0][2] - KNEE + .012                     # above, the border covers it
    low = HEM + TRIM
    zs = [knee, lambda a: BEND, lambda a: .69, lambda a: low] if lod < 2 else [knee, lambda a: BEND, lambda a: low]
    flap = [f % 360 for f in FLAP]
    height = lambda z: np.clip((1.0 - z) / .44, .02, .98)
    P.around(b, k, ang, point, zs, [height(q(0)) for q in zs], A.PLAIN, weight, [.62, .92, 1, 1][-len(zs):], light=light)
    P.around(b, k, ang, point, [lambda a: low, lambda a: HEM], [.04, .96], A.TRIM, weight, [1, 1], light=light)
    # trimmed edge of the overlapping front, lies on the tunic
    out = []
    for z in zs + [lambda a: HEM + .001]:
        r = []
        for f, a in zip((.04, .96), flap):
            q = z(a); p = point(a, q); n = unit(np.array([p[0], p[1], 0]))
            r.append((p + n * (.005 if f < .5 else .0035), n, f, q))
        out.append(r)
    b.grid([[b.vert(p, n, P.column_uv(k, np.clip((.9 - q) / .36, .02, .98), A.TRIM, f), .97, weight(p)) for p, n, f, q in r] for r in out])
    # Dark inner side and a ceiling between the legs, or one looks through the tunic from below. It needs the columns and rows of
    # the outer side, otherwise gaps open between them when a leg is raised.
    rows = [HEM, .69, BEND] if lod < 2 else [HEM, BEND]
    inner = lambda a, z: point(a, z) * ([.985, .985, 1] if z > HEM else [1, 1, 1])                 # the hem is shared
    P.around(b, k, ang, inner, [lambda a, z=z: z for z in rows], [.95, .5, .05][-len(rows):], A.PLAIN, weight, [.42, .30, .22][-len(rows):], flip=True)
    down, uv = np.array([0, 0, -1.0]), P.column_uv(k, .5, A.PLAIN, .5)
    mid = b.vert(np.array([0, -.02, BEND + .03]), down, uv, .18, weight(np.array([0, -.02, BEND])))
    edge = [b.vert(inner(a, BEND), down, uv, .22, weight(inner(a, BEND))) for a in ang]
    for q, r in zip(edge, edge[1:] + edge[:1]):
        b.tri(mid, q, r)
    return b.skin()


def border(rim, k, lod, weight):
    """Band with plaques and band with the scroll below the lamellae."""
    b = S.Builder(); ang = angles(lod); place = shell(rim, lod)
    e = lambda a: rim(a)[0][2]

    def point(a, z):
        t = np.clip((e(a) - z) / KNEE, 0, 1)
        return place(a, z, .016 - .003 * (t < .01) - (.007 - .007 * (lod == 2)) * t)
    mid = lambda a: e(a) - .032
    P.around(b, k, ang, point, [lambda a: e(a) + .003, mid], [.03, .97], A.STUDS, weight, [.85, 1])
    P.around(b, k, ang, point, [mid, lambda a: e(a) - KNEE], [.02, .98], A.SCROLL, weight, [1, 1])
    if lod < 2:                                                       # underside, or one looks up between the border and the tunic
        P_ = lambda a, f: point(a, e(a) - KNEE) * [f, f, 1]
        down, uv = np.array([0, 0, -1.0]), P.column_uv(k, .5, A.PLAIN, .5)
        b.grid([[b.vert(P_(a, f), down, uv, .35, weight(point(a, e(a) - KNEE))) for a in np.r_[ang, ang[0]]] for f in (1, .90)])
    return b.skin(), point


def leather(body, edge, rim, k, lod, weight):
    """Belt with buckle and loose end, and the strap of the sword from the belt in front to the left hip and up again behind."""
    b = S.Builder(); on = lambda p: S.sample_weights([p], body)[0]; z0 = 1.082
    w = lambda p: weight(p) if p[2] < rim(np.degrees(np.arctan2(p[0], p[1])))[0][2] + .02 else on(p)
    n = (16, 16, 12)[lod]
    p, nn = M.ring(body, z0, n); p, nn = np.r_[p, p[:1]], np.r_[nn, nn[:1]]
    P.ribbon(b, k, p + nn * (.003, .004, .008)[lod], nn, .036, .007, w, np.arange(n + 1) / (n / 4), 3, part=A.LEATHER)
    ground = S.join([body, edge])

    def at(a, z, out):
        q = np.radians(a); d = np.array([np.sin(q), np.cos(q), 0])
        t = S.rays(np.array([[0, 0, z]]), d[None], ground)[0]
        return d * ((t if np.isfinite(t) else .2) + out) + [0, 0, z], d
    # sword strap
    a = np.array([[-6, -28, -52, -76, -100, -124, -148, -168], [-6, -36, -68, -100, -134, -168], [-6, -55, -105, -168]][lod], float)
    dip = np.sin(np.pi * np.clip((a - a[-1]) / (a[0] - a[-1]), 0, 1)) ** .8
    q = [at(x, z0 - .012 - .108 * d, .007 + .003 * lod) for x, d in zip(a, dip)]
    P.ribbon(b, k, [x[0] for x in q], [x[1] for x in q], .022, .005, w, np.linspace(0, .98, len(a)), 3, part=A.LEATHER)
    if lod < 2:
        # loose end of the belt: over the belt and down
        pts = [(5, z0 + .012, .010), (7, z0 - .022, .010), (10, z0 - .070, .006), (13, z0 - .120, .008), (15, z0 - .165, .010)][::1 + lod]
        q = [at(*x) for x in pts]
        P.ribbon(b, k, [x[0] for x in q], [x[1] for x in q], .022, .004, w, np.linspace(.1, .6, len(q)), 3, part=A.LEATHER)
        # buckle
        c, d = at(1, z0, .012); one = on(c); up = np.array([0, 0, 1.0]); t = np.cross(up, d); g = (10, 8)[lod]
        rows = []
        for i in range(g + 1):
            s, co = np.sin(2 * np.pi * i / g), np.cos(2 * np.pi * i / g); o = t * s + up * co
            rows.append([b.vert(c + t * s * r * 1.05 + up * co * r * 1.15 + d * h, unit(d * .7 + o * m), P.column_uv(k, .3 + .5 * i / g, A.BROOCH, v), 1, one)
                         for r, h, m, v in ((.024, -.004, 1, .2), (.021, .004, 0, .5), (.015, .002, -1, .8))])
        b.grid(rows)
    b.v = [(*v[:4], v[4](v[0])) if callable(v[4]) else v for v in b.v]      # ribbon() leaves the weights open
    return b.skin()


def brooch(k, lod, solid):
    b = S.Builder(); n = unit(np.array([.22, .72, .66])); c = S.closest([(.150, .068, 1.535)], solid)[0][0] + n * .024
    w = S.sample_weights([c], solid)[0]; up = unit(np.array([0, 0, 1.0]) - n * n[2]); t = np.cross(up, n); g, r = (12, 8, 6)[lod], .033
    uv = lambda x, y: P.column_uv(k, (19 + x * 18) / A.W, A.BROOCH, (19 - y * 18) / 38)
    mid = b.vert(c + n * .011, n, uv(0, 0), 1, w); q = [(np.sin(2 * np.pi * i / g), np.cos(2 * np.pi * i / g)) for i in range(g)]
    rim = [b.vert(c + (t * x + up * y) * r + n * .004, unit(n + (t * x + up * y) * .5), uv(x, y), .95, w) for x, y in q]
    low = [b.vert(c + (t * x + up * y) * r - n * .008, t * x + up * y, uv(x, y), .5, w) for x, y in q]
    back = [b.vert(c + (t * x + up * y) * r - n * .008, -n, uv(x, y), .5, w) for x, y in q]
    for i in range(g):
        j = (i + 1) % g
        b.tri(mid, rim[i], rim[j]); b.quad(rim[i], rim[j], low[j], low[i])
        if 0 < i < g - 1:
            b.tri(back[0], back[i], back[i + 1])
    return b.skin()


def sleeves(cloth, body, k):
    """Sleeves that reach into the armholes, and trousers."""
    s = P.dress(cloth, k); p = s.pos
    arm = s.rim() & (p[:, 2] > 1.3) & (np.abs(p[:, 0]) < .26)
    hole = body.pos[body.rim()]; hole = hole[hole[:, 2] > 1.3]
    q = hole[np.linalg.norm(p[arm][:, None] - hole[None], axis=2).argmin(1)]
    p[arm] = q - np.sign(q[:, :1]) * [.025, 0, 0]
    return s


def lining(body, k):
    """Cloth that closes the armholes from inside, or one looks through the cuirass beside a raised arm."""
    b = S.Builder(); on = S.Later(body); edge = body.rim() & (body.pos[:, 2] > 1.3) & (np.abs(body.pos[:, 0]) > .17)
    for side in (-1, 1):
        p = body.pos[edge & (body.pos[:, 0] * side > 0)]; c = p.mean(0)
        a = np.arctan2(p[:, 1] - c[1], p[:, 2] - c[2]).round(3); _, i = np.unique(a, return_index=True)
        p = p[i] - [side * .012, 0, 0]; n = np.array([side, 0, 0]); uv = P.column_uv(k, .5, A.PLAIN, .5)
        m = b.vert(c - n * .045, n, uv, .45, on); q = [b.vert(x, n, uv, .45, on) for x in p]
        for i in range(len(q)):
            b.tri(m, q[i], q[(i + 1) % len(q)])
    return b.skin()


def base(src, lod, k, full=False):
    body, cloth, _ = P.source(src, ("", ".lod1", ".lod2")[lod])
    if not full:
        body = simplify(body, (.58, .74, 1)[lod], joints=.012); cloth = simplify(cloth, (.55, .70, 1)[lod], joints=.040)
    body = P.cuirass(body)
    return body, sleeves(cloth, body, k)


def build(src, lod, k, plates):
    body, cloth = base(src, lod, k); body0, cloth0 = base(src, 0, k, True)
    rim = P.hem(body); weight = K.hanging(rim, KNEE, BEND)
    U = (body.uv[:, 0] - P.U0) / (P.U1 - P.U0) * L.PLATES[plates] * 3
    parts = dict(scales=L.lay(body, U, P.rows(body), plates))
    edge, _ = border(rim, k, lod, weight)
    solid = S.join([body0, cloth0])
    b = S.Builder(); M.mantle(b, lod, S.Skin.from_brf(src[f"{M.CAPE}.1"]))
    parts["cape"] = S.join([P.over_back(b.skin(), body0, lod), M.cloak(lod, solid, lambda x, z: M.front(body0, x, z, .026)[1], 1.85, .03)])
    fixed = [tunic_skirt(rim, k, lod, weight), edge, leather(body if lod == 2 else body0, edge, rim, k, lod, weight), brooch(k, lod, solid), lining(body, k)]
    c = cloth.centre(); test = np.nonzero((c[:, 2] > 1.02) & (np.abs(c[:, 0]) < .30))[0]
    q = cloth.copy(); q.tris = q.tris[test]
    hidden = np.zeros(len(c), bool); hidden[test[~S.visible(q, S.join([cloth, *parts.values(), *fixed]), 90)]] = True
    parts["cloth"] = S.join([cloth.keep(~hidden), *fixed])
    world = S.join(list(parts.values()))
    for name, dark in (("scales", .45), ("cloth", .50), ("cape", .35)):
        q = parts[name]; q.col = np.clip(q.col * (1 - dark * S.occlusion(q, world, n=24))[:, None] * 1.04, 0, 1)
    return parts


# name: strip of the cloth sheet, lamellae, cloak
ARMOURS = {"arab_lamellar_1": (0, L.IRON, "cape_legio"), "arab_lamellar_2": (1, L.BRONZE, "cape_optio"), "arab_lamellar_3": (2, L.GILT, "acan_cape_white")}


def meshes(job):
    res, name, lod = job
    k, plates, cape = ARMOURS[name]
    parts = build(M.sources(res), lod, k, plates); ext = ("", ".lod1", ".lod2")[lod]
    return [parts[p].to_brf(name + ext + (f".{i}" if i else ""), m) for i, (p, m) in enumerate(dict(scales="lamellar_acan", cloth="arab_cloth", cape=cape).items())]


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    lods = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "012")]
    with ProcessPoolExecutor(4) as pool:
        ms = [m for part in pool.map(meshes, [(sys.argv[1], name, lod) for name in ARMOURS for lod in lods]) for m in part]
    with open(sys.argv[2], "wb") as f:
        f.write(S.brfmesh.write_brf([("rfver ", b"\1\0\0\0"), ("mesh", ms), ("end", b"")]))
    for m in ms:
        print(f"{m['name']:28s} {m['material']:16s} {len(m['tris'])} triangles {len(m['verts'])} vertices")
