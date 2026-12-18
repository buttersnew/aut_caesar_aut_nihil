"""Vertex and triangle counts of meshes, to pick pieces within the prop budget.

    python counts.py <file.brf>... [--grep REGEX]

verts = render vertices (what the 5000 per prop limit counts), pos = shared positions.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brfany  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    rx = None
    if "--grep" in args:
        i = args.index("--grep")
        rx = re.compile(args[i + 1])
        del args[i:i + 2]
    for f in args:
        for m in brfany.read_meshes(f):
            if rx and not rx.search(m["name"]):
                continue
            print(f"{m['name']:32s} {m['material']:20s} verts={len(m['verts']):6d} pos={len(m['pos']):6d} tris={len(m['tris']):6d}")
