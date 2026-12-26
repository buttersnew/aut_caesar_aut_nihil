"""Muscled cuirass after a Roman officer's statue: two rows of lappets, two tiers of pteruges, a cord with Hercules knot
and a cloak gathered over the chest.

    python musculata_statue.py <Resource folder with the source BRFs> <out.brf> [levels of detail, e.g. 0]

Taken from the mod: the bronze musculata (berber_breastplate_1.3), the tunic (musculata_legatus_1), the picture and the
weights of a cloak (musculata_2.1). New: everything on the pteruges sheet, the cord, the brooch and the cloak.
"""
import os
import sys

import numpy as np

import pteruges as K
import skin as S
from simplify import simplify
from skin import unit

BODY, TUNIC, CAPE, ARMS = "berber_breastplate_1", "musculata_legatus_1", "musculata_2", "palmyran_lamellar_armor_heavy"

# lower edge of the musculata: angle, radius, height
RIM = np.array([(0, .159, .997), (32, .166, 1.010), (63, .195, 1.038), (95, .213, 1.056), (121, .207, 1.049), (144, .164, 1.039), (180, .144, 1.033)])
ANG = (0, 32, 63, 95, 121, 144, 180)
SKIRT = K.Surface(ANG, {1.04: (.150, .158, .186, .204, .198, .162, .140),
                        .94: (.168, .184, .222, .243, .240, .214, .186),
                        .84: (.171, .194, .240, .262, .260, .236, .208),
                        .74: (.177, .205, .254, .276, .274, .254, .228),
                        .60: (.203, .232, .272, .293, .292, .277, .254)})


def rim(a, back=.006):
    """Point under the edge of the musculata at an angle and the horizontal normal there."""
    q = abs((a + 180) % 360 - 180)
    k = min(np.searchsorted(RIM[:, 0], q, side="right") - 1, len(RIM) - 2)
    p = [np.array([r * np.sin(np.radians(b)), r * np.cos(np.radians(b)), z]) for b, r, z in RIM[k:k + 2]]
    d = np.array([np.sin(np.radians(q)), np.cos(np.radians(q)), 0])
    e = p[1] - p[0]
    t = np.cross(p[0], d)[2] / -np.cross(e, d)[2]
    c = p[0] + e * t
    n = unit(np.array([e[1], -e[0], 0])); n = n if n @ d > 0 else -n
    if (a + 180) % 360 - 180 < 0:
        c, n = c * [-1, 1, 1], n * [-1, 1, 1]
    return c - n * back, n


KNEE, BEND = .085, .842                                             # tips of the lappets below the edge, bend of the straps
hanging = K.hanging(rim, KNEE, BEND)


def ease(x, xs, ys):
    return np.interp(x, xs, ys)


def arm(side):
    return K.Arm(side, lambda d: (ease(d, (.15, .25, .36), (-.030, -.036, -.027)), ease(d, (.15, .25, .36), (1.462, 1.462, 1.463))),
                 lambda d: (ease(d, (.15, .20, .25, .30, .36), (.098, .102, .100, .096, .094)), ease(d, (.15, .20, .25, .30, .36), (.070, .080, .082, .082, .084))))


# ---------------------------------------------------------------- pieces

def waist(lod):
    """Lappets and both tiers of straps. The statue has single straps thrown to the side."""
    b, rng = S.Builder(), np.random.default_rng(7)
    n, cols, steps = ((24, (-1, 1), 2), (18, (-1, 1), 2), (14, (-1, 1), 1))[lod]
    knee = lambda a: rim(a)[0][2] - KNEE
    gap, out = ((-.012, 0), (-.014, .002), (-.014, .008))[lod]     # coarse straps need more room between the tiers
    K.tier(b, SKIRT, n, knee, .598, gap, rng, shift=.5, columns=(-1, 1), steps=max(1, steps - 1), width=1.06, ao=(.35, .92), tuck=.014, bend=(BEND,) if lod < 2 else (), weight=hanging, back=lod < 2,
           swing=({-24: -11, 33: -13, 152: 12, -118: -11} if lod < 2 else None))
    K.tier(b, SKIRT, n, lambda a: rim(a)[0][2] - .012, .742, out, rng, columns=cols, steps=steps, width=1.06, ao=(.35, .95), bend=(knee, BEND) if lod < 2 else (knee,), weight=hanging, back=lod == 0,
           swing=({-42: -14, 12: -14, -140: 12, 168: -13} if lod < 2 else None))
    weight = hanging
    m = (26, 18, 14)[lod]
    if lod < 2:
        K.ceiling(b, 12, lambda a, z: SKIRT.point(a, z, -.004)[0], lambda a: BEND, .30, weight)
    K.lappets(b, SKIRT, m, lambda a: rim(a, .002), 0, [2, 0, 3, 1], .5, .019, weight, top=.17, down=.035, reach=.046, ao=(.30, .95), detail=0, back=lod == 0)
    K.lappets(b, SKIRT, m, lambda a: rim(a, .007), 0, [0, 1, 2, 3], 0, .027, weight, top=.10, down=-.006, ao=(.55, 1.0), detail=lod == 0)
    return b.skin()


