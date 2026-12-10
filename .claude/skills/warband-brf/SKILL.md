---
name: warband-brf
description: Read and edit Mount & Blade Warband BRF resource files (textures, materials, shaders) with a script, find which BRF holds a mesh, material or texture, and create new BRF files. Use for adding or changing textures and materials, looking up resources referenced by module_meshes.py or strings, or questions about .brf contents.
---

# BRF files

BRF files (`<module>/Resource/*.brf`) are binary resource lists. `scripts/brf_tool.py` reads every chunk type and rewrites files that only contain texture, shader and material chunks. For meshes, collision bodies, skeletons and animations, use OpenBRF; the tool can still list and find them.

## Concepts
- A BRF is a list of chunks: `rfver` (Warband version marker), `texture`, `shader`, `material`, `mesh`, `body`, `skeleton`, `skeleton_anim`, `end`. Layout: `references/format.md`.
- **Texture entry:** the name of a `.dds` file in `<module>/Textures/` (with `.dds`) plus flags. It only links the file; the image itself is the `.dds`.
- **Material entry:** a name, a shader (technique in the shader `.fx`), up to five texture names without `.dds` (diffuse A/B, bump, environment, specular), flags, a coefficient and a specular color.
- **Mesh:** geometry that uses a material. `module_meshes.py` and scene props refer to mesh names; some presentations and strings refer to material names directly.
- A chain is therefore: `.dds` file → texture entry → material → (mesh) → module system.
- The game only loads BRFs listed in `module.ini` (`load_mod_resource = <name>` for files in the module, `load_resource` for files of the base game). Names are global: a duplicate name in another loaded BRF causes conflicts.
- Textures: DDS, usually DXT1 (no alpha) or DXT5 (alpha), with mipmaps, power-of-two sizes. Match the format and size of comparable existing textures.

## Commands
Run from the repository root; the script path is `.claude/skills/warband-brf/scripts/brf_tool.py`.

| Task | Command |
|------|---------|
| Chunks and counts, and whether the tool can write the file | `info <file.brf>` |
| List entries | `list <file.brf> [--type texture\|shader\|material] [--grep REGEX]` |
| Details of an entry | `show <file.brf> <name>` |
| Which BRF has a name | `find <name\|REGEX> --dir <module>/Resource` |
| Add textures (flags from a similar one) | `add-texture <file.brf> <a.dds> <b.dds> --like <existing.dds>` |
| Add materials as copies of an existing one | `add-material <file.brf> <name>... --like <material> [--diffuse "{name}"] [--shader X] [--flags 0x300]` |
| Remove / rename entries | `remove <file.brf> <name>...` / `rename <file.brf> <old> <new>` |
| New empty BRF | `new <file.brf>`, then add it to `module.ini` |

Every writing command accepts `--dry-run`. Before writing, the tool checks that the file re-encodes byte for byte; afterwards it re-reads the result. It refuses files with mesh, body or skeleton chunks.

## Meshes
`brf_tool.py` cannot write meshes. To build new meshes from parts of existing ones (e.g. map icons), use the scripts in `aux_functions/map_icons/` (see its `README.md`): they read and write mesh-only BRFs byte for byte, split meshes into parts, render previews, and compose new meshes. For map icons load the `warband-map-icons` skill.

## Which module folder
Edit the BRFs and textures of the module folder the game loads, not a copy. In this repository that is the **export folder** (see "Binary Assets" in `AGENTS.md`): check `python aux_functions/sync_assets.py status` first, work on the export folder's `Resource/` and `Textures/`, then copy the result into the repository with `python aux_functions/sync_assets.py pull`. `<module>` below means that folder.

## Workflow: add a texture and material
1. Find a comparable existing resource: `find <similar name> --dir <module>/Resource`. Note its BRF files, texture flags, shader and material flags.
2. Put the `.dds` files into `<module>/Textures/` (same format and size as the comparable one). Never overwrite an existing file without asking.
3. Check that the new names are free: `find "<name>(\.dds)?"`.
4. `add-texture` into the BRF that holds the comparable texture, with `--like`.
5. `add-material` into the BRF that holds the comparable material, with `--like`; the diffuse texture defaults to the material name.
6. Check with `show`. If the material is used by a mesh, the mesh must be made in OpenBRF.
7. Point the module system at the new material or mesh only when the texture is final, otherwise the game shows the placeholder image.
8. Copy the changed files into the repository (`sync_assets.py pull`) and tell the user which BRF files changed. They are binary, so the git diff is not readable; list the added entries in the commit message.

## Rules
- Do not edit BRFs of the base game (`CommonRes`, the game's `Data`), only the module's.
- Keep one name per resource across all loaded BRFs.
- Do not rename or remove entries that the module system or other BRFs use; search with `find` and `grep -r` in `module_system/` first.
- Shaders: a material's shader must exist as a technique; see the `warband-shaders` skill for `mb.fx` and shader BRF entries.
- Release: the module folder is zipped for releases, so commit new `.dds` and BRF changes only when the user agrees.
