# Skinned armour and pteruges

Builds skinned armour meshes with three-dimensional pteruges (straps, lappets, cords, brooches) and writes them as BRF.
All meshes made here go into `Resource/armors_acan.brf`.

| Script | Purpose |
|--------|---------|
| `pteruges_tex.py` | Paints the texture sheet `pteruges_<colour>` (white, red, brown, black) with `pteruges_normal` and `pteruges_specular`. All colours share one layout, so a mesh changes its colour by changing its material. `python pteruges_tex.py <folder> [--png] [colour ...]` |
| `pteruges.py` | The kit: `tier()` (a row of straps around the hips), `lappets()` (a row of lappets under an edge), `strap()`, `lappet()`, `cord()`, `brooch()`, `skirt_weights()` |
| `skin.py` | Skinned meshes in numpy: read and write BRF, copy weights from another mesh, push out of a body, hidden triangles, soft shadows in the vertex colours, skeleton and animations of the game |
| `musculata_statue.py` | `musculata_statue_1` to `_5` and, with the arm guards of a cataphract, `musculata_statue_heavy_1` to `_3`, each with two LODs. `python musculata_statue.py <Resource> <out.brf> [levels]`; every line in `ARMOURS` is one armour |
| `lamellar_tex.py` | Paints the sheet `lamellar_acan` (1024, with normal and specular map): iron, bronze, gilded and iron rows, lacquered rawhide, 512 each. `python lamellar_tex.py <folder> [--png]` |
| `lamellar.py` | `lay()` puts one of the four kinds on any skinned mesh; it cuts the triangles where the tile repeats |
| `palmyrene_cloth_tex.py` | Paints `palmyrene_cloth` (1024, with normal map): three tunics with trousers, the spiral and dotted hems and the sashes. `python palmyrene_cloth_tex.py <Textures> <folder> [--png]` |
| `palmyrene_lamellar.py` | `palmyrene_lamellar_1` to `_3` and, with the arm guards of a cataphract, `palmyrene_lamellar_heavy_1` to `_3`, each with two LODs. `python palmyrene_lamellar.py <Resource> <out.brf> [levels]`; every line in `ARMOURS` is one armour. Append the meshes to `armors_acan.brf` |
| `arab_cloth_tex.py` | Paints `arab_cloth` (1024, normal map 512): three tunics with trousers, scroll and plaque borders, trim, belt leather and brooch. `python arab_cloth_tex.py <Textures> <folder> [--png]` |
| `arab_lamellar.py` | `arab_lamellar_1` to `_3`, each with two LODs, on the sheets `lamellar_acan` and `arab_cloth`. `python arab_lamellar.py <Resource> <out.brf> [levels]` |
| `cloth_tex.py` | Recolours the legate's tunic and the cloak: `acan_tunic_*`, `acan_cape_*`. `python cloth_tex.py <Textures> <out folder>` |
| `arab_tunic.py` | The tunics `arabian_cloth_1` to `_3` on the sheet of `arab_cloth_tex.py`, blue and green by vertex colours. `python arab_tunic.py <out.brf> [levels]` |
| `arab_noble_tex.py` | Paints `arab_noble_cloth` (1024): pale cloth for dyeing by vertex colours, vine, rosette and chevron bands, cuffs, cloth with suns, and its normal map. `python arab_noble_tex.py <Textures> <folder> [--png]` |
| `arab_noble.py` | The noble tunics `arabian_noble_cloth_1` to `_3` on that sheet, body and loose cloth from `arab_tunic.py`. `python arab_noble.py <out.brf> [levels]` |
| `palmyrene_tunic.py` | `palmyrene_tunic_1` to `_3` on `palmyrene_cloth`, one mesh each: tunics with the bands of the sheet down the front, around cuffs and upper arms, sash or shawl. `python palmyrene_tunic.py <out.brf> [levels]` |
| `shawl_test.py` | Measures over whole animations how much of the shawl and sash of these tunics the tunic covers. With `--poses` it writes `source/tunic_poses.npz`, the frames the cloth is fitted to |
| `holes_test.py` | Finds see-through places from below, the side and above in five poses. `python holes_test.py <brf> <mesh,...> <skeletons.brf> <CommonRes> [out.png]` |
| `pose_test.py` | Writes copies of an armour posed with animations of the game (stand, run, walk, ride, strike, crouch) into a BRF for a preview |

## Giving another armour new pteruges
1. Remove the old straps from the mesh (`Skin.keep()`), keep the cuirass and the tunic.
2. Measure the lower edge of the cuirass (`RIM`) and a surface around the skirt (`SKIRT`, radius by angle and height) that lies at least 3 cm outside the tunic.
3. Call `tier()` once or twice and `lappets()` with that edge and surface.
4. Give the skirt of the tunic the same weights (`fit_tunic()`), otherwise it comes through the straps when the legs move.
5. Check with `pose_test.py`, above all running and riding.

## Notes
- Normal maps are DirectX style (green points down), like all normal maps of the base game.
- The material needs alpha test for the fringes (flags `0x2720`, like `cape_optio`).
- One weight for the whole width of a strap keeps its width: the straps slide apart over the thighs of a rider instead of stretching.
- Two rows of straps need the same upper end and the same `bend` height. Otherwise the lower row cuts through the upper one when a leg moves.
- Triangles are only visible from the front. Every open edge needs something behind it, also seen from below: inner side and ceiling of the tunic, ends of the straps, hem of the cloak. The rules are in the skill `warband-armour`.

`simplify.py` removes triangles from the source meshes (body, tunic, trousers, iron sleeves) before the armours are built. Seams, open edges and the rings at the joints stay; the shares are set in `base`/`build` of the armour scripts.

`source/palmyran_lamellar_old.brf` holds the removed `palmyran_lamellar_armor` meshes, from which the body, sleeves, trousers and iron arms are taken.

Everything that hangs under the cuirass takes its weights from `pteruges.hanging()` and has vertex rows at the same heights, or the layers cross in motion. `layers_test.py` measures in the animations of the game how much of the lappets lies under the straps and how much of the straps under the tunic.
