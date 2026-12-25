"""Kit for pteruges: straps, lappets, cords and brooches as skinned geometry on the sheet of pteruges_tex.py.

Everything takes the same description of a strip: a list of stations along its middle line (dicts with the point c, the
outward normal n, the sideways direction t, the width w, the row y of the texture and the shade ao). skirt() and
sleeve() lay complete rows of straps and lappets around the hips or the upper arm of any armour, see musculata_statue.py.
"""
import numpy as np

import skin as S
from skin import unit

CELL, HALF, END, FRINGE, LAP_Y, LAP_H = 96, 44, 640, 80, (640, 752), 112      # layout, see pteruges_tex.py
UP = np.array([0, 0, 1.0])


def uv(x, y):
    return x / 1024, 1 - y / 1024


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- weights of everything that hangs over the legs

def skirt_weights(p, stiff=0.0):
    """Hips to thighs by height, left to right thigh by x. The same function for all layers, so that they move together.
    stiff 0..1 keeps the upper part (lappets) with the hips."""
    x, y, z = p
    back = smooth(-y, .02, .16)
    top, low = 1.03 - .05 * back - .05 * stiff, .80 - .05 * back - .05 * stiff
    leg = 1 - smooth(z, low, top)
    right = np.clip(.5 + x / .19, 0, 1)                             # like the tunics of the mod between their front vertices
    w = np.zeros(S.BONES)
    w[S.ABDOMEN], w[S.THIGH_L], w[S.THIGH_R] = 1 - leg, leg * (1 - right), leg * right
    return w


def hanging(rim, knee, bend, stiff=.8, soft=.0):
    """Weights for everything that hangs under the edge of a cuirass: lappets, straps and tunic. They only stay in their order in
    motion if they have the same weights at the same place and vertex rows at the same heights: at the edge, `knee` metres below
    it (tips of the lappets) and at `bend`. Between these heights the weights change evenly, like on a straight strap.
    stiff, soft: how much the edge and the tips of the lappets stay with the hips, see skirt_weights()"""
    def weight(p):
        x, y, z = p
        e = rim(np.degrees(np.arctan2(x, y)))[0]
        zz = (bend, e[2] - knee, e[2])
        if z <= bend:
            return skirt_weights(p)
        rows = [skirt_weights((x, y, bend)), skirt_weights((x, y, zz[1]), soft), skirt_weights((x, y, zz[2]), stiff)]
        if z >= zz[2]:
            return rows[2]
        k = int(z > zz[1]); f = (z - zz[k]) / (zz[k + 1] - zz[k])
        return rows[k] * (1 - f) + rows[k + 1] * f
    return weight


# ---------------------------------------------------------------- surfaces

class Surface:
    """Closed surface around the body: radius by angle (degrees, 0 = front, + = right) and height, symmetric."""

    def __init__(s, angles, rows):
        from scipy.interpolate import CubicSpline, PchipInterpolator
        z = np.array(sorted(rows))
        a = np.array(angles, float)
        full = np.r_[a, 360 - a[-2:0:-1], 360]
        ring = []
        for q in z:
            r = np.array(rows[q], float)
            ring.append(CubicSpline(full, np.r_[r, r[-2:0:-1], r[0]], bc_type="periodic"))
        grid = np.arange(0, 360, 2.0)
        s.grid, s.z = np.r_[grid, 360], z
        val = np.array([f(s.grid) for f in ring])
        s.f = PchipInterpolator(z, val, axis=0, extrapolate=True)

    def r(s, a, z):
        return np.interp(np.mod(a, 360), s.grid, s.f(z))

    def point(s, a, z, off=0.0):
        """Point on the surface (moved off outwards) and the normal there."""
        def p(a, z):
            q = np.radians(a); r = s.r(a, z)
            return np.array([r * np.sin(q), r * np.cos(q), z])
        c = p(a, z)
        n = unit(np.cross(p(a, z + .01) - p(a, z - .01), p(a + 2, z) - p(a - 2, z)))
        n = n if n @ [np.sin(np.radians(a)), np.cos(np.radians(a)), 0] > 0 else -n
        return c + n * off, n

    def spread(s, count, z, shift=0.0):
        """Angles of count points with equal distances along the ring at height z."""
        a = np.linspace(0, 360, 721)
        p = np.array([[s.r(q, z) * np.sin(np.radians(q)), s.r(q, z) * np.cos(np.radians(q))] for q in a])
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        return np.interp((np.arange(count) + shift) / count % 1 * d[-1], d, a), d[-1]


