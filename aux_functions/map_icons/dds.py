"""Decode the top mip level of a DXT1/DXT3/DXT5 .dds into an RGB numpy array (no dependencies besides numpy).
python dds.py <file.dds> <out.png> [--uv <brf> <mesh>...]   (optionally draws the meshes' UVs on top)"""
import struct, sys
import numpy as np

def _color_block(b):
    c0, c1 = struct.unpack_from("<HH", b, 0)
    def rgb(c):
        return np.array([((c >> 11) & 31) * 255 / 31, ((c >> 5) & 63) * 255 / 63, (c & 31) * 255 / 31])
    p0, p1 = rgb(c0), rgb(c1)
    if c0 > c1:
        pal = [p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3]
    else:
        pal = [p0, p1, (p0 + p1) / 2, np.zeros(3)]
    bits = struct.unpack_from("<I", b, 4)[0]
    return np.array([pal[(bits >> (2 * i)) & 3] for i in range(16)]).reshape(4, 4, 3)

def decode(path):
    d = open(path, "rb").read()
    assert d[:4] == b"DDS "
    h, w = struct.unpack_from("<II", d, 12)
    fourcc = d[84:88]
    bsize = 8 if fourcc == b"DXT1" else 16
    off = 128
    img = np.zeros((h, w, 3), np.float32)
    for by in range(h // 4):
        for bx in range(w // 4):
            blk = d[off:off + bsize]; off += bsize
            img[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4] = _color_block(blk[bsize - 8:])
    return img

if __name__ == "__main__":
    sys.path.insert(0, __file__.rsplit("\\", 1)[0])
    from render import png
    img = decode(sys.argv[1])
    if "--uv" in sys.argv:
        from brfmesh import read_brf
        i = sys.argv.index("--uv"); brf, names = sys.argv[i + 1], sys.argv[i + 2:]
        ms = {m["name"]: m for t, p in read_brf(brf) if t == "mesh" for m in p}
        h, w, _ = img.shape
        cols = [(255, 0, 0), (0, 200, 255), (0, 255, 0), (255, 0, 255), (255, 255, 0)]
        for k, n in enumerate(names):
            m = ms[n]
            for t in m["tris"]:
                uv = [struct.unpack_from("<2f", m["verts"][v][1], len(m["verts"][v][1]) - 8) for v in t]
                for a in range(3):
                    (u0, v0), (u1, v1) = uv[a], uv[(a + 1) % 3]
                    for s in np.linspace(0, 1, 60):
                        x = int(((u0 + (u1 - u0) * s) % 1) * (w - 1)); y = int((1 - (v0 + (v1 - v0) * s) % 1) * (h - 1))
                        img[y, x] = cols[k % len(cols)]
    png(sys.argv[2], img)
