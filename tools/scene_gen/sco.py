"""Build .sco scene files and the module_scenes.py record for generated scenes.

A scene file is a header, the mission objects, and a tail of two blocks:

    [uint32 ai_size][AI mesh: vertex, edge, face counts and data]
    [uint32 0xFF4AD1A6][uint32 size][uint32 13][uint32 w][uint32 h][13 layers]

`write_scene` writes an empty AI mesh (navmesh.py fills it right after) and the ground paint block.
`make_code` builds the terrain code the engine generates the terrain from.
"""
import math
import struct

import paths  # noqa: F401  (tools/aimesh on the path)
from sco_replace import MAGIC as SCO_MAGIC
from sco_replace import write_sco

GARBAGE = 0x0317F2C0          # the editor's version constant for Warband scenes (see mab_sco_file.bt)

# region types of the terrain code.  ACAN reuses the "snow" region (and its ground and flora) for
# the Mediterranean; the forest variants grow more trees and use forest ground.
REGION = {"plain": 3, "steppe": 2, "mediterranean": 4, "desert": 5}
FOREST_REGION = {"plain": 11, "steppe": 10, "mediterranean": 12, "desert": 13}


def make_code(size_x, size_y, detail_idx, region=3, hill=0, ruggedness=0, valley=0,
              river=0, deep_water=0, vegetation=0, disable_grass=False,
              seeds=(0x1234, 0x2345, 0x3456)):
    """Terrain code: sizes in metres, detail_idx 0..3 -> 2, 3, 4, 5 m faces.

    Procedural hills, ruggedness and valley noise are switched off; the imported DEM lives in the
    ground_elevation layer instead.  Field layout as in the W.R.E.C.K. compiler
    (unparse_terrain_aggregate): vegetation is bits 21..27 of k4, disable_grass bit 2 of k5.
    """
    if not 0 <= detail_idx <= 3:
        raise ValueError("detail_idx must be 0..3 (2, 3, 4 or 5 m faces)")
    size_x, size_y = int(size_x), int(size_y)
    d = detail_idx + 2
    for s in (size_x, size_y):
        if not (40 * d <= s <= min(1023, 250 * d)):
            raise ValueError(f"size {s} m does not fit {d} m faces: it must give 40..250 faces "
                             f"and stay within 1023 m")
    k0 = seeds[0] & 0x7FFFFFFF
    k1 = (seeds[1] & 0x7FFFFFFF) | ((deep_water & 1) << 31)
    k2 = seeds[2] & 0x7FFFFFFF
    k3 = size_x | (size_y << 10) | ((river & 1) << 31)
    k4 = (((region & 0xF) << 28) | ((int(vegetation) & 0x7F) << 21) | ((ruggedness & 0x7F) << 14)
          | ((hill & 0x7F) << 7) | (valley & 0x7F))
    k5 = (detail_idx & 3) | (4 if disable_grass else 0)
    return "0x" + "".join(f"{k:08x}" for k in (k5, k4, k3, k2, k1, k0))


def yaw(angle):
    """Rotation matrix for a turn about z, in the .sco's row-major layout."""
    c, s = math.cos(angle), math.sin(angle)
    return [c, s, 0.0, -s, c, 0.0, 0.0, 0.0, 1.0]


def flora(kind_index, name, variant, pos, angle, scale):
    """A flora object (type 4): the kind is the object's sub-type, the variant its first word.

    The name is informational; the game reads the kind index and does not use it.
    """
    return {"head": struct.pack("<III", 4, int(kind_index), GARBAGE), "rot": yaw(angle),
            "pos": [float(v) for v in pos], "name": name,
            "mid": struct.pack("<II", int(variant), 0),
            "scale": [float(scale)] * 3, "type": 4}


def entry_point(number, pos, angle=0.0):
    """An entry point object (type 1), looking north (+y) turned left by `angle` radians."""
    return {"head": struct.pack("<III", 1, 0, GARBAGE), "rot": yaw(angle),
            "pos": [float(v) for v in pos], "name": "", "mid": struct.pack("<II", int(number), 0),
            "scale": [1.0] * 3, "type": 1}


def write_scene(path, objs, paint_bytes):
    """Write a .sco with an empty AI mesh and the given ground paint block."""
    ai_body = struct.pack("<III", 0, 0, 0)                 # no vertices, edges or faces
    tail = struct.pack("<I", len(ai_body)) + ai_body + paint_bytes
    start = struct.pack("<II", SCO_MAGIC, 4)
    data = write_sco(start, objs, tail)
    with open(path, "wb") as fh:
        fh.write(data)
    return data


def scene_tuple(name, size_x, size_y, water_level, code, outer=None,
                flags="sf_generate|sf_auto_entry_points"):
    """The line to paste into module_system/module_scenes.py."""
    if water_level is None:
        level = "-100"
    else:
        level = f"{water_level:g}"
    line = (f'("{name}", {flags}, "none", "none", (0, 0), ({int(size_x)}, {int(size_y)}), '
            f'{level}, "{code}", [], []')
    if outer:
        line += f', "{outer}"'
    return line + "),"
