"""Shared parts of the AI mesh builders (sco_aibuild.py, sco_aivec.py) and of tools/scene_gen:
the scene and prop readers, the props with collision, the AI mesh block and the command line.

    python sco_aivec.py   <module folder> <scene> [--dry-run] [--force] [--png out.png] [--zoom x0,x1,y0,y1 ...]
    python sco_aibuild.py <module folder> <scene> [same options] [--dump x0,x1,y0,y1]

A builder is a function build(module, info, opts) -> {"mesh": aimesh_geom.Mesh, "errors": [...],
"marks": [points], "old_faces": n, "ladder_faces": [face indices]}; info comes from scene_info()
(plus an optional "water": the water level, default WATER) and opts are the command line options.
"""
import collections
import os
import sys

import numpy as np
import shapely

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE_PROPS = os.path.join(os.path.dirname(HERE), "scene_props")
if SCENE_PROPS not in sys.path:
    sys.path.insert(1, SCENE_PROPS)   # brfany (BRF meshes)
import aimesh_geom as G  # noqa: E402
import brfany  # noqa: E402
from sco_aimesh import body_polys, read_ai, write_ai  # noqa: E402
from sco_replace import backup, read_sco, write_sco  # noqa: E402

CELL = 0.5                       # sample size (metres): columns, the walkable terrain mask
GRID = 6.0                       # grid on the terrain and wide floors (metres)
OFFSET = 0.25                    # AI vertices above the surface (as the game's editor places them)
CLEAR_LO, CLEAR_HI = 0.45, 1.8   # free space needed above a floor
STEP = 0.6                       # largest height step the AI takes
TOP_NZ = 0.6                     # upward faces steeper than ~53 degrees are not floors
BORDER = 8.0                     # no ground this close to the terrain edge
WATER, WADE = 0.0, 1.0           # water level and the depth agents still walk through
MAX_SLOPE = 1.0                  # terrain steeper than 45 degrees is not walkable
CLUTTER_LOW = 0.55               # props lower than this are minor clutter (ignored) ...
CLUTTER_SIZE = 1.2               # ... and so are props smaller and lower than this
CLUTTER_FLOOR = 2.0              # ... unless they have this much standing surface (m2)
BLOCKING = (8, 9)                # AI limiters and barriers (prop types) always block
LADDER = 0xB                     # prop type ladder: siege ladders, and stairs with a walkable slope
SKIP_TYPES = {0xD}               # player limiters do not stop the AI
EXTRA = b"\x01\x00\x00\x00\x00\x00\x00\x00"   # the last 8 bytes of every AI face
EDITOR_EDGES = 65536 // 6        # the game's AI mesh editor draws every edge with 6 vertices and 16 bit indices:
                                 # edges after the 10,922nd are missing and long stray strips appear instead
EDGE_BUDGET = 9500               # edges a builder aims for (the user adds some by hand)
SF_GENERATE = 0x100              # scene flag: terrain generated from the terrain code


# ---- scene and props ----------------------------------------------------------------------------

def scene_info(module, scene):
    """{"id", "sco", "code", "flags", "body"} of a scene id (with or without scn_) or a .sco path,
    from the module's scenes.txt."""
    if scene.lower().endswith(".sco"):
        sco = scene
        sid = os.path.splitext(os.path.basename(scene))[0]
    else:
        sid = scene if scene.startswith("scn_") else "scn_" + scene
        sco = os.path.join(module, "SceneObj", sid + ".sco")
    info = {"id": sid, "sco": sco, "code": None, "flags": 0, "body": None}
    path = os.path.join(module, "scenes.txt")
    if os.path.exists(path):
        with open(path, encoding="latin-1") as fh:
            for line in fh:
                p = line.split()
                if p and p[0] == sid and len(p) >= 11:
                    info["flags"] = int(p[2])
                    info["body"] = p[4] if p[4] != "none" else None
                    info["code"] = p[10] if p[10] not in ("0", "0x0") else None
                    break
    return info


def prop_table(module):
    """{prop id: (flags, mesh, body)} from the module's scene_props.txt."""
    res = {}
    with open(os.path.join(module, "scene_props.txt"), encoding="latin-1") as fh:
        for line in fh:
            p = line.split()
            if len(p) >= 5 and p[0].startswith("spr_"):
                res[p[0]] = (int(p[1]), p[3], p[4])
    return res


def world(ob, pts):
    """Points in a scene object's local coordinates -> world coordinates."""
    ax = np.array([ob["rot"][0:3], ob["rot"][3:6], ob["rot"][6:9]])
    return np.asarray(ob["pos"]) + (np.asarray(pts) * np.asarray(ob["scale"])) @ ax