def shoulders(lod, tunic, under=None, cloak=True):
    """Short straps and two rows of lappets on the upper arms. cloak: leaves room for it on the left shoulder."""
    b, rng = S.Builder(), np.random.default_rng(11)
    weight = S.Later(under or tunic)                                # over iron they have to move with the iron
    tunic = under or tunic                                          # what the pieces must not cut into
    for side in (-1, 1):
        A = arm(side)
        out = np.array([side, 0, 0.0])
        n = (8, 6, 4)[lod]
        for i in range(n):                                          # straps
            a = -112 + 224 * (i + .5) / n
            j = rng.normal(0, 1, 3)
            tip = .333 + .004 * j[0] - .012 * abs(a) / 112
            top = .200 if side < 0 and cloak else .185                         # the cloak lies over the left shoulder
            ds = [top, .245, tip] if lod == 0 else [top, tip]
            pts, nr = zip(*(A.point(a + 2 * j[1] * k / 3, d, .006 + .003 * (k == len(ds) - 1)) for k, d in enumerate(ds)))
            pts = S.push_out(pts, tunic, .018 if under else .007, 2)
            w = [.054 * 8 / n] * len(ds)
            q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            y = K.END - 1 - (q[-1] - q) * 1500
            K.strap(b, K.stations(pts, nr, w, y, ([.45, .8, 1] if lod == 0 else [.45, 1])), K.QUIET[i % 5], weight,
                    (-1, 1), sink=.002, stiff=False)
        for row, (d0, off, k) in enumerate(((.196, .009, 0), (.160, .003, .5))):
            m = (8, 6, 5)[lod]; d0 += .026 * (side < 0 and cloak)                 # the cloak covers more of the left shoulder
            for i in range(m + (row == 0)):
                a = -112 + 224 * (i + k) / m
                p, nn = A.point(a, d0, off)
                p2, _ = A.point(a, d0 + .05, off + (.006 if row == 0 else .016))
                more = .009 if under else 0
                p = S.push_out([p], tunic, .004 + more, 2)[0]; p2 = S.push_out([p2], tunic, (.013 if row == 0 else .019) + more, 2)[0]
                K.lappet(b, p, nn, unit(p2 - p), .044 * 9 / m, 0, [0, 2, 1, 3][(i + row) % 4], weight, top=.05 if row else .15,
                         ao=(.40, .95) if row == 0 else (.7, 1), detail=lod == 0 and row == 0)
    return b.skin()


def front(body, x, z, gap=0.0):
    """Point on the front of the body at (x, z), pushed out by gap."""
    o = np.array([[x, -.05, z]]); d = np.array([[0, 1.0, 0]])
    t = S.rays(o, d, body)[0]
    return np.array([x, -.05 + (t if np.isfinite(t) else .2) + gap, z])


