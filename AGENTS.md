# Aut Caesar Aut Nihil — Agent Instructions

Mod for **Mount & Blade: Warband**. This is the single source of rules for AI agents working in this repository. Task-specific detail lives in the skills listed below.

**Setting:** c. 50–70 AD. Names, titles, equipment, and images should fit this period.

## Repository Layout
| Path | Content |
|------|---------|
| `module_system/` | Module system source (`module_*.py`, `header_*.py`) and the compiler |
| `Aut_Caesar_Aut_Nihil/` | Mod folder: assets, exported data, and shaders (`mb_src.fx`, `postFX.fx`, `fx_configuration.h`) |
| `tools/` | Python helper and check scripts, the module formatter, and `companion_dialogues_input/` drafts |
| `tools/aimesh/` | AI mesh builders and `.sco` scene file tools |
| `tools/armor/` | Builders, texture painters and tests for skinned armour meshes |
| `tools/interiors/` | Interior scenes from props: finding parts, placing, previews, checks, installing |
| `tools/exteriors/` | Exterior scenes from terrain, props and plants: scene scripts, AI mesh, checks, prop heights, pictures without the game |
| `tools/scene_gen/` | Scene generator: scenes from heightmaps, colour maps and real-world data |
| `tools/culture_maps/` | Culture and language of every settlement and people, the changed names, places, regions and provinces, and the new settlements of the campaign map (`data.py`), and the scripts that draw all these maps (`draw_maps.py`, `draw_regions.py`) |
| `data_sourcefiles/` | Flora and skybox definitions |
| `docs/` | Documentation: `companions.md`, `cultures_and_languages.md` (definition, maps, language of each culture), `map_proposals.md` (changed names and places on the campaign map, proposed settlements), `regions_and_provinces.md` (which village belongs to which town, and which town to which province: what was changed and what is open, with maps), `settlements.md` (all settlements of the campaign map with the source of each name), changelogs, quest summaries, and the handbook (`.odt`/`.pdf`) |
| `quest_summaries/` | Summaries of quests, equipment types, and troop types |
| `tests/` | Test framework for module changes (`tests/check.py`) and its own tests |
| `website_code/` | Website source: pages, styles, manifest, CI snippets, and vendored JS (`lib/`) |
| `website_content/` | Website assets: images, gallery screenshots, and data files |
| `.claude/skills/` | Agent skills |

## Skills
Load the matching skill before starting the task.

| Skill | Use for |
|-------|---------|
| `warband-core` | Module system code, compile errors, script errors, crashes |
| `warband-testing` | Testing changes: `tests/check.py`, condition checks and chances, performance, engine runs |
| `warband-shaders` | `mb_src.fx`, `postFX.fx`, shader compilation |
| `warband-brf` | BRF resource files: textures, materials, shaders; finding resources |
| `warband-savegame` | Reading and repairing `.sav` savegames: header/version, party records, troops, slots, stacks; back up and verify edits |
| `warband-map-icons` | Settlement map icons built from existing mesh parts: towns, castles, villages, harbours, icon assignment |
| `warband-armour` | Skinned body armour in `tools/armor/`: new armours, variants, LODs, skinning, see-through places |
| `warband-scene-props` | New scene props combined from existing meshes as submeshes (max 5000 vertices, all in `props_acan.brf`) |
| `warband-aimesh` | Automatic AI meshes for scenes, replacing props in `.sco` files, scene terrain from the terrain code |
| `warband-scene-gen` | Generated scenes from heightmaps, colour maps and real-world data; the `--demo` test kinds |
| `warband-interior-scenes` | Interior scenes (halls, prisons, taverns, houses) put together from props: concept, matching parts, light, entry points, checks |
| `warband-exterior-scenes` | Exterior scenes (castles, towns, villages) from terrain, props and plants: layout, stairs, cliffs, fields, gardens, AI limiters, ground paint, entry points, checks |
| `warband-companions` | Creating, changing, or balancing companions |
| `warband-factions` | New kingdoms, minor factions, bandit factions, and cultures |
| `ancient-linguist` | Researching historical names, titles, places and troop terms, and documenting their sources in `docs/sources.md` |
| `mod-website` | The website and its deployment |
| `historical-image-prompts` | Historically accurate image generation prompts |
| `historical-picture-research` | Finding, downloading and documenting pictures of real ancient objects: shield patterns, symbols, weapons, clothing |
| `bug-triage` | Reading and sorting player bug reports: crashes, scenes, bugged features, balance, not-a-bug |
| `changelog` | Player-facing changelogs, `docs/changelog/`, and GitHub release notes |

Each skill is at `.claude/skills/<name>/SKILL.md`.

## Module System Rules
This is a **Warband Module System**, not a standard Python application. The `module_*.py` files define Python lists and tuples that the compiler turns into Warband `.txt` files.