class Arm:
    """Surface around the upper arm in T-pose. a: degrees around the arm, 0 = up, + = front; d: distance from the middle of the body."""

    def __init__(s, side, centre, radius):
        s.side, s.centre, s.radius = side, centre, radius

    def point(s, a, d, off=0.0):
        def p(a, d):
            (y, z), q = s.centre(d), np.radians(a)
            ry, rz = s.radius(d)
            return np.array([s.side * d, y + (ry + off) * np.sin(q), z + (rz + off) * np.cos(q)])
        c = p(a, d)
        n = unit(np.cross(p(a, d + .005) - p(a, d - .005), p(a + 3, d) - p(a - 3, d)))
        (y, z) = s.centre(d)
        return c, n if n @ (c - [c[0], y, z]) > 0 else -n


# ---------------------------------------------------------------- parts

def stations(points, normals, widths, rows, shades):
    """Fills in the sideways direction: right hand of somebody who looks at the strip from outside, top up."""
    c, n = np.array(points), np.array(normals)
    d = unit(np.gradient(c, axis=0))
    out = []
    for k in range(len(c)):
        nn = unit(n[k] - d[k] * (n[k] @ d[k]))
        out.append(dict(c=c[k], n=nn, t=unit(np.cross(nn, d[k])), w=widths[k], y=rows[k], ao=shades[k]))
    return out


def strap(b, st, cell, weight, columns=(-1, 0, 1), sink=.008, edge=.80, back=False, roundness=.55, stiff=True):
    """Strap with a curved cross-section. columns: positions across, sink: how far the edges lie behind the middle.
    back: the strap also gets a back side, "end": only its last piece, which one sees from below.
    stiff: one weight for the whole width, so the strap keeps its width and the straps slide apart when the legs spread."""
    rows, rear = [], []
    for s in st:
        r, q = [], []
        for x in columns:
            p = s["c"] + s["t"] * x * s["w"] / 2 - s["n"] * sink * x * x
            n = unit(s["n"] + s["t"] * x * roundness)
            t = uv(cell * CELL + CELL / 2 + x * (HALF - .5), s["y"])
            w = weight(s["c"] if stiff else p)
            r.append(b.vert(p, n, t, s["ao"] * (1 - (1 - edge) * x * x), w))
            if back and abs(x) == 1:                               # the back side is flat
                q.append(b.vert(p - s["n"] * .0015, -n, t, s["ao"] * .6, w))
        rows.append(r); rear.append(q)
    b.grid(rows)
    if back:
        b.grid([q[::-1] for q in (rear[-2:] if back == "end" else rear[1:])])


def lappet(b, c, n, down, width, row, cell, weight, top=0.0, bulge=.004, ao=(.6, 1.0), detail=2, back=False):
    """Round-ended lappet hanging from c. top: share of the texture that is skipped at the upper end. back: with a back side."""
    n = unit(n - down * (n @ down)); t = unit(np.cross(n, down))
    m = width / (2 * (HALF - 1))                       # metres per texture pixel
    y0, yc, r = top * LAP_H, LAP_H - 4 - (HALF - 1), HALF - 1

    def v(x, y, h):
        p = c + t * x * m + down * (y - y0) * m + n * h
        k = np.clip((y - y0) / (LAP_H - 4 - y0), 0, 1)
        shade = ao[0] + (ao[1] - ao[0]) * k ** .7
        return b.vert(p, unit(n + t * x / r * .5 + down * .25 * (k > .6)), uv(cell * CELL + CELL / 2 + x, LAP_Y[row] + y), shade, weight(p - t * x * m))

    def behind(o):                                                    # same points as the front, so the edge is closed
        q = [b.vert(b.v[i][0], -b.v[i][1], b.v[i][2], .35, b.v[i][4]) for i in o]
        for i in range(1, len(q) - 1):
            b.tri(q[0], q[i], q[i + 1])
    if detail == 0:
        o = [v(-r, y0 + 1, 0), v(r, y0 + 1, 0), v(r, yc + 8, 0), v(.45 * r, yc + r, 0), v(-.45 * r, yc + r, 0), v(-r, yc + 8, 0)]
        b.tri(o[0], o[1], o[2]); b.tri(o[0], o[2], o[5]); b.tri(o[5], o[2], o[3]); b.tri(o[5], o[3], o[4])
        if back:
            behind(o)
        return
    arc = [(-1, .02), (-.71, .755), (0, 1.02), (.71, .755), (1, .02)]
    if detail > 1:
        a = [v(-r, y0 + 1, 0), v(0, y0 + 1, bulge), v(r, y0 + 1, 0)]
        mid = v(0, yc, bulge)
        o = [v(x * r, yc + y * r, 0) for x, y in arc]
        b.quad(a[0], a[1], mid, o[0]); b.quad(a[1], a[2], o[4], mid)
        for p, q in zip(o, o[1:]):
            b.tri(p, q, mid)
    else:
        o = [v(-r, y0 + 1, 0)] + [v(x * r, yc + y * r, 0) for x, y in arc] + [v(r, y0 + 1, 0)]
        b.quad(o[0], o[6], o[5], o[1]); b.quad(o[1], o[5], o[4], o[2]); b.tri(o[2], o[3], o[4])
        if back:
            behind([o[0], o[2], o[3], o[4], o[6]])