def ring(body, z, seg):
    """Points and normals of a tight belt around the body at height z, the first one in front."""
    from scipy.spatial import ConvexHull
    a = np.radians(np.arange(0, 360, 5))
    dirs = np.c_[np.sin(a), np.cos(a), 0 * a]
    t = S.rays(np.tile([[0, 0, z]], (len(a), 1)), dirs, body)
    p2 = (dirs * t[:, None])[np.isfinite(t)][:, :2]
    h = p2[ConvexHull(p2).vertices]                                 # a tight cord spans the hollows
    h = np.r_[h, h[:1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]
    start = s[np.argmax(h[:-1, 1])]
    g = (start + np.arange(seg) / seg * s[-1]) % s[-1]
    P = np.c_[np.interp(g, s, h[:, 0]), np.interp(g, s, h[:, 1]), np.full(seg, z)]
    d = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0))
    N = np.cross(d, [0, 0, 1.0]); N *= np.sign((N * P).sum(1))[:, None]
    return P, N


def girdle(lod, body):
    """Cord around the chest: two strands, Hercules knot, ends drawn up behind the cord and hanging down."""
    b, weight = S.Builder(), S.Later(body)
    r, z0 = .0062, 1.262
    seg = (18, 12, 10)[lod]
    for dz in ((-.0068, .0068) if lod < 2 else (0,)):
        z = z0 + dz
        P, N = ring(body, z, seg)
        # a little lower in the back
        P[:, 2] -= .012 * K.smooth(-P[:, 1], -.05, .12)
        K.cord(b, P + N * (.005, .007, .009)[lod], N, r * 1.1 if lod < 2 else r * 2.1, weight, .95, 2, closed=True)
    if lod == 2:
        return b.skin()
    y0 = front(body, 0, z0)[1] + .004
    N = np.array([0, 1.0, 0])
    for side in (-1, 1):                                            # two bights that hold each other
        n = (9, 7)[lod]
        u = np.linspace(-1, 1, n)
        path, sc = [], []
        for q in u:
            q1 = abs(q)
            if q1 > .42:                                            # strands
                f = (q1 - .42) / .58
                x, z = -.016 + (.066 + .016) * f, np.sign(q) * (.0205 - .0137 * K.smooth(f, .10, .85))
            else:                                                   # bend
                g = q / .42 * np.pi / 2
                x, z = -.016 - .0190 * np.cos(g), .0205 * np.sin(g)
            lift = .0105 * np.exp(-((x - .031) / .014) ** 2) - .003 * np.exp(-((x + .033) / .012) ** 2)
            path.append([side * x, front(body, side * x, z0)[1] * .35 + y0 * .65 + .002 + lift, z0 + z]); sc.append(1)
        K.cord(b, path, [N] * n, .0074, weight, 1.0, 3 if lod == 0 else 2)
        # loose end: up behind the cord, bent over it, hanging down
        for x1, x2, low, k in ((.094, .110, .066, 0), (.110, .096, .052, 1))[:2 - lod]:
            pts = []
            for f in np.linspace(0, 1, (6, 5)[lod]):
                if f < .4:
                    g = f / .4
                    pts.append((x1 + .004 * k, z0 - low + (low + .012) * g, .004 + .006 * g))
                else:
                    g = (f - .4) / .6
                    pts.append((x1 + (x2 - x1) * min(1, g * 2.2), z0 + .012 + .012 * np.sin(np.pi * min(1, g * 1.6)) - (.024 + low * .4) * max(0, g - .35) / .65, .013))
            P = np.array([front(body, side * x, z, g) for x, z, g in pts])
            K.cord(b, P, [unit(np.array([side * .35, 1, 0]))] * len(P), .0052, weight, 1.0, 2, ends=np.r_[1.7, np.ones(len(P) - 1)])
    return b.skin()


FOLDS = {0: ([0, .06, .22, .38, .54, .72, .90, 1], [0, .9, 1, .2, 1, .2, .85, 0]),      # place and height
         1: ([0, .10, .32, .55, .80, 1], [0, 1, .1, 1, .7, 0]), 2: ([0, .10, .35, .65, 1], [0, 1, .2, .9, 0])}


def seam(y):
    """Column of the gold border in the picture of the cloak (cape_diffuse) at row y."""
    return np.interp(y, (150, 230, 310, 390, 470, 510, 590, 670, 750, 870), (452, 454, 457, 461, 463, 460, 455, 459, 455, 457))


