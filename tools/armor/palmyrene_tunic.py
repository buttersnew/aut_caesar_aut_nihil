"""Palmyrene tunics with trousers on the sheet of palmyrene_cloth_tex.py (one material, one mesh each).

    python palmyrene_tunic.py <out.brf> [levels of detail, e.g. 0]

1: dark red, golden spirals down the front, violet sash with a hanging end
2: blue, red sash, dark red shawl with golden spirals over the left shoulder
3: ochre, blue bands with dots down the front and around the upper arms, violet sash

Body, skirt, sash and shawl come from arab_tunic.py, the trousers from palmyrene_lamellar.py. Every band is the hem of the sheet.
"""
import sys

import numpy as np

import arab_noble as N
import arab_tunic as T
import lamellar as L
import palmyrene_cloth_tex as C
import skin as S

HEM, HIGH = N.HEM, .066
JOIN = 1.36                                                       # the band down the front begins anew here, in the skirt at the row T.THIGH
FIGURE = C.COLUMN_W / C.FIGURES                                   # pixels from one spiral or dot to the next
CUFF = [421, 401, 382]                                            # the flat cloth of a strip ends here


def band(k, x, y):
    """Point of the hem band of strip k, x in pixels from its left end, y 0..1 from its upper edge."""
    return N.at((k * C.STRIP + C.HEM[0], C.HEM[1]), C.COLUMN_X + np.clip(x, .5, C.COLUMN_W - .5), np.clip(y, .02, .98))


class Bands:
    """Cuffs, and as wanted a band down the front and one around each upper arm."""
    wide, cuff, arm = .035, .695, (.350, .415)

    def __init__(s, k, front, arms):
        s.k, s.front, s.arms = k, front, arms

    def cut(s, k):
        for x in (s.cuff,) + (s.arm if s.arms else ()):
            for x in (-x, x):
                k, _ = L.split(k, k.pos[:, 0].copy(), x)
        if s.front:
            k, _ = L.split(k, k.pos[:, 2].copy(), JOIN)
            k = s.sides(k)
        return k

    def sides(s, k):
        for x in (-s.wide, s.wide):
            k, _ = L.split(k, k.pos[:, 0].copy(), x)
        return k

    def corners(s, k):
        return (k.pos[:, 1] > -.01) & (np.abs(np.abs(k.pos[:, 0]) - s.wide) < 1e-4) & (k.pos[:, 2] > 1.44) & s.front

    def lay(s, k, q, uv):
        c = q.mean(1); far = np.abs(c[:, 0]); x = np.abs(q[..., 0])
        uv[..., 0] = (14 + (uv[..., 0] * 1024 - 14) * (CUFF[s.k] - 22) / 410) / 1024        # the arab_cloth sheet has more flat cloth
        for lo, hi in ((s.cuff, x.max()),) + ((s.arm,) if s.arms else ()):
            on = (far > lo) & (far < hi); mid = T.axis(T.source(), np.full(1, (lo + hi) / 2))[0]
            m = np.arctan2(c[:, 1] - mid[0], c[:, 2] - mid[1])[:, None]; a = np.arctan2(q[..., 1] - mid[0], q[..., 2] - mid[1])
            a = m + (a - m + np.pi) % (2 * np.pi) - np.pi             # around the arm, the seam below
            uv[on] = band(s.k, (a / (2 * np.pi) + .5) * C.COLUMN_W, (x - lo) / (hi - lo))[on]
        if s.front:
            up = c[:, 2] > JOIN
            s.strip(q, uv, np.where(up[:, None], (q[..., 2] - JOIN) * 830, C.COLUMN_W + (q[..., 2] - JOIN) * 830))
        return uv

    def strip(s, q, uv, x):
        c = q.mean(1); on = (c[:, 1] > 0) & (np.abs(c[:, 0]) < s.wide)
        uv[on] = band(s.k, x, (q[..., 0] / s.wide + 1) / 2)[on]


