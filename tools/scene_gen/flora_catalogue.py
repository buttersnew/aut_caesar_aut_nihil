#!/usr/bin/env python3
"""Pictures and measurements of every flora mesh, to decide what a kind really shows.

    python tools/scene_gen/flora_catalogue.py [--module <folder>] [--out <folder>]
        [--category tree|bush|grass|rock] [--mesh <name>...] [--zones]

Writes sheet_<n>.png (front views, all with their own scale; the label gives kind index, mesh,
height above ground and vertex count) and catalogue.csv to --out (default: scene_gen/out/flora).
The names in flora_kinds.txt are not reliable: `aspen` is a rock, half of `small_rock` are trees.
--zones instead draws the plants of every vegetation zone (flora_zones.py) at their real size next
to a man of 1.8 m (zone_<name>.png).  Only reads the module.  Needs Pillow.
"""
import argparse
import csv
import glob
import os
import struct
import sys

import numpy as np

import paths
import flora

sys.path.insert(1, os.path.join(paths.REPO, "tools", "map_icons"))
sys.path.insert(1, os.path.join(paths.REPO, ".claude", "skills", "warband-brf", "scripts"))
import brf_tool  # noqa: E402
import brfmesh  # noqa: E402

CELL, LABEL, COLS, ROWS = 230, 30, 7, 5


def read_meshes(folder, wanted):
    """{base name: [submesh, ...]} for the wanted meshes (LODs left out), and LOD counts."""
    meshes, lods = {}, {}
    for path in sorted(glob.glob(os.path.join(folder, "*.brf"))):
        with open(path, "rb") as fh:
            r = brfmesh.R(fh.read())
        while True:
            tag = r.tag()
            if tag == "rfver ":
                r.raw(4)
                continue
            if tag != "mesh":          # meshes come first in these files, or there are none
                break
            for _ in range(r.u32()):
                m = brfmesh.read_mesh(r)
                base = m["name"].split(".")[0]
                if base not in wanted or not m["pos"]:
                    continue
                if ".lod" in m["name"].lower():
                    lods.setdefault(base, set()).add(m["name"].lower().split(".lod")[1][:1])
                else:
                    meshes.setdefault(base, []).append(m)
    return meshes, {k: len(v) for k, v in lods.items()}


def stems(subs):
    """(n, 3) lowest point of every separate part that reaches the ground: the trunk bases."""
    out = []
    for m in subs:
        pos = np.array(m["pos"])
        for part in brfmesh.components(m):
            p = pos[[m["verts"][i][0] for t in part for i in m["tris"][t]]]
            low = p[:, 2].min()
            if low < 0.5:
                out.append(p[p[:, 2] <= low + 0.05].mean(axis=0))
    return np.array(out).reshape(-1, 3)


def measure(kinds, folder):
    """({mesh: {"height", "width", "vertices", "lods", "materials"[, "stems"]}}, submeshes) of all flora meshes.

    The height is the one above the ground (the mesh origin): the trunks of tree groups reach up to
    19 m below it, so that no root shows on a slope.  Wide meshes (over 5 m) also get their stems.
    """
    wanted = {v for k in kinds for v in k["variants"]}
    meshes, lods = read_meshes(folder, wanted)
    out = {}
    for name, subs in meshes.items():
        p = np.concatenate([np.array(m["pos"]) for m in subs])
        size = p.max(axis=0) - p.min(axis=0)
        out[name] = {"height": float(p[:, 2].max()), "width": float(max(size[0], size[1])),
                     "vertices": sum(len(m["verts"]) for m in subs), "lods": lods.get(name, 0),
                     "materials": sorted({m["material"] for m in subs})}
        if max(size[0], size[1]) > 5.0:
            out[name]["stems"] = stems(subs)
    return out, meshes


class Textures:
    """Diffuse texture of a material as an RGBA array."""

    def __init__(self, module):
        self.dirs = [os.path.join(module, "Textures")] + paths.native_textures(module)
        common = [os.path.join(os.path.dirname(d), "CommonRes") for d in self.dirs[1:]]
        self.diffuse, self.cache = {}, {}
        for folder in [os.path.join(module, "Resource")] + common:
            for path in glob.glob(os.path.join(folder, "*material*.brf")):
                if "physics" in path:
                    continue
                try:
                    sections = brf_tool.read_brf(path)
                    for _, _, m in brf_tool.items(sections, "material"):
                        self.diffuse.setdefault(m["name"], m["diffuse_a"])
                except (ValueError, KeyError, SystemExit, struct.error) as e:
                    print(f"note: {os.path.basename(path)} not read ({e})")

    def get(self, material):
        if material not in self.cache:
            self.cache[material] = self._load(self.diffuse.get(material))
        return self.cache[material]

    def _load(self, name):
        from PIL import Image
        for d in self.dirs if name else ():
            path = os.path.join(d, name if name.lower().endswith(".dds") else name + ".dds")
            if os.path.exists(path):
                img = Image.open(path).convert("RGBA")
                img.thumbnail((1024, 1024))
                return np.asarray(img, np.float32)
        return None


