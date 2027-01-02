"""Build the AI mesh of a generated scene from its terrain code, without compiling the module.

The scene must exist as a .sco (with its ground_elevation layer) before this runs, because the AI
builders replay the game's terrain generator on the code and then apply the saved elevation.  Water
deeper than 1 m and slopes over 45 degrees are left out, which is exactly the minimal AI mesh the
generator wants.

Two builders:
    quadtree  quadmesh.py: big squares on flat ground, small ones where it bends, within a vertex
              budget (the game's AI mesh editor crashes on 27,000 vertices); the default
    vector    tools/aimesh/sco_aivec.py: the 6 m grid of the town and castle scenes; on a
              1 km scene it makes 6,000 to 28,000 vertices
"""
import collections
import os

import paths  # noqa: F401  (tools/aimesh on the path)
import aimesh_common as C
import quadmesh


def build(module, sco_path, code, water_level=None, flags=C.SF_GENERATE, verbose=True,
          method="quadtree", budget=7500, max_cell=32.0):
    """Replace the empty AI mesh block of a .sco with a generated one.

    module      the export folder (scene_props.txt and the BRFs are read from it; vector method)
    water_level the scene's water-level field; None for a dry scene
    Returns the builder's report ('errors', ...) plus the counts 'verts', 'edges' and 'faces';
    nothing is written if errors is not empty, so the caller can decide.
    """
    if method == "vector":
        import sco_aivec
        info = {"id": os.path.splitext(os.path.basename(sco_path))[0], "sco": sco_path,
                "code": code, "flags": int(flags) | C.SF_GENERATE, "body": None,
                "water": float(water_level) if water_level is not None else -1e9}
        report = sco_aivec.build(module, info, collections.defaultdict(list))
        mesh = report["mesh"]
        verts, faces = mesh.verts, mesh.faces
    else:
        report = quadmesh.build(module, sco_path, code, water_level=water_level, max_cell=max_cell,
                                budget=budget, verbose=verbose)
        verts, faces = report["verts"], report["faces"]
    edges, out = C.ai_edges(faces, links=True)
    report.update(verts=len(verts), edges=len(edges), faces=len(out))
    if report["errors"]:
        if verbose:
            print("AI mesh not written, the builder reported:")
            for e in report["errors"]:
                print("   " + e)
        return report
    with open(sco_path, "rb") as fh:
        data = C.with_ai_mesh(fh.read(), verts, faces, links=True)
    with open(sco_path, "wb") as fh:
        fh.write(data)
    if verbose:
        print(f"AI mesh: {len(verts)} vertices, {len(edges)} edges, {len(out)} faces")
    return report
