"""Build an interior scene from props. A scene is a small script that uses Scene (example: nabatean_hall.py).

All coordinates are relative to the room origin, which lies away from the scene mesh at (0, 0). x is east, y north,
z up, the floor is z = 0; yaw is counter-clockwise in degrees. Entry points look along their +y axis: yaw 0 looks
north, 180 south, 90 west, -90 east."""
import math

from common import *  # noqa: F403

STATE = bytes.fromhex("33fdffff04000000")                    # header of a .sco without other data
NO_AI = bytes.fromhex("0c000000") + bytes(12)                # empty AI mesh and no ground paint: enough indoors


def rotation(yaw=0, pitch=0, roll=0):
    """Rows = local axes in the world; roll about y, then pitch about x, then yaw about z.
    The third row says where the top of a tilted prop points."""
    y, p, r = map(math.radians, (yaw, pitch, roll))
    rz = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
    rx = np.array([[1, 0, 0], [0, math.cos(p), -math.sin(p)], [0, math.sin(p), math.cos(p)]])
    ry = np.array([[math.cos(r), 0, math.sin(r)], [0, 1, 0], [-math.sin(r), 0, math.cos(r)]])
    return (rz @ rx @ ry).T.ravel().tolist()


class Scene:
    def __init__(self, origin=(-30.0, 0.0)):
        self.ox, self.oy = origin
        self.objs, self.shadows = [], 0
        self.meshes, _ = cache()
        self.props = props()
        self.index = {n: i for i, n in enumerate(self.props)}

    def add(self, typ, name, x, y, z, yaw=0, s=1, entry=0, menu=0, pitch=0, roll=0, rot=None):
        s = list(s) if isinstance(s, (tuple, list)) else [s] * 3
        if typ == 0 and name not in self.props:
            raise SystemExit(f"unknown prop {name}")
        self.objs.append(dict(type=typ, head=struct.pack("<IiI", typ, self.index[name] if typ == 0 else 0, 0),
                              rot=[float(v) for v in rot] if rot else rotation(yaw, pitch, roll),
                              pos=[self.ox + x, self.oy + y, z], name=name, mid=struct.pack("<II", entry, menu), scale=s))

    def prop(self, name, x, y, z, **k):
        """Prop with its own origin at the point."""
        self.add(0, "spr_" + name, x, y, z, **k)

    def box(self, name):
        return bbox(self.meshes, self.props["spr_" + name][1])

    def stand(self, name, x, y, z=0, yaw=0, s=1, **k):
        """Prop standing with its lowest point at height z."""
        sz = s[2] if isinstance(s, (tuple, list)) else s
        self.prop(name, x, y, z - float(self.box(name)[0][2]) * sz, yaw=yaw, s=s, **k)

    def face(self, name, side, dist, off, z, slide=0, s=1):
        """House or wall prop whose -y side looks into the room and lies dist from the middle on side n, s, w or e.
        off = distance of that face from the prop's origin (find_props.py planes); slide moves it along the wall."""
        d = dist + off * s
        x, y, yaw = {"n": (slide, d, 0), "s": (-slide, -d, 180), "w": (-d, slide, 90), "e": (d, -slide, -90)}[side]
        self.prop(name, x, y, z, yaw=yaw, s=s)

    def shadow(self, kind, x, y, sx, sy):
        """Painted shadow (kind circle or square): point lights cast none. Heights differ a little against flicker."""
        self.shadows += 1
        self.prop(f"shadow_{kind}_2", x, y, 0.012 + 0.003 * (self.shadows % 6), s=(sx, sy, 1))

    def entry(self, n, x, y, yaw=180):
        self.add(1, "", x, y, 0.05, yaw=yaw, entry=n)

    def look(self, n, x, y, tx, ty):
        """Entry point that looks towards (tx, ty)."""
        self.entry(n, x, y, math.degrees(math.atan2(x - tx, ty - y)))

    def talk(self, *group):
        """Entry points (n, x, y) that look at each other as if talking."""
        cx, cy = (sum(g[i] for g in group) / len(group) for i in (1, 2))
        for n, x, y in group:
            self.look(n, x, y, cx, cy)

    def passage(self, x, y, z, entry, menu, yaw=0, s=1.5):
        self.add(5, "", x, y, z, yaw=yaw, s=s, entry=entry, menu=menu)

    def write(self, path):
        data = write_sco(STATE, self.objs, NO_AI)
        assert len(read_sco(data)[1]) == len(self.objs)
        with open(path, "wb") as f:
            f.write(data)
        print("written", path, len(self.objs), "objects")
