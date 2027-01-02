"""Check how the props of an interior scene lie, stand and hang (check_scene.py does not see this).

    python check_placing.py <scene id or .sco> [--origin -30,0]

FLOATS     touches nothing below, beside or above it
PARTLY     less than 60 % of its foot is carried
OFF WALL   hanging carpet, wall shelf, door or wood heap with a gap to the wall behind it
FLICKER    mats or carpets that overlap at the same height
IN COLUMN  a column, post or arch stands through a mat
STRETCHED  table with food scaled differently along its axes
BREAKABLE  prop with sokf_destructible: the player can smash it, so never as a fake door
CONTAINER  prop of type sokf_type_container: an interactive chest or the player's inventory, never decoration

Coordinates are relative to the room origin. Needs numpy and shapely. load() and ray() are also used by furnish.py."""
from shapely.geometry import LineString, Polygon

from common import *  # noqa: F403

SHELL = "wall(?!_shelf)|keep|hut|house|tower|palace_a"                     # what a room is made of
FLAT = r"spr_(mat_[a-z]$|carpet_[def]$|carpet_with)"
HUNG = "lamp_a|hook_a|shield|spear|carpet_[abc]$|torture_tool_b|smoked|door|mp_gate|winery_wall_shelf|chain"
SKIP = "shadow|mp_gate|light|roof_floor|wall_tower|mud_wall|small_wall|keep_a|village_hut"
SOFT = "|pillow|straw|bed|date_fruit|cooking_fire|portcullis|bowl_wood"
AT_WALL = "winery_wall_shelf|sally_door|tavern_door|tutorial_door|wood_heap"
CONTAINER = 5                                                     # sokf_type_container, lowest 4 bits of the flags


def breakable():
    """Props with sokf_destructible, read from module_scene_props.py."""
    with open(os.path.join(REPO, "module_system", "module_scene_props.py"), encoding="utf-8") as f:
        return {"spr_" + n for n in re.findall(r'^\("(\w+)",[^"]*sokf_destructible', f.read(), re.M)}


def points(o, meshes, pt, it):
    """World coordinates of all vertices and triangles of an object."""
    if o["type"] not in (0, 2) or o["name"].startswith("spr_light"):
        return None, None
    ks = submeshes(meshes, pt[o["name"]][1] if o["type"] == 0 else it[o["name"]])
    ws = [((meshes[k]["pos"] * o["scale"]) @ np.array(o["rot"]).reshape(3, 3) + o["pos"], meshes[k]["tri"]) for k in ks]
    return (np.concatenate([w for w, _ in ws]), np.concatenate([w[t] for w, t in ws])) if ws else (None, None)


def load(objs, meshes, pt, it):
    """(triangles, object number of each triangle, vertices of each object); painted shadows carry nothing."""
    T, own, P = [], [], []
    for i, o in enumerate(objs):
        p, t = points(o, meshes, pt, it)
        P.append(p)
        if t is not None and "shadow" not in o["name"]:
            T.append(t)
            own.append(np.full(len(t), i))
    return np.concatenate(T), np.concatenate(own), P


def ray(T, p, d):
    """Distance from p along d to the nearest triangle, 99 without one."""
    a, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    ok = abs(det) > 1e-9
    f = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = p - a
    u = f * (s * h).sum(1)
    q = np.cross(s, e1)
    v = f * (q @ d)
    t = f * (e2 * q).sum(1)
    t = t[ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0)]
    return float(t.min()) if len(t) else 99.


def outline(meshes, pt, o):
    """Rectangle of a flat prop seen from above."""
    a, b = (x * np.array(o["scale"]) for x in bbox(meshes, pt[o["name"]][1]))
    c = np.array([(a[0], a[1], 0), (b[0], a[1], 0), (b[0], b[1], 0), (a[0], b[1], 0)])
    return Polygon((c @ np.array(o["rot"]).reshape(3, 3) + o["pos"])[:, :2])


def wall_gap(o, q, shell, middle):
    """How far the back of a prop is from the wall: of its flat side that looks away from the middle of the room,
    or of the cloth of a hanging carpet (its local +y looks to the wall)."""
    R = np.array(o["rot"]).reshape(3, 3)
    if "carpet" in o["name"]:
        z = q[:, 2]
        cloth = q[z < z.min() + .7 * np.ptp(z)]                    # without the fold at the top
        return max(ray(shell, x - R[1] * .3, R[1]) - .3 for x in cloth[np.linspace(0, len(cloth) - 1, 24).astype(int)])
    d = min(R[0], R[1], key=lambda v: np.ptp(q @ v))               # across the thin side
    d = d if (q.mean(0) - middle)[:2] @ d[:2] > 0 else -d
    s = q @ d
    e = q[s > s.max() - .03]
    e = e[np.linspace(0, len(e) - 1, min(len(e), 12)).astype(int)]
    return float(np.median([ray(shell, x - d, d) - 1 for x in e]))