def swag(b, line, solid, weight, amp, uvbox, folds, gap=.004):
    """Gathered cloth along a line of (point, width, depth of the folds, slope of the ground: 0 front, 90 top, 180 back).
    Lies on `solid`, its edges and its end go into it."""
    P = np.array([l[0] for l in line], float); W = np.array([l[1] for l in line]); A = np.array([l[2] for l in line])
    m = len(line)
    d = unit(np.gradient(P, axis=0))
    N = np.array([(0, np.cos(np.radians(l[3])), np.sin(np.radians(l[3]))) for l in line]) + np.c_[P[:, 0] * [.8 * np.cos(np.radians(l[3])) ** 2 + .9 for l in line], 0 * P[:, 1:]]
    N = unit(N - d * (N * d).sum(1)[:, None])
    T = np.cross(d, N)                                              # across, towards the neck for a line that runs to the left
    v, folds = np.array(folds[0]) - .5, np.array(folds[1]); k = len(folds)
    grid = P[:, None] + T[:, None] * (v[None, :, None] * W[:, None, None])
    flat = grid.reshape(-1, 3)
    q, t, _ = S.closest(flat, solid)                                # over the shoulder the cloth lies on, on the chest it spans the hollows
    pull = np.repeat(np.clip((np.array([l[3] for l in line]) - 20) / 50, 0, 1), k) * (np.linalg.norm(flat - q, axis=1) < .05)
    flat = flat + (q - flat) * .8 * pull[:, None]
    out = S.push_out(flat, solid, gap).reshape(m, k, 3)
    out[1:-1] = .5 * out[1:-1] + .25 * (out[:-2] + out[2:])
    out = S.push_out(out.reshape(-1, 3), solid, gap * .8).reshape(m, k, 3)
    nn = np.zeros_like(out)
    for i in range(m):
        for j in range(k):
            a = out[min(i + 1, m - 1), j] - out[max(i - 1, 0), j]; c = out[i, min(j + 1, k - 1)] - out[i, max(j - 1, 0)]
            x = unit(np.cross(c, a)); nn[i, j] = x if x @ N[i] > 0 else -x
    h = folds[None, :] * (amp * A)[:, None]
    h[:, 0] = h[:, -1] = -.004
    h[0] *= .6; h[m - 1, :] = -.006
    pos = out + nn * h[..., None]
    x0, x1, y0, y1 = uvbox
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s /= s[-1]
    picture = lambda f, y: (np.interp(f, (0, .82, .93, 1), (x0, seam(y) + 20, seam(y) - 1, seam(y) - 10)) if x1 is None else x0 + (x1 - x0) * f, y)
    rows = []
    for i in range(m):
        r = []
        for j in range(k):
            a = pos[min(i + 1, m - 1), j] - pos[max(i - 1, 0), j]; c = pos[i, min(j + 1, k - 1)] - pos[i, max(j - 1, 0)]
            x = unit(np.cross(c, a)); x = x if x @ N[i] > 0 else -x
            r.append(b.vert(pos[i, j], x, K.uv(*picture(v[j] + .5, y0 + (y1 - y0) * s[i])), .50 + .50 * folds[j] if 0 < j < k - 1 else .55, weight(pos[i, j])))
        rows.append(r)
    b.grid(rows)
    # a plain strip from edge to edge closes the folds, or they are invisible from behind when they stand off the body
    behind = []
    for i in range(m):
        behind.append([b.vert(pos[i, j], -N[i], K.uv(*picture(.1 + .6 * v_, y0 + (y1 - y0) * s[i])), .45, weight(pos[i, j])) for j, v_ in ((0, 0), (k - 1, 1))])
    b.grid(behind)


