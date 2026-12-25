"""Noble Arabian tunics on the sheet of arab_noble_tex.py (one material, one mesh each).

    python arab_noble.py <out.brf> [levels of detail, e.g. 0]

1: undyed, blue vine band with pearls as round collar, front strip, cuffs and hem, yellow sash
2: blue, golden rosettes down the front, chevrons along the hem, red drape and sash
3: dark blue, wide sash in the red of the suns, open mantle with suns

Body, skirt, sash and loose cloth come from arab_tunic.py, the trousers from palmyrene_lamellar.py. The patterns are cut into
the mesh, so they lie in one surface with the cloth and move with it.
"""
import os
import sys

import numpy as np

import arab_cloth_tex as A
import arab_noble_tex as N
import arab_tunic as T
import lamellar as L
import palmyrene_lamellar as P
import skin as S
from simplify import simplify

HEM = .585                                                        # above the knee, so that the bent calf swings under it
KNEE = .45
CALF = .35                                                         # share of the calf in the weights of the hem behind
BELOW, COLLAR = 1.140, .080                                       # lower end of the front strip of 1, width of the collar


def at(area, x, y):
    """Point of a band, x in pixels, y 0..1 from its upper edge."""
    return np.stack(np.broadcast_arrays(np.asarray(x) / 1024, 1 - (area[0] + .5 + np.asarray(y) * (area[1] - 1)) / 1024), -1)


def around(q, y0=-.03):
    """Angle of the corners of triangles around the body in turns, without a jump inside a triangle."""
    c = q.mean(1); m = np.arctan2(c[:, 0], c[:, 1] - y0)[:, None]; a = np.arctan2(q[..., 0], q[..., 1] - y0)
    return (m + (a - m + np.pi) % (2 * np.pi) - np.pi) / (2 * np.pi)


class Vine:
    """Collar, front strip down to the belt and cuffs of tunic 1."""
    wide, cuff = .044, .655

    def neck(s, k, p):
        """Distance from the neck, along which the collar lies. The mesh is closed there, the head of the figure covers it."""
        if not hasattr(s, "edge"):                                  # before anything is cut
            a = np.radians(np.arange(0, 360, 5)); o = np.c_[.060 * np.sin(a), .058 * np.cos(a) - .042, 0 * a + 1.9]
            s.edge = o - np.c_[0 * a, 0 * a, S.rays(o, np.tile([[0, 0, -1.0]], (len(a), 1)), k, cull=False)]
        d = np.linalg.norm(p[..., None, :] - s.edge, axis=-1).min(-1)
        return np.where((np.hypot(p[..., 0] / .060, (p[..., 1] + .042) / .058) < 1) & (p[..., 2] > 1.4), -d, d)

    def cut(s, k):
        s.neck(k, k.pos)
        # always through the whole mesh: a cut that ends inside it leaves a point without a partner, and a slit when that point moves
        for z in (1.36, 1.42, 1.48, 1.53):                          # finer triangles for a round collar
            k, _ = L.split(k, k.pos[:, 2].copy(), z)
        for x in (-.14, -.08, .08, .14):
            k, _ = L.split(k, k.pos[:, 0].copy(), x)
        k, _ = L.split(k, s.neck(k, k.pos), COLLAR)
        for x in (-s.wide, s.wide):
            k, _ = L.split(k, k.pos[:, 0].copy(), x)
        for z in (BELOW, BELOW + .014):
            k, _ = L.split(k, k.pos[:, 2].copy(), z)
        for x in (-s.cuff, s.cuff):
            k, _ = L.split(k, k.pos[:, 0].copy(), x)
        return k

    def lay(s, k, q, uv):
        c = q.mean(1); d = s.neck(k, q); collar = s.neck(k, c) < COLLAR
        uv[collar] = at(N.VINE, around(q, s.edge[:, 1].mean()) * 768, np.clip(d / COLLAR, 0, 1))[collar]
        strip = (c[:, 1] > 0) & (np.abs(c[:, 0]) < s.wide) & (c[:, 2] > BELOW) & ~collar
        uv[strip] = at(N.VINE, 200 + q[..., 2] * 830, (q[..., 0] / s.wide + 1) / 2)[strip]
        end = strip & (c[:, 2] < BELOW + .014)
        uv[end] = at(N.PEARLS, 100 + q[..., 0] * 1060, (BELOW + .014 - q[..., 2]) / .014)[end]
        s.cuffs(q, c, uv, N.CUFF, 440)
        return uv

    def corners(s, k):
        return (k.pos[:, 1] > 0) & (np.abs(np.abs(k.pos[:, 0]) - s.wide) < 1e-4) & (k.pos[:, 2] < BELOW + .015)

    def cuffs(s, q, c, uv, area, long):
        """Pattern around the wrist, the seam below."""
        hand = np.abs(c[:, 0]) > s.cuff; side = np.sign(c[:, 0])
        x = np.abs(q[..., 0]); mid = T.axis(T.source(), np.full(1, .72))[0]
        m = np.arctan2(c[:, 1] - mid[0], c[:, 2] - mid[1])[:, None]; a = np.arctan2(q[..., 1] - mid[0], q[..., 2] - mid[1])
        a = m + (a - m + np.pi) % (2 * np.pi) - np.pi
        wide = x.max()
        uv[hand] = at(area, 2 + (long - 4) * np.clip(a / (2 * np.pi) + .5, 0, 1), np.clip((x - s.cuff) / (wide - s.cuff), 0, 1))[hand]