def skirt(old, k, lod, bands=None):
    s = N.follow(T.skirt(old, k, k, T.PLAIN, HEM, (C.HEM, HIGH), lod), HEM)
    if not bands or not bands.front:
        return s
    front = s.centre()[:, 1] > 0; s = S.join([s.keep(~front), bands.sides(s.keep(front))])
    on = (s.pos[:, 1] > 0) & (np.abs(s.pos[:, 0]) < bands.wide + 1e-4)
    z = s.pos[on, 2].round(4); x = s.pos[on, 0]                      # the band keeps its width when the legs part
    rows = [r for r in np.unique(z) if np.ptp(x[z == r]) > 1.9 * bands.wide]; mean = np.array([s.w[on][z == r].mean(0) for r in rows])
    s.w[on] = np.stack([np.interp(z, rows, mean[:, b]) for b in range(mean.shape[1])], -1)      # also where a cut crosses a diagonal
    s.w = S.limit(s.w)
    q = s.pos[s.tris]; c = q.mean(1); uv = s.uv[s.tris].copy(); body = uv.copy(); low = HEM + HIGH
    bands.strip(q, body, np.where(c[:, 2:] > T.THIGH, (q[..., 2] - T.THIGH) * 830, (q[..., 2] - low) / (T.THIGH - low) * 5 * FIGURE))
    above = c[:, 2] > low; uv[above] = body[above]
    return T.mapped(s, uv)


def pieces(lod, k, sash, front, arms, loose, cloth):
    old = T.source(); gap = (.013, .020, .024)[lod]; bands = Bands(k, front, arms)
    parts = [T.upper(old, k, k, T.PLAIN, lod, bands, (290, 200, 130)), skirt(old, k, lod, bands)]
    full = S.join([T.upper(old, k, k, T.PLAIN, 0), skirt(old, k, 0)])
    w = T.sash(full, sash, lod, C.SASH); solid = S.join([full, T.sash(full, sash, 0, C.SASH)])
    if loose == "end":
        hang = N.HANG if lod < 2 else [N.HANG[i] for i in (0, 2, 4)]
        cloths = [T.shawl(full, [(-x, z, b, g) for x, z, b, g in hang], cloth, cloth, lod, .006, (False, True), gap - .004, long=270, first=34, scale=(520, 760), border=(C.HEM, .055))]
        cloths[0][0].uv[:, 0] += (C.TROUSERS_X + 16) / 1024          # from the cloth of the trousers, which has the colour of the sash
    elif loose == "shawl":
        cloths = [T.shawl(solid, T.OVER, cloth, cloth, lod, .010, gap=gap, long=CUFF[cloth] - 8, border=(C.HEM, .055))]
    else:
        cloths = []
    parts = [T.sunk(p, S.join([w] + [c for c, _ in cloths]), HEM + HIGH) for p in parts]
    inside = S.lining(parts[1], T.THIGH); p = inside.pos              # plain cloth without seams
    dark = inside.col.max(1, keepdims=True); inside.col = np.where(dark < .3, dark, .45) * np.ones(3)
    inside.uv = np.c_[(60 + (p[:, 1] + .25) * 600) / 1024, 1 - (k * C.STRIP + 60 + (p[:, 2] - .5) * 330 + np.abs(p[:, 0]) * 330) / 1024]
    parts.append(inside)
    loose_ = [c for pair in cloths for c in pair if c]
    if loose_:
        loose_ = T.settle(loose_, S.join(parts + [w]), N.LIFT[lod] if loose == "end" else .030)
    return parts + [N.tuck(N.trousers(lod, 1.0, k), parts[1])], w, loose_


def build(lod, **look):
    parts, w, loose = pieces(lod, **look)
    s = S.weld(S.join(parts + [w] + loose))
    s.col = np.clip(s.col * (1 - .50 * S.occlusion(s, s, n=24))[:, None] * 1.04, 0, 1)
    return s


# strips of the sheet: 0 dark red, 1 blue, 2 ochre; their sashes are red, red, violet
ARMOURS = {"palmyrene_tunic_1": dict(k=0, sash=2, front=True, arms=False, loose="end", cloth=0),
           "palmyrene_tunic_2": dict(k=1, sash=0, front=False, arms=False, loose="shawl", cloth=0),
           "palmyrene_tunic_3": dict(k=2, sash=2, front=True, arms=True, loose=None, cloth=0)}


def looks(name):
    return ARMOURS[name]


def meshes(job):
    name, lod = job
    return build(lod, **looks(name)).to_brf(name + ("", ".lod1", ".lod2")[lod], "palmyrene_cloth")


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    lods = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "012")]
    with ProcessPoolExecutor(5) as pool:
        ms = list(pool.map(meshes, [(name, lod) for name in ARMOURS for lod in lods]))
    with open(sys.argv[1], "wb") as f:
        f.write(S.brfmesh.write_brf([("rfver ", b"\1\0\0\0"), ("mesh", ms), ("end", b"")]))
    for m in ms:
        print(f"{m['name']:28s} {m['material']:16s} {len(m['tris'])} triangles {len(m['verts'])} vertices")