1. **Never write runtime Python** inside script, trigger, menu, or dialog blocks (no `class`, no helper `def` called as a game script, no Python `if`/`for` inside operation lists, no `try/except`).
2. **Never guess opcodes, flags, or argument order.** Inspect the relevant `header_*.py` file (`header_operations.py`, `header_triggers.py`, `header_common.py`, etc.) before writing or editing operations.
3. **Only use operations present in `header_operations.py`, and guard WSE2.** New operations below the `### WSE2 specific operations` marker, and the extra parameters it adds to redefined vanilla operations, do not work in vanilla Warband (`is_vanilla_warband` itself does). Use them only where `(neg|is_vanilla_warband)` has succeeded, and provide a vanilla fallback where the feature is needed.
4. **Never hand-edit generated or compiler files** (`IDs/ID_*.py`, exported `.txt` files, `compile.py`, `compiler.py`, `Process/`) unless explicitly asked to modify the compiler.
5. **Preserve slot ranges and engine callbacks.** Check `module_constants.py` before adding slots, and never alter the parameter or return conventions of engine-called `game_*` scripts.
6. **Avoid editing `header_*.py`** unless a new constant is required; it affects the whole build.

## Code Style
All `module_system/module_*.py` files are formatted by `tools/format_module.py`. It changes whitespace only and verifies that the code stays identical, so it is always safe to run.

- **4 spaces, no tabs, no trailing whitespace.** CRLF line endings and UTF-8 without BOM stay as they are.
- **Top-level list entries start in column 0**, and so does the closing `]` of the list. Continuation lines of an entry are indented one level (animations, items, troops, menus). Exception: when a block opened on the entry's first line closes at the start of a line (dialogs `], "text",`, triggers `], [`), the rest of that entry stays in column 0.
- **Blank line between entries** in scripts, game menus and presentations (inserted by the formatter).
- **Compact entry opener:** `("name", [` and `[anyone, "state", [`, not the bracket on its own line.
- **Inside any bracket**, lines are indented 4 more than the line that opened it. The closing bracket returns to the indent of that line.
- **Try blocks:** the operations after `try_begin` / `try_for_*` are indented one level; `else_try` and `try_end` are at the level of their `try_begin`.
- **One operation per line** in operation blocks (not enforced by the formatter).
- **Spacing:** `, ` after commas, no space before commas or inside brackets, one space before a trailing comment.
- **Comments:** commented-out code keeps its text and is indented like the surrounding code.

After editing module files, run `python tools/format_module.py --write` (optionally with file names). `python tests/check.py` reports unformatted files as errors. Patterns for every entry type are in `.claude/skills/warband-core/references/dsl-syntax.md`.

A pre-commit hook (`.githooks/pre-commit`) checks the staged module files. If any is not formatted, it formats the file in the working tree and blocks the commit; review, `git add` and commit again. A commit-msg hook (`.githooks/commit-msg`) blocks a commit that changes game code or assets without a valid Changelog trailer (see below). Enable both once per clone with `git config core.hooksPath .githooks`. Do not bypass them with `--no-verify` unless the user asks.

To prove that a change left the build untouched (formatting, refactoring), run `python tools/compare_build.py [git-ref]`. It compiles a commit and the working tree in sandboxes and compares every exported file byte for byte.

## Conventions
- Follow the naming and layout of surrounding entries: lowercase identifiers with underscores.
- Add new entries at the end of the relevant list unless the list has ID ranges that require a specific position (check `module_constants.py`).
- Prefix scripts that can fail with `cf_`.
- When only improving text, change the string content and leave the code structure alone.
- Run Python tools with Python 3.

## Commits & Changelogs
Every commit that changes what a player sees carries a finished, player-facing sentence in a `Changelog:` trailer. One commit per player-visible change is preferred; a batch commit is allowed if it has one trailer per change.

```
Fix senate event chain stalling after the fifth event

Changelog: Fixed: Senate events 6 to 9 never appeared; the event chain stopped after the fifth event.
```

- Categories: `New`, `Changed`, `Balance`, `Fixed`.
- Name the specific situation a player recognizes. Never mention scripts, variables, slots, files or tests.
- `Changelog: none` is for refactoring, formatting, tests, docs and tooling.
- The `.githooks/commit-msg` hook blocks a commit that stages real changes to `module_system/module_*.py` or to mod assets without a valid trailer. It skips merge, `fixup!`, `squash!` and `amend!` commits. Do not use `--no-verify` unless the user asks.

The `changelog` skill (`.claude/skills/changelog/SKILL.md`) collects the trailers, groups the entries, and writes `docs/changelog/<version>.md`. The release workflows use that file as the GitHub release body.

## Build & Verification
The compiler is `Warband Refined & Enhanced Compiler Kit (W.R.E.C.K.) v1.1.4`.

After editing module files, run the formatter (see Code Style), then run this from the repository root and fix every new error it reports:

```powershell
python tests/check.py
```

It compiles a sandbox copy (the live module and `module_system/IDs/` are not touched), checks every code block for conditions that can never or always hold, missing operands and similar bugs, and compares the result with the last commit. Exit code 0 and `RESULT: OK` mean no new errors. Load the `warband-testing` skill for the details, for chances of conditions, and for performance measurements and script error checks in the real engine.