class Rosettes:
    """Strip of squares from the neck to the hem of tunic 2."""
    wide = .036

    def cut(s, k):
        for x in (-s.wide, s.wide):
            k, _ = L.split(k, k.pos[:, 0].copy(), x)
        return k

    def corners(s, k):
        return (k.pos[:, 1] > -.01) & (np.abs(np.abs(k.pos[:, 0]) - s.wide) < 1e-4) & (k.pos[:, 2] > 1.44)      # upper end of the strip

    def lay(s, k, q, uv):
        c = q.mean(1); on = (c[:, 1] > 0) & (np.abs(c[:, 0]) < s.wide)
        uv[on] = at(N.ROSETTES, np.clip((1.545 - q[..., 2]) * 760, 1, 739), (q[..., 0] / s.wide + 1) / 2)[on]
        return uv


def dyed(k, tint):
    """The pale cloth takes the dye, the patterns keep their own colours."""
    return np.where(k.uv[:, 1:] > 1 - N.SUNS[0] / 1024 + 1e-4, tint, 1.0)


def follow(k, hem):
    """The back of the skirt goes with the calves, too."""
    f = CALF * np.interp(k.pos[:, 2], (hem, .82), (1, 0)) * np.interp(k.pos[:, 1], (-.10, .02), (1, 0))      # a bent calf lifts the cloth behind it
    for thigh, calf in ((S.THIGH_L, S.THIGH_L + 1), (S.THIGH_R, S.THIGH_R + 1)):
        w = k.w[:, thigh] * f; k.w[:, calf] += w; k.w[:, thigh] -= w
    k.w = S.limit(k.w)
    return k


def skirt(old, lod, hem, high, area, tiles, tint, strip=None):
    k = follow(T.skirt(old, 0, 0, T.PLAIN, hem, (A.PLAIN, high), lod), hem)
    if strip:
        c = k.centre(); front = c[:, 1] > 0; k = S.join([k.keep(~front), strip.cut(k.keep(front))])
    q = k.pos[k.tris]; c = q.mean(1); uv = k.uv[k.tris].copy()
    if strip:
        body = uv.copy(); strip.lay(k, q, body); above = c[:, 2] > hem + high; uv[above] = body[above]
    if area:
        low = c[:, 2] < hem + high; turn = around(q, -.01)
        if area[2] == 1024:
            x = turn * 1024 * tiles
        else:                                                       # a quarter of the way for every repeat, mirrored
            x = np.abs((turn * tiles + 1) % 2 - 1); x = np.where(np.abs(x - x.mean(1, keepdims=True)) > .8, np.round(x.mean(1, keepdims=True)), x) * (area[2] - 2) + 1
        uv[low] = at(area, x, np.clip((hem + high - q[..., 2]) / high, 0, 1))[low]
    k = T.mapped(k, uv); k.col = k.col * dyed(k, tint)
    return k


