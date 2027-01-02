"""Shared by the interior scene tools: module paths, meshes and materials of all loaded BRF files (cached),
prop and item tables. Paths come from module_system/compile_config.ini (export folder of the branch)."""
import collections
import os
import pickle
import re
import struct
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(REPO, "tools"), os.path.join(REPO, "tools", "aimesh")]
import sync_assets  # noqa: E402
from sco_replace import backup, read_sco, write_sco  # noqa: E402,F401  (also puts brfany and brf_tool on the path)
import brf_tool  # noqa: E402
import brfany  # noqa: E402
from aimesh_common import prop_table  # noqa: E402
from sco_aimesh import body_polys  # noqa: E402,F401

M = os.path.normpath(os.environ.get("ACAN_MODULE") or sync_assets.export_dir())  # module (export) folder
G = os.path.dirname(os.path.dirname(M))                                          # game folder with CommonRes
TMP = os.path.join(tempfile.gettempdir(), "acan_interiors")
os.makedirs(TMP, exist_ok=True)


def scene_path(name):
    """A .sco path, or a scene id without scn_ in the module."""
    return name if name.endswith(".sco") else os.path.join(M, "SceneObj", f"scn_{name}.sco")


def load_order():
    out = []
    for line in open(os.path.join(M, "module.ini"), encoding="latin-1"):
        m = re.match(r"\s*load_(mod_)?resource\s*=\s*(\S+)", line)
        if m:
            f = os.path.join(M, "Resource") if m[1] else os.path.join(G, "CommonRes")
            f = os.path.join(f, m[2] + ".brf")
            if os.path.exists(f):
                out.append(f)
    return out


def _uv(verts):
    """Texture coordinates: the last pair of a vertex; many plants have zeros there and use the pair before."""
    a = np.array([struct.unpack_from("<4f", x[1], len(x[1]) - 16) for x in verts], np.float32)
    return a[:, 2:] if a[:, 2:].any() else a[:, :2]


def cache():
    """(meshes, materials) of all loaded BRF files; read again when one of them changed (about 15 s)."""
    p = os.path.join(TMP, "meshes.pkl")
    key = ["uv 2"] + [(f, os.path.getmtime(f), os.path.getsize(f)) for f in load_order()]
    if os.path.exists(p):
        with open(p, "rb") as fh:
            old, meshes, mats = pickle.load(fh)
        if old == key:
            return meshes, mats
    meshes, mats = {}, {}
    for f, _, _ in key[1:]:
        try:
            for m in brfany.read_meshes(f):
                if m["name"] in meshes or ".lod" in m["name"] or not m["verts"]:
                    continue
                v = m["verts"]
                meshes[m["name"]] = dict(
                    brf=os.path.basename(f), mat=m["material"], flags=m["flags"],
                    pos=np.array(m["pos"], np.float32)[[x[0] for x in v]],
                    nor=np.array([struct.unpack_from("<3f", x[1], 4) for x in v], np.float32),
                    col=np.array([struct.unpack_from("<I", x[1], 0)[0] for x in v], np.uint32),
                    uv=_uv(v),
                    tri=np.array(m["tris"], np.int32).reshape(-1, 3))
            for t, d in brf_tool.read_brf(f):
                if t == "material":
                    for x in d:
                        mats.setdefault(x["name"], x)
        except Exception as e:
            print("skip", os.path.basename(f), e)
    with open(p, "wb") as fh:
        pickle.dump((key, meshes, mats), fh)
    return meshes, mats


_subs = {}


def submeshes(meshes, name):
    """Names of a mesh and its parts name.<n>."""
    if not _subs:
        for k in meshes:
            _subs.setdefault(re.sub(r"\.\d+$", "", k), []).append(k)
    return _subs.get(name, [])


def bbox(meshes, name):
    ps = [meshes[k]["pos"] for k in submeshes(meshes, name)]
    if not ps:
        return None
    a = np.concatenate(ps)
    return a.min(0), a.max(0)


def items():
    """{item id: mesh name} (items can stand in scenes too)."""
    res = {}
    for line in open(os.path.join(M, "item_kinds1.txt"), encoding="latin-1"):
        p = line.split()
        if len(p) > 5 and p[0].startswith("itm_"):
            res[p[0]] = p[4] if p[3].isdigit() else p[3]
    return res


def props():
    """{spr_ id: (flags, mesh, body)}, with props of module_scene_props.py that are not compiled yet."""
    pt = prop_table(M)
    src = os.path.join(REPO, "module_system", "module_scene_props.py")
    for m in re.finditer(r'^\("(\w+)",\s*([^,]+),\s*"(\w+)",\s*"(\w+)"', open(src, encoding="utf-8").read(), re.M):
        pt.setdefault("spr_" + m[1], (0, m[3], m[4]))
    return pt


def numbers(o):
    """(entry_no, menu_item_no) of a scene object."""
    return struct.unpack("<II", o["mid"])


def world(o, p):
    """Points in the local coordinates of a scene object -> world coordinates."""
    return np.asarray(o["pos"]) + (np.asarray(p, float) * o["scale"]) @ np.array(o["rot"]).reshape(3, 3)


__all__ = [n for n in dir() if not n.startswith("__")]
