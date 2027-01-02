"""Finds places where one looks through an armour: triangles are only visible from the front, so a camera that sees the back of a
triangle first sees a hole.

    python holes_test.py <armour.brf> <mesh name,...> <skeletons.brf> <CommonRes folder of the game> [out.png]

Prints for every pose the share of the armour's picture that is a hole, from below / from the side / from above, and a close up of the hips from below. The picture shows
the views of the first mesh: grey = visible, red = hole. The neck, the feet and the wrists are left out, body parts close them.
"""
import sys

import numpy as np
from scipy import ndimage as ndi

import skin as S

POSES = [("ani_stand", "stand_man", 0), ("ani_run_p", "run_man_forward", 3), ("ani_run_p", "run_man_forward", 15), ("ani_stand_onhorse", "stand_onhorse", 0),
         ("ani_strikes", "strikes", 120)]
VIEWS = {"below": [(a, -e) for a in range(0, 360, 60) for e in (35, 65)], "side": [(a, 0) for a in range(0, 360, 45)], "above": [(a, 45) for a in range(0, 360, 60)]}
STEP = .010
CLOSE = [(a, -e) for a in range(0, 360, 60) for e in (50, 75)]           # close up from below at the hips: slits between layers


def look(k, yaw, pitch, low=.62, high=1.42, STEP=STEP, size=1.32, mid=.95):
    """Picture along one direction: 0 nothing, 1 visible, 2 hole."""
    a, e = np.radians(yaw), np.radians(pitch)
    d = -np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)])
    right = np.array([np.cos(a), -np.sin(a), 0]); up = np.cross(right, d); up *= np.sign(up[2]) or 1
    n = int(size / STEP); depth = np.full((2, n, n), np.inf)         # nearest front side, nearest back side
    q = np.c_[k.pos @ right, (k.pos - [0, 0, mid]) @ up, k.pos @ d]
    q[:, :2] = (q[:, :2] + size / 2) / STEP - .5
    for (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) in q[k.tris]:
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        a0, a1 = max(int(np.ceil(min(x0, x1, x2))), 0), min(int(max(x0, x1, x2)), n - 1)
        b0, b1 = max(int(np.ceil(min(y0, y1, y2))), 0), min(int(max(y0, y1, y2)), n - 1)
        if abs(area) < 1e-6 or a1 < a0 or b1 < b0:
            continue
        y, x = np.mgrid[b0:b1 + 1, a0:a1 + 1]
        u = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / area; v = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / area
        z = np.where((u >= 0) & (v >= 0) & (u + v <= 1), z0 + u * (z1 - z0) + v * (z2 - z0), np.inf)
        side = int((area > 0) == (np.cross(right, up) @ d > 0))
        w = depth[side, b0:b1 + 1, a0:a1 + 1]; np.minimum(w, z, out=w)
    front, back = depth
    y, x = np.mgrid[0:n, 0:n]
    r = np.where(np.isfinite(front), 1, 0); hole = back < front - .004
    p = ((x + .5) * STEP - size / 2)[..., None] * right + ((y + .5) * STEP - size / 2)[..., None] * up + np.where(hole, back, 0)[..., None] * d
    p = p + (np.array([0, 0, mid]) @ up) * up
    hole &= (p[..., 2] > low) & (p[..., 2] < high) & (np.abs(p[..., 0]) < .30)
    hole = ndi.binary_opening(hole, np.ones((2, 2)))                 # lines of one pixel are the joints between triangles
    return np.where(hole, 2, r)[::-1]


def main(brf, names, skeletons, common, out=None):
    skel = S.skeleton(skeletons); rest, files = S.rest_pose(skel), {}
    for f, _, _ in POSES:
        files.setdefault(f, S.animations(f"{common}/{f}.brf"))
    all_ = S.brfany.read_meshes(brf)
    for i, name in enumerate(names.split(",")):
        k = S.join([S.Skin.from_brf(m) for m in all_ if m["name"] == name or (m["name"].startswith(name + ".") and m["name"][len(name) + 1:].isdigit())])
        line, rows, closeups = [], [], []
        for f, clip, frame in POSES:
            rot = files[f][clip][0]
            q = S.deform(k, rest, S.pose(skel, [S.quat(r[min(frame, len(r) - 1)][1]) for r in rot]))
            pics = {v: [look(q, *c) for c in VIEWS[v]] for v in VIEWS}
            line.append(f"{clip}@{frame} " + "/".join(f"{100 * sum((p == 2).sum() for p in ps) / sum((p > 0).sum() for p in ps):.1f}" for ps in pics.values()))
            near = [look(q, *c, low=.50, high=1.05, STEP=.002, size=.64, mid=.76) for c in CLOSE]
            line[-1] += f" close {100 * sum((p == 2).sum() for p in near) / sum((p > 0).sum() for p in near):.2f}"
            closeups.append(np.hstack(near[:6]))
            rows.append(np.hstack(pics["below"][:6]))
        print(name, "| holes % below/side/above:", ", ".join(line), flush=True)
        if out and i == 0:
            from PIL import Image
            c = np.array([(235, 235, 240), (130, 130, 130), (220, 20, 20)], np.uint8)[np.vstack(rows)]
            Image.fromarray(np.array([(235, 235, 240), (130, 130, 130), (220, 20, 20)], np.uint8)[np.vstack(closeups)]).save(out[:-4] + "_close.png")
            Image.fromarray(c).resize((c.shape[1] * 2, c.shape[0] * 2), 0).save(out)


if __name__ == "__main__":
    main(*sys.argv[1:6])