def mesh_boxes(module, names):
    """Bounding boxes of meshes (all submeshes) from the module's BRFs and CommonRes."""
    folders = [os.path.join(module, "Resource"),
               os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(module))), "CommonRes")]
    if not names:
        return {}
    pts = {n: [] for n in names}
    seen = set()
    for d in folders:
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith(".brf"):
                continue
            try:
                ms = brfany.read_meshes(os.path.join(d, f))
            except Exception:
                continue
            for m in ms:
                base = m["name"].split(".")[0]
                if base in pts and m["name"] not in seen:
                    seen.add(m["name"])
                    pts[base] += [m["pos"][v[0]] for v in m["verts"]]
    return {n: (np.min(p, 0), np.max(p, 0)) for n, p in pts.items() if p}


def is_up(w):
    """True if the 3D polygon w faces upward enough to be a floor (TOP_NZ)."""
    n = np.cross(np.subtract(w[1], w[0]), np.subtract(w[2], w[0]))
    ln = np.linalg.norm(n)
    return ln > 1e-9 and n[2] / ln > TOP_NZ


def load_props(module, info, objs, table):
    """The props of a scene that the AI mesh must respect.

    Props without collision and player limiters are skipped; minor clutter (low or small props:
    stones, debris, jugs, statues) is ignored, while barriers, AI limiters, ladders and stairs, the
    scene body (indoor scenes) and props one can stand on stay. Ladder props without a walkable
    slope are siege ladders.
    Returns (props [(object, body)], ladders [(object, mesh)], {body: polygons}, {body: solid pieces}).
    """
    use = []
    for ob in objs:
        if ob["type"] != 0 or ob["name"] not in table:
            continue
        pflags, mesh_name, body = table[ob["name"]]
        if (pflags & 0xFF) in SKIP_TYPES or body in ("0", "none"):
            continue
        use.append((ob, body, mesh_name))
    if info["body"]:  # indoor scenes: the scene body is the floor and walls
        ident = {"rot": [1, 0, 0, 0, 1, 0, 0, 0, 1], "pos": [0, 0, 0], "scale": [1, 1, 1], "name": "scene"}
        use.append((ident, info["body"], None))
    body_parts = {}
    bodies = body_polys(module, {b for _, b, _ in use}, body_parts)

    kept, clutter = [], collections.Counter()
    for ob, body, mesh_name in use:
        kind = (table[ob["name"]][0] & 0xFF) if ob.get("name") in table else None
        pl = bodies.get(body, [])
        if kind in BLOCKING + (LADDER,) or ob.get("name") == "scene" or not pl:
            kept.append((ob, body, mesh_name))
            continue
        W = np.concatenate([world(ob, p) for p in pl])
        dx, dy, dz = W.max(0) - W.min(0)
        floor_area = 0.0
        for p in pl:
            w = world(ob, p)
            if is_up(w):
                floor_area += abs(G.signed_area(w[:, :2]))
        small = dz < CLUTTER_LOW or (max(dx, dy) < CLUTTER_SIZE and dz < CLUTTER_SIZE)
        if small and floor_area < CLUTTER_FLOOR:
            clutter[ob["name"]] += 1
            continue
        kept.append((ob, body, mesh_name))
    if clutter:
        print(f"{sum(clutter.values())} minor props ignored: "
              + ", ".join(f"{n[4:]} x{c}" for n, c in clutter.most_common()))

    props, ladders = [], []
    for ob, body, mesh_name in kept:
        if (ob.get("name") in table and (table[ob["name"]][0] & 0xFF) == LADDER
                and not any(is_up(p) for p in bodies.get(body, []))):
            ladders.append((ob, mesh_name))
        else:
            props.append((ob, body))
    print(f"{len(props)} props with collision, {len(ladders)} siege ladders")
    return props, ladders, bodies, body_parts


# ---- shapely helpers ----------------------------------------------------------------------------

def overlay(op, a, b):
    """a.op(b) for shapely geometries; on a GEOS robustness error retried on a 0.1 mm grid."""
    try:
        return getattr(a, op)(b)
    except shapely.errors.GEOSException:
        pass
    for grid in (1e-4, 1e-3):
        try:
            a2 = shapely.set_precision(shapely.make_valid(a), grid)
            b2 = shapely.set_precision(shapely.make_valid(b), grid)
            return getattr(a2, op)(b2)
        except shapely.errors.GEOSException:
            continue
    a2 = shapely.set_precision(a.buffer(0), 1e-3).buffer(0)
    b2 = shapely.set_precision(b.buffer(0), 1e-3).buffer(0)
    return getattr(a2, op)(b2)


