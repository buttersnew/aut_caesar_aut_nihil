"""Build a scene script (def build(flat) -> Exterior) into a .sco with AI mesh.

    python tools/exteriors/build_scene.py <script.py> <scene id> <out.sco> [--png ai.png] [--no-ai]

The scene is built twice: a flat variant (level date fields, blocks, even AI floors) for the AI mesh, then the real one,
which gets the finished mesh. The scene id is looked up in the module's scenes.txt, so its entry must be compiled once.
Nothing is written outside <out.sco>; exit code 1 when the checks of the AI mesh fail. --no-ai: quick look without mesh."""
import argparse
import collections
import importlib.util
import math
import os
import struct
import sys
import tempfile

import numpy as np

import exterior
from common import M

import aimesh_common
import sco_aivec

BOX = (0, "barrier_20m", "bo_barrier_20m")


def load(path):
    spec = importlib.util.spec_from_file_location("scene_script", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def bend_ladders(mesh, faces, objs):
    """The builder leads a ladder face straight from the ground to the walk, through the parapet. Bend it over the top of
    the ladder, as in the hand-made meshes: up along the ladder, then down to the walk."""
    for o in objs:
        if o["type"] != 0 or not o["name"].startswith("spr_siege_ladder"):
            continue
        length = float(o["name"].rsplit("_", 1)[1][:-1]) * o["scale"][2]
        foot, up = np.array(o["pos"]), np.array(o["rot"][6:9])
        top = foot + (length - .2) * up
        way = up[:2] / np.linalg.norm(up[:2])
        for k in faces:
            f = list(mesh.faces[k])
            p = np.array([mesh.verts[i] for i in f])
            if len(f) != 4 or math.dist(p.mean(0)[:2], (foot[:2] + top[:2]) / 2) > 2.5:
                continue
            i = next(i for i in range(4) if max(p[i][2], p[i - 3][2]) < min(p[i - 2][2], p[i - 1][2]))   # i, i+1 on the ground
            a, b, c, d = (f[(i + n) % 4] for n in range(4))
            new = []
            for low, high in ((a, d), (b, c)):
                low, high = np.array(mesh.verts[low]), np.array(mesh.verts[high])
                t = ((top - low)[:2] @ way) / ((high - low)[:2] @ way)
                if .5 < t < .98:
                    new.append(len(mesh.verts))
                    mesh.verts.append(np.array([*(low + t * (high - low))[:2], top[2]]))
            if len(new) == 2:
                mesh.faces[k] = [a, b, new[1], new[0]]
                mesh.faces.append([new[0], new[1], c, d])


TOWERS = {"spr_castle_i_tower_a": 15.9, "spr_castle_i_gate_house": 14.6}     # height of the upper floor


def tower_stairs(mesh, objs):
    """The inner stairs of the castle_i towers are too steep for the builder (about 60 degrees), so the upper floor stays
    empty. Add both, as in the hand-made meshes: one face from the lower floor up the stair, five round the hole."""
    errors = []
    for o in objs:
        if o["type"] != 0 or o["name"] not in TOWERS:
            continue
        axes, z = np.array(o["rot"]).reshape(3, 3), TOWERS[o["name"]] + aimesh_common.OFFSET
        local = (np.array(mesh.verts) - o["pos"]) @ axes.T / np.array(o["scale"])
        foot = [k for k, n in mesh.edge_use().items() if n == 1 and all(
            -2.6 < local[i][0] < -1.5 and -2.1 < local[i][1] < .1 and 9 < local[i][2] < 10 for i in k)]
        foot = max(foot, key=lambda k: max(local[i][0] for i in k), default=None)
        if foot is None:                           # the builder can drop the tiny faces beside the stair: put them back
            a = min(range(len(local)), key=lambda i: math.dist(local[i], (-1.86, -.15, 9.45)))
            out = [k for k, n in mesh.edge_use().items() if n == 1 and a in k and min(local[i][0] for i in k) < -2.4]
            if math.dist(local[a][:2], (-1.86, -.15)) < .2 and len(out) == 1:
                w = sum(out[0]) - a                # the border runs from the doorway at w straight to a: split it at the wall
                t = (-2.3 - local[a][0]) / (local[w][0] - local[a][0])
                q, b = len(mesh.verts), len(mesh.verts) + 1
                new = [local[a] + t * (local[w] - local[a]), (-1.85, -1.75, local[a][2])]
                mesh.verts += list(aimesh_common.world(o, new))
                k = next(k for k, f in enumerate(mesh.faces) if a in f and w in f)
                f = list(mesh.faces[k])
                n = next(n for n in range(len(f)) if {f[n - 1], f[n]} == {a, w})
                mesh.faces[k] = f[:n] + [q] + f[n:]
                if len(mesh.faces[k]) > 4:         # five corners are too many
                    f = mesh.faces[k][n:] + mesh.faces[k][:n]
                    mesh.faces[k] = f[:4]
                    mesh.faces.append([f[0], f[3], f[4]])
                mesh.faces.append([q, b, a])
                local, foot = np.concatenate([local, new]), (a, b)
        if foot is None or abs(local[foot[0]][1] - local[foot[1]][1]) < 1:
            errors.append(f"no edge at the foot of the stair in {o['name']} at {o['pos'][0]:.1f}, {o['pos'][1]:.1f}")
            continue
        b, a = sorted(foot, key=lambda i: local[i][1])
        mesh.verts[b] = aimesh_common.world(o, [(-1.85, local[b][1], local[b][2])])[0]
        n = len(mesh.verts)
        mesh.verts += list(aimesh_common.world(o, [(u, v, z) for u, v in (
            (1.55, -.45), (1.55, -1.8), (2.3, -1.8), (2.3, -.3), (2.3, 2.9), (-2.3, 2.9), (-2.3, -.3), (-2.3, -1.8),
            (-.6, -1.8), (-.6, -.3))]))
        mesh.faces += [[b, n + 1, n, a]] + [[n + i for i in f] for f in (
            (1, 2, 3, 0), (0, 3, 4), (9, 0, 4, 5), (6, 9, 5), (7, 8, 9, 6))]
    return errors


def ai_mesh(sco, scene, png=None):
    """The AI mesh of a flat scene: (bytes of the block, errors)."""
    table = aimesh_common.prop_table
    aimesh_common.prop_table = lambda module: {**table(module), "spr_" + exterior.AI_FLOOR: BOX}
    try:
        info = dict(aimesh_common.scene_info(M, scene), sco=sco)
        report = sco_aivec.build(M, info, collections.defaultdict(list))
    finally:
        aimesh_common.prop_table = table
    mesh = report["mesh"]
    bend_ladders(mesh, report["ladder_faces"], exterior.objects(sco)[1])
    report["errors"] += tower_stairs(mesh, exterior.objects(sco)[1])
    if png:
        sco_aivec.G.draw(png, mesh.verts, mesh.faces, highlight=report["ladder_faces"], marks=report["marks"])
    print(f"AI mesh: {len(mesh.faces)} faces, {len(mesh.edge_use())} edges (the editor shows {aimesh_common.EDITOR_EDGES})")
    with open(sco, "rb") as f:
        data = aimesh_common.with_ai_mesh(f.read(), mesh.verts, mesh.faces)
    tail = exterior.read_sco(data)[2]
    return tail[:struct.unpack_from("<I", tail)[0] + 4], report["errors"]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("script")
    p.add_argument("scene")
    p.add_argument("out")
    p.add_argument("--png")
    p.add_argument("--no-ai", action="store_true")
    a = p.parse_args()
    script, block, errors = load(a.script), None, []
    if not a.no_ai:
        with tempfile.TemporaryDirectory() as tmp:
            flat = os.path.join(tmp, "flat.sco")
            script.build(True).write(flat)
            block, errors = ai_mesh(flat, a.scene, a.png)
    script.build(False).write(a.out)
    if block:
        with open(a.out, "rb") as f:
            data = f.read()
        tail = exterior.read_sco(data)[2]
        with open(a.out, "wb") as f:
            f.write(data[:len(data) - len(tail)] + block + tail[struct.unpack_from("<I", tail)[0] + 4:])
        print("AI mesh checks:", "OK" if not errors else "FAILED\n   " + "\n   ".join(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
