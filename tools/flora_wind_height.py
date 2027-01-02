#!/usr/bin/env python3
"""Store the height above the ground in the vertex alpha of all plant meshes, for the wind shader.

    python tools/flora_wind_height.py            # which files are not up to date (exit code 1)
    python tools/flora_wind_height.py --write    # update them, in the export folder
    python tools/sync_assets.py pull             # then copy them into the repository

The engine merges all plants of a scene into big meshes in world coordinates, so the shader cannot
see where a plant stands: the z of a vertex is the height of the terrain plus the height in the plant.
Without this data a tree on a 150 m hill would sway like a 150 m tree.  Run it after adding or
changing a plant mesh; a mesh without the data stands still.

Encoding (GetPlantHeight in mb_src.fx): height = 50 m * ((255 - alpha) / 64)^2, so 255 is the ground
and 191 is 50 m.  Alpha never gets lower, because the fallback shaders still draw with it.  Only the
alpha bytes change; everything else in the .brf stays byte for byte.
"""
import argparse
import glob
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(HERE, "scene_gen"), os.path.join(HERE, "map_icons"),
                os.path.join(REPO, ".claude", "skills", "warband-brf", "scripts")]
import brf_tool  # noqa: E402
import brfmesh  # noqa: E402
import flora  # noqa: E402
import paths  # noqa: E402

WIND_SHADERS = {"flora_shader_season", "flora_shader_season_grass", "grass_shader",
                "grass_no_shadow_shader", "dot3_alpha_biased_bark_movement"}
STEPS, TOP = 64, 50.0


def encode(z):
    """Vertex alpha for a height above the mesh origin in metres."""
    return 255 - min(STEPS, int(round(STEPS * (max(z, 0.0) / TOP) ** 0.5)))


def decode(alpha):
    return TOP * ((255 - alpha) / STEPS) ** 2


def wind_materials(resource):
    out = set()
    for path in glob.glob(os.path.join(resource, "*material*.brf")):
        for _, _, m in brf_tool.items(brf_tool.read_brf(path), "material"):
            if m["shader"] in WIND_SHADERS:
                out.add(m["name"])
    return out


def bake(data, names, materials):
    """(new bytes, meshes, changed vertices) of a .brf that starts with its mesh chunk."""
    out, r = bytearray(data), brfmesh.R(data)
    meshes = changed = 0
    while True:
        tag = r.tag()
        if tag == "rfver ":
            r.raw(4)
            continue
        if tag != "mesh":
            return bytes(out), meshes, changed
        for _ in range(r.u32()):
            m = brfmesh.read_mesh(r)
            if m["name"].split(".")[0] not in names or m["material"] not in materials:
                continue
            size = brfmesh.vsize(m["flags"])
            start = r.p - 12 * len(m["tris"]) - 4 - size * len(m["verts"])
            meshes += 1
            for i, (pos, _) in enumerate(m["verts"]):
                at = start + i * size               # u32 position index, then the ARGB colour
                if struct.unpack_from("<I", data, at)[0] != pos:
                    raise ValueError(f"{m['name']}: vertex records are not where they should be")
                alpha = encode(m["pos"][pos][2])
                changed += out[at + 7] != alpha
                out[at + 7] = alpha


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--module", help="module folder (default: the current branch's export folder)")
    ap.add_argument("--write", action="store_true", help="write the changed files")
    a = ap.parse_args()
    module = a.module or paths.export_dir()
    if not module:
        ap.error("no export folder found, use --module")
    resource = os.path.join(module, "Resource")
    kinds = flora.read_kinds(os.path.join(module, "Data", "flora_kinds.txt"))
    names = {v for k in kinds for v in k["variants"]}
    materials = wind_materials(resource)
    stale = 0
    for path in sorted(glob.glob(os.path.join(resource, "flora_*.brf"))):
        with open(path, "rb") as fh:
            data = fh.read()
        new, meshes, changed = bake(data, names, materials)
        if not changed:
            continue
        stale += 1
        if a.write:
            with open(path, "wb") as fh:
                fh.write(new)
        print(f"{os.path.basename(path)}: {changed} vertices in {meshes} meshes "
              f"{'written' if a.write else 'not up to date'}")
    if not stale:
        print("all plant meshes have their height")
    return 1 if stale and not a.write else 0


if __name__ == "__main__":
    sys.exit(main())
