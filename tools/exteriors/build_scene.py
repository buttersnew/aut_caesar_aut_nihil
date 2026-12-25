"""Build a scene script (def build(flat) -> Exterior) into a .sco with AI mesh.

    python tools/exteriors/build_scene.py <script.py> <scene id> <out.sco> [--png ai.png] [--no-ai]

The scene is built twice: a flat variant (level date fields, blocks, even AI floors) for the AI mesh, then the real one,
which gets the finished mesh. The scene id is looked up in the module's scenes.txt, so its entry must be compiled once.
Nothing is written outside <out.sco>; exit code 1 when the checks of the AI mesh fail. --no-ai: quick look without mesh."""
import argparse
import collections
import importlib.util
import os
import struct
import sys
import tempfile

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
