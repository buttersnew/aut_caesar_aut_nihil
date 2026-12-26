"""Arabian tunics with a shawl over the left shoulder, everything on the sheet of arab_cloth_tex.py (one material, one mesh).

    python arab_tunic.py <out.brf> [levels of detail, e.g. 0]

Chest, sleeves and weights from the old arabian_cloth_2 (source/arabian_cloth_old.brf), new UVs. New: skirt in rings with a woven
border and an inner side, belt or sash, shawl. Colours the sheet does not have are its pale cloth tinted by the vertex colours.
"""
import os
import sys

import numpy as np

import arab_cloth_tex as A
import lamellar as L
import musculata_statue as M
import palmyrene_cloth_tex as C
import palmyrene_lamellar as P
import skin as S
from simplify import simplify
from skin import unit

WAIST, THIGH, SHOULDER, WRIST = 1.050, .88, .205, .735


def connected(k):
    """Number of the connected part of every triangle."""
    _, inv = np.unique(k.pos.round(4), axis=0, return_inverse=True); t = inv.ravel()[k.tris]
    group = np.arange(t.max() + 1)
    while True:
        g = group.copy(); np.minimum.at(g, t.ravel(), np.repeat(group[t].min(1), 3)); g = g[g]
        if (g == group).all():
            return group[t[:, 0]]
        group = g