def polygons_in(geom):
    """All polygons in a geometry (also inside multi-polygons and collections)."""
    if geom.geom_type == "Polygon":
        return [geom]
    if hasattr(geom, "geoms"):
        return [p for g in geom.geoms for p in polygons_in(g)]
    return []


# ---- the AI mesh block ----------------------------------------------------------------------------

def ai_edges(faces, links=False):
    """Edges and faces in the layout of the .sco AI mesh block (for sco_aimesh.write_ai).

    The engine recomputes the faces of every edge on loading, so they are written as -1, as the
    builders always did. With links, each edge gets its face count and first two faces instead
    (-10000 for none), as the scene generator writes them.
    """
    edges, eidx, efaces, out = [], {}, [], []
    for fi, f in enumerate(faces):
        es = []
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            key = (min(a, b), max(a, b))
            if key not in eidx:
                eidx[key] = len(edges)
                edges.append([-1, a, b, -1, -1])
                efaces.append([])
            efaces[eidx[key]].append(fi)
            es.append(eidx[key])
        out.append([f, es, EXTRA])
    if links:
        for e, fs in zip(edges, efaces):
            e[0] = len(fs)
            e[3] = fs[0] if fs else -10000
            e[4] = fs[1] if len(fs) >= 2 else -10000
    return edges, out


def with_ai_mesh(data, verts, faces, links=False):
    """The bytes of a .sco file (data) with its AI mesh replaced; the rest is kept as it is."""
    start, objs, tail = read_sco(data)
    rest = read_ai(tail)[3] if tail else b""
    edges, out = ai_edges(faces, links)
    return write_sco(start, objs, write_ai(verts, edges, out, rest))


# ---- command line ---------------------------------------------------------------------------------

def main(build, tag, extra=()):
    """Command line of a builder: build, report, draw the previews and write (see the docstring).
    tag names the backup (<module>/sco_backups/<scene>/<date_time>_<tag>.sco); extra lists more
    options that take a value (e.g. --dump)."""
    args = sys.argv[1:]
    flags = {a for a in args if a in ("--dry-run", "--force")}
    args = [a for a in args if a not in flags]
    opts = collections.defaultdict(list)
    rest = []
    i = 0
    while i < len(args):
        if args[i] in ("--png", "--zoom") + tuple(extra):
            opts[args[i]].append(args[i + 1])
            i += 2
        else:
            rest.append(args[i])
            i += 1
    if len(rest) != 2:
        print(__doc__)
        return 2
    module, scene = rest
    info = scene_info(module, scene)
    sco = info["sco"]
    report = build(module, info, opts)
    mesh, errors = report["mesh"], report["errors"]

    print(f"new AI mesh: {len(mesh.verts)} vertices, {len(mesh.faces)} faces "
          f"(old: {report['old_faces']} faces)")
    n_edges = len(mesh.edge_use())
    print(f"edges: {n_edges} of the {EDITOR_EDGES} the game's AI mesh editor can show")
    if n_edges > EDITOR_EDGES:
        print("WARNING: too many edges for the editor's AI mesh view: edges will be missing there and long "
              "stray strips appear (the game itself uses the mesh correctly)")
    if errors:
        print("CHECKS FAILED:")
        for e in errors:
            print("   " + e)
    else:
        print("checks: OK")

    if opts["--png"]:
        png = opts["--png"][0]
        G.draw(png, mesh.verts, mesh.faces, highlight=report["ladder_faces"], marks=report["marks"])
        for n, zs in enumerate(opts["--zoom"]):
            G.draw(png.replace(".png", f"_zoom{n + 1}.png"), mesh.verts, mesh.faces, scale=16,
                   highlight=report["ladder_faces"], marks=report["marks"], box=[float(a) for a in zs.split(",")])
        for n, p in enumerate(report["marks"][:8]):
            G.draw(png.replace(".png", f"_problem{n + 1}.png"), mesh.verts, mesh.faces, scale=16,
                   highlight=report["ladder_faces"], marks=report["marks"], box=[p[0] - 12, p[0] + 12, p[1] - 12, p[1] + 12])
        print(f"preview {png}")
    if "--dry-run" in flags:
        return 1 if errors else 0
    if errors and "--force" not in flags:
        print("not written (fix the problems or use --force)")
        return 1
    with open(sco, "rb") as fh:
        data = with_ai_mesh(fh.read(), mesh.verts, mesh.faces)
    bak = backup(sco, tag)
    with open(sco, "wb") as fh:
        fh.write(data)
    print(f"written {sco} (backup {bak})")
    return 0
