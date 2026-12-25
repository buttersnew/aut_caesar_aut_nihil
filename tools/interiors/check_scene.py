"""Check an interior scene file.

    python check_scene.py <scene id or .sco> [--origin -30,0]

Prints unknown props and missing collision bodies; for every entry point the floor below it, the free space and the
next entry (<<< = problem); the walkable area for a 0.3 m wide agent from entry 0 and whether all entries are in it;
collision props scaled below 0.5; holes (rays against front faces, as the engine culls back faces); props whose
meshes cut into each other (sections every 5 cm up to 2.6 m; carpets, pillows, shadows, lamps are left out) and the
direction in which leaning props lean (their top must point to what they rest on). Coordinates are relative to the
room origin. Needs numpy, shapely and numba."""
import math

import numba as nb
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, polygonize, unary_union

from common import *  # noqa: F403

args = sys.argv[1:]
OX, OY = -30.0, 0.0
if "--origin" in args:
    i = args.index("--origin")
    OX, OY = map(float, args[i + 1].split(","))
    del args[i:i + 2]
if len(args) != 1:
    raise SystemExit(__doc__)
_, objs, _ = read_sco(open(scene_path(args[0]), "rb").read())
meshes, _m = cache()
pt = props()


def clip(p, z, up):
    out = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        ia, ib = (a[2] >= z) == up, (b[2] >= z) == up
        if ia: out.append(a)
        if ia != ib: out.append(a + (b - a) * (z - a[2]) / (b[2] - a[2]))
    return np.array(out)
P0 = [o for o in objs if o["type"] == 0]
bad = [o["name"] for o in P0 if o["name"] not in pt]; print("unknown props:", bad or "none")
names = {pt[o["name"]][2] for o in P0} - {"0"}; bodies = body_polys(M, names); print("bodies missing:", names - set(bodies) or "none")
obst, floors = [], []
for o in P0:
    for p in bodies.get(pt[o["name"]][2], []):
        w = world(o, p); n = np.cross(w[1] - w[0], w[2] - w[0]); n /= np.linalg.norm(n) + 1e-9
        if abs(n[2]) > .7: floors.append((w, o["name"]))
        c = clip(w, .4, True)
        if len(c) > 1: c = clip(c, 1.75, False)
        if len(c) < 2: continue
        g = LineString(c[:, :2]) if len(c) == 2 or Polygon(c[:, :2]).area < 1e-4 else Polygon(c[:, :2]).buffer(0)
        obst.append((g, o["name"]))
def ground(x, y, zmax):
    best = (-99, "")
    for w, n in floors:
        if Polygon(w[:, :2]).buffer(.001).contains(Point(x, y)):
            nn = np.cross(w[1] - w[0], w[2] - w[0]); z = w[0][2] - (nn[0] * (x - w[0][0]) + nn[1] * (y - w[0][1])) / nn[2]
            if best[0] < z < zmax: best = (z, n)
    return best
E = {struct.unpack("<II", o["mid"])[0]: o for o in objs if o["type"] == 1}
for e, o in sorted(E.items()):
    x, y, z = o["pos"]; d, n = min(((g.distance(Point(x, y)), n) for g, n in obst)); gz, gn = ground(x, y, 1.5)
    q = min((math.dist(o["pos"][:2], b["pos"][:2]), k) for k, b in E.items() if k != e)
    print(f"entry {e:2d} ({x-OX:5.2f},{y-OY:5.2f}) floor {gz:5.2f} {gn[4:]:22s} free {d:.2f} m to {n[4:]:28s} next entry {q[1]} at {q[0]:.2f}", "" if d > .3 and q[0] > .6 and abs(gz - z) < .2 else "  <<<")
# walkable region for a 0.3 m wide agent from entry 0
free = Polygon([(OX - 30, OY - 30), (OX + 30, OY - 30), (OX + 30, OY + 30), (OX - 30, OY + 30)]).difference(unary_union([g.buffer(.3) for g, _ in obst]))
reg = [g for g in getattr(free, "geoms", [free]) if g.contains(Point(E[0]["pos"][:2]))][0]
print("walkable area %.1f m2, bounds" % reg.area, [round(v - (OY if i % 2 else OX), 2) for i, v in enumerate(reg.bounds)], "entries reachable:", sorted(k for k, o in E.items() if reg.contains(Point(o["pos"][:2]))) == sorted(E))
for o in objs:
    if o["type"] == 5: print("passage: entry %d, menu item %d," % numbers(o), "%.2f m from the walkable area" % reg.distance(Point(o["pos"][:2])))
for o in P0:
    if pt[o["name"]][2] != "0" and min(map(abs, o["scale"])) < .5:
        print("SMALL COLLISION PROP", o["name"][4:], np.round(o["scale"], 2).tolist(), "(can crash the game)")
# holes: rays against front faces only (the engine culls back faces)
T = []
for o in P0:
    if o["name"].startswith(("spr_shadow", "spr_light", "spr_glow")): continue
    for k in submeshes(meshes, pt[o["name"]][1]):
        m = meshes[k]
        if not len(m["tri"]): continue
        P = m["pos"][m["tri"]]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); 
        if ((n * m["nor"][m["tri"][:, 0]]).sum(1) > 0).mean() < .5: P = P[:, ::-1]
        w = world(o, P.reshape(-1, 3)).reshape(-1, 3, 3); T.append(w[:, ::-1] if np.prod(o["scale"]) < 0 else w)