def cord(b, path, normals, radius, weight, ao=1.0, columns=4, closed=False, x0=960, scale=None, ends=None):
    """Half-round cord along path, open towards the body. Texture tiles along it. columns 2 = flat ribbon."""
    P, N = np.array(path), np.array(normals)
    if closed:
        P, N = np.r_[P, P[:1]], np.r_[N, N[:1]]
        d = unit(np.r_[P[1:2] - P[-2:-1], P[2:] - P[:-2], P[1:2] - P[-2:-1]])
    else:
        d = unit(np.gradient(P, axis=0))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    k = scale or 32 / (np.pi * radius)                 # texture pixels per metre
    if closed:
        k = round(s[-1] * k / (1024 / 60)) * (1024 / 60) / s[-1]
    ang = np.linspace(-1, 1, columns) * np.radians(100 if columns > 2 else 75)
    rows = []
    for i in range(len(P)):
        n = unit(N[i] - d[i] * (N[i] @ d[i])); t = np.cross(n, d[i])
        r = radius * (ends[i] if ends is not None else 1)
        a = ao if np.isscalar(ao) else ao[i]
        row = []
        for q in ang:
            dirn = n * np.cos(q) + t * np.sin(q)
            p = P[i] + dirn * r
            q1 = q if columns > 2 else q * .45                        # a flat ribbon with too much slope looks grey
            row.append(b.vert(p, n * np.cos(q1) + t * np.sin(q1), uv(x0 + 16 + 15.5 * q / ang[-1], s[i] * k), a * (.72 + .28 * np.cos(q) ** 2), weight(p)))
        rows.append(row)
    b.grid(rows)


def brooch(b, c, n, up, radius, weight, which=0, height=.008, seg=12, back=False):
    """Round brooch, a flat cone with an edge. which: 0 rosette, 1 lion. back: closed on the back side."""
    n = unit(n); up = unit(up - n * (up @ n)); side = np.cross(up, n)
    cx, cy = 160 * which + 80, 864 + 80
    mid = b.vert(c + n * height, n, uv(cx, cy), 1, weight(c))
    ring, rim = [], []
    for k in range(seg):
        a = 2 * np.pi * k / seg
        d = side * np.sin(a) + up * np.cos(a)
        u = uv(cx + 76 * np.sin(a), cy - 76 * np.cos(a))
        p = c + d * radius
        ring.append(b.vert(p + n * height * .45, unit(n + d * .5), u, 1, weight(p)))
        rim.append((b.vert(p + n * height * .45, d, u, .8, weight(p)), b.vert(p * 1 - n * height * .8, d, u, .5, weight(p))))
    for k in range(seg):
        j = (k + 1) % seg
        b.tri(mid, ring[k], ring[j])
        b.quad(rim[k][0], rim[j][0], rim[j][1], rim[k][1])
    if back:
        r = [b.vert(b.v[q[1]][0], -n, b.v[q[1]][2], .5, b.v[q[1]][4]) for q in rim]
        for k in range(1, seg - 1):
            b.tri(r[0], r[k], r[k + 1])


def ring(b, c, n, up, radius, wire, weight, seg=8):
    """Metal ring lying on a surface, with the metal of the brooch's edge."""
    n = unit(n); up = unit(up - n * (up @ n)); side = np.cross(up, n)
    rows = []
    for k in range(seg + 1):
        a = 2 * np.pi * k / seg
        d = side * np.sin(a) + up * np.cos(a)
        rows.append([b.vert(c + d * (radius + q * wire) + n * h, unit(n * .6 + d * q), uv(80 + r * np.sin(a), 944 - r * np.cos(a)), s, weight)
                     for q, h, r, s in ((1, wire * .3, 77, .85), (-1, wire * .8, 63, 1))])
    b.grid(rows)


# ---------------------------------------------------------------- complete rows

LONG = [0, 4, 1, 7, 2, 5, 3, 7, 0, 4, 9, 7, 1, 5, 2, 7]          # order of the strap pictures around the body
QUIET = [0, 1, 2, 3, 9]


