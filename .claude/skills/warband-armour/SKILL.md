---
name: warband-armour
description: Create, rework, simplify or fix skinned body armour meshes for Mount & Blade Warband with the scripts in tools/armor - lamellar and muscle cuirasses, tunics, pteruges, cloaks, LODs, bone weights, shared texture sheets, and installing them in armors_acan.brf. Use when asked for a new armour from a picture or relief, colour variants, fewer triangles, or when parts of an armour are see-through (also from below or behind), poke through each other in motion, or have wrong skinning.
---

# Skinned armour

Armours are built by Python scripts in `tools/armor/`, not by hand. Read `tools/armor/README.md` for the script list and load `warband-brf` for textures and materials. Every armour is generated, so change the script and rebuild; never patch the BRF.

## Rules
1. **No see-through places, also from below and behind.** Triangles are only visible from their front. The camera often looks up at riders and at men on walls, slopes and ladders, so every open edge needs something behind it:
   - **Tunic skirt:** a dark inner side from the hem up to the bend, and a ceiling between the legs. Use `skin.lining()`, which cuts it from the outer side: the same points and weights, and **both share the points of the hem**. An inner side of its own opens gaps as soon as a leg is raised, and one that starts a few millimetres further in leaves a slit along the whole hem.
   - **Straps:** the ends get a back side (`tier(back=...)`), so do the lappets at full detail (`lappets(back=...)`), and `ceiling()` puts a dark ring between tunic and straps at the bend.
   - **Cloak:** the back side may leave out folds higher up, but at the hem it follows all of them, and hem and side edges use the same points as the front. Where front and back have the same columns, split their quads along the same diagonal, or they cut through each other.
   - **Folds of cloth that stand off the body** (cloak on the chest): one strip from edge to edge behind them.
   - **Armholes:** cloth inside the hole (`lining()`), or one looks through the cuirass beside a raised arm.
   - Close gaps with a few dark faces. Do not double all faces of a part.
   - Check with `holes_test.py`. Aim for less than 1 % from below and 1.5 % in the close-up; distant LODs may be worse. Look at the `_close.png` picture too: a continuous red line along an edge is a slit that a player finds.
2. **Layers that lie over each other share their weights.** Everything below the edge of the cuirass (border, lappets, straps, tunic) takes its weights from `pteruges.hanging()` and has vertex rows at the same heights: edge, tips of the lappets, bend. The same goes for loose cloth on a skirt (ends of a shawl or sash): rows at the heights of the skirt's rows, or it sinks in when a leg swings. That alone is not enough: fit it in motion with `settle()` (`arab_tunic.py`), which lifts it wherever the tunic comes through in frames of the animations, and check every frame with `shawl_test.py`, also from behind; single poses miss it. Check with `layers_test.py`; in rest and riding nothing may be covered.
   A tunic over modelled trousers ends above the knee (about 0.58 m) and its hem behind gets about a third of the calf's weight, or the bent calf comes through when running; the trousers reach up under the skirt. Take the wide straight legs of `palmyrene_lamellar.py` (`trousers()` in `arab_noble.py`): legs that get narrower towards the hem look wrong. A band down the front of a skirt needs the same weights on both edges at every height (`skirt()` in `palmyrene_tunic.py`), or it widens when the legs part. Fit their hidden thighs with `tuck()` (`arab_noble.py`), or they come through the skirt. A loose sash end may be lifted by about 1 cm only, or it stands off the hip: look at it from the side. Cuts with `split()` must go through the whole mesh; one that ends inside leaves a slit.
3. **At most 4 bones per vertex**, weights sum to 1.
4. **Triangles at full detail:** about 1800 to 2800 with cloak, up to 3300 with iron sleeves, two LODs with about 70 % and 45 %. Save first where nobody looks: rows under another layer (upper ends of the lower straps, tunic above the border), and old skirts that the pattern repeats cut into slivers (build them in rings with `around()`). `simplify.py` reduces source meshes and keeps seams, open edges and the rings at the joints. Compare renders with the old version afterwards: a coarser layer comes through the one above it (tunic through iron sleeves, cuirass through shoulder pieces), and small round parts such as a bow turn angular. Where a layer covers another one completely, sink the lower one by 1-2 cm (`sunk()` in `arab_tunic.py`): both can then be coarse. Cut the lining only after that, and keep a row of vertices at the height of its ceiling in every LOD.
5. **Reuse the sheets** before painting a new one: `lamellar_acan` (iron, bronze, gilded, rawhide), `pteruges_<colour>`, `palmyrene_cloth`, `arab_cloth`, `arab_noble_cloth` (pale cloth to dye, vine, rosettes, suns), and the cloak materials `cape_optio`, `cape_legio`, `acan_cape_*`. A colour variant is another material, another strip of a sheet, or its pale cloth tinted by the vertex colours (`arab_tunic.py`). Every submesh is one more draw call. `skin.weld()` before baking the shadows merges duplicate vertices, about 30 % without a visible change. A normal map can have half the size, and a new sheet with the layout of an old one can use its normal map. Bands of patterns (collar, front strip, cuffs) are cut into the mesh with `lamellar.split()` and get their own UVs (`Vine`, `Rosettes` in `arab_noble.py`); a layer on top would come through.
6. **All meshes go into `Resource/armors_acan.brf`** of the export folder. LODs are `<name>.lod1`, `.lod2`; submeshes `<name>.1`, `<name>.lod1.1`.

## Workflow
1. Study the picture and list the parts; ask only when the design is unclear. Look at the item, its stats, who wears it, and what else uses its materials.
2. Paint missing cloth (`*_tex.py`), build level 0, render it from the front, side and back.
3. Pose it with `pose_test.py` (run, walk, ride, strike, crouch) and render the poses, **also with the camera below the hips**.
4. Run `holes_test.py` and `layers_test.py`, then build and render the LODs.
5. Install: `sync_assets.py status` first. OpenBRF must not have the file open, otherwise a later save overwrites the new meshes. If the export folder's `armors_acan.brf` differs from the repository, compare the geometry before replacing it: a save in OpenBRF only merges vertices, but it could also be the user's own edit. Back up the old file, replace the meshes, copy the file into the repository.
6. Items: set the mesh name and the skin in `ti_on_init_item`. Armour with modelled trousers uses `skin_very_short_boots`, armour with bare legs `skin_boots`. Keep the item ID and its place in the list.
7. Run `python tools/format_module.py --write module_system/module_items.py` and `python tests/check.py`. The game shows the result only after a real compile, which also syncs to Steam.

## Removing old armour
Remove a material or texture only when no mesh in any loaded BRF and no module file uses it. Source meshes that the scripts still need go into `tools/armor/source/`.

## Tests
Run from `tools/armor/`; `<CommonRes>` is the folder of the game installation.

| Command | Shows |
|---------|-------|
| `python holes_test.py <brf> <mesh,...> <skeletons.brf> <CommonRes> [out.png]` | see-through share from below / side / above in five poses, and close up at the hips with 2 mm per pixel (`<out>_close.png`); red = hole |
| `python shawl_test.py <skeletons.brf> <CommonRes> 012` | share of the shawl and sash of the Arabian tunics that the tunic covers, over whole animations (should be below 0.5 %) |
| `python layers_test.py <brf> <mesh,...> <skeletons.brf> <CommonRes>` | share of the lappets under the straps and of the straps under the tunic (armours with pteruges only) |
| `python pose_test.py <brf> <mesh> <skeletons.brf> <CommonRes> <out.brf>` | posed copies `<mesh>_p0` to `_p7` for a preview |
