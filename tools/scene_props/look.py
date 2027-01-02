"""Textured preview of existing meshes (all submeshes of a prop together).

    python look.py <module folder> <out.png> <mesh or prop name>... [--az -55] [--el 30]

A name without ".n" shows the mesh and all its submeshes "name.<n>"; LODs (.lodN) are skipped.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brfany  # noqa: E402
import prop  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    az, el = -55, 30
    if "--az" in args:
        i = args.index("--az"); az = float(args[i + 1]); del args[i:i + 2]
    if "--el" in args:
        i = args.index("--el"); el = float(args[i + 1]); del args[i:i + 2]
    mod, out, names = args[0], args[1], args[2:]
    res = os.path.join(mod, "Resource")
    brfs = [os.path.join(res, f) for f in os.listdir(res) if f.lower().endswith(".brf")]
    want = set(n.split(".")[0] for n in names)
    meshes = {}
    for b in brfs:
        try:
            for m in brfany.read_meshes(b):
                if m["name"].split(".")[0] in want:
                    meshes.setdefault(m["name"], m)
        except Exception as e:
            print("skip", os.path.basename(b), e)
    mats = prop.materials(res)
    views = []
    for n in names:
        subs = [m for k, m in meshes.items() if k == n or (("." not in n) and re.fullmatch(re.escape(n) + r"\.\d+", k))]
        print(n, [(m["name"], m["material"]) for m in subs])
        views.append(prop.render(subs, mats, [os.path.join(mod, "Textures")], az=az, el=el))
    prop.sheet(out, views, names)
    print("written", out)
