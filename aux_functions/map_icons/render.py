"""Render a contact sheet of the connected parts of meshes (numpy z-buffer, no deps).
python render.py brf out.png [--whole] mesh1 mesh2 ..."""
import sys, math, zlib, struct
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import numpy as np
from brfmesh import read_brf, components, bbox

CELL = 400
FONT = {}  # tiny 3x5 digit/letter font for labels
_F = {
 "0":"111101101101111","1":"010110010010111","2":"111001111100111","3":"111001111001111","4":"101101111001001",
 "5":"111100111001111","6":"111100111101111","7":"111001001001001","8":"111101111101111","9":"111101111001111",
 "#":"101111101111101","-":"000000111000000","_":"000000000000111",".":"000000000000010"," ":"000000000000000",
}
for ch in "abcdefghijklmnopqrstuvwxyz":
    _F.setdefault(ch, None)
_L = {
 "a":"010101111101101","b":"110101110101110","c":"111100100100111","d":"110101101101110","e":"111100110100111",
 "f":"111100110100100","g":"111100101101111","h":"101101111101101","i":"111010010010111","j":"001001001101111",
 "k":"101101110101101","l":"100100100100111","m":"101111111101101","n":"110101101101101","o":"111101101101111",
 "p":"111101111100100","q":"111101101111001","r":"110101110101101","s":"111100111001111","t":"111010010010010",
 "u":"101101101101111","v":"101101101101010","w":"101101111111101","x":"101101010101101","y":"101101010010010",
 "z":"111001010100111"}
_F.update(_L)

def text(img, x, y, s, scale=2):
    for ch in s.lower():
        g = _F.get(ch) or _F[" "]
        for i, b in enumerate(g):
            if b == "1":
                r, c = divmod(i, 3)
                img[y + r*scale:y + (r+1)*scale, x + c*scale:x + (c+1)*scale] = (255, 255, 255)
        x += 4 * scale

def png(path, img):
    h, w, _ = img.shape
    raw = b"".join(b"\x00" + img[r].astype(np.uint8).tobytes() for r in range(h))
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

def project(P, az=-55, el=35):
    a, e = math.radians(az), math.radians(el)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    xr = x * math.cos(a) - y * math.sin(a)
    yr = x * math.sin(a) + y * math.cos(a)
    sx = xr
    sy = z * math.cos(e) - yr * math.sin(e)   # screen up
    depth = yr * math.cos(e) + z * math.sin(e)  # bigger = nearer? (towards viewer = -yr)
    return np.stack([sx, sy, -depth], 1)

def planes(tris, sea_x=None, sea_z=-0.45):
    """Ground plane z=0 under the mesh; with sea_x, water at sea_z for x > sea_x."""
    lo, hi = tris.reshape(-1, 3).min(0) - 0.6, tris.reshape(-1, 3).max(0) + 0.6
    def quad(x0, x1, z):
        a, b, c, d = (x0, lo[1], z), (x1, lo[1], z), (x1, hi[1], z), (x0, hi[1], z)
        return [(a, b, c), (a, c, d)]
    if sea_x is None:
        return [(q, (120, 105, 70)) for q in quad(lo[0], hi[0], -0.02)]
    return [(q, (120, 105, 70)) for q in quad(lo[0], sea_x, -0.02)] + [(q, (50, 90, 130)) for q in quad(sea_x, hi[0], sea_z)]

