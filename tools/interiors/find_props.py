"""Find building parts for a scene.

    python find_props.py sizes "<regex>"            name, size, lowest z, triangles, collision body, materials
    python find_props.py material "<regex>"         the same, searched by material name (e.g. stucco_byz)
    python find_props.py sheet <out.png> name[:yaw] ...   textured contact sheet (yaw turns the prop)
    python find_props.py planes [n] name ...        its n largest flat faces: normal, distance, extent, material
    python find_props.py used "<regex>"             in which scenes, how often and how small props are used

planes shows how to turn and sink a house or wall so that one plain face becomes a wall, bench or ceiling."""
import glob
import math


from common import *  # noqa: F403


def sizes(rx, by_material=False):
    meshes, _ = cache()
    for n, (_, mesh, body) in props().items():
        ks = submeshes(meshes, mesh)
        if not ks:
            continue
        mats = sorted({meshes[k]["mat"] for k in ks})
        if not (any(rx.search(m) for m in mats) if by_material else rx.search(n)):
            continue
        lo, hi = bbox(meshes, mesh)
        d = hi - lo
        print(f"{n[4:]:34s} {d[0]:6.1f} x{d[1]:6.1f} x{d[2]:6.1f}  z0 {lo[2]:6.2f}  t {sum(len(meshes[k]['tri']) for k in ks):5d}"
              f"  {body[:28]:28s} {','.join(mats)}")


def planes(polys, tag, limit):
    d=collections.defaultdict(lambda:[0,[9e9]*3,[-9e9]*3])
    for p in polys:
        p=np.asarray(p,float); n=np.zeros(3)
        for i in range(1,len(p)-1): n+=np.cross(p[i]-p[0],p[i+1]-p[0])
        a=np.linalg.norm(n)/2
        if a<.02: continue
        n/=2*a; k=(tuple(float(v) for v in np.round(n,1)+0.0),round(float(n@p.mean(0)),1)); e=d[k]; e[0]+=a; e[1]=np.minimum(e[1],p.min(0)); e[2]=np.maximum(e[2],p.max(0))
    for k,(a,lo,hi) in sorted(d.items(),key=lambda x:-x[1][0])[:limit]: print("  ",tag,"n",k[0],"d",k[1],"area %.1f"%a,np.round(lo,2),np.round(hi,2))


def sheet(out, names, cols=5):
    from PIL import Image, ImageDraw
    import render_scene
    meshes, _ = cache()
    pt = props()
    objs, labels = [], []
    for nm in names:
        nm, _, yaw = nm.partition(":")
        b = bbox(meshes, pt["spr_" + nm][1]) if "spr_" + nm in pt else None
        if b is None:
            print("no such prop or mesh:", nm)
            continue
        a, d, n = math.radians(float(yaw or 0)), b[1] - b[0], len(objs)
        s = 1.7 / max(math.hypot(d[0], d[1]), d[2])
        c, ca, sa = (b[0] + b[1]) / 2 * s, math.cos(a), math.sin(a)
        pos = [n % cols * 2.2 - (c[0] * ca - c[1] * sa), -(c[0] * sa + c[1] * ca), -(n // cols) * 2.2 - c[2]]
        objs.append(dict(type=0, name="spr_" + nm, rot=[ca, sa, 0, -sa, ca, 0, 0, 0, 1], pos=pos, scale=[s] * 3, mid=bytes(8)))
        labels.append((nm, d))
    base, w, h = os.path.join(TMP, "sheet"), cols * 2.2, (len(objs) + cols - 1) // cols * 2.2
    render_scene.export("sheet", base, False, objs)
    f = render_scene.render(base, [dict(name="s", eye=[w / 2 - 1.1, -30, 10.1 - h / 2], at=[w / 2 - 1.1, 0, 1.1 - h / 2], ortho=max(w, h),
                                   clip=[1, 100], amb=.85, res=[1400, int(1400 * h / w)], marks=False)])[0]
    im = Image.open(f).convert("RGB")
    dr, q = ImageDraw.Draw(im), 1400 / w * 2.2
    for k, (nm, d) in enumerate(labels):
        dr.text((k % cols * q + 4, k // cols * q + 4), f"{nm}\n{d[0]:.1f}x{d[1]:.1f}x{d[2]:.1f}", fill=(255, 255, 0))
    im.save(out)
    print("written", out)


def used(rx):
    use = {}
    for f in glob.glob(os.path.join(M, "SceneObj", "*.sco")):
        try:
            objs = read_sco(open(f, "rb").read())[1]
        except (Exception, SystemExit):
            continue
        for o in objs:
            if o["type"] == 0 and rx.search(o["name"][4:]):
                use.setdefault(o["name"][4:], []).append((os.path.basename(f)[4:-4], min(map(abs, o["scale"]))))
    for n, u in sorted(use.items(), key=lambda x: -len(x[1])):
        c = collections.Counter(s for s, _ in u)
        print(f"{n}: {len(u)} in {len(c)} scenes, smallest scale {min(k for _, k in u):.2f};", ", ".join(f"{s} {k}" for s, k in c.most_common(6)))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd in ("sizes", "material"):
        sizes(re.compile(args[0]), cmd == "material")
    elif cmd == "sheet":
        sheet(args[0], args[1:])
    elif cmd == "used":
        used(re.compile(args[0]))
    elif cmd == "planes":
        n = int(args.pop(0)) if args[0].isdigit() else 6
        meshes, _ = cache()
        pt = props()
        for nm in args:
            _, mesh, body = pt["spr_" + nm]
            print(nm, mesh, body)
            for k in submeshes(meshes, mesh):
                planes([meshes[k]["pos"][t] for t in meshes[k]["tri"]], meshes[k]["mat"][:16], n)
            if body != "0":
                planes(body_polys(M, {body}).get(body, []), "COLLISION", n)
    else:
        raise SystemExit(__doc__)