def tier(b, surf, count, z_top, z_end, off, rng, cells=QUIET, shift=0.0, width=1.0, columns=(-1, 0, 1), steps=2,
         ao=(.45, .9), weight=skirt_weights, z_ring=None, sway=1.6, swing=None, bend=(), place=None, tuck=0.0, back=False):
    """One row of straps. z_top / z_end: upper end and tip of the fringe (numbers or functions of the angle).
    bend: heights of vertex rows in between (numbers or functions of the angle), the same for all tiers, see hanging().
    tuck: how much deeper the rows above the last bend lie, for a tier under another one.
    back: the ends of the straps have a back side, or one looks through them from below.
    place(angle, z): point between the edge and the last bend, instead of the surface.
    swing {angle: degrees}: the strap next to the angle is thrown to the side, lies on its neighbour and lifts off."""
    top = z_top if callable(z_top) else (lambda a: z_top)
    ang, ring = surf.spread(count, z_ring or (top(0) + z_end) / 2, shift)
    low = surf.spread(count, z_end + .03, shift)
    thrown = {int(np.abs((ang - a + 180) % 360 - 180).argmin()): d for a, d in (swing or {}).items()}
    for i, a in enumerate(ang):
        jit = rng.normal(0, 1, 5)
        a1, dev = low[0][i], thrown.get(i, 0)
        if abs(a1 - a) > 180:
            a1 += 360 * np.sign(a - a1)
        ze, zt = z_end + .005 * jit[0] + (.014 if dev else 0), top(a)
        zz = np.linspace(zt, ze, steps + 1 + 2 * bool(dev))
        if bend:
            mid = [q(a) if callable(q) else q for q in bend]
            zz = np.r_[zt, mid, [(mid[-1] + ze) / 2] * bool(dev), ze]
        c, n, w, y, sh = [], [], [], [], []
        for k, z in enumerate(zz):
            f = (zt - z) / (zt - ze)
            lift = .001 + (.015 if len(columns) > 2 else .019) * smooth(f, .45 if len(columns) > 2 else .30, 1.0) if dev else .003 * jit[2] * f + .004 * (k == len(zz) - 1)
            lift -= tuck * (k < len(bend))
            lift -= .007 * (k == 0)                                     # the upper end stays under the lappets
            p, q = surf.point(a + (a1 - a) * f + (dev * smooth(f, .12, 1.25) * 1.25 if dev else sway * jit[1] * f * f), z, off + lift)
            if place and k <= len(zz) - 2:
                p = place(a + (a1 - a) * f, z) + q * (off + lift)
            c.append(p); n.append(q)
            w.append(low[1] / count * width * (.84 + .16 * f))
            sh.append(ao[0] + (ao[1] - ao[0]) * min(1, f * (2.2 if dev else 1.6)))
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        px = CELL / 1.09 / np.mean(w)                                  # pixels per metre
        y = np.maximum(END - 1 - (d[-1] - d) * px, 2)
        st = stations(c, np.array(n) + (0 if dev else .10 * jit[3]) * np.cross(n, UP), w, y, sh)
        strap(b, st, cells[i % len(cells)], weight, columns, sink=.005 if dev else .008 if len(columns) > 2 else .003, back=bool(dev) or (back and "end"))


def ceiling(b, count, point, z, depth, weight, texture=(48, 60)):
    """Dark ring that faces down between the tunic and the straps: from below one would look through the backs of the straps.
    point(angle, z): just inside the upper tier, z: height as function of the angle, best at the bend of the straps."""
    a = np.arange(count + 1) * 360 / count
    out = [point(x, z(x)) for x in a]
    b.grid([[b.vert(p * [f, f, 1], -UP, uv(texture[0], texture[1] + 60 * i), .34, weight(p)) for p in out]
            for i, f in enumerate((1, 1 - depth))])


def lappets(b, surf, count, rim, row, cells, shift, off, weight, reach=.055, width=1.06, top=0.0, down=0.0, ao=(.55, 1.0), detail=2, z_ring=.97, place=None, back=False):
    """Row of lappets under an edge. rim(angle) = (point, normal) of the edge, down: metres below it, off: distance of
    the tips from the surface `reach` metres below the edge."""
    ang, ring = surf.spread(count, z_ring, shift)
    for i, a in enumerate(ang):
        c, n = rim(a)
        tip, q = surf.point(a, c[2] - reach - down, off)
        if place:
            tip = place(a, c[2] - reach - down) + q * off
        d = unit(tip - c)
        nn = unit(n - d * (n @ d))
        lappet(b, c + d * down, nn, d, ring / count * width, row, cells[i % len(cells)], weight, top, ao=ao, detail=detail, back=back)
