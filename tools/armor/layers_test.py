"""Counts how much of the lappets under a cuirass is covered by the straps, and of the straps by the tunic, in many animations.

    python layers_test.py <armour.brf> <mesh name,...> <skeletons.brf> <CommonRes folder of the game>
"""
import sys

import numpy as np

import pteruges as K
import skin as S

CLIPS = [("ani_stand", "stand_man", (0,)), ("ani_run_p", "run_man_forward", range(0, 25, 4)), ("ani_man_walk", "man_walk", range(0, 33, 6)),
         ("ani_run_p", "run_backward", range(0, 22, 6)), ("ani_run_sideways", "run_man_left", range(0, 25, 8)),
         ("ani_stand_onhorse", "stand_onhorse", (0, 200)), ("ani_strikes", "strikes", range(0, 250, 50)), ("ani_crouch_down", "crouch_down", (20, 40, 60))]


def main(brf, names, skeletons, common):
    skel = S.skeleton(skeletons); rest, files = S.rest_pose(skel), {}
    all_ = S.brfany.read_meshes(brf)
    for name in names.split(","):
        ms = [m for m in all_ if m["name"] == name or (m["name"].startswith(name + ".") and m["name"][len(name) + 1:].isdigit())]
        straps = next(S.Skin.from_brf(m) for m in ms if m["material"].startswith("pteruges"))
        cloth = next(S.Skin.from_brf(m) for m in ms if "tunic" in m["material"] or "cloth" in m["material"])
        y = (1 - straps.uv[straps.tris][..., 1].mean(1)) * 1024
        q = straps.pos[straps.tris]
        front = (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * q.mean(1))[:, :2].sum(1) > 0       # back sides always face the tunic
        low = (q[..., 2].max(1) < 1.07) & front
        x = straps.uv[straps.tris][..., 0].mean(1) * 1024
        lap = low & (y > min(K.LAP_Y)) & (y < max(K.LAP_Y) + K.LAP_H) & (x < 960)
        L, T = straps.keep(lap), straps.keep(low & (y < K.END + 5) & (x < 960))
        C = cloth.keep((cloth.pos[cloth.tris][..., 2].max(1) < 1.12))
        out = []
        for f, clip, ks in CLIPS:
            if f not in files:
                files[f] = S.animations(f"{common}/{f}.brf")
            rot = files[f][clip][0]; r = []
            for k in ks:
                G = S.pose(skel, [S.quat(q[min(k, len(q) - 1)][1]) for q in rot])
                l, t, c = (S.deform(q, rest, G) for q in (L, T, C))

                def covered(a, by):
                    p = a.pos[a.tris]; n = S.unit(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])); area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
                    o = np.concatenate([p.mean(1), (p * np.array([.6, .2, .2])[:, None]).sum(1), (p * np.array([.2, .6, .2])[:, None]).sum(1), (p * np.array([.2, .2, .6])[:, None]).sum(1)])
                    h = np.isfinite(S.rays(o, np.tile(n, (4, 1)), by, far=.05))
                    return 100 * (h * np.tile(area, 4)).sum() / area.sum() / 4
                r.append((covered(l, t), covered(t, c)))
            out.append(f"{clip} {np.mean(r, 0)[0]:.0f}/{np.mean(r, 0)[1]:.1f}")
        print(name, "| lappets under straps % / straps under tunic %:", ", ".join(out))


if __name__ == "__main__":
    main(*sys.argv[1:5])
