# Warband BRF format

Little endian. Source: Swyter's 010 Editor template `mab_brf_file.bt` (github.com/Swyter/mab-tools), checked by round trip against all 109 BRF files of this mod.

**tag** = `u32 length` + that many bytes (latin-1), no terminator.

The file is a sequence of chunks, each `tag` + data, ending with the tag `end`:

| Tag | Data |
|-----|------|
| `rfver ` (with trailing space) | `u32 version` (1 = Warband). First chunk of Warband files. |
| `texture` | `u32 count`, then per entry: `tag name` (with `.dds`), `u32 flags` |
| `shader` | `u32 count`, then: `tag name`, `u32 flags`, `u32 zero`, `tag technique`, `u32 alt_count`, `alt_count × tag`, `u32 n`, `n × (i32 map, u32 color_op, u32 alpha_op, u32 flags)` |
| `material` | `u32 count`, then: `tag name`, `u32 flags`, `tag shader`, `tag diffuse_a`, `tag diffuse_b`, `tag bump`, `tag environ`, `tag specular` (`none` if unused), `f32 coeff`, `3 × f32 specular rgb` |
| `mesh` | name, flags, material, positions, bone influences, vertex frames, vertices (size depends on flags `0x20000` Warband format / `0x10000` tangents), triangles |
| `body` | name, then a body part: `composite` / `sphere` / `capsule` / `face` / `manifold` |
| `skeleton`, `skeleton_anim` | bones / animation frames |

## Texture flags (selection)
`0x2` force high resolution, `0x8` language dependent, `0x10` HDR only, `0x20` no HDR, bits 12–15 / 16–19 size limits U/V, `0x100000` / `0x200000` clamp U/V, bits 24–27 animation frames (`<name>_<n>.dds`).

## Material flags (selection)
`0x1` no fog, `0x2` no lighting, `0x8` no z-write, `0x10` no depth test, `0x20` specular, bits 8–10 transparency (0 opaque, 1 blend, 2 additive, 3 multiply, 7 auto), bits 12–13 alpha test, `0x10000` render first, `0x20000` origin at camera, bits 24–27 render order.

Examples in this mod: UI pictures use `simple_shader` or `no_shade` with flags `0x300` (transparency field = 3) and only `diffuse_a`. When in doubt, copy the flags of a comparable material with `--like` instead of composing them.
