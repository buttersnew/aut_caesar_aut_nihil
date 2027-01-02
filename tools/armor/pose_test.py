"""Shows how a skinned armour moves in animations of the game: writes posed copies of its meshes into a BRF for a preview.

    python pose_test.py <armour.brf> <mesh name> <skeletons.brf> <CommonRes folder of the game> <out.brf>

Every pose becomes <name>_p<k>.
"""
import sys

import numpy as np

import skin as S

POSES = [("ani_stand", "stand_man", 0), ("ani_run_p", "run_man_forward", 3), ("ani_run_p", "run_man_forward", 9), ("ani_run_p", "run_man_forward", 15),
         ("ani_man_walk", "man_walk", 8), ("ani_stand_onhorse", "stand_onhorse", 0), ("ani_strikes", "strikes", 120), ("ani_crouch_down", "crouch_down", 60)]


def frames(skel, common):
    rest, files, out = S.rest_pose(skel), {}, []
    for f, name, k in POSES:
        if f not in files:
            files[f] = S.animations(f"{common}/{f}.brf")
        rot, _ = files[f][name]
        out.append((name, k, S.pose(skel, [S.quat(r[min(k, len(r) - 1)][1]) for r in rot])))
    return rest, out


def main(brf, name, skeletons, common, out):
    skel = S.skeleton(skeletons)
    rest, poses = frames(skel, common)
    src = [m for m in S.brfany.read_meshes(brf) if m["name"] == name or (m["name"].startswith(name + ".") and m["name"][len(name) + 1:].isdigit())]
    ms = []
    for k, (anim, frame, G) in enumerate(poses):
        for m in src:
            p = S.deform(S.Skin.from_brf(m), rest, G)
            p.w[:] = 0; p.w[:, 0] = 1
            ms.append(p.to_brf(name + f"_p{k}" + m["name"][len(name):], m["material"]))
        print(f"_p{k}: {anim} frame {frame}")
    open(out, "wb").write(S.brfmesh.write_brf([("rfver ", b"\1\0\0\0"), ("mesh", ms), ("end", b"")]))


if __name__ == "__main__":
    main(*sys.argv[1:6])
