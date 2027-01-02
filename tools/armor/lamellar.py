"""Lays lamellae from the sheet of lamellar_tex.py on any skinned mesh.

lay(skin, U, V, kind): U counts plates around the body, V counts rows upwards, both may run on without end. The quarter of
the sheet cannot repeat by itself, so the triangles are cut where a new tile of 16 x 6 plates begins.
"""
import numpy as np

import skin as S

IRON, BRONZE, GILT, HIDE = range(4)
PLATES, ROWS, TILE, GUTTER = (16, 16, 16, 12), 6, 480, 16      # layout, see lamellar_tex.py


def split(skin, value, level):
    """Cuts all triangles along value == level. Returns the new skin and its values."""
    A = np.c_[skin.pos, skin.nrm, skin.uv, skin.col, skin.w, value]
    d = A[:, -1] - level
    d[np.abs(d) < 1e-6] = 0
    new, tris, cache = [], [], {}

    def mid(i, j):
        k = (min(i, j), max(i, j))
        if k not in cache:
            i, j = k; t = d[i] / (d[i] - d[j])
            q = A[i] + (A[j] - A[i]) * t; q[-1] = level
            new.append(q); cache[k] = len(A) + len(new) - 1
        return cache[k]
    for t in skin.tris:
        s = np.sign(d[t])
        if s.min() >= 0 or s.max() <= 0:
            tris.append(t); continue
        k = next((k for k in range(3) if s[k] * s[(k + 1) % 3] <= 0 and s[k] * s[(k + 2) % 3] <= 0 and s[k] != 0), None)
        a, b, c = np.roll(t, -k)                                   # a is alone on its side
        p = b if d[b] == 0 else mid(a, b)
        q = c if d[c] == 0 else mid(a, c)
        tris.append((a, p, q))
        if p != b and q != c:
            tris += [(p, b, c), (p, c, q)]
        elif p != b:
            tris.append((p, b, c))
        else:
            tris.append((b, c, q))
    if new:
        A = np.r_[A, new]
    n = S.BONES
    return S.Skin(A[:, :3], S.unit(A[:, 3:6]), A[:, 6:8], A[:, 8:11], A[:, 11:11 + n], tris), A[:, -1]


def lay(skin, U, V, kind):
    """Skin with the UVs of one kind of lamellae."""
    U, V = np.asarray(U, float) / PLATES[kind], np.asarray(V, float) / ROWS
    s = skin.copy(); s.uv = np.c_[U, V]
    for axis in (0, 1):
        for level in np.arange(np.floor(s.uv[:, axis].min()) + 1, np.ceil(s.uv[:, axis].max())):
            s, _ = split(s, s.uv[:, axis].copy(), level)
    base = np.floor(s.uv[s.tris].mean(1) + 1e-9)                    # tile of every triangle
    key = np.c_[s.tris.ravel(), np.repeat(base, 3, 0)].astype(int)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    i = u[:, 0]
    f = s.uv[i] - u[:, 1:]
    x = kind % 2 * 512 + GUTTER + f[:, 0] * TILE
    y = kind // 2 * 512 + GUTTER + (1 - f[:, 1]) * TILE
    return S.Skin(s.pos[i], s.nrm[i], np.c_[x / 1024, 1 - y / 1024], s.col[i], s.w[i], inv.reshape(-1, 3))
