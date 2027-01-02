"""Size of map icons on the map: mesh bounding box times the scale from module_map_icons.py.

    python sizes.py <module_map_icons.py> <file.brf>... -- <mesh>...

Compare new icons with existing ones of the same kind: footprint (x by y) and height in map units.
Similar footprints can still look small when an icon packs more buildings into them: compare the
size of single houses too (scale x part size)."""
import re
import sys
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
from brfmesh import read_brf, bbox

if __name__ == "__main__":
    args = sys.argv[1:]
    icons_py = args.pop(0)
    sep = args.index("--")
    brfs, names = args[:sep], args[sep + 1:]
    meshes = {m["name"]: m for f in brfs for t, p in read_brf(f) if t == "mesh" for m in p}
    scale = {}
    for line in open(icons_py, encoding="utf-8"):
        g = re.match(r'\("(\w+)", [^,]+, "(\w+)", ([\d.]+)', line)
        if g:
            scale.setdefault(g.group(2), float(g.group(3)))
    for n in names:
        lo, hi = bbox(meshes[n]); s = scale.get(n)
        if s is None:
            print(f"{n:36s} (no map icon uses this mesh)")
            continue
        print(f"{n:36s} scale {s:.2f}  {(hi[0] - lo[0]) * s:.2f} x {(hi[1] - lo[1]) * s:.2f}  top {hi[2] * s:.2f}")