T = np.concatenate(T)
@nb.njit(parallel=True, fastmath=True)
def cast(O, D, T):
    out = np.full(len(D), 1e9); n = len(T)
    A = T[:, 0] - O; E1 = T[:, 1] - T[:, 0]; E2 = T[:, 2] - T[:, 0]
    for r in nb.prange(len(D)):
        dx, dy, dz = D[r]; best = 1e9
        for t in range(n):
            ax, ay, az = E1[t]; bx, by, bz = E2[t]
            px, py, pz = dy*bz-dz*by, dz*bx-dx*bz, dx*by-dy*bx
            det = ax*px+ay*py+az*pz
            if det < 1e-12: continue            # back face or parallel
            sx, sy, sz = -A[t, 0], -A[t, 1], -A[t, 2]; u = (sx*px+sy*py+sz*pz)/det
            if u < -1e-6 or u > 1.000001: continue
            qx, qy, qz = sy*az-sz*ay, sz*ax-sx*az, sx*ay-sy*ax; v = (dx*qx+dy*qy+dz*qz)/det
            if v < -1e-6 or u+v > 1.000001: continue
            x = (bx*qx+by*qy+bz*qz)/det
            if 1e-4 < x < best: best = x
        out[r] = best
    return out
g = (1 + 5 ** .5) / 2; N = 20000; i = np.arange(N); z = 1 - 2 * (i + .5) / N; ph = 2 * math.pi * i / g
D = np.stack([np.cos(ph) * np.sqrt(1 - z * z), np.sin(ph) * np.sqrt(1 - z * z), z], 1)
limit = math.dist(reg.bounds[:2], reg.bounds[2:]) + 4
eyes = [E[0]["pos"][:2]] + [(x, y) for x in reg.bounds[::2] for y in reg.bounds[1::2]]
for x, y in eyes:  # entry 0 and the walkable points nearest to the four corners
    p = nearest_points(reg.buffer(-.05), Point(x, y))[0]
    h = cast(np.array([p.x, p.y, E[0]["pos"][2] + 1.7]), D, T)
    far = h > limit
    print(f"eye ({p.x - OX:.1f},{p.y - OY:.1f}): {far.sum()} of {N} rays leave the room", ("<<< HOLE towards " + str(np.round(D[far][:4], 2).tolist())) if far.any() else "")
SOFT = ("spr_shadow", "spr_light", "spr_straw", "spr_dungeon_bed_a", "spr_torture", "spr_torch", "spr_lamp", "spr_arabian_ground", "spr_roof_floor", "spr_carpet", "spr_pillow")
P = []
print("---- props cutting into each other, leaning props")
for i, o in enumerate(objs):
    if o["type"] != 0 or o["name"].startswith(SOFT): continue
    R = np.array(o["rot"]).reshape(3, 3)
    T = np.concatenate([meshes[k]["pos"][meshes[k]["tri"]].reshape(-1, 3) for k in submeshes(meshes, pt[o["name"]][1]) if len(meshes[k]["tri"])])
    P.append((i, o, (np.array(o["pos"]) + (T * o["scale"]) @ R).reshape(-1, 3, 3)))
def section(T, z):
    a = T[(T[:, :, 2].min(1) < z) & (T[:, :, 2].max(1) > z)]; L = []
    for t in a:
        p = [t[j] + (t[(j+1) % 3] - t[j]) * (z - t[j][2]) / (t[(j+1) % 3][2] - t[j][2]) for j in range(3) if (t[j][2] - z) * (t[(j+1) % 3][2] - z) < 0]
        if len(p) == 2: L.append(LineString([np.round(p[0][:2], 4), np.round(p[1][:2], 4)]))
    if not L: return None
    pol = list(polygonize(unary_union(L))); return unary_union([q for q in pol]) if pol else None
zs = np.arange(.03, 2.6, .05); small = [p for p in P if np.ptp(p[2].reshape(-1, 3), 0).max() < 2.5]
near = lambda a, b: (a.reshape(-1,3).min(0) < b.reshape(-1,3).max(0) + .02).all() and (b.reshape(-1,3).min(0) < a.reshape(-1,3).max(0) + .02).all()
sec = {}
def S_(p, k):
    if (p[0], k) not in sec: sec[p[0], k] = section(p[2], zs[k])
    return sec[p[0], k]
nm = lambda p: f"{p[1]['name'][4:]} ({p[1]['pos'][0]-OX:.2f},{p[1]['pos'][1]-OY:.2f})"
for a in small:
    for b in P:
        if b[0] == a[0] or (b in small and b[0] < a[0]) or not near(a[2], b[2]): continue
        best = (0, 0, 0); dm = 9
        for k, z in enumerate(zs):
            x, y = S_(a, k), S_(b, k)
            if x is None or y is None: continue
            dm = min(dm, x.distance(y)); q = x.intersection(y)
            if q.area > best[0]:
                r = q.minimum_rotated_rectangle; c = list(r.exterior.coords) if r.geom_type == "Polygon" else [(0,0)]*3
                best = (q.area, min(math.dist(c[0], c[1]), math.dist(c[1], c[2])), z)
        if best[0] > 1e-5: print(f"  CUTS {nm(a)} into {nm(b)}: {best[1]*100:.0f} cm deep at height {best[2]:.2f}")
        elif dm < .1: print(f"  near {nm(a)} - {nm(b)}: gap {dm*100:.0f} cm")
for i, o, T in P:
    z = np.array(o["rot"][6:9])
    if .02 < math.hypot(z[0], z[1]) < .7: print(f"  LEANS {o['name'][4:]} ({o['pos'][0]-OX:.2f},{o['pos'][1]-OY:.2f}): {math.degrees(math.acos(z[2])):.0f} deg, top towards x{z[0]:+.2f} y{z[1]:+.2f}, facing(-y axis) {np.round(-np.array(o['rot'][3:6]),2)}")
