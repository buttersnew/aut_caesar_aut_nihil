"""Pictures of an exterior scene without the game or Blender: terrain with its paint, props, plants.

    python render_exterior.py <scene id or .sco> <out.png> [--code <scene id or 0x...>]
        --view x,y,z,tx,ty,tz    camera and target, in world coordinates (repeat for more pictures: out_2.png ...)
        --top x,y,width          plan from above with AI mesh (green, heights in blue), AI limiters (red, the tick points
                                 to the closed side) and entry points (yellow, the line is where they look)
        --cut z,x0,x1,y0,y1      props cut at height z (yellow) and ground above it (brown): shows gaps in rock and walls
        --size 1300x750  --fov 70

Light is one sun without shadows, colours differ from the engine; plants whose mesh is only
in the game folder are drawn as simple shapes. Needs numpy, numba, Pillow; reads textures from the module and the game."""
import argparse
import math
import os
import re
import struct

import numba as nb
import numpy as np
from PIL import Image, ImageDraw

from exterior import terrain_code
from common import G, M, REPO, cache, numbers, props, read_sco, scene_path, submeshes, world
from sco_aimesh import read_ai
from terraingen import Terrain, read_ground_layers
import flora as kinds_file
import ground

PAINT = {"gray_stone": (124, 118, 108), "brown_stone": (122, 100, 78), "steppe": (150, 142, 92), "earth": (112, 86, 60),
         "desert": (200, 176, 124), "pebbles": (136, 128, 112), "village": (135, 135, 132), "path": (176, 150, 108),
         "turf": (96, 112, 60), "forest": (86, 80, 54), "snow": (120, 122, 70)}
HIDDEN = r"limiter|barrier|light_|glow|snd|sound|particle"
FALLBACK = (180, 170, 150)


