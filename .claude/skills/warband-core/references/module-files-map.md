# Warband Module System — File Map

## User-Edited Source Files (`module_*.py`)
- `compile_config.ini`: Local build settings: export profile (`auto`/`main`/`dev`), optional post-compile mirror sync, and the export/target folders.
- `module_info.py`: Applies `compile_config.ini` and exposes `export_dir` for the compiler.
- `module_constants.py`: Integer constants, slot indices, and shared ranges. **Always check before adding new slots.**
- `module_variables.py`: Reserved/initial global variable names (rarely needs manual edits; globals are normally auto-collected).
- `module_scripts.py`: Named reusable scripts (`script_*`). Builds the final list from itself plus the files below, so search all of them for a script:
  - `module_scripts_hardcoded.py`: Engine-called scripts (`game_*`), placed first.
  - `module_scripts_wse2.py`: WSE2 callback scripts (`wse_*`), currently commented-out templates.
  - `module_scripts_dplmc.py`: Diplomacy scripts (`dplmc_*`), placed last.
- `module_simple_triggers.py`: Periodic triggers with no separate condition block.
- `module_triggers.py`: Timed or `ti_*` triggers with condition + consequence + rearm intervals.
- `module_dialogs.py`: NPC/player conversation states and dialogue trees.
- `module_game_menus.py`: Campaign/screen menus (`mnu_*`) and their options.
- `module_mission_templates.py`: Battle/scene rulesets (`mt_*`) and `ti_*` mission triggers.
- `module_presentations.py`: Custom UI overlays (`prsnt_*`). Prepends the list from `module_presentations_wse2.py`.
- `module_troops.py`: Characters, troops, NPCs, companions, and player template (`trp_*`).
- `module_items.py`: Weapons, armor, horses, goods (`itm_*`).
- `module_factions.py`: Kingdoms, cultures, outlaw factions (`fac_*`).
- `module_parties.py`: Static world map parties like towns/castles/villages (`p_*`).
- `module_party_templates.py`: Spawning templates for patrols/bandits/caravans (`pt_*`).
- `module_quests.py`: Quest definitions (`qst_*`).
- `module_strings.py`: Named localized/formatted strings (`str_*`).
- `module_skills.py`, `module_scenes.py`, `module_scene_props.py`, `module_meshes.py`, `module_sounds.py`, `module_music.py`, `module_animations.py`, `module_map_icons.py`, `module_skins.py`, `module_particle_systems.py`, `module_tableau_materials.py`, `module_info_pages.py`, `module_postfx.py`: Asset and engine data definitions.

## Read-Only Reference Headers (`header_*.py`)
- `header_operations.py`: Authoritative opcode names, IDs, and parameter docs.
- `header_triggers.py`: `ti_*` trigger constants and trigger parameter indices.
- `header_common.py`: Source of truth for all registers (`reg*`, `s*`, `pos*`), plus shared constants.
- `header_troops.py`, `header_items.py`, `header_parties.py`, `header_mission_templates.py`, `header_game_menus.py`, `header_dialogs.py`, `header_presentations.py`, `header_skills.py`, `header_factions.py`, `header_terrain_types.py`: Flag/modifier bitmasks for each module file.

## Generated & Compiler Files (Do Not Hand-Edit)
- `IDs/ID_*.py`: Overwritten at the end of every compile with numeric indices for `module_*.py` entries. Imported by `module_constants.py` and others, so computed constants lag one compile behind.
- `systems/`: W.R.E.C.K. plugin folder; every `.py` file in it is loaded automatically (imported at the end of `module_info.py`).
- `compile.py` & `compiler.py`: The W.R.E.C.K. compiler, which writes `.txt` files to `export_dir`. `compile.bat` is its interactive wrapper.
- `compile_config.py`: Reads `compile_config.ini` and mirrors the exported module folder to the game installation after a successful compile.
- `Process/process_*.py` & `build_module.bat`: Deprecated vanilla build path.