def render(subs, tex, size=CELL):
    """Front view with alpha test, light background."""
    img = np.full((size, size, 3), 205, np.float32)
    zb = np.full((size, size), np.inf)
    allp = np.concatenate([np.array(m["pos"]) for m in subs])
    lo, hi = allp.min(axis=0), allp.max(axis=0)
    r = max(hi[0] - lo[0], hi[2] - lo[2], 1e-3) / 2 * 1.05
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    s = size / 2 / r
    for m in subs:
        p, t = np.array(m["pos"]), tex.get(m["material"])
        # vertex record after the position index: colour, normal, then (tangent,) texture coords
        off = 16 if not m["flags"] & 0x20000 else None
        q = [p[v[0]] for v in m["verts"]]
        uv = [struct.unpack_from("<2f", v[1], len(v[1]) - 8 if off is None else off)
              for v in m["verts"]]
        for tri in m["tris"]:
            a, b, c = (q[i] for i in tri)
            px = np.array([(v[0] - cx) * s + size / 2 for v in (a, b, c)])
            py = np.array([size / 2 - (v[2] - cz) * s for v in (a, b, c)])
            x0, x1 = max(int(px.min()), 0), min(int(px.max()) + 1, size - 1)
            y0, y1 = max(int(py.min()), 0), min(int(py.max()) + 1, size - 1)
            d = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
            if x0 > x1 or y0 > y1 or abs(d) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            w0 = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / d
            w1 = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / d
            w2 = 1 - w0 - w1
            depth = w0 * a[1] + w1 * b[1] + w2 * c[1]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            hit = (w0 >= 0) & (w1 >= 0) & (w2 >= 0) & (depth < sub)
            if not hit.any():
                continue
            if t is None:
                col = np.full((int(hit.sum()), 4), (200, 60, 200, 255), np.float32)
            else:
                u = (w0 * uv[tri[0]][0] + w1 * uv[tri[1]][0] + w2 * uv[tri[2]][0])[hit] % 1.0
                v = (w0 * uv[tri[0]][1] + w1 * uv[tri[1]][1] + w2 * uv[tri[2]][1])[hit] % 1.0
                h, w = t.shape[:2]
                col = t[((1 - v) * (h - 1)).astype(int), (u * (w - 1)).astype(int)]
            ok = col[:, 3] > 100
            if "bark" in m["material"] or "rock" in m["material"] or "stone" in m["material"]:
                ok[:] = True               # opaque materials keep other data in the alpha channel
            yy, xx = np.nonzero(hit)
            yy, xx = yy[ok], xx[ok]
            sub[yy, xx] = depth[yy, xx]
            img[y0 + yy, x0 + xx] = col[ok, :3]
    return img


