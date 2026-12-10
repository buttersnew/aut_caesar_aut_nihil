# Map icons from existing mesh parts

Builds new map icon meshes by moving, rotating and scaling the separate parts (houses, walls, towers, pyramids) of meshes in `Resource/icon_settlements.brf`. The result is `Resource/icon_settlements_acan.brf` (loaded in `module.ini`).

| Script | Purpose |
|--------|---------|
| `brfmesh.py` | Read/write BRF files with only mesh chunks (byte-exact round trip); split a mesh into connected parts. `python brfmesh.py <brf>` lists the meshes. |
| `render.py` | Contact sheet PNG of meshes and their numbered parts: `python render.py <brf> <out.png> <mesh>...` |
| `compose.py` | Builds a mesh from parts (`at`, `rot`, `scale` number or `[sx,sy,sz]`, `top`, `box`); all parts of one mesh must share a material. |
| `design.py` | The Arab, South Arabian and Nubian icons, including harbour variants and burned villages (vertex colour `0x424242`). |
| `mapinfo.py` | Terrain around map positions from `map.txt`: ground height, shore distance and bearing, sea and river distance per 30 degrees. |
| `preview.py` | Textured preview of single meshes side by side. |
| `sizes.py` | Icon size on the map (mesh size x scale from `module_map_icons.py`). |
| `dds.py` | Decodes DXT1/3/5 textures for previews; `--uv <brf> <mesh>...` draws mesh UVs onto the texture. |

Pass `steppe_fake_houses.dds` as fourth argument to `design.py` for a textured preview. Stretched boxes (`box()`) get planar texture coordinates from plain areas of that texture (`PLASTER`, `STONE`, roof tile on top) instead of the stretched house facade. BRF texture coordinates count v from the bottom of the image (`v = 1 - row / height`).

Rebuild after changing `design.py` (export folder = the module the game loads):

```powershell
python aux_functions/map_icons/design.py "<export>/Resource/icon_settlements.brf" "<export>/Resource/icon_settlements_acan.brf" preview.png
python aux_functions/sync_assets.py pull
```

Part numbers are those shown by `render.py` (parts sorted by triangle count). Only scale rotated parts uniformly or in height; stretch in x/y only axis-aligned parts (`icon_berber_town` part 13, used by `box`).

Harbour icons have their harbour on the mesh's +x side. The party direction (last field in `module_parties.py`) rotates the icon counter-clockwise: set it to the bearing of the sea (`mapinfo.py`, angle from +x counter-clockwise).

The full workflow and the lessons learned are in the `warband-map-icons` skill (`.claude/skills/warband-map-icons/SKILL.md`).
