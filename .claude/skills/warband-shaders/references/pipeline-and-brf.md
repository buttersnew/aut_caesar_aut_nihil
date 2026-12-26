# Warband Shader Compilation & BRF Registration

## 1. Compilation (`mb_src.fx` -> `mb.fx`)
- Warband loads compiled shaders from the mod root folder (next to `module.ini`), overriding the base game's shader file.
- This mod uses the DirectX 9 `fxc.exe` in `Aut_Caesar_Aut_Nihil/`. `compile_fx.bat` there is the interactive wrapper (it loops forever); agents use the one-shot command in `AGENTS.md`:
  - Targets `/T fx_2_0` (Effects 2.0) with `PS_2_X=ps_2_b`, compiling `mb_src.fx` into binary `mb.fx`.
  - `postFX.fx` is compiled by the engine. `AGENTS.md` has a check command that supplies placeholder `postfx*` macros; without them it fails with `undeclared identifier 'postfxParams1'`.
  - Check `compile_fx.bat` before changing compile flags.
- **Live reload (`Ctrl + F`):**
  - When **Edit Mode** is enabled in the Warband launcher, pressing `Ctrl + F` in-game reloads `mb.fx` and `postFX.fx` without restarting.
  - **Caution:** If uncompiled text is placed directly in `mb.fx` and has a syntax error, pressing `Ctrl + F` crashes the game. Always compile `mb_src.fx` with `fxc.exe` first.

## 2. Registering a New Shader in `.brf` (OpenBRF)
Adding a `technique` in `mb_src.fx` is only half the job—materials can only select shaders registered in a loaded `.brf` resource (`module.ini` -> `load_mod_resource = ...`).

Key OpenBRF Shader fields (compare against a similar Native shader in `CommonRes/shaders.brf` or OpenBRF):
- **Technique:** Exact `technique` name from `mb_src.fx`.
- **Alternative Name:** Skinned/unskinned counterpart technique name.
  - If `shf_uses_skinning` flag is set: primary `Technique` = skinned variant, `Alternative Name` = unskinned variant.
  - If `shf_uses_skinning` is NOT set: primary `Technique` = unskinned variant, `Alternative Name` = skinned variant.
- **Requires:** Prerequisite shader model / engine flags (copy from a matching Native shader).
- **Fallback:** Safe fallback shader name if hardware/settings cannot run this shader.
- **Flags:** `shf_*` shader flags (e.g., skinning, bias/alpha flags—copy from matching Native shader).
- **Texture Access slots (`map`):**
  - `0`: Diffuse
  - `1`: Diffuse 2
  - `2`: Specular
  - `3`: Normal map
  - `4`: Environment texture

## 3. Common `fxc.exe` Errors
- **`error X3004: undeclared identifier`:** Used a DX10+ type (`Texture2D`), invented a global uniform, or misspelled a sampler/helper from `fx_configuration.h`.
- **`error X5608` / `error X5609` (too many arithmetic / total instruction slots):** Shader exceeds `ps_2_0` / `ps_2_a` / `ps_2_b` hardware slots. Simplify math, unroll/shrink loops, or target a higher supported profile (`ps_2_a` / `ps_2_b` / `ps_3_0`) if appropriate for the mod.
- **`error X4502` (invalid input/output semantic):** A semantic is not allowed for the target profile, e.g. a `ps_2_0` pixel shader returning `NORMAL`.
- **`error X3507` (not all control paths return a value):** A function has a branch without a `return`.
- **In-game `Unable to find Shader parameter` or white/broken textures:** Usually a mismatch between `fx_configuration.h` / `mb.fx` / `postFX.fx` and the engine or `.brf` Texture Access setup.