def sheets(cells, out):
    """cells: [(image, line 1, line 2)] -> sheet_<n>.png"""
    from PIL import Image, ImageDraw
    per, files = COLS * ROWS, []
    for n in range(0, len(cells), per):
        page = Image.new("RGB", (COLS * CELL, ROWS * (CELL + LABEL)), (30, 30, 30))
        draw = ImageDraw.Draw(page)
        for i, (img, l1, l2) in enumerate(cells[n:n + per]):
            x, y = (i % COLS) * CELL, (i // COLS) * (CELL + LABEL)
            page.paste(Image.fromarray(img.astype(np.uint8)), (x, y + LABEL))
            draw.text((x + 4, y + 2), l1, fill=(255, 255, 255))
            draw.text((x + 4, y + 15), l2, fill=(255, 220, 120))
        files.append(os.path.join(out, f"sheet_{n // per + 1}.png"))
        page.save(files[-1])
    return files


def draw_zones(kinds, sizes, meshes, tex, out, scale=11):
    """zone_<name>.png: every plant at its mean height, `scale` pixels per metre; the number is its
    share of the zone's trees or bushes."""
    from PIL import Image, ImageDraw
    import flora_zones
    table, cache, files = flora_zones.resolve(kinds, sizes), {}, []
    for zone, z in flora_zones.ZONES.items():
        pics = []
        for role in ("tree", "bush"):
            share = {}
            for habitat in flora_zones.HABITATS:
                rate, mix = z[habitat][role]
                for plant, w in mix.items():
                    share[plant] = share.get(plant, 0.0) + rate * w / sum(mix.values())
            for plant, w in sorted(share.items(), key=lambda kv: -kv[1]):
                mesh = table[plant][0][3]
                height = sum(flora_zones.PLANTS[plant]["height"]) / 2.0
                if (plant, mesh) not in cache:
                    size = sizes[mesh]
                    allp = np.concatenate([np.array(m["pos"]) for m in meshes[mesh]])
                    lo, hi = allp.min(axis=0), allp.max(axis=0)
                    span = max(hi[0] - lo[0], hi[2] - lo[2]) * 1.05           # as in render()
                    k = height / size["height"] * scale                       # pixels per mesh metre
                    px = max(int(span * k), 8)
                    pic = Image.fromarray(render(meshes[mesh], tex, px * 2).astype(np.uint8))
                    ground = px / 2.0 + (lo[2] + hi[2]) / 2.0 * k             # row of the origin
                    top = ground - hi[2] * k
                    cache[plant, mesh] = pic.resize((px, px), Image.LANCZOS).crop(
                        (0, max(int(top), 0), px, max(int(ground), int(top) + 1)))
                pics.append((cache[plant, mesh], plant, 100 * w / sum(share.values()), height))
        gap, top = 14, 34
        widths = [max(p[0].width, 92) for p in pics]
        rows, x = [[]], 0
        for pic, w in zip(pics, widths):
            if x + w > 1500:
                rows.append([])
                x = 0
            rows[-1].append((pic, w))
            x += w + gap
        heights = [max(p[0].height for p, _ in r) + 34 for r in rows]
        page = Image.new("RGB", (1560, top + sum(heights)), (205, 205, 205))
        draw = ImageDraw.Draw(page)
        draw.text((10, 8), f"{zone}: {z['area']}", fill=(0, 0, 0))
        y = top
        for r, h in zip(rows, heights):
            ground, x = y + h - 34, 30
            draw.rectangle((10, ground - int(1.8 * scale), 15, ground), fill=(180, 30, 30))
            for (pic, plant, share, height), w in r:
                page.paste(pic, (x, ground - pic.height))
                x += w + gap
            draw.line((0, ground, 1560, ground), fill=(120, 110, 90))
            x = 30
            for (pic, plant, share, height), w in r:
                draw.text((x, ground + 4), plant, fill=(0, 0, 0))
                draw.text((x, ground + 16), f"{share:.0f}%  {height:.1f} m", fill=(90, 40, 0))
                x += w + gap
            y += h
        files.append(os.path.join(out, f"zone_{zone}.png"))
        page.save(files[-1])
    return files


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--module", help="module folder (default: the current branch's export folder)")
    ap.add_argument("--out", default=os.path.join(paths.HERE, "out", "flora"))
    ap.add_argument("--category", choices=["tree", "bush", "grass", "rock"])
    ap.add_argument("--mesh", nargs="*", default=[], help="further meshes that are not in the list")
    ap.add_argument("--zones", action="store_true", help="draw the plants of every vegetation zone")
    a = ap.parse_args()
    module = a.module or paths.export_dir()
    if not module:
        ap.error("no export folder found, use --module")
    os.makedirs(a.out, exist_ok=True)
    kinds = flora.read_kinds(os.path.join(module, "Data", "flora_kinds.txt"))
    if a.category:
        kinds = [k for k in kinds if k["category"] == a.category]
    if a.mesh:
        kinds = kinds + [{"name": "-", "index": -1, "category": "-", "variants": a.mesh}]
    sizes, meshes = measure(kinds, os.path.join(module, "Resource"))
    if a.zones:
        print("\n".join(draw_zones(kinds, sizes, meshes, Textures(module), a.out)))
        return
    tex, cells, rows = Textures(module), [], []
    for k in kinds:
        for vi, v in enumerate(k["variants"]):
            s = sizes.get(v)
            if not s:
                print(f"missing mesh: {k['index']} {k['name']} {v}")
                continue
            cells.append((render(meshes[v], tex), f"{k['index']}:{vi} {k['name']}",
                          f"{v} {s['height']:.1f}m {s['vertices']}v"))
            rows.append([k["index"], vi, k["name"], v, k["category"], round(s["height"], 1),
                         round(s["width"], 1), s["vertices"], s["lods"], "+".join(s["materials"])])
    files = sheets(cells, a.out)
    with open(os.path.join(a.out, "catalogue.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["kind", "variant", "kind_name", "mesh", "category", "height_m", "width_m",
                    "vertices", "lods", "materials"])
        w.writerows(rows)
    print("\n".join(files))


if __name__ == "__main__":
    main()