def cloak(lod, solid, near=None, wide=1.0, drop=0.0):
    """Folds from the brooch on the right shoulder over the chest and the left shoulder, and from the brooch to the back.
    near(x, z): depth at which the folds hang in front of a flatter chest than that of the musculata.
    wide: factor for the width of the folds on the chest, drop: metres that they hang lower in the middle."""
    b = S.Builder(); weight = S.Later(solid)
    line = [((.150, .064, 1.525), .034, .4, 45), ((.138, .098, 1.508), .044, .7, 25), ((.112, .140, 1.484), .058, .9, 15), ((.077, .168, 1.447), .072, 1.05, 10),
            ((.036, .180, 1.425), .084, 1.1, 10), ((-.008, .184, 1.418), .092, 1.15, 10), ((-.052, .178, 1.427), .098, 1.15, 10), ((-.092, .156, 1.454), .104, 1.1, 14),
            ((-.124, .120, 1.494), .112, 1.05, 24), ((-.144, .072, 1.525), .122, 1, 45), ((-.152, .015, 1.548), .130, .9, 80), ((-.152, -.045, 1.548), .134, .8, 105),
            ((-.146, -.100, 1.525), .134, .7, 135), ((-.138, -.150, 1.495), .130, .5, 155), ((-.130, -.185, 1.425), .120, .3, 165)]
    if wide != 1 or drop:
        line = [((p[0], p[1], p[2] - drop * np.sin(np.pi * i / 10) * (i < 10)), w * (1 + (wide - 1) * min(1, i / 4)), a, g) for i, (p, w, a, g) in enumerate(line)]
    if near:
        line = [((p[0], min(p[1], near(p[0], p[2])), p[2]), *q) if q[2] < 30 else (p, *q) for p, *q in line]
    line = [line[i] for i in ((0, 2, 3, 5, 6, 8, 9, 10, 12, 14), (0, 2, 4, 6, 8, 10, 12, 14), (0, 3, 5, 8, 10, 12, 14))[lod]]
    swag(b, line, solid, weight, .016, (640, None, 170, 860), FOLDS[lod], (.012, .013, .018)[lod])
    back = [((.150, .066, 1.525), .036, .4, 45), ((.150, .022, 1.545), .076, .9, 80), ((.150, -.035, 1.546), .112, .9, 105), ((.144, -.095, 1.525), .130, .7, 135),
            ((.134, -.155, 1.490), .130, .3, 155)]
    swag(b, back, solid, weight, .012, (860, 700, 330, 560), FOLDS[max(1, lod)], (.004, .010, .018)[lod])
    return b.skin()


def pin(lod, solid):
    """Brooch on the right shoulder, moves as one piece."""
    b = S.Builder()
    n = unit(np.array([.22, .72, .66])); c = S.closest([(.150, .068, 1.535)], solid)[0][0] + n * .024
    w = S.sample_weights([c], solid)[0]
    K.brooch(b, c, n, np.array([0, 0, 1.0]), .031, lambda p: w, 0, .009, (8, 8, 6)[lod], back=True)
    return b.skin()


# ---------------------------------------------------------------- parts of the mod

def fit_tunic(t, body, lod=0):
    """Tunic under the new armour: skirt inside the straps with their weights, chest inside the musculata."""
    p = t.pos
    k = K.smooth(-p[:, 2], -1.06, -.98)[:, None]
    outside = (t.nrm[:, :2] * p[:, :2]).sum(1) > .1 * np.hypot(p[:, 0], p[:, 1])
    k = k * outside[:, None] * K.smooth(p[:, 2], .72, .84)[:, None]    # below, the tunic already goes with the thighs
    t.w = t.w * (1 - k) + np.array([hanging(q) for q in p]) * k
    a, r = np.degrees(np.arctan2(p[:, 0], p[:, 1])), np.hypot(p[:, 0], p[:, 1])
    most = np.array([SKIRT.r(x, max(z, .58)) for x, z in zip(a, p[:, 2])]) - .028 - .036 * K.smooth(p[:, 2], .74, .84)
    f = np.where((p[:, 2] < 1.03) & (r > most), most / np.maximum(r, 1e-6), 1)
    p[:, :2] *= f[:, None]
    s = (p[:, 2] > 1.0) & (p[:, 2] < 1.36)                            # below the arms: inside the ring of the musculata
    ds = np.c_[p[s, 0], p[s, 1], 0 * p[s, 0]]; r = np.linalg.norm(ds, axis=1)
    hit = S.rays(np.c_[0 * r, 0 * r, p[s, 2]], ds / r[:, None], body)
    p[np.nonzero(s)[0], :2] *= np.minimum(1, np.where(np.isfinite(hit), hit - (.010, .016, .022)[lod], 1e9) / r)[:, None]
    chest = (p[:, 2] > 1.0) & (p[:, 2] < 1.62) & (np.abs(p[:, 0]) < .205) & ((p[:, 2] < 1.50) | (np.abs(p[:, 0]) > .075) | ((p[:, 1] < -.05) & (p[:, 2] < 1.56)) | ((p[:, 2] < 1.535) & (lod > 0)))
    face = unit(np.cross(body.pos[body.tris[:, 1]] - body.pos[body.tris[:, 0]], body.pos[body.tris[:, 2]] - body.pos[body.tris[:, 0]]))
    chest &= (t.nrm * (p - [0, -.02, 1.45]) * [1, 1, 0]).sum(1) > -.02    # not the inside of the collar
    for _ in range(3):
        q, tr, _ = S.closest(p[chest], body)
        n = face[tr]
        far = (np.linalg.norm(p[chest] - q, axis=1) < .06) & (((p[chest] - q) * n).sum(1) > (-.008, -.014, -.020)[lod])
        m = np.nonzero(chest)[0][far]
        p[m] = q[far] - n[far] * (.010, .016, .022)[lod]
    return t