def source():
    """Outer side of the old tunic without its shawl and belt."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "arabian_cloth_old.brf")
    k = S.Skin.from_brf(S.brfany.read_meshes(path)[0])
    part = connected(k); arm = np.abs(k.pos[:, 0]).argmax()
    k = k.keep(part == part[(k.tris == arm).any(1)][0]); k.col[:] = 1
    q = k.pos[k.tris]; f = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    return k.keep(~((q[..., 2].max(1) < 1.0) & ((f * (q.mean(1) - [0, -.02, 0]))[:, :2].sum(1) < 0)))


def mapped(k, uv):
    """Skin with a UV for every corner of every triangle."""
    t = k.tris.ravel(); key, first, inv = np.unique(np.c_[t, uv.reshape(-1, 2).round(5)], axis=0, return_index=True, return_inverse=True)
    i = t[first]
    return S.Skin(k.pos[i], k.nrm[i], uv.reshape(-1, 2)[first], k.col[i], k.w[i], inv.reshape(-1, 3))


def sheet(k, x, y):
    return np.stack([x / 1024, 1 - (k * C.STRIP + y) / 1024], -1)


def upper(old, k, cuff, tint, lod, work=None, goal=(370, 250, 150)):
    """Chest and sleeves on the flat cloth of strip k, the cuffs from strip `cuff`.
    work: object that cuts patterns into the mesh: cut(skin) before the UVs are made, lay(skin, corners, uv) changes them,
    corners(skin) marks vertices that must stay."""
    s, _ = L.split(old, old.pos[:, 2].copy(), WAIST)
    s = s.keep(s.pos[s.tris][..., 2].min(1) > WAIST - 1e-4)
    for x in (-WRIST, -SHOULDER, SHOULDER, WRIST):
        s, _ = L.split(s, s.pos[:, 0].copy(), x)
    if work:
        s = work.cut(s)
    q = s.pos[s.tris]; c = q.mean(1); far = np.abs(c[:, 0])
    arm = far > SHOULDER; hand = far > WRIST
    uv = np.zeros(q.shape[:2] + (2,))
    # sleeves: along the arm to the right, around it downwards, seam below
    mid = axis(old, np.abs(q[..., 0]))
    a = np.arctan2(q[..., 1] - mid[..., 0], q[..., 2] - mid[..., 1])
    ref = np.arctan2(c[:, 1] - mid[..., 0].mean(1), c[:, 2] - mid[..., 1].mean(1))[:, None]
    a = ref + (a - ref + np.pi) % (2 * np.pi) - np.pi
    y = np.clip(157 + a / np.pi * 140, 12, 300)
    along = np.clip((np.abs(q[..., 0]) - SHOULDER) / (WRIST - SHOULDER), 0, 1)
    uv[arm] = sheet(k, 14 + along * 408, y)[arm]
    uv[hand] = sheet(cuff, 431 + 12 * np.clip((np.abs(q[..., 0]) - WRIST) / .025, 0, 1), y)[hand]
    # chest and back: half the way around each, up and over the shoulders
    front = c[:, 1] > -.03
    w = np.degrees(np.arctan2(q[..., 0], np.where(front[:, None], 1, -1) * (q[..., 1] + .03)))
    flat = M.K.smooth(q[..., 2], 1.24, 1.38)                          # across the shoulders evenly, not by the angle
    w = w * (1 - flat) + q[..., 0] / SHOULDER * 88 * flat
    r = np.hypot(q[..., 0] * .6, q[..., 1] + .03)
    u = 217 + np.clip(w / 90, -1.12, 1.12) * 180
    v = 306 - (q[..., 2] - WAIST) * 470 - 330 * np.clip(.13 - r, 0, .1) * (q[..., 2] > 1.45)
    uv[~arm] = sheet(k, u, np.clip(v, 10, 310))[~arm]
    if work:
        uv = work.lay(s, q, uv)
    s = mapped(s, uv)                                               # simplified after the cuts and seams, they stay straight and get coarser too
    s = simplify(s, goal[lod] / len(s.tris), joints=(.035, .025, .02)[lod], limit=(.014, .022, .035)[lod], fixed=work.corners(s) if work else None)
    dyed = s.pos[s.tris].mean(1)[:, 0]; s = S.join([s.keep(np.abs(dyed) <= WRIST), s.keep(np.abs(dyed) > WRIST)])
    pale = np.zeros(len(s.pos), bool); pale[s.tris[np.abs(s.pos[s.tris].mean(1)[:, 0]) > WRIST].ravel()] = True
    s.col = np.where(pale[:, None], 1, tint) * 1.0
    return s


def axis(old, x):
    """Middle of the arm (y, z) at a distance from the body."""
    p = old.pos[(np.abs(old.pos[:, 0]) > .22) & (old.pos[:, 2] > 1.3)]; bins = np.linspace(.22, .76, 7); d = np.abs(p[:, 0])
    m = np.array([(p[(d >= lo) & (d <= hi), 1:].min(0) + p[(d >= lo) & (d <= hi), 1:].max(0)) / 2 for lo, hi in zip(bins, bins[1:])])
    at = (bins[1:] + bins[:-1]) / 2
    return np.stack([np.interp(x, at, m[:, 0]), np.interp(x, at, m[:, 1])], -1)


def skirt(old, k, edge, tint, hem, band, lod):
    """Skirt with folds. edge: strip of the woven border, band: which border and how high it is."""
    part, high = band; n = (16, 12, 12)[lod]; ang = np.arange(n) * 360 / n
    rng = np.random.default_rng(9)
    fold = np.where(np.arange(n) % 2 == 0, 1, -1) * rng.uniform(.5, 1, n) * (.013, .012, .008)[lod]
    wave = lambda a: np.interp(a % 360, np.r_[ang, 360], np.r_[fold, fold[0]])
    low = old.keep(old.pos[old.tris][..., 2].min(1) < WAIST + .1)
    q = np.array([[S.rays(np.array([[0, -.01, z]]), np.array([[np.sin(a), np.cos(a), 0]]), low)[0] for a in np.radians(np.arange(0, 360, 10))] for z in (1.05, .97, .88, .78, .70, .64)])
    q = np.where(np.isfinite(q), q, np.nanmedian(np.where(np.isfinite(q), q, np.nan), 1, keepdims=True))
    q = (np.roll(q, 1, 1) + 2 * q + np.roll(q, -1, 1)) / 4

    def point(a, z):
        r = [np.interp(a % 360, np.arange(0, 361, 10), np.r_[x, x[:1]]) for x in q]
        r = np.interp(-z, [-1.05, -.97, -.88, -.78, -.70, -.64], r) + max(0, .64 - z) * .16 - .006 + .012 * M.K.smooth(1.04 - z, 0, .10) + wave(a) * M.K.smooth(1.02 - z, 0, .30)
        a = np.radians(a)
        return np.array([r * np.sin(a), r * np.cos(a) - .01, z])
    weight = lambda p: S.sample_weights([[p[0], p[1], max(p[2], .63)]], low)[0]
    light = lambda a: .88 + .12 * np.clip(wave(a) / .009, -1, 1)
    f = lambda z: (lambda a: z)
    b = S.Builder(); rows = [WAIST + .008, .96, THIGH, .80, hem + high] if hem > .58 and lod < 2 else [WAIST + .008, THIGH, hem + high] if hem > .58 else [WAIST + .008, .96, THIGH, .76, .64, hem + high] if lod < 2 else [WAIST + .008, THIGH, .64, hem + high]
    P.around(b, k, ang, point, [f(z) for z in rows], list(np.interp([-z for z in rows], [-rows[0], -rows[-1]], [.04, .97])), A.PLAIN, weight, [.80] + [1] * (len(rows) - 1), light=light)
    cloth = b.skin(); cloth.col = cloth.col * tint
    b = S.Builder()
    P.around(b, edge, ang, point, [f(hem + high), f(hem)], [.03, .97], part, weight, [1, 1], light=light)
    return S.join([cloth, b.skin()])


def around_waist(solid, z, n):
    """Points and normals of a belt. It begins under the shawl on the right hip and overlaps there by one piece, so no seam shows."""
    p, q = M.ring(solid, z, n); i = np.hypot(p[:, 0] - .10, p[:, 1] - .10).argmin()
    i = (i + np.arange(n + 2)) % n
    return p[i], q[i]


def belt(solid, k, lod):
    b = S.Builder(); on = S.Later(solid); n = (12, 12, 10)[lod]
    p, q = around_waist(solid, WAIST + .012, n)
    P.ribbon(b, k, p + q * (.009, .010, .012)[lod], q, .054, .008, on, np.arange(n + 2) / (n / 4), 3, part=A.LEATHER)
    return b.skin()


def sash(solid, k, lod, part=A.PLAIN):
    """Wide cloth around the waist, wound in two turns that do not lie quite parallel."""
    b = S.Builder(); on = S.Later(solid); n = 12; f = np.arange(n + 2) / n * 2 * np.pi
    for dz, tilt, out in ((.028, .008, .003), (-.016, -.006, .007))[:2 if lod < 2 else 1]:
        p, q = around_waist(solid, WAIST + .012 + dz, n)
        p[:, 2] += tilt * np.sin(f)
        P.ribbon(b, k, p + q * out, q, .066 if lod < 2 else .11, .009, on, np.arange(n + 2) / (n / 4), 3, part=part)
    return b.skin()


def shawl(solid, line, k, edge, lod, amp, ends=(True, True), gap=.007, scale=(620, 900), long=420, first=14, border=(A.TRIM, .034)):
    """Gathered cloth along (x, z, width, slope 0 front - 90 top - 180 back). It repeats back and forth on the flat cloth of strip k,
    its ends have a woven edge of strip `edge`, border: which one and how high."""
    if lod and len(line) > 4:
        line = [l for i, l in enumerate(line) if i in (0, len(line) - 1) or l[3] not in (0, 180) or l[1] < 1 or lod == 1 or i % 2 == 0]
    out = []
    for x, z, w, g in line:
        side = 1 if g < 90 else -1
        t = S.rays(np.array([[x, -.03, z]]), np.array([[0, side, 0.0]]), solid)[0]
        y = -.03 + side * (t if np.isfinite(t) else .05)
        out.append(((x, y if g in (0, 180) else {90: -.035}.get(g, .55 * y - .015), z), w, 1.0, g))
    b = S.Builder(); on = S.Later(solid); folds = FOLDS[lod]; n = len(folds[0])
    M.swag(b, out, solid, on, amp, (20, 400, 20, 300), folds, gap)
    m = len(out); at = np.array([v[0] for v in b.v[:m * n]])
    gap = gap + .007 * (at[:, 2] < 1.0)                             # more room where the legs move the cloth
    clear = np.ones((m, n)) * .01                                  # valleys of the folds and loose ends stay above the tunic
    clear[0] *= 1 if ends[0] else -.5; clear[-1] *= 1 if ends[1] else -.5
    g3 = at.reshape(m, n, 3)                                        # loose ends hang on straight from the rows before
    for i, j, l in ((0, 1, 2), (m - 1, m - 2, m - 3)):
        if ends[i > 0]:
            for q in ((j, i) if m > 4 else (i,)):
                g3[q] = g3[l if m > 4 else j] + np.array(out[q][0]) - out[l if m > 4 else j][0]
    at = g3.reshape(-1, 3); q = S.closest(at, solid)[0]; d = np.linalg.norm(at - q, axis=1)
    most = gap + np.where(np.isin(np.arange(m * n) % n, (0, n - 1)), .002, .022)                    # no edge stands off the hip
    row = np.arange(m * n) // n; most[(ends[0] & (row < 2)) | (ends[1] & (row > m - 3))] += .03                 # keeps the ends straight
    at = np.where((d > most)[:, None], q + (at - q) * (most / np.maximum(d, 1e-6))[:, None], at)
    fit = np.where((at[:, 2] < 1.0)[:, None], S.push_out(at, solid, gap.max(), 4), S.push_out(at, solid, gap.min(), 4)); at = np.where((clear > 0).ravel()[:, None], fit, at).reshape(m, n, 3)
    for i in range(m * n):
        b.v[i] = (at.reshape(-1, 3)[i], *b.v[i][1:])
    for i in range(m):
        for j, e in enumerate((0, n - 1)):
            b.v[m * n + 2 * i + j] = (at[i, e], *b.v[m * n + 2 * i + j][1:])
    x, step, xs = 16.0, 1, []
    for i in range(m):                                             # back and forth, turned at a row of vertices
        d = 0 if i == 0 else np.linalg.norm(at[i] - at[i - 1], axis=1).mean() * scale[0]
        if not 12 <= x + step * d <= long:
            step = -step
        x = np.clip(x + step * d, 12, long); xs.append(x)
    wide = lambda i: min(280, np.linalg.norm(np.diff(at[i], axis=0), axis=1).sum() * scale[1])
    for i in range(m):
        for j in range(n):
            v = b.v[i * n + j]; b.v[i * n + j] = (v[0], v[1], tuple(sheet(k, xs[i], first + wide(i) * folds[0][j])), *v[3:])
        for j in (0, 1):
            v = b.v[m * n + 2 * i + j]; b.v[m * n + 2 * i + j] = (v[0], v[1], tuple(sheet(k, xs[i], first + wide(i) * j)), *v[3:])
    cloth = b.v[:]; r = S.Builder(); r.v, r.t = cloth, b.t
    s = r.skin()
    trim = S.Builder()
    for i, j, want in ((0, 1, ends[0]), (m - 1, m - 2, ends[1])):
        if not want:
            continue
        d = unit((at[i] - at[j]).mean(0)); nn = np.array([cloth[i * n + q][1] for q in range(n)])
        for sign, dark in ((1, 1.0), (-1, .5)):
            trim.grid([[trim.vert(at[i, q] + d * o, nn[q] * sign, P.column_uv(edge, .05 + .5 * folds[0][q], border[0], y), dark, on(at[i, q])) for q in range(n)] for o, y in ((0, .04), (border[1], .96))])
    return s, trim.skin() if trim.v else None


FOLDS = [([0, .14, .38, .62, .86, 1], [0, 1, .1, 1, .3, 0]), ([0, .2, .5, .8, 1], [0, 1, .15, .9, 0]), ([0, .3, .7, 1], [0, .8, .5, 0])]      # place and height
# below the belt the rows lie at the heights of the skirt's rows, or the cloth sinks into it when a leg swings
OVER = [(.088, .80, .165, 0), (.090, .88, .175, 0), (.088, .96, .18, 0), (.082, 1.03, .18, 0), (.055, 1.16, .185, 0), (.010, 1.295, .185, 0), (-.052, 1.42, .175, 0),
        (-.112, 1.525, .15, 45), (-.126, 1.560, .15, 90), (-.116, 1.530, .15, 135), (-.070, 1.42, .17, 180), (-.012, 1.28, .185, 180), (.034, 1.15, .185, 180),
        (.068, 1.03, .18, 180), (.080, .96, .18, 180), (.084, .88, .175, 180), (.086, .80, .17, 180)]
DRAPE = [(.105, 1.070, .12, 0), (.074, 1.155, .155, 0), (.014, 1.29, .18, 0), (-.052, 1.42, .18, 0),
         (-.112, 1.525, .16, 45), (-.126, 1.560, .16, 90), (-.112, 1.530, .18, 135), (-.072, 1.42, .225, 180), (-.025, 1.285, .25, 180), (.025, 1.17, .23, 180), (.070, 1.070, .16, 180)]
HANG = [(.090, 1.040, .11, 0), (.098, .96, .125, 0), (.103, .88, .13, 0), (.110, .76, .14, 0), (.115, .64, .14, 0), (.118, .566, .14, 0)]
RED, WHITE = 2, 1
PLAIN = np.ones(3)
# strip and tint of the tunic, strip of cuffs and border, border, hem, strip and tint of the shawl
ARMOURS = {"arabian_cloth_1": dict(k=WHITE, tint=np.array([1.12, 1.14, 1.20]), edge=WHITE, band=(A.TRIM, .032), hem=.50, shawl=RED, dye=PLAIN, wound=True),
           "arabian_cloth_2": dict(k=WHITE, tint=np.array([.36, .56, .90]), edge=RED, band=(A.SCROLL, .078), hem=.600, shawl=0, dye=np.array([.78, .76, .90]), wound=False),
           "arabian_cloth_3": dict(k=0, tint=PLAIN, edge=0, band=(A.SCROLL, .078), hem=.600, shawl=WHITE, dye=np.array([.36, .60, .34]), wound=False)}


def sunk(k, cover, hem, deep=.016):
    """Moves the tunic inwards where the shawl or the belt lies over it, so that both can be coarse without the tunic coming through."""
    P_, inv = np.unique(k.pos.round(5), axis=0, return_inverse=True); inv = inv.ravel()
    n = np.zeros_like(P_); np.add.at(n, inv, k.nrm); n = unit(n)
    hit = np.isfinite(S.rays(P_ - n * .02, n, cover, far=.075, cull=False)) & (P_[:, 2] > hem + .02)
    k.pos = P_[inv] - (n * deep * hit[:, None])[inv]
    return k


MIX = np.array([(a, b, 6 - a - b) for a in range(7) for b in range(7 - a)]) / 6


def no_arms(s):
    """Without the sleeves: an arm in front of the shawl is no fault."""
    return s.keep(np.abs(s.pos[s.tris][..., 0]).max(1) < .23)


def settle(loose, tunic, most=.030, rounds=12):
    """Lifts the loose cloth where the tunic comes through it in motion. source/tunic_poses.npz holds frames of the game's animations
    (written by shawl_test.py --poses)."""
    tunic = no_arms(tunic)
    d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "tunic_poses.npz")); poses = [S.deform(tunic, d["rest"], g) for g in d["poses"]]
    cloth = S.join(loose); P_, inv = np.unique(cloth.pos.round(5), axis=0, return_inverse=True); inv = inv.ravel()
    q = P_[inv][cloth.tris]; face = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); c = q.mean(1)
    out = c - np.c_[np.zeros(len(c)), np.full(len(c), -.02), np.minimum(c[:, 2], 1.42)]
    seen = (face * out).sum(1) > 0                                  # not the inner side of folds and borders
    n = np.zeros_like(P_)
    for i in range(3):
        np.add.at(n, inv[cloth.tris[seen, i]], face[seen])
    n = unit(n); lift = np.zeros(len(P_)); tri = inv[cloth.tris[seen]]
    for _ in range(rounds):
        cloth.pos = P_[inv] + n[inv] * lift[inv][:, None]; need = np.zeros(len(P_))
        for g, under in zip(d["poses"], poses):
            p = S.deform(cloth, d["rest"], g).pos[cloth.tris[seen]]; m = unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))
            deep = S.rays(np.einsum("sv,tvx->stx", MIX, p).reshape(-1, 3), np.tile(m, (len(MIX), 1)), under, far=.05).reshape(len(MIX), -1)
            deep = np.where(np.isfinite(deep), deep + .002, 0)
            for i in range(3):
                np.maximum.at(need, tri[:, i], (deep * (MIX[:, i:i + 1] > .3)).max(0))
        if need.max() == 0:
            break
        lift = np.minimum(lift + .5 * need, most)
    k = 0
    for part in loose:
        part.pos = cloth.pos[k:k + len(part.pos)]; k += len(part.pos)
    return loose


def pieces(lod, k, tint, edge, band, hem, shawl_strip, dye, wound):
    old = source()
    parts = [upper(old, k, edge, tint, lod), skirt(old, k, edge, tint, hem, band, lod)]
    full = S.join([upper(old, k, edge, tint, 0), skirt(old, k, edge, tint, hem, band, 0)])
    gap = (.013, .020, .024)[lod]
    if wound:
        w = sash(full, shawl_strip, lod); solid = S.join([full, sash(full, shawl_strip, 0)])
        cloths = [shawl(full, DRAPE, shawl_strip, shawl_strip, lod, .012, (False, False), gap), shawl(full, HANG if lod == 0 else [HANG[i] for i in ((0, 2, 3, 4, 5) if lod == 1 else (0, 2, 4, 5))], shawl_strip, shawl_strip, lod, .006, (False, True), gap - .004)]
    else:
        w = belt(full, k if k != WHITE else 0, lod); solid = S.join([full, belt(full, 0, 0)])
        cloths = [shawl(solid, OVER, shawl_strip, edge, lod, .010, gap=gap)]
    parts = [sunk(p, S.join([w] + [c for c, _ in cloths]), hem + band[1]) for p in parts]
    parts.append(S.lining(parts[1], THIGH))                          # inner side of the skirt, cut from its final shape
    loose = []
    for cloth, trim in cloths:
        cloth.col = cloth.col * dye; loose += [cloth] + ([trim] if trim else [])
    return parts, w, settle(loose, S.join(parts + [w]), .012 if wound else .030)     # a sash end that is lifted more stands off the hip


def build(lod, **look):
    parts, w, loose = pieces(lod, **look)
    s = S.join(parts + [w] + loose)
    s.col = np.clip(s.col * (1 - .50 * S.occlusion(s, s, n=24))[:, None] * 1.04, 0, 1)
    return s


def looks(name):
    look = dict(ARMOURS[name]); look["shawl_strip"] = look.pop("shawl")
    return look


def meshes(job):
    name, lod = job
    return build(lod, **looks(name)).to_brf(name + ("", ".lod1", ".lod2")[lod], "arab_cloth")


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    lods = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "012")]
    with ProcessPoolExecutor(4) as pool:
        ms = list(pool.map(meshes, [(name, lod) for name in ARMOURS for lod in lods]))
    with open(sys.argv[1], "wb") as f:
        f.write(S.brfmesh.write_brf([("rfver ", b"\1\0\0\0"), ("mesh", ms), ("end", b"")]))
    for m in ms:
        print(f"{m['name']:24s} {m['material']:12s} {len(m['tris'])} triangles {len(m['verts'])} vertices")
