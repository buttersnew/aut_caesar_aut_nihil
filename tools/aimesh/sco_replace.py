"""Replace scene props in a .sco file and fit the new prop into the bounding box of the old one.

    python sco_replace.py <module folder> <file.sco> old=new [old=new ...] [--dry-run]

Each object of a prop `old` (prop names without `spr_`) becomes `new`. Its scale is set per axis so
that the new mesh's bounding box (all submeshes `name`, `name.<n>`) has the size of the old one's,
and its position is moved so the two boxes coincide. Rotation and any scale the object already had
are kept, so collision bodies scale along with the mesh. Backs the file up to <module>/sco_backups/<scene>/ before changing the
file; everything after the object list (ground paint etc.) is copied unchanged.
"""
import os
import re
import shutil
import struct
import sys
import time

SCENE_PROPS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scene_props")
if SCENE_PROPS not in sys.path:
    sys.path.insert(1, SCENE_PROPS)   # brfany (BRF meshes)
import brfany  # noqa: E402

MAGIC = 0xFFFFFD33


def read_sco(d):
    magic, ver, n = struct.unpack_from("<III", d, 0)
    if magic != MAGIC:
        raise SystemExit(f"not a .sco file (magic {magic:#x})")
    o, objs = 12, []
    for _ in range(n):
        head = d[o:o + 12]; o += 12
        rot = list(struct.unpack_from("<9f", d, o)); o += 36
        pos = list(struct.unpack_from("<3f", d, o)); o += 12
        ln, = struct.unpack_from("<I", d, o); o += 4
        name = d[o:o + ln].decode("latin-1"); o += ln
        mid = d[o:o + 8]; o += 8
        scale = list(struct.unpack_from("<3f", d, o)); o += 12
        objs.append({"head": head, "rot": rot, "pos": pos, "name": name, "mid": mid, "scale": scale,
                     "type": struct.unpack_from("<I", head)[0]})
    return d[:8], objs, d[o:]


def backup(sco, tag):
    """Copy a .sco to <module>/sco_backups/<scene>/<date_time>_<tag>.sco (outside SceneObj)."""
    module = os.path.dirname(os.path.dirname(os.path.abspath(sco)))
    scene = os.path.splitext(os.path.basename(sco))[0]
    folder = os.path.join(module, "sco_backups", scene)
    os.makedirs(folder, exist_ok=True)
    dst = os.path.join(folder, f"{time.strftime('%Y%m%d_%H%M%S')}_{tag}.sco")
    shutil.copy2(sco, dst)
    return dst


def write_sco(start, objs, tail):
    out = [start, struct.pack("<I", len(objs))]
    for ob in objs:
        nm = ob["name"].encode("latin-1")
        out += [ob["head"], struct.pack("<9f", *ob["rot"]), struct.pack("<3f", *ob["pos"]),
                struct.pack("<I", len(nm)), nm, ob["mid"], struct.pack("<3f", *ob["scale"])]
    out.append(tail)
    return b"".join(out)


def prop_boxes(module, names):
    """Bounding box over all submeshes of each prop mesh (mesh name = prop name here)."""
    res = os.path.join(module, "Resource")
    pts, seen = {n: [] for n in names}, set()
    for f in sorted(os.listdir(res)):
        if not f.lower().endswith(".brf"):
            continue
        try:
            ms = brfany.read_meshes(os.path.join(res, f))
        except Exception:
            continue
        for m in ms:
            base = re.sub(r"\.\d+$", "", m["name"])
            if base in pts and m["name"] not in seen:
                seen.add(m["name"])
                pts[base] += [m["pos"][v[0]] for v in m["verts"]]
    boxes = {}
    for n, ps in pts.items():
        if not ps:
            raise SystemExit(f"mesh {n} not found in {res}")
        boxes[n] = ([min(p[i] for p in ps) for i in range(3)], [max(p[i] for p in ps) for i in range(3)])
    return boxes


def main():
    args = sys.argv[1:]
    dry = "--dry-run" in args
    args = [a for a in args if a != "--dry-run"]
    module, sco, pairs = args[0], args[1], dict(a.split("=", 1) for a in args[2:])
    boxes = prop_boxes(module, set(pairs) | set(pairs.values()))
    start, objs, tail = read_sco(open(sco, "rb").read())
    changed = 0
    for i, ob in enumerate(objs):
        old = ob["name"][4:] if ob["name"].startswith("spr_") else None
        if ob["type"] != 0 or old not in pairs:
            continue
        new = pairs[old]
        (lo_o, hi_o), (lo_n, hi_n) = boxes[old], boxes[new]
        s_old = ob["scale"]
        s_new = [s_old[k] * (hi_o[k] - lo_o[k]) / (hi_n[k] - lo_n[k]) for k in range(3)]
        # local offset of the box centre from the origin, before and after
        d = [s_old[k] * (lo_o[k] + hi_o[k]) / 2 - s_new[k] * (lo_n[k] + hi_n[k]) / 2 for k in range(3)]
        axes = [ob["rot"][0:3], ob["rot"][3:6], ob["rot"][6:9]]
        pos = [ob["pos"][j] + sum(axes[k][j] * d[k] for k in range(3)) for j in range(3)]
        print(f"#{i:3d} {old} -> {new}  pos ({', '.join(f'{v:.2f}' for v in ob['pos'])}) -> "
              f"({', '.join(f'{v:.2f}' for v in pos)})  scale ({', '.join(f'{v:.3f}' for v in s_old)}) -> "
              f"({', '.join(f'{v:.3f}' for v in s_new)})")
        ob["name"], ob["pos"], ob["scale"] = "spr_" + new, pos, s_new
        changed += 1
    print(f"{changed} of {len(objs)} objects replaced")
    if dry or not changed:
        return
    data = write_sco(start, objs, tail)
    check = read_sco(data)
    assert len(check[1]) == len(objs) and check[2] == tail
    bak = backup(sco, "before_replace")
    open(sco, "wb").write(data)
    print(f"written {sco} (backup {bak})")


if __name__ == "__main__":
    main()
