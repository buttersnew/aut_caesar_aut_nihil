"""Where meshes are and what they are made of: BRF, material, vertices, frames and bounding box of
every submesh (name, name.<n>, name.lod<n>) of the given props or items, searched in all BRFs of
the module.

    python info.py <module folder> <name>...
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brfany  # noqa: E402
from brfmesh import bbox  # noqa: E402

if __name__ == "__main__":
    mod, names = sys.argv[1], set(sys.argv[2:])
    res = os.path.join(mod, "Resource")
    found = {}
    for f in sorted(os.listdir(res)):
        if not f.lower().endswith(".brf"):
            continue
        try:
            ms = brfany.read_meshes(os.path.join(res, f))
        except Exception:
            continue
        for m in ms:
            if re.sub(r"\.(\d+|lod\d+)$", "", m["name"]) in names or m["name"] in names:
                found.setdefault(m["name"], (f, m))
    for n in sorted(names):
        subs = sorted(k for k in found if k == n or re.sub(r"\.(\d+|lod\d+)$", "", k) == n)
        if not subs:
            print(f"MISSING {n}")
        for k in subs:
            f, m = found[k]
            lo, hi = bbox(m)
            print(f"{k:30s} {f:26s} {m['material']:24s} v={len(m['verts']):5d} fr={len(m['frames'])} "
                  f"({lo[0]:.2f},{lo[1]:.2f},{lo[2]:.2f})..({hi[0]:.2f},{hi[1]:.2f},{hi[2]:.2f})")