**Compiling for real writes outside the repository.** Only do it when the user wants to play the result. `module_system/compile_config.ini` selects the export folder: `profile = auto` follows the git branch (`main` exports to the release module, every other branch to the `dev` module), or force `main`/`dev`. With `sync = true` the compiler also mirrors the whole export folder to the Steam installation after a successful export; a failed sync only prints a warning and never fails the build. Check the config before compiling. Compiling also regenerates `module_system/IDs/`. Run from `module_system/`:

```powershell
python compile.py tag nested_loops
```

- The exit code is 0 even when compilation fails. A clean build needs **both** `COMPILATION SUCCESSFUL` **and** no `The following errors were generated during compilation:` section: some errors are listed while the build still reports success.
- **Compile twice** after adding, removing, or reordering entries. Constants computed from `IDs/` (e.g. `number_of_companions`) use the numbers from the previous compile, so the first export can contain stale values.
- `nested_loops` turns **off** the "Nested performance heavy loops" warning. Omit it to check new loops for performance problems.
- Do not run `compile.bat`: it is an interactive wrapper that loops forever.
- Do not use `build_module.bat`: it is deprecated.

## Binary Assets (Textures, BRF, Scenes, Sounds, Music)
**The export folder is the source of truth for binary assets**, not the repository. It is the module folder that `module_system/compile_config.ini` selects for the current branch (`main` → the release module, every other branch → the `dev` module), where the user playtests and edits with OpenBRF and the in-game editors; the game only recognizes resources correctly there. `Aut_Caesar_Aut_Nihil/` in the repository follows it.

Covered: `Textures/`, `Resource/` (`.brf`), `SceneObj/` (`.sco`), `Music/`, `Sounds/`, and `.brf` files in the module root. Shaders (`.fx`), `Data/` and the exported `.txt` files come from the repository and the compiler.

- Create or change binary assets **in the export folder** (e.g. run the `warband-brf` tool on the export folder's BRF, put new `.dds` files into its `Textures/`), never only in the repository.
- Then copy them into the repository: `python tools/sync_assets.py pull`. Check with `python tools/sync_assets.py status` (exit code 0 = in sync).
- Before changing an asset, run `status`. If the repository has files or newer changes the export folder lacks, ask the user before overwriting anything.
- Never delete files in the export folder; `pull --delete` removes repository files only when the user removed them in the export folder on purpose.
- The compiler's `sync` mirrors the export folder to the Steam installation and deletes files that exist only there, so assets must live in the export folder.

## Shader Rules
Shaders are in `Aut_Caesar_Aut_Nihil/`.

1. **DirectX 9 HLSL (`fx_2_0`) only.** No DirectX 10+ syntax (`Texture2D`, `.Sample()`, `cbuffer`, `SV_Target`, `SV_Position`), GLSL, or Unity/Unreal shader syntax.
2. **Never edit `fx_configuration.h`.** It holds engine-bound sampler registers and defines. Inspect it and the top of `mb_src.fx` before editing.
3. **Compile with `fxc.exe` before testing in-game.** Never write uncompiled HLSL into the runtime `mb.fx`; a syntax error can crash Warband on `Ctrl+F` live reload.
4. **Do not invent uniform variables or samplers.** The engine binds only predefined matrices, lighting arrays, and material texture slots.
5. **Remember BRF registration.** A new `technique` does nothing in-game until a shader entry in a loaded `.brf` file points to its exact name.

Do not run `compile_fx.bat`: it loops forever. Run its compiler call once from `Aut_Caesar_Aut_Nihil/` (this overwrites `mb.fx`):

```powershell
.\fxc.exe /nologo /D PS_2_X=ps_2_b /Tfx_2_0 /Fomb.fx mb_src.fx
```

`postFX.fx` is compiled by the engine, which supplies the `postfx*` macros. Check it with placeholder values; this writes no file:

```powershell
.\fxc.exe /nologo /D "postfxTonemapOp=0" /D "postfxParams1=float4(1,1,1,1)" /D "postfxParams2=float4(1,1,1,1)" /D "postfxParams3=float4(1,1,1,1)" /Tfx_2_0 /FoNUL postFX.fx
```

## Releases & Website
- Pushing a change to `version.txt` **publishes a release**: a pre-release from `develop` (`create-pre-release.yml`), a stable release from `main` (`create-release.yml`). Change it only when asked.
- Both zip `Aut_Caesar_Aut_Nihil/` and attach the handbook PDF.
- Write the player changelog to `docs/changelog/<version>.md` before or with the version bump. Both release workflows use it as the release body; without it they fall back to a placeholder. `update-release-notes.yml` updates an existing release when the file is pushed later. Use the `changelog` skill.
- `static.yml` assembles `website_code/` and `website_content/` into `_site/` and deploys that to GitHub Pages on pushes to `develop` or `main` that touch either folder, after a release workflow, or manually.