def read_dds(path, most=512):
    """RGBA pixels of a DXT1, 3 or 5 texture, from its first mipmap of at most `most` pixels; None for other formats."""
    with open(path, "rb") as f:
        data = f.read()
    kind = data[84:88]
    if kind not in (b"DXT1", b"DXT3", b"DXT5"):
        return None
    h, w = struct.unpack_from("<2I", data, 12)
    mips, size, at = max(1, struct.unpack_from("<I", data, 28)[0]), 8 if kind == b"DXT1" else 16, 128
    while max(w, h) > most and mips > 1 and min(w, h) > 8:
        at += ((w + 3) // 4) * ((h + 3) // 4) * size
        w, h, mips = w // 2, h // 2, mips - 1
    bw, bh = (w + 3) // 4, (h + 3) // 4
    b = np.frombuffer(data, "u1", bw * bh * size, at).reshape(-1, size)
    ends = b[:, size - 8:size - 4].copy().view("<u2").astype(int)
    rgb = np.stack([(ends >> 11) * 255 / 31, (ends >> 5 & 63) * 255 / 63, (ends & 31) * 255 / 31], -1)
    a, z = rgb[:, 0], rgb[:, 1]
    four = (ends[:, 0] > ends[:, 1])[:, None] | (kind != b"DXT1")
    colours = np.stack([a, z, np.where(four, (2 * a + z) / 3, (a + z) / 2), np.where(four, (a + 2 * z) / 3, 0)], 1)
    pick = b[:, size - 4:, None] >> np.array([0, 2, 4, 6]) & 3                       # blocks, rows, columns
    n = np.arange(len(b))[:, None, None]
    out = colours[n, pick]
    if kind == b"DXT1":
        alpha = np.where(~four[:, None] & (pick == 3), 0, 255)
    elif kind == b"DXT3":
        alpha = np.stack([b[:, 0:8:2], b[:, 1:8:2]], -1)[..., None] >> np.array([0, 4]) & 15
        alpha = alpha.reshape(-1, 4, 4) * 17
    else:
        lo, hi = b[:, :1].astype(float), b[:, 1:2].astype(float)
        i = np.arange(1, 7)
        eight = np.hstack([lo, hi, ((7 - i) * lo + i * hi) / 7])
        six = np.hstack([lo, hi, ((5 - i[:4]) * lo + i[:4] * hi) / 5, 0 * lo, 0 * lo + 255])
        bits = (b[:, 2:8].astype("u8") << (8 * np.arange(6, dtype="u8"))).sum(1)
        pick = (bits[:, None] >> (3 * np.arange(16, dtype="u8")) & np.uint64(7)).astype(int)
        alpha = np.where(lo > hi, eight, six)[np.arange(len(b))[:, None], pick].reshape(-1, 4, 4)
    out = np.concatenate([out, alpha[..., None]], -1).astype("u1")
    return np.ascontiguousarray(out.reshape(bh, bw, 4, 4, 4).swapaxes(1, 2).reshape(bh * 4, bw * 4, 4)[:h, :w])


@nb.njit(fastmath=True, cache=True)
def raster(tri, uv, col, tex, size, start, pixels, cam, foc, ortho, light, img, depth):
    h, w = depth.shape
    v = np.empty((3, 8))
    c = np.empty((5, 8))
    near = -1e9 if ortho else .2
    for t in range(len(tri)):
        n = np.cross(tri[t, 1] - tri[t, 0], tri[t, 2] - tri[t, 0])
        length = math.sqrt((n * n).sum())
        if length < 1e-9:
            continue
        n = n / length
        seen = (cam[3] * n).sum() if ortho else ((tri[t, 0] - cam[0]) * n).sum()
        if seen > 0:
            n = -n
        shade = .42 + .12 * n[2] + .62 * max(0., (n * light).sum())
        for k in range(3):
            d = tri[t, k] - cam[0]
            for j in range(3):
                v[k, j] = (d * cam[1 + j]).sum()
            v[k, 3:5] = uv[t, k]
            v[k, 5:] = col[t, k]
        m = 0
        for k in range(3):
            a, b = v[k], v[(k + 1) % 3]
            if a[2] >= near:
                c[m] = a
                m += 1
            if (a[2] >= near) != (b[2] >= near):
                c[m] = a + (b - a) * (near - a[2]) / (b[2] - a[2])
                m += 1
        for k in range(2, m):
            q = (0, k - 1, k)
            i0, i1, i2 = [1. if ortho else 1 / c[j, 2] for j in q]
            x0, x1, x2 = w / 2 + foc * c[0, 0] * i0, w / 2 + foc * c[k - 1, 0] * i1, w / 2 + foc * c[k, 0] * i2
            y0, y1, y2 = h / 2 - foc * c[0, 1] * i0, h / 2 - foc * c[k - 1, 1] * i1, h / 2 - foc * c[k, 1] * i2
            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-9:
                continue
            for y in range(int(max(0, math.floor(min(y0, y1, y2)))), int(min(h - 1, math.ceil(max(y0, y1, y2)))) + 1):
                for x in range(int(max(0, math.floor(min(x0, x1, x2)))), int(min(w - 1, math.ceil(max(x0, x1, x2)))) + 1):
                    px, py = x + .5, y + .5
                    b1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / area
                    b2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / area
                    b0 = 1 - b1 - b2
                    if b0 < -1e-5 or b1 < -1e-5 or b2 < -1e-5:
                        continue
                    iz = b0 * i0 + b1 * i1 + b2 * i2
                    z = b0 * c[0, 2] + b1 * c[k - 1, 2] + b2 * c[k, 2] if ortho else 1 / iz
                    if z >= depth[y, x]:
                        continue
                    p = (b0 * i0 * c[0, 3:] + b1 * i1 * c[k - 1, 3:] + b2 * i2 * c[k, 3:]) / iz
                    r, g, b = 180., 170., 150.
                    s = tex[t]
                    if s >= 0:
                        tw, th = size[s, 0], size[s, 1]
                        at = start[s] + (int(math.floor((1 - p[1]) * th)) % th) * tw + int(math.floor(p[0] * tw)) % tw
                        if pixels[at, 3] < 110:
                            continue
                        r, g, b = pixels[at, 0], pixels[at, 1], pixels[at, 2]
                    depth[y, x] = z
                    fog = 0. if ortho else 1 - math.exp(-z / 900)
                    img[y, x, 0] = r * p[2] * shade * (1 - fog) + 205 * fog
                    img[y, x, 1] = g * p[3] * shade * (1 - fog) + 212 * fog
                    img[y, x, 2] = b * p[4] * shade * (1 - fog) + 222 * fog


class View:
    def __init__(self, path, code):
        with open(path, "rb") as f:
            _, self.objs, self.tail = read_sco(f.read())
        self.terrain = Terrain(code)
        self.terrain.apply_sco(path)
        self.meshes, self.mats = cache()
        self.table = props()
        self.textures, self.images = {}, []
        kinds = kinds_file.read_kinds(os.path.join(REPO, "Aut_Caesar_Aut_Nihil", "Data", "flora_kinds.txt"))
        with open(os.path.join(REPO, "module_system", "module_items.py"), encoding="utf-8", errors="replace") as f:
            items = dict(re.findall(r'^\["(\w+)", *"[^"]*", *\[\("([^"]+)"', f.read(), re.M))
        parts = [self._ground(path)]
        for o in self.objs:
            if o["type"] == 0 and o["name"] in self.table and not re.search(HIDDEN, o["name"]):
                parts += self._mesh(o, self.table[o["name"]][1])
            elif o["type"] == 2 and o["name"][4:] in items:
                parts += self._mesh(o, items[o["name"][4:]])
            elif o["type"] == 4:
                kind, variant = struct.unpack_from("<I", o["head"], 4)[0], numbers(o)[0]
                name = kinds[kind]["variants"][variant % len(kinds[kind]["variants"])]
                parts += self._mesh(o, name) or self._palm(o, name)
        self.tri, self.uv, self.col, self.tex = (np.ascontiguousarray(np.concatenate(x)) for x in zip(*parts))
        self.size = np.array([i.shape[1::-1] for i in self.images] or [(1, 1)])
        self.pixels = np.concatenate([i.reshape(-1, 4) for i in self.images] or [np.zeros((1, 4), "u1")])
        self.start = np.cumsum([0] + [len(i.reshape(-1, 4)) for i in self.images])

    def _texture(self, material):
        name = self.mats.get(material, {}).get("diffuse_a") or material
        if name not in self.textures:
            self.textures[name] = -1
            files = [os.path.join(d, "Textures", re.sub(r"\.dds$", "", name, flags=re.I) + ".dds") for d in (M, G)]
            path = next((f for f in files if os.path.exists(f)), None)
            image = read_dds(path) if path else None
            if image is not None:
                self.textures[name] = len(self.images)
                self.images.append(image)
        return self.textures[name]

    def _mesh(self, o, name):
        out = []
        for k in submeshes(self.meshes, name):
            m = self.meshes[k]
            if len(m["tri"]):
                t, c = m["tri"], m["col"][m["tri"]]
                rgb = np.stack([c >> 16 & 255, c >> 8 & 255, c & 255], -1) / 255
                out.append((world(o, m["pos"][t].reshape(-1, 3)).reshape(-1, 3, 3), m["uv"][t].astype("f8"), rgb,
                            np.full(len(t), self._texture(m["mat"]))))
        return out

    @staticmethod
    def _palm(o, name):
        """Stand-in for plants whose mesh is only in the game's own files."""
        h, leaf = (9, 3.4) if "palm" in name else (1, .6)
        t = [((-.15, 0, 0), (.15, 0, 0), (0, 0, h)), ((0, -.15, 0), (0, .15, 0), (0, 0, h))]
        for a in range(0, 360, 60):
            c, s = math.cos(math.radians(a)) * leaf, math.sin(math.radians(a)) * leaf
            t.append(((0, 0, h), (c - s * .2, s + c * .2, h * .87), (c + s * .2, s - c * .2, h * .87)))
        t = world(o, np.array(t).reshape(-1, 3)).reshape(-1, 3, 3)
        return [(t, np.zeros((len(t), 3, 2)), np.full((len(t), 3, 3), (.45, .5, .25)), np.full(len(t), -1))]

    def _ground(self, path):
        z, d = self.terrain.z.astype("f8"), float(self.terrain.detail)
        nx, ny = z.shape
        rgb = np.full(z.shape + (3,), PAINT["desert"], float)
        layers = read_ground_layers(path)
        for name in ground.SPECS:
            if name in layers:
                a = np.asarray(layers[name][2], float).reshape(ny, nx).T[..., None] / 255
                rgb = rgb * (1 - a) + np.array(PAINT.get(name, PAINT["desert"])) * a
        i, j = (q.ravel() for q in np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij"))
        one = self.terrain.orient[i, j].astype(bool)
        tri = []
        for m, corners in ((one, ((0, 0), (1, 0), (1, 1))), (one, ((0, 0), (1, 1), (0, 1))),
                           (~one, ((0, 0), (1, 0), (0, 1))), (~one, ((1, 0), (1, 1), (0, 1)))):
            tri.append(np.stack([np.stack([i[m] + a, j[m] + b], -1) for a, b in corners], 1))
        t = np.concatenate(tri)
        a, b = t[..., 0], t[..., 1]
        return (np.stack([a * d, b * d, z[a, b]], -1), np.zeros(t.shape), rgb[a, b] / np.array(FALLBACK), np.full(len(t), -1))

    def draw(self, eye, at, size, fov=70., scale=None):
        """scale (pixels per metre) = parallel view."""
        eye = np.array(eye, float)
        f = np.array(at, float) - eye
        f /= np.linalg.norm(f)
        r = np.cross(f, (0, 1, 0) if abs(f[2]) > .999 else (0, 0, 1))
        r /= np.linalg.norm(r)
        cam = np.array([eye, r, np.cross(r, f), f])
        img = np.full((size[1], size[0], 3), (196., 208., 222.))
        light = np.array([-.55, -.45, .7]) / np.linalg.norm([-.55, -.45, .7])
        raster(self.tri, self.uv.astype("f8"), self.col.astype("f8"), self.tex.astype("i8"), self.size.astype("i8"),
               self.start.astype("i8"), self.pixels, cam, scale or size[0] / 2 / math.tan(math.radians(fov / 2)),
               scale is not None, light, img, np.full(size[::-1], 1e18))
        return Image.fromarray(np.clip(img, 0, 255).astype("u1"))

    def top(self, x, y, width, n=1100):
        k = n / width
        img = self.draw((x, y, 500), (x, y, 0), (n, n), scale=k)
        d = ImageDraw.Draw(img)

        def at(p):
            return (p[0] - x) * k + n / 2, n / 2 - (p[1] - y) * k

        verts, _, faces, _ = read_ai(self.tail)
        for f in faces:
            p = [verts[i] for i in f[0]]
            if min(math.dist(q[:2], (x, y)) for q in p) < width:
                d.line([at(q) for q in p + p[:1]], fill=(0, 170, 60), width=2)
                if width < 40:
                    for q in p:
                        d.text(at(q), f"{q[2]:.1f}", fill=(0, 0, 160))
        for o in self.objs:
            ends = [world(o, p) for p in ((-2, 0, 0), (2, 0, 0), (0, 0, 0))]
            if o["type"] == 0 and "ai_limiter" in o["name"]:
                back = ends[2] + np.array(o["rot"][3:6]) * .4
                d.line([at(ends[0]), at(ends[1])], fill=(220, 40, 0), width=3)
                d.line([at(ends[2]), at(back)], fill=(220, 40, 0), width=3)
            elif o["type"] == 1:
                a, b = at(o["pos"]), at(world(o, (0, 1.5, 0)))
                d.ellipse([a[0] - 5, a[1] - 5, a[0] + 5, a[1] + 5], fill=(255, 230, 0))
                d.line([a, b], fill=(255, 230, 0), width=3)
                d.text((a[0] + 7, a[1] - 5), str(numbers(o)[0]), fill=(255, 255, 255))
        return img

    def cut(self, z, x0, x1, y0, y1, n=1100):
        k = n / max(x1 - x0, y1 - y0)
        w, h = int((x1 - x0) * k), int((y1 - y0) * k)
        gx, gy = np.meshgrid((np.arange(w) + .5) / k + x0, y1 - (np.arange(h) + .5) / k)
        a = np.where((self.terrain.height(gx, gy) > z)[..., None], (80, 40, 20), (90, 110, 130)).astype("u1")
        img = Image.fromarray(a)
        d = ImageDraw.Draw(img)
        skip = 2 * (self.terrain.z.shape[0] - 1) * (self.terrain.z.shape[1] - 1)      # the terrain comes first
        t = self.tri[skip:]
        for q in t[(t[..., 2].min(1) < z) & (t[..., 2].max(1) > z)]:
            c = [q[i] + (q[(i + 1) % 3] - q[i]) * (z - q[i][2]) / (q[(i + 1) % 3][2] - q[i][2])
                 for i in range(3) if (q[i][2] - z) * (q[(i + 1) % 3][2] - z) < 0]
            if len(c) == 2:
                d.line([((p[0] - x0) * k, (y1 - p[1]) * k) for p in c], fill=(255, 235, 60), width=2)
        return img


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("scene")
    a.add_argument("out")
    a.add_argument("--code")
    a.add_argument("--view", action="append", default=[])
    a.add_argument("--top", action="append", default=[])
    a.add_argument("--cut", action="append", default=[])
    a.add_argument("--size", default="1300x750")
    a.add_argument("--fov", type=float, default=70)
    a = a.parse_args()
    path = scene_path(a.scene)
    v = View(path, terrain_code(path, a.code))
    size = tuple(map(int, a.size.split("x")))
    jobs = [lambda n=n: v.draw(n[:3], n[3:], size, a.fov) for n in (list(map(float, s.split(","))) for s in a.view)]
    jobs += [lambda n=n: v.top(*n) for n in (list(map(float, s.split(","))) for s in a.top)]
    jobs += [lambda n=n: v.cut(*n) for n in (list(map(float, s.split(","))) for s in a.cut)]
    for i, job in enumerate(jobs):
        out = a.out if i == 0 else f"{os.path.splitext(a.out)[0]}_{i + 1}.png"
        job().save(out)
        print("written", out)


if __name__ == "__main__":
    main()
