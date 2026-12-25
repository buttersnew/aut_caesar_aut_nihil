"""Counts how much of the shawl and sash of the tunics (arab_tunic.py, arab_noble.py, palmyrene_tunic.py) the tunic covers, frame by frame through whole animations.

    python shawl_test.py <skeletons.brf> <CommonRes folder of the game> [levels of detail, e.g. 012] [mesh,...]

    python shawl_test.py --poses <skeletons.brf> <CommonRes>      writes source/tunic_poses.npz, the frames settle() fits the cloth to

Prints the mean and the worst frame of every animation in percent of the visible side of the loose cloth.
"""
import sys

import numpy as np

import arab_noble as N
import arab_tunic as T
import palmyrene_tunic as Y
import skin as S

CLIPS = [("ani_stand", "stand_man", 1), ("ani_run_p", "run_man_forward", 1), ("ani_man_walk", "man_walk", 2), ("ani_run_p", "run_backward", 1),
         ("ani_run_sideways", "run_man_left", 1), ("ani_run_sideways", "run_man_right", 1), ("ani_stand_onhorse", "stand_onhorse", 60), ("ani_strikes", "strikes", 20)]
MIX = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4]]) / np.array([[3], [6], [6], [6]])


def job(a):
    skeletons, common, name, lod = a
    skel = S.skeleton(skeletons); rest = S.rest_pose(skel); files = {}
    from_ = N if "noble" in name else Y if "palmyrene" in name else T
    parts, w, loose = from_.pieces(lod, **from_.looks(name))
    # without trousers: a bent calf swings out behind the hem
    tunic = T.no_arms(S.join(parts[:3] + [w])); cloth = S.join(loose)
    q = cloth.pos[cloth.tris]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); c = q.mean(1)
    cloth = cloth.keep((n[:, :2] * (c[:, :2] - [0, -.02])).sum(1) + (n[:, 2] * (c[:, 2] > 1.45)) > 0)
    out = []
    for f, clip, step in CLIPS:
        if f not in files:
            files[f] = S.animations(f"{common}/{f}.brf")
        rot = files[f][clip][0]; r = []
        frames = range(0, max(len(x) for x in rot), step)
        for k in frames:
            G = S.pose(skel, [S.quat(x[min(k, len(x) - 1)][1]) for x in rot])
            a, b = S.deform(cloth, rest, G), S.deform(tunic, rest, G)
            p = a.pos[a.tris]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); area = np.linalg.norm(n, axis=1); n = S.unit(n)
            near = b.keep(b.pos[b.tris].min(1)[:, 2] < p[..., 2].max())
            hit = np.isfinite(S.rays(np.einsum("sv,tvx->stx", MIX, p).reshape(-1, 3), np.tile(n, (4, 1)), near, far=.06))
            r.append(100 * (hit * np.tile(area, 4)).sum() / area.sum() / 4)
        out.append(f"{clip} {np.mean(r):.1f}/{max(r):.1f}@{frames[int(np.argmax(r))]}")
    return f"{name}{('', '.lod1', '.lod2')[lod]} | mean/worst@frame: " + ", ".join(out)


def poses(skeletons, common):
    skel = S.skeleton(skeletons); out = []
    for f, clip, step in CLIPS:
        rot = S.animations(f"{common}/{f}.brf")[clip][0]; long = max(len(x) for x in rot)
        out += [S.pose(skel, [S.quat(x[min(k, len(x) - 1)][1]) for x in rot]) for k in range(0, long, {"run_man_forward": 3, "run_man_left": 3, "run_man_right": 3, "strikes": 80}.get(clip, 200 if long > 60 else 8))]
    np.savez_compressed("source/tunic_poses.npz", rest=np.array(S.rest_pose(skel)), poses=np.array(out)); print(len(out), "poses")


if __name__ == "__main__":
    if sys.argv[1] == "--poses":
        sys.exit(poses(*sys.argv[2:4]))
    from concurrent.futures import ProcessPoolExecutor
    lods = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "0")]
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(job, [(*sys.argv[1:3], n, l) for l in lods for n in (sys.argv[4].split(",") if len(sys.argv) > 4 else ("arabian_cloth_1", "arabian_cloth_2", *N.ARMOURS, *Y.ARMOURS))]):
            print(line)
