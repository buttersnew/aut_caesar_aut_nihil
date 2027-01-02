"""Pictures of a scene without starting the game.

    python render_scene.py <scene id or .sco> <out.png> [--view ex,ey,ez,ax,ay,az]... [--top 16] [--fov 80] [--amb 0.2]

--view looks from (ex, ey, ez) to (ax, ay, az), relative to the room origin (--origin, default -30,0); several are
put on one sheet, two per row. --top N adds a plan of N metres with the entry points: each arrow points where the
agent looks (green 0 and 7, blue the others, pink passages). Needs Blender (environment variable BLENDER, or its
usual places) and Pillow. Colours and brightness must still be judged from engine pictures."""
import argparse
import json
import shutil
import subprocess

from PIL import Image

from common import *  # noqa: F403


def blender():
    for p in (os.environ.get("BLENDER"), shutil.which("blender"),
              r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"):
        if p and os.path.exists(p):
            return p
    raise SystemExit("Blender not found: set the environment variable BLENDER to blender.exe")


def export(sco, out, scene_mesh=True, objs=None):
    meshes, mats = cache()
    pt = props()
    it = items()
    if objs is None:
        _, objs, _ = read_sco(open(scene_path(sco), "rb").read())
    insts, used, miss = [], {}, set()
    def add(name, mesh, rot, pos, sc, i):
        ks = submeshes(meshes, mesh)
        if not ks: miss.add((name, mesh)); return
        for k in ks: used[k] = 1
        insts.append(dict(i=i, name=name, subs=ks, rot=rot, pos=pos, scale=sc))
    if scene_mesh is True:
        sid = "scn_" + sco if not sco.endswith(".sco") else os.path.basename(sco)[:-4]
        for l in open(os.path.join(M, "scenes.txt"), encoding="latin-1"):
            p = l.split()
            if p and p[0] == sid and p[3] != "none": add("SCENE", p[3], [1,0,0,0,1,0,0,0,1], [0,0,0], [1,1,1], -1)
    lights, entries, passages = [], [], []
    for i, o in enumerate(objs):
        e, m = struct.unpack("<II", o["mid"])
        if o["type"] == 0:
            fl, mesh, body = pt.get(o["name"], (0, "?", ""))
            if o["name"].startswith("spr_light"): lights.append(dict(name=o["name"], pos=o["pos"], s=o["scale"][0])); continue
            if fl & 0x4000: continue  # invisible in the game (barriers)
            add(o["name"], mesh, o["rot"], o["pos"], o["scale"], i)
        elif o["type"] == 2: add(o["name"], it.get(o["name"], o["name"]), o["rot"], o["pos"], o["scale"], i)
        elif o["type"] == 1: entries.append(dict(e=e, pos=o["pos"], rot=o["rot"]))
        elif o["type"] == 5: passages.append(dict(e=e, m=m, pos=o["pos"], rot=o["rot"], scale=o["scale"]))
        else: add(o["name"], o["name"], o["rot"], o["pos"], o["scale"], i)
    arr, minfo = {}, {}
    names = list(used)
    for n, k in enumerate(names):
        m = meshes[k]
        for f in ("pos", "nor", "col", "uv", "tri"): arr[f"{n}_{f}"] = m[f]
        mt = mats.get(m["mat"], {})
        tex = mt.get("diffuse_a", ""); f = None
        for d in (os.path.join(M, "Textures"), os.path.join(G, "Textures")):
            for t in (tex, tex + ".dds"):
                if tex and os.path.isfile(os.path.join(d, t)): f = f or os.path.join(d, t)
        minfo[k] = dict(n=n, mat=m["mat"], tex=f, mflags=mt.get("flags", 0), shader=mt.get("shader", ""), flags=m["flags"])
        if not f: print("no texture", k, m["mat"], tex)
    np.savez(out + ".npz", **arr)
    json.dump(dict(insts=insts, meshes=minfo, lights=lights, entries=entries, passages=passages), open(out + ".json", "w"), default=float)
    if miss: print("no mesh for", sorted(miss))
    return dict(entries=entries, passages=passages, lights=lights)


def render(base, views):
    """Renders views of an exported scene; returns the picture files."""
    with open(base + "_views.json", "w") as f:
        json.dump(views, f)
    for v in views:
        if os.path.exists(f"{base}_{v['name']}.png"):
            os.remove(f"{base}_{v['name']}.png")
    r = subprocess.run([blender(), "-b", "-P", os.path.join(HERE, "view.py"), "--", base, base, base + "_views.json"],
                       capture_output=True, text=True, errors="replace")
    out = [f"{base}_{v['name']}.png" for v in views]
    if not all(os.path.exists(p) for p in out):
        raise SystemExit("Blender failed:\n" + (r.stdout + r.stderr)[-2000:])
    return out


def sheet(files, out, cols=2, size=(900, 614)):
    ims = [Image.open(f).convert("RGB") for f in files]
    if len(ims) > 1:
        ims = [i.resize(size) for i in ims]
        o = Image.new("RGB", (cols * size[0], size[1] * ((len(ims) + cols - 1) // cols)))
        for k, i in enumerate(ims):
            o.paste(i, (k % cols * size[0], k // cols * size[1]))
        ims = [o]
    ims[0].save(out)
    print("written", out)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("scene")
    a.add_argument("out")
    a.add_argument("--view", action="append", default=[])
    a.add_argument("--top", type=float)
    a.add_argument("--top-height", type=float, default=4.7, help="cut the plan here, below the ceiling")
    a.add_argument("--origin", default="-30,0")
    a.add_argument("--fov", type=float, default=80)
    a.add_argument("--amb", type=float, default=.2)
    a.add_argument("--scene-mesh", action="store_true", help="also show the scene mesh at the origin")
    # argparse takes "-1,2" for an option: join it to the option before it
    argv = []
    for s in sys.argv[1:]:
        if argv and argv[-1] in ("--view", "--origin"):
            argv[-1] += "=" + s
        else:
            argv.append(s)
    a = a.parse_args(argv)
    ox, oy = map(float, a.origin.split(","))
    base = os.path.join(TMP, "scene")
    export(a.scene, base, a.scene_mesh)
    views = []
    for k, s in enumerate(a.view):
        e = list(map(float, s.split(",")))
        views.append(dict(name=f"v{k}", eye=[e[0] + ox, e[1] + oy, e[2]], at=[e[3] + ox, e[4] + oy, e[5]], fov=a.fov, amb=a.amb))
    if a.top:
        views.append(dict(name="top", eye=[ox, oy, a.top_height], at=[ox, oy, 0], ortho=a.top, clip=[.02, 50], amb=.6, res=[1000, 1000]))
    if not views:
        raise SystemExit("give --view and/or --top")
    files = render(base, views)
    if a.top and len(views) > 1:  # the plan is square: its own file
        sheet(files[-1:], os.path.splitext(a.out)[0] + "_top.png")
        files = files[:-1]
    sheet(files, a.out)


if __name__ == "__main__":
    main()
