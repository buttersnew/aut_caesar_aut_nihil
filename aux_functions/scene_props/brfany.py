"""Read the meshes of any BRF file (also files with bodies, skeletons, materials).

    python brfany.py <file.brf>... [--grep REGEX]     list meshes with material, size and bounding box

Meshes are returned in the dict format of aux_functions/map_icons/brfmesh.py, so compose.py and
render.py work on them. Other chunks are skipped with the readers of the warband-brf skill.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "aux_functions", "map_icons"))
sys.path.insert(0, os.path.join(ROOT, ".claude", "skills", "warband-brf", "scripts"))

import brfmesh  # noqa: E402
import brf_tool  # noqa: E402


class _R(brfmesh.R):
    """brfmesh reader with the skip() that brf_tool's skip functions expect."""
    path = "?"

    def skip(s, n):
        s.p += n

    def f32(s, n=1):
        import struct
        v = struct.unpack_from(f"<{n}f", s.d, s.p)
        s.p += 4 * n
        return v if n > 1 else v[0]

    def need(s, n):
        pass


def read_meshes(path):
    d = open(path, "rb").read()
    r = _R(d)
    r.path = path
    out = []
    skip = {"texture": brf_tool.read_texture, "shader": brf_tool.read_shader,
            "material": brf_tool.read_material, "body": brf_tool.skip_body,
            "skeleton": brf_tool.skip_skeleton, "skeleton_anim": brf_tool.skip_skeleton_anim}
    while r.p < len(d):
        t = r.tag()
        if t == "end":
            break
        if t == "rfver ":
            r.u32()
        elif t == "mesh":
            out.extend(brfmesh.read_mesh(r) for _ in range(r.u32()))
        else:
            skip[t](r)
    return out


def load(paths):
    """{name: mesh} from several BRFs (first one wins)."""
    res = {}
    for p in paths:
        for m in read_meshes(p):
            res.setdefault(m["name"], m)
    return res


if __name__ == "__main__":
    args = sys.argv[1:]
    rx = None
    if "--grep" in args:
        i = args.index("--grep")
        rx = re.compile(args[i + 1])
        del args[i:i + 2]
    for p in args:
        for m in read_meshes(p):
            if rx and not rx.search(m["name"]):
                continue
            lo, hi = brfmesh.bbox(m)
            print(f"{os.path.basename(p):24s} {m['name']:30s} {m['material']:26s} fl={m['flags']:#x} t={len(m['tris'])} "
                  f"fr={len(m['frames'])} ({lo[0]:.2f},{lo[1]:.2f},{lo[2]:.2f})..({hi[0]:.2f},{hi[1]:.2f},{hi[2]:.2f})")