def trousers(lod, tint, strip=0):
    """Wide straight trousers of the Palmyrene lamellar armours (palmyrene_lamellar.py), whose sheet has them at the same place."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "palmyran_lamellar_old.brf")
    src = {m["name"]: m for m in S.brfany.read_meshes(path)}
    cloth = P.dress(P.source(src, ("", ".lod1", ".lod2")[lod])[1], strip)
    k = cloth.keep(cloth.pos[cloth.tris][..., 2].max(1) < .80)
    k = simplify(k, (.60, .75, 1)[lod], joints=.040)
    k, _ = L.split(k, k.pos[:, 2].copy(), HEM + .02)                # tuck() moves only what the skirt covers
    k.col = np.ones_like(k.col) * tint * np.interp(k.pos[:, 2], (.50, .66), (1, .45))[:, None]
    return k


def tuck(legs, outer, most=.05, rounds=14):
    """Moves the thighs inwards where they come through the skirt in motion (the frames of arab_tunic.settle)."""
    d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "tunic_poses.npz")); skirts = [S.deform(outer, d["rest"], g) for g in d["poses"]]
    P_, inv = np.unique(legs.pos.round(5), axis=0, return_inverse=True); inv = inv.ravel(); tri = inv[legs.tris]
    axis = np.c_[np.where(P_[:, 0] < 0, -.10, .10), np.full(len(P_), -.035), P_[:, 2]]; n = S.unit(axis - P_); free = P_[:, 2] > HEM + .01
    tris = np.nonzero(free[tri].any(1))[0]; move = np.zeros(len(P_))
    for _ in range(rounds):
        legs.pos = P_[inv] + n[inv] * move[inv][:, None]; need = np.zeros(len(P_))
        for g, skirt_ in zip(d["poses"], skirts):
            p = S.deform(legs, d["rest"], g).pos[legs.tris[tris]]; m = S.unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))
            t = S.rays(np.einsum("sv,tvx->stx", T.MIX, p).reshape(-1, 3), -np.tile(m, (len(T.MIX), 1)), skirt_, far=.06, cull=False).reshape(len(T.MIX), -1)
            t = np.where(np.isfinite(t), t + .003, 0)
            for i in range(3):
                np.maximum.at(need, tri[tris, i], (t * (T.MIX[:, i:i + 1] > .2)).max(0))
        need *= free
        if need.max() == 0:
            break
        move = np.minimum(move + .5 * need, np.where(P_[:, 2] < HEM + .03, .008, most))      # hardly at the hem, or the leg looks pinched
    return legs


# rows below the belt at the heights of the skirt's rows, x > 0 is the wearer's right
MANTLE = [(-.132, .675, .175, 0), (-.131, .80, .175, 0), (-.128, .88, .170, 0), (-.124, .96, .165, 0), (-.119, 1.04, .155, 0), (-.115, 1.17, .145, 0), (-.119, 1.30, .145, 0), (-.128, 1.43, .150, 0),
          (-.138, 1.522, .150, 45), (-.139, 1.552, .165, 90), (-.118, 1.525, .205, 135), (-.105, 1.42, .212, 180), (-.098, 1.28, .200, 180), (-.096, 1.15, .195, 180),
          (-.096, 1.04, .195, 180), (-.097, .96, .200, 180), (-.099, .88, .205, 180), (-.103, .80, .215, 180), (-.106, .675, .220, 180)]
HANG = [(.090, 1.040, .11, 0), (.098, .96, .125, 0), (.103, .88, .13, 0), (.109, .80, .14, 0), (.115, .665, .14, 0)]



def mirrored(k):
    """The other side: left and right bones changed."""
    k = k.copy(); k.pos = k.pos * [-1, 1, 1]; k.nrm = k.nrm * [-1, 1, 1]; k.tris = k.tris[:, ::-1].copy()
    swap = np.arange(S.BONES); swap[1:7] = [4, 5, 6, 1, 2, 3]; swap[10:20] = [15, 16, 17, 18, 19, 10, 11, 12, 13, 14]
    k.w = k.w[:, swap]
    return k


def mantle(solid, lod, gap):
    """Two lengths of cloth from the thighs over the shoulders, joined down the back."""
    line = [l for i, l in enumerate(MANTLE) if i not in ((5, 12), (5, 12), (3, 5, 6, 8, 12, 13, 15))[lod]]
    s, trim = T.shawl(solid, line, 1, 0, max(1, lod), .009 if lod else .006, gap=gap, scale=(820, 900), long=9999, first=101)
    out = []
    for k, tint in ((s, 1), (trim, np.array([.33, .32, .31]))):
        k.col = k.col * tint; back = (k.pos[:, 1] < -.05) & (k.pos[:, 2] < 1.56) & (k.pos[:, 0] > -.028)
        k.pos[back, 0] = 0
        flat = (k.pos[:, 1] < -.05) & (k.pos[:, 2] < 1.50)             # evenly from the seam down the back, so that the suns stay round there
        if k is s:
            k.uv[flat, 1] = 1 - (N.SUNS[0] + 108 + np.abs(k.pos[flat, 0]) * 900) / 1024
        out += [k, mirrored(k)]
    return out


BLUE = N.DYE_BLUE / np.array([.9, .9, .9]) * .9
ARMOURS = {"arabian_noble_cloth_1": dict(tint=np.array([.90, .77, .58]), hem=HEM, sash=np.array([.98, .74, .14]), legs=np.array([.50, .13, .17])),
           "arabian_noble_cloth_2": dict(tint=BLUE, hem=HEM, sash=np.array([.62, .13, .13]), legs=np.array([.50, .13, .17])),
           "arabian_noble_cloth_3": dict(tint=np.array([.20, .29, .58]), hem=HEM, sash=np.array([.66, .27, .15]), legs=np.array([.44, .42, .40]))}


def looks(name):
    return dict(ARMOURS[name], kind=int(name[-1]))


LIFT = .012, .024, .030                                                     # how far the sash end may move outwards for the legs


def closed(k, n):
    """Faces between the folds and the flat back strip at both ends of a cloth from shawl() with n columns, or one looks in from below."""
    m = len(k.pos) // (n + 2); b = S.Builder()
    for i in (0, m - 1):
        v = [b.vert(k.pos[i * n + q], (0, 0, -1), k.uv[i * n + q], k.col[i * n + q] * .4, k.w[i * n + q]) for q in range(n)]
        for q in range(1, n - 1):
            b.tri(v[0], v[q], v[q + 1])
    return S.join([k, b.skin()])


def pieces(lod, kind, tint, hem, sash, legs):
    old = T.source(); gap = (.013, .020, .024)[lod]
    work = {1: Vine, 2: Rosettes}.get(kind, lambda: None)
    band = {1: (.056, N.VINE, 1), 2: (.052, N.CHEVRONS, 2)}.get(kind, (.03, None, 0))

    def tunic(level, plain=False):
        w = None if plain else work()
        u = T.upper(old, 0, 0, T.PLAIN, level, w, (290, 200, 130)); u.col = dyed(u, tint) * 1.0
        return [u, skirt(old, level, hem, *band, tint, w if kind == 2 else None)]
    full = S.join(tunic(0, True) if kind != 2 else [T.upper(old, 0, 0, T.PLAIN, 0), skirt(old, 0, hem, *band, tint)])
    parts = tunic(lod)
    w = T.sash(full, 0, lod); w.col = w.col * sash; wound = T.sash(full, 0, 0); solid = S.join([full, wound])
    if kind == 1:
        hang = HANG if lod < 2 else [HANG[i] for i in (0, 2, 4)]
        cloths = [T.shawl(full, [(-x, z, b, g) for x, z, b, g in hang], 0, 0, lod, .006, (False, True), gap - .004)]
    elif kind == 2:
        hang = HANG if lod < 2 else [HANG[i] for i in (0, 2, 4)]
        cloths = [T.shawl(full, T.DRAPE, 0, 0, lod, .012, (False, False), gap), T.shawl(full, hang, 0, 0, lod, .006, (False, True), gap - .004)]
    else:
        cloths = []
    loose = []
    for cloth, trim in cloths:
        cloth.col = cloth.col * sash; loose.append(cloth)
        if trim:
            trim.col = trim.col * [.85, .66, .30]; loose.append(trim)
    if kind == 3:
        loose = mantle(solid, lod, gap)
    parts = [T.sunk(p, S.join([w] + loose), hem + band[0]) for p in parts]
    inside = S.lining(parts[1], T.THIGH); p = inside.pos              # plain cloth without seams: nobody sees a pattern in there
    dark = inside.col.max(1, keepdims=True); inside.col = np.where(dark < .3, dark, .45) * tint
    inside.uv = np.c_[(60 + (p[:, 1] + .25) * 600) / 1024, 1 - (60 + (p[:, 2] - .5) * 330 + np.abs(p[:, 0]) * 330) / 1024]
    parts.append(inside)
    loose = T.settle(loose, S.join(parts + [w]), *(() if kind == 3 else (LIFT[lod],)))
    if kind == 3:
        loose = [closed(q, len(T.FOLDS[max(1, lod)][0])) for q in loose[:2]] + loose[2:]      # the borders follow after the two cloths
    return parts + [tuck(trousers(lod, legs), parts[1])], w, loose


def build(lod, **look):
    parts, w, loose = pieces(lod, **look)
    s = S.weld(S.join(parts + [w] + loose))
    s.col = np.clip(s.col * (1 - .50 * S.occlusion(s, s, n=24))[:, None] * 1.04, 0, 1)
    return s


def meshes(job):
    name, lod = job
    return build(lod, **looks(name)).to_brf(name + ("", ".lod1", ".lod2")[lod], "arab_noble_cloth")


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    lods = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "012")]
    with ProcessPoolExecutor(5) as pool:
        ms = list(pool.map(meshes, [(name, lod) for name in ARMOURS for lod in lods]))
    with open(sys.argv[1], "wb") as f:
        f.write(S.brfmesh.write_brf([("rfver ", b"\1\0\0\0"), ("mesh", ms), ("end", b"")]))
    for m in ms:
        print(f"{m['name']:28s} {m['material']:16s} {len(m['tris'])} triangles {len(m['verts'])} vertices")
