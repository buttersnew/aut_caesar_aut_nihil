"""Textured preview of whole meshes, side by side, as the game shows them.

    python preview.py <out.png> --tex <texture.dds> <file.brf>... -- <mesh>... [--size 500]

All meshes must use the given texture for the colours to be right (others render with it anyway)."""
import sys
sys.path.insert(0, __file__.rsplit("\\", 1)[0])
import numpy as np
from brfmesh import read_brf
from dds import decode
from render import render, mesh_tris, mesh_uvs, png, planes

if __name__ == "__main__":
    args = sys.argv[1:]
    out = args.pop(0)
    size = 500
    if "--size" in args:
        i = args.index("--size"); size = int(args[i + 1]); del args[i:i + 2]
    i = args.index("--tex"); tex = decode(args[i + 1]); del args[i:i + 2]
    sep = args.index("--")
    brfs, names = args[:sep], args[sep + 1:]
    meshes = {m["name"]: m for f in brfs for t, p in read_brf(f) if t == "mesh" for m in p}
    imgs = []
    for n in names:
        tr = mesh_tris(meshes[n])
        imgs.append(render(tr, size=size, uvs=mesh_uvs(meshes[n]), tex=tex, extra=planes(tr)))
    png(out, np.concatenate(imgs, 1))
    print("written", out)