def render(tris, size=CELL, fixed=None, extra=(), uvs=None, tex=None):
    """tris: (n,3,3) array. fixed: (center, radius) to use a common scale. extra: [(tri, rgb)] drawn unshaded."""
    img = np.full((size, size, 3), 40, np.float32); zb = np.full((size, size), np.inf)
    if len(tris) == 0: return img
    n_mesh = len(tris)
    if extra:
        tris = np.concatenate([tris, np.array([t for t, _ in extra], np.float64)])
    Q = project(tris.reshape(-1, 3)).reshape(-1, 3, 3)
    QM = Q[:n_mesh]
    if fixed is None:
        lo, hi = QM[:, :, :2].reshape(-1, 2).min(0), QM[:, :, :2].reshape(-1, 2).max(0)
        c, r = (lo + hi) / 2, max(hi - lo) / 2 * 1.1 + 1e-6
    else:
        c, r = fixed
    s = (size / 2 - 4) / r
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    L = np.array([0.4, -0.5, 0.77]); L /= np.linalg.norm(L)
    lum = 0.3 + 0.7 * np.abs(n @ L)
    for t in range(len(Q)):
        px = (Q[t, :, 0] - c[0]) * s + size / 2
        py = size / 2 - (Q[t, :, 1] - c[1]) * s
        dz = Q[t, :, 2]
        x0, x1 = max(int(px.min()), 0), min(int(px.max()) + 1, size - 1)
        y0, y1 = max(int(py.min()), 0), min(int(py.max()) + 1, size - 1)
        if x0 > x1 or y0 > y1: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        (ax, bx, cx), (ay, by, cy) = px, py
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9: continue
        w0 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d
        w1 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
        w2 = 1 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        z = w0 * dz[0] + w1 * dz[1] + w2 * dz[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        upd = inside & (z < sub)
        sub[upd] = z[upd]
        if t >= n_mesh:
            img[y0:y1 + 1, x0:x1 + 1][upd] = np.array(extra[t - n_mesh][1], np.float32)
        elif tex is not None and uvs is not None:
            uu = (w0 * uvs[t, 0, 0] + w1 * uvs[t, 1, 0] + w2 * uvs[t, 2, 0]) % 1.0
            vv = (w0 * uvs[t, 0, 1] + w1 * uvs[t, 1, 1] + w2 * uvs[t, 2, 1]) % 1.0
            th, tw, _ = tex.shape
            # BRF stores v from the bottom of the image upwards
            smp = tex[((1.0 - vv[upd]) * (th - 1)).astype(int), (uu[upd] * (tw - 1)).astype(int)]
            img[y0:y1 + 1, x0:x1 + 1][upd] = smp * (0.45 + 0.65 * lum[t])
        else:
            img[y0:y1 + 1, x0:x1 + 1][upd] = np.array([215, 185, 140]) * lum[t]
    return img

def mesh_uvs(m, idx=None):
    import struct as _s
    idx = range(len(m["tris"])) if idx is None else idx
    return np.array([[_s.unpack_from("<2f", m["verts"][i][1], len(m["verts"][i][1]) - 8) for i in m["tris"][t]] for t in idx], np.float64).reshape(-1, 3, 2)

def mesh_tris(m, idx=None):
    idx = range(len(m["tris"])) if idx is None else idx
    return np.array([[m["pos"][m["verts"][i][0]] for i in m["tris"][t]] for t in idx], np.float64).reshape(-1, 3, 3)

def sheet(cells, out, cols=6, tex=None):
    rows = math.ceil(len(cells) / cols)
    img = np.zeros((rows * (CELL + 20), cols * CELL, 3), np.float32)
    for i, cell in enumerate(cells):
        tris, label = cell[0], cell[1]; extra = cell[2] if len(cell) > 2 else (); uvs = cell[3] if len(cell) > 3 else None
        r, c = divmod(i, cols)
        img[r * (CELL + 20) + 20:(r + 1) * (CELL + 20), c * CELL:(c + 1) * CELL] = render(tris, extra=extra, uvs=uvs, tex=tex)
        text(img, c * CELL + 4, r * (CELL + 20) + 4, label)
    png(out, img)

if __name__ == "__main__":
    brf, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    meshes = {m["name"]: m for t, p in read_brf(brf) if t == "mesh" for m in p}
    cells = []
    for n in names:
        m = meshes[n]
        cells.append((mesh_tris(m), n))
        for i, comp in enumerate(sorted(components(m), key=lambda c: -len(c))):
            cells.append((mesh_tris(m, comp), f"{i} t{len(comp)}"))
    sheet(cells, out)