def mantle(b, lod, hang):
    """Back of the cloak: hangs from shoulder to shoulder in deep folds, seen from both sides, with a woven hem."""
    n = (13, 11, 7)[lod]
    heights = ((1.530, 1.568, 1.52, 1.36, 1.02, .622, .600), (1.530, 1.568, 1.50, 1.20, .622, .600), (1.53, 1.568, 1.42, .600))[lod]
    u = np.linspace(-1, 1, n)
    rng = np.random.default_rng(3)
    alt = lambda k: np.where(np.arange(k) % 2 == 0, 1.0, -1.0) * rng.uniform(.7, 1.1, k)     # uneven folds
    wave = alt(n)
    P = np.zeros((len(heights), n, 3))
    for r, z in enumerate(heights):
        f = np.clip((1.56 - z) / .96, 0, 1)
        half = ease(z, (.60, 1.0, 1.40, 1.55, 1.59), (.315, .285, .245, .215, .200))
        deep = ease(z, (.60, .75, 1.0, 1.25, 1.45, 1.55, 1.59), (-.385, -.345, -.285, -.248, -.215, -.160, -.135))
        side = ease(z, (.60, 1.0, 1.25, 1.45, 1.55, 1.59), (-.250, -.190, -.160, -.110, -.045, -.030))
        if r == 0:                                               # the upper edge is turned in at the neck
            half, deep, side = .150, -.108, -.030
        amp = ease(z, (.60, 1.0, 1.45, 1.55), (.040, .028, .013, .003)) * (r > 0)
        x = half * np.sin(u * np.pi / 2 * .96) / np.sin(np.pi / 2 * .96)
        bow = np.abs(u) ** 2.6
        y = deep + (side - deep) * bow
        zz = z - (.040 * bow if 1 <= r <= 2 else .012 * bow * (r > 2)) - (.004 * wave if r >= len(heights) - 2 else 0)
        nx, ny = u * .55, -np.sqrt(1 - (u * .55) ** 2)
        P[r] = np.c_[x + nx * amp * wave, y + ny * amp * wave, zz]
    hem = len(heights) - 2 if lod < 2 else len(heights) - 1
    ridge = .5 + .5 * np.clip(wave, -1, 1)
    # weights of the cloaks of the mod, evened out over the cloth and with less pull from the arms, or it tears at the shoulders
    w = S.sample_weights(P.reshape(-1, 3), hang).reshape(*P.shape[:2], -1)
    for a in (S.ARM_L, S.ARM_L + 1, S.ARM_R, S.ARM_R + 1, S.SHOULDER_L, S.SHOULDER_R):
        w[..., S.THORAX] += w[..., a] * .65; w[..., a] *= .35
    for _ in range((10, 6, 3)[lod]):
        for ax in (0, 1):
            q = np.concatenate([w.take([0], ax), w, w.take([-1], ax)], ax)
            k = q.shape[ax]
            w = .25 * q.take(range(0, k - 2), ax) + .5 * w + .25 * q.take(range(2, k), ax)
    s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, n // 2], axis=0), axis=1))]; s_ /= s_[-1]
    dr, du = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = unit(np.cross(dr, du)); N *= np.sign(-N[..., 1].mean())
    for sgn, dim, x0, x1 in ((1, 1.0, 488, 935), (-1, .62, 60, 360)):
        def row(r, tex):
            out = []
            for j in range(n):
                q = P[r, j] - N[r, j] * (0 if sgn > 0 or j in (0, n - 1) or r == len(heights) - 1 else .004)     # the edges are shared
                shade = dim * ((.52 + .48 * ridge[j]) if sgn > 0 else (.72 - .16 * (j // 2 % 2)))
                out.append(b.vert(q, N[r, j] * sgn, tex(r, j), shade, w[r, j]))
            return out
        body = lambda r, j: K.uv(x0 + (x1 - x0) * (u[j] + 1) / 2, 330 + 530 * s_[r])
        rows = [row(r, body) for r in range(0 if sgn > 0 else 1, hem + 1)]
        # behind, only the folds that lie next to the body: flat cloth between them stays inside the front side
        near = [j for j in range(n) if sgn > 0 or j in (0, n - 1) or wave[j] < 0]
        b.grid([[r[j] for j in near] for r in rows[:-1]])
        up, low = rows[-2:]
        if sgn > 0:                                              # split like the back side, or the two cut through each other
            for j in range(n - 1):
                b.tri(up[j], up[j + 1], low[j + (wave[j] < 0)]); b.tri(low[j], low[j + 1], up[j + (wave[j] > 0)])
        else:                                                    # the hem has all folds again, or one looks into them from below
            for i0, i1 in zip(near, near[1:]):
                half = (i0 + i1 + 1) // 2
                for q in range(i0, i1):
                    b.tri(up[i0 if q < half else i1], low[q], low[q + 1])
                b.tri(up[i0], up[i1], low[half])
        if hem < len(heights) - 1:                               # woven border along the hem, taken from the side of the picture
            band = lambda r, j: K.uv(seam(260 + 560 * (u[j] + 1) / 2) + 30 - 37 * (r - hem), 260 + 560 * (u[j] + 1) / 2)
            b.grid([row(hem, band), row(hem + 1, band)])


def build(src, lod, heavy=False):
    ext = ("", ".lod1", ".lod2")[lod]
    get = lambda n: S.Skin.from_brf(src[n])
    body = simplify(get(f"{BODY}{ext}.3"), (.72, .75, 1)[lod])
    solid0 = get(f"{BODY}.3")
    tunic = fit_tunic(simplify(get(f"{TUNIC}{ext}"), (.52, .66, 1)[lod], joints=.035), solid0, lod)
    tunic0 = fit_tunic(get(TUNIC), solid0)
    hang = get(f"{CAPE}.1")                                       # only its weights are used
    solid = S.join([solid0, tunic0])
    under = None
    if heavy:                                                     # iron from below the straps on, the tunic only in the armhole
        cut = lambda s, x, far: s.keep((np.abs(s.pos[s.tris][..., 0]).max(1) > x) == far)
        iron, iron0 = cut(get(f"{ARMS}{ext}.1"), .285, True), cut(get(f"{ARMS}.1"), .20, True)
        under = S.join([cut(tunic0, .215, False), iron0])
    if heavy:
        iron = simplify(iron, (.62, .75, 1)[lod], limit=.022)
    straps = S.join([waist(lod), shoulders(lod, tunic0, under), girdle(lod, solid0)])
    if heavy:                                                     # no sleeves under the iron
        q = tunic.pos[tunic.tris]
        tunic = tunic.keep(~((np.abs(q[..., 0]).max(1) > .290) & (q[..., 2].min(1) > 1.25)))
    # The inner side of the source is a flat bowl that comes through the skirt when a leg swings.
    q = tunic.pos[tunic.tris]; f = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    tunic = tunic.keep(~((q[..., 2].max(1) < .80) & ((f * q.mean(1))[:, :2].sum(1) < 0)))
    q = tunic.pos[tunic.tris]
    tunic = S.join([tunic, S.lining(tunic.keep(q[..., 2].min(1) < .90), .80)])
    b = S.Builder(); mantle(b, lod, hang); back = b.skin()
    folds = cloak(lod, solid)
    brooch = pin(lod, solid)
    return dict(body=body, tunic=tunic, cape=S.join([back, folds]), straps=straps, brooch=brooch, **(dict(arms=iron) if heavy else {}))


def assemble(p, lod, with_cloak=True):
    """Removes what nobody can see, bakes soft shadows into the vertex colours and returns the submeshes."""
    parts = dict(body=p["body"], tunic=p["tunic"], straps=S.join([p["straps"], p["brooch"]]) if with_cloak else p["straps"])
    if with_cloak:
        parts["cape"] = p["cape"]
    if "arms" in p:
        parts["arms"] = p["arms"]
    world = S.join(list(parts.values()))
    low = parts["tunic"].centre()
    test = np.nonzero((np.abs(low[:, 0]) < .15) & (low[:, 2] > 1.02) & (low[:, 2] < 1.47))[0]
    q = parts["tunic"].copy(); q.tris = q.tris[test]
    hidden = np.zeros(len(low), bool); hidden[test[~S.visible(q, world, 90)]] = True
    parts["tunic"] = parts["tunic"].keep(~hidden)
    world = S.join(list(parts.values()))
    for name, k in (("straps", .55), ("tunic", .60), ("body", .30), ("cape", .35), ("arms", .30)):
        if name in parts:
            q = parts[name]
            q.col = np.clip(q.col * (1 - k * S.occlusion(q, world, n=24))[:, None] * 1.04, 0, 1)
    return parts


def meshes(job):
    """The submeshes of one level of detail for all armours of one shape: name, name.1, ... or name.lod1, name.lod1.1, ..."""
    res, lod, looks = job
    first = next(iter(looks.values()))
    parts = assemble(build(sources(res), lod, "arms" in first), lod, "cape" in first)
    ext = ("", ".lod1", ".lod2")[lod]
    return [parts[k].to_brf(name + ext + (f".{i}" if i else ""), m) for name, look in looks.items() for i, (k, m) in enumerate(look.items())]


def sources(res):
    old = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "palmyran_lamellar_old.brf")     # no longer in the mod
    return S.brfany.load([os.path.join(res, f) for f in ("mod_eastern_armor.brf", "mod_eastern_armor_2.brf", "roman_legions_armor.brf")] + [old])


def look(tunic, cape, straps, **more):
    return dict(body="roman_musculata_brass", straps="pteruges_" + straps, tunic=tunic, cape=cape, **more)


# name: material of every part. Another colour is another material; without "cape" the armour has no cloak, "arms" adds the
# segmented arm guards of a cataphract.
NATURAL, WHITE, IRON = "legatus_legionis_west1_tunic", "legatus_legionis_west1_tunic_white", dict(arms="iron_simple")
ARMOURS = {"musculata_statue_1": look(NATURAL, "cape_optio", "white"),
           "musculata_statue_2": look("acan_tunic_red", "acan_cape_white", "white"),
           "musculata_statue_3": look(WHITE, "acan_cape_purple", "red"),
           "musculata_statue_4": look("acan_tunic_blue", "cape_legio", "white"),
           "musculata_statue_5": look("acan_tunic_green", "acan_cape_ochre", "brown"),
           "musculata_statue_heavy_1": look(NATURAL, "cape_optio", "white", **IRON),
           "musculata_statue_heavy_2": look("acan_tunic_red", "acan_cape_white", "red", **IRON),
           "musculata_statue_heavy_3": look(WHITE, "acan_cape_purple", "black", **IRON)}


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    lods = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "012")]
    shapes = {}
    for name, k in ARMOURS.items():
        shapes.setdefault(tuple(k), {})[name] = k
    with ProcessPoolExecutor(3) as pool:
        done = list(pool.map(meshes, [(sys.argv[1], lod, looks) for looks in shapes.values() for lod in lods]))
    ms = sorted((m for part in done for m in part), key=lambda m: list(ARMOURS).index(m["name"].split(".")[0]))
    with open(sys.argv[2], "wb") as f:
        f.write(S.brfmesh.write_brf([("rfver ", b"\1\0\0\0"), ("mesh", ms), ("end", b"")]))
    for m in ms:
        print(f"{m['name']:32s} {m['material']:30s} {len(m['tris'])} triangles {len(m['verts'])} vertices")
