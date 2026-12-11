"""Bounding boxes of collision bodies (bo_*) in BRF files: where a prop's ground and walkable parts are.

    python bodies.py <file.brf>... --grep REGEX
"""
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brfany  # noqa: E402,F401  (puts brf_tool on the path)
import brf_tool  # noqa: E402


def body_points(r, out):
    kind = r.tag()
    if kind == "composite":
        for _ in range(r.u32()):
            body_points(r, out)
    elif kind == "sphere":
        rad, x, y, z = struct.unpack_from("<4f", r.d, r.p)
        r.skip(20)
        out += [(x - rad, y - rad, z - rad), (x + rad, y + rad, z + rad)]
    elif kind == "capsule":
        rad, x1, y1, z1, x2, y2, z2 = struct.unpack_from("<7f", r.d, r.p)
        r.skip(32)
        out += [(x1, y1, z1 - rad), (x2, y2, z2 + rad)]
    elif kind == "face":
        n = r.u32()
        out += [struct.unpack_from("<3f", r.d, r.p + 12 * i) for i in range(n)]
        r.skip(12 * n + 4)
    elif kind == "manifold":
        n = r.u32()
        out += [struct.unpack_from("<3f", r.d, r.p + 12 * i) for i in range(n)]
        r.skip(12 * n)
        for _ in range(r.u32()):
            r.skip(8)
            r.skip(4 * r.u32())
    else:
        raise ValueError(kind)


def bodies(path):
    r = brf_tool.Reader(open(path, "rb").read(), path)
    res = {}
    while r.p < len(r.d):
        t = r.tag()
        if t == "end":
            break
        if t == "body":
            for _ in range(r.u32()):
                name = r.tag()
                pts = []
                body_points(r, pts)
                res[name] = pts
            continue
        skip = {"rfver ": lambda r: r.u32(), "texture": brf_tool.read_texture, "shader": brf_tool.read_shader,
                "material": brf_tool.read_material, "mesh": brf_tool.skip_mesh,
                "skeleton": brf_tool.skip_skeleton, "skeleton_anim": brf_tool.skip_skeleton_anim}
        skip[t](r)
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    i = args.index("--grep")
    rx = re.compile(args[i + 1])
    del args[i:i + 2]
    for f in args:
        for name, pts in bodies(f).items():
            if rx.search(name) and pts:
                lo = [min(p[k] for p in pts) for k in range(3)]
                hi = [max(p[k] for p in pts) for k in range(3)]
                print(f"{os.path.basename(f):24s} {name:28s} ({lo[0]:.2f},{lo[1]:.2f},{lo[2]:.2f})..({hi[0]:.2f},{hi[1]:.2f},{hi[2]:.2f})")
