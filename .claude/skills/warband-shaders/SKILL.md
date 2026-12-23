---
name: warband-shaders
description: Core Mount & Blade Warband DirectX 9 HLSL shader development for mb_src.fx, postFX.fx, fx_configuration.h, fxc.exe compilation, and BRF shader registration. Use whenever reading, editing, debugging, or compiling Warband .fx shader files, vertex/pixel shaders, techniques, uniforms, or fxc compiler errors.
---

# Warband Shaders (`mb_src.fx`) — Core Skill

Use this skill for all Mount & Blade: Warband shader work (`mb_src.fx`, `postFX.fx`, `fxc.exe`). The shader files are in `Aut_Caesar_Aut_Nihil/`. Always inspect the local `mb_src.fx` and `fx_configuration.h` in the workspace before writing code—exact macro names and helper functions can vary slightly between Warband versions and mods.

## 1. Engine & HLSL Constraints (DX9 Effects 2.0)

- **API & Language:** DirectX 9 HLSL using the D3DX Effects framework (`fx_2_0`).
- **Forbidden modern syntax:** Do **not** use `Texture2D`, `SamplerState`, `.Sample()`, `SV_POSITION`, `SV_TARGET`, `cbuffer`, or Shader Model 4.0/5.0 intrinsics.
- **Required DX9 syntax:**
  - Texture reads: `tex2D(SamplerName, uv)` / `texCUBE(...)` using samplers already declared in `mb_src.fx` / `fx_configuration.h`.
  - Semantics: `POSITION`, `NORMAL`, `TANGENT`, `BINORMAL`, `COLOR0`, `COLOR1`, `TEXCOORD0`..`TEXCOORD7`, `FOG`, `BLENDWEIGHT`, `BLENDINDICES`, and pixel output `COLOR` / `COLOR0`.
- **Sampler limit:** DX9 limits pixel shaders to 16 samplers (`s0`–`s15`), which are already mapped in `fx_configuration.h`. Reuse existing engine samplers (`MeshTextureSampler` for the diffuse texture, `NormalTextureSampler`, `SpecularTextureSampler`, `EnvTextureSampler`, etc.—verify exact names in local `mb_src.fx` / `fx_configuration.h`).
- **Instruction limits:** Shader Model `2_0` (`vs_2_0` / `ps_2_0`) has strict instruction and temp-register limits. Avoid heavy dynamic loops or large multi-tap blurs inside `ps_2_0` passes; check how local `mb_src.fx` uses `PS_2_X` / `ps_2_a` / `ps_2_b` / `ps_3_0` macros.

## 2. Standard Shader Anatomy in `mb_src.fx`

Every Warband shader consists of up to 4 parts:

1. **Output Struct (`VS_OUTPUT_*`):**
   - Warband passes `VS_OUTPUT_*` directly into the pixel shader input (`PS_INPUT` is redundant unless explicitly declared).
   - Must match field semantics 1:1 between vertex shader return and pixel shader parameter.
2. **Vertex Shader (`VS_OUTPUT_* vs_name(...)`):**
   - Inspect existing similar vertex shaders in `mb_src.fx` (skinned vs. unskinned, instanced vs. non-instanced, normal-mapped vs. basic) and copy their exact input signature and `INITIALIZE_OUTPUT(VS_OUTPUT_..., Out);` pattern.
   - Use the matrix/lighting helpers already defined in `mb_src.fx` (e.g., `matWorldViewProj`, `matWorld`, `matWorldView`, skinning functions, fog calculation, gamma macros).
3. **Pixel Shader (`PS_OUTPUT ps_name(VS_OUTPUT_* In, ...)` or `float4 ... : COLOR`):**
   - Match the local `mb_src.fx` return struct (`PS_OUTPUT` with `RGBColor`) or `: COLOR` convention.
   - Respect Warband's gamma-correction helpers (`INPUT_TEX_GAMMA`, `OUTPUT_GAMMA`, etc.) if present in the local `mb_src.fx`—do not double-gamma-correct UI/font/diffuse maps.
4. **Technique Block:**
   ```hlsl
   technique my_custom_shader
   {
       pass P0
       {
           VertexShader = compile vs_2_0 vs_my_custom();
           PixelShader  = compile PS_2_X ps_my_custom();
       }
   }
   ```
   *(Check local `mb_src.fx` to see whether techniques use `PS_2_X`, `ps_2_a`, `ps_2_b`, or `ps_2_0`, and whether uniform compile-time bool parameters are passed via `vs_foo(true)` / `ps_foo(false)`.)*

## 3. Crucial Warband Shader Rules

- **Do NOT modify `fx_configuration.h`:** Application-bound registers and defines are hardcoded by the Warband executable.
- **No arbitrary CPU uniforms:** You cannot invent a new `float g_MyScriptVar;` and set it from `module_scripts.py` in stock Warband. You must work with the uniforms, vertex colors, UV channels, material parameters (`vMaterialColor`, `vSpecularColor`, `fMaterialPower`), and texture maps the engine already sends (or verify if WSE2/custom engine hooks exist in this workspace).
- **Plants are merged:** the engine merges all flora of a scene (grass, bushes, trees) into big meshes in world coordinates. In their vertex shaders `matWorld` has no position and `vPosition.z` is terrain height plus plant height. The height above the foot is in the vertex alpha, written by `tools/flora_wind_height.py` and read by `GetPlantHeight`; run the tool after adding or changing plant meshes. Never scale a movement by `vPosition.z` directly.
- **Skinned vs. Unskinned variants:** Meshes with skeletal animation (armor, horses, bodies) require a skinned vertex shader path (or `shf_uses_skinning` + Alternative Technique in the `.brf`). Check how neighboring techniques in `mb_src.fx` handle `use_skinning` / `_skin`.
- **`mb_src.fx` vs. `postFX.fx`:**
  - `mb_src.fx` compiles to binary `mb.fx` via `fxc.exe` for world, character, map, water, sky, and UI shaders.
  - `postFX.fx` handles fullscreen post-processing (e.g., `FinalScenePassPS`, HDR, DoF) and is compiled by the engine at startup. Check it with the `postFX.fx` command in `AGENTS.md`.
  - `mb_src_backup.fx` and `mb_src_stochastic.fx` are not built by the documented commands. Do not edit them unless asked.

## 4. Mandatory Workflow

1. **Inspect local files first:**
   - Read `fx_configuration.h` and the top declarations/structs of `mb_src.fx` to verify exact sampler names, globals, `#define` macros, and vertex structs.
   - Find the closest existing Vanilla/mod shader in `mb_src.fx` to the effect you want and use its input/output/gamma/fog conventions as your base.
2. **Edit cleanly & guard new code:**
   - Keep changes localized to new functions/techniques or clearly commented edits inside existing ones.
   - Watch for DX9 type strictness (explicit `float4(...)`, `mul(...)` matrix order, `clip(...)` instead of `discard` if matching `mb_src.fx` style).
3. **Compile & verify:**
   - Run the one-shot `fxc.exe` command for the edited file from "Shader Rules" in `AGENTS.md` (not `compile_fx.bat`, which loops forever) and check every `error X...` and warning (especially instruction slot limits like `error X5608` / `X5609`).
   - Remind the user if a **new `technique`** also needs to be registered in a `.brf` file (via OpenBRF) before materials can use it.

For `fxc.exe` compilation flags, `Ctrl+F` live-reload behavior, and `.brf` shader registration fields, see [pipeline-and-brf.md](references/pipeline-and-brf.md).