def main(path, ox, oy):
    meshes, _ = cache()
    pt, it = props(), items()
    with open(scene_path(path), "rb") as f:
        objs = read_sco(f.read())[1]
    T, own, P = load(objs, meshes, pt, it)
    lo, hi = T.min(1), T.max(1)
    found = 0

    def report(kind, o, text):
        nonlocal found
        found += 1
        x, y, z = o["pos"]
        print(f"  {kind} {o['name'][4:]} ({x - ox:.2f},{y - oy:.2f},{z:.2f}): {text}")

    is_shell = np.array([bool(re.search(SHELL, o["name"])) for o in objs])
    shell = T[is_shell[own]]
    hooks = [o["pos"] for o in objs if o["name"] == "spr_hook_a"]
    baskets = [o["pos"] for o in objs if "basket" in o["name"]]
    smash = breakable()
    for i, o in enumerate(objs):
        name = o["name"]
        if o["type"] == 0 and name in smash:
            report("BREAKABLE", o, "the player can destroy it, use a prop without sokf_destructible")
        if o["type"] == 0 and pt[name][0] & 15 == CONTAINER:
            report("CONTAINER", o, "interactive chest or player inventory, use a plain prop (chest_b, chest_c, box_a)")
        if "_meal_" in name and max(o["scale"]) > 1.02 * min(o["scale"]):
            report("STRETCHED", o, f"scale {np.round(o['scale'], 2).tolist()}, its food is stretched too")
        if P[i] is None:
            continue
        q = P[i]
        if re.search(AT_WALL + "|carpet_[abc]$", name) and len(shell):
            g = wall_gap(o, q, shell, np.array([ox, oy, 0]))
            if g > .04:
                report("OFF WALL", o, f"{g * 100:.0f} cm in front of the wall")
        if re.search(SKIP, name):
            continue
        if "smoked" in name and any(flat_dist(h, o["pos"]) < .3 for h in hooks):
            continue
        if o["type"] == 2 and any(flat_dist(b, o["pos"]) < .1 for b in baskets):
            continue                                              # goods in a basket
        a, b = q.min(0) - .5, q.max(0) + .5
        t = T[(own != i) & (lo < b).all(1) & (hi > a).all(1)]

        def gap(d, k=6):
            d = np.array(d, float)
            s = q @ d
            e = q[s > s.max() - .02]
            if len(e) > k:
                e = e[np.linspace(0, len(e) - 1, k).astype(int)]
            return [ray(t, x - d * .1, d) - .1 for x in e] if len(t) else [99]

        down = min(gap((0, 0, -1)))
        if down < .015:
            carried = np.mean([x < .025 for x in gap((0, 0, -1), 20)])
            if carried < .6 and not re.search(HUNG + SOFT, name):
                report("PARTLY", o, f"only {carried * 100:.0f} % of its foot is carried")
            continue
        side = min(min(gap(d)) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)))
        if side > .03:
            report("FLOATS", o, f"{down * 100:.0f} cm above the next thing, {side * 100:.0f} cm beside it")

    flats = [(o, outline(meshes, pt, o)) for o in objs if o["type"] == 0 and re.match(FLAT, o["name"])]
    for i, (o, a) in enumerate(flats):
        for o2, b in flats[:i]:
            if a.intersection(b).area > .01 and abs(o["pos"][2] - o2["pos"][2]) < .015:
                report("FLICKER", o, f"overlaps {o2['name'][4:]} at the same height; lay them side by side or one 3 cm higher")
    columns = [i for i, o in enumerate(objs) if re.search("column|pole|keep|post|pillar", o["name"])]
    for o, a in flats:
        z, a = o["pos"][2] + .05, a.buffer(-.03)
        for i in columns:
            t = T[(own == i) & (lo[:, 2] < z) & (hi[:, 2] > z)]
            cut = [LineString(s) for s in map(lambda x: section(x, z), t) if s is not None]
            if any(a.intersects(s) for s in cut):
                report("IN COLUMN", o, f"{objs[i]['name'][4:]} stands through it")
    print("problems:", found)


def flat_dist(a, b):
    """Distance seen from above."""
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5


def section(t, z):
    """Where a triangle crosses height z."""
    p = []
    for a, b in zip(t, np.roll(t, -1, 0)):
        if (a[2] - z) * (b[2] - z) < 0:
            p.append(tuple((a + (b - a) * (z - a[2]) / (b[2] - a[2]))[:2]))
    return p if len(p) == 2 and p[0] != p[1] else None


if __name__ == "__main__":
    args = sys.argv[1:]
    origin = (-30., 0.)
    if "--origin" in args:
        n = args.index("--origin")
        origin = tuple(map(float, args[n + 1].split(",")))
        del args[n:n + 2]
    if len(args) != 1:
        raise SystemExit(__doc__)
    main(args[0], *origin)
