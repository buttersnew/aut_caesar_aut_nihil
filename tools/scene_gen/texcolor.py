"""Average colours of the ground textures, for previews and the colour-map tint.

Each ground spec in Data/ground_specs.txt names a material; the material (in a BRF) names its
diffuse texture.  The average colour of a DDS is read from its smallest mip level, so this is fast
and needs no image library.  DXT1, DXT3, DXT5 and uncompressed 24/32-bit DDS files are supported.

    colours = ground_colours(module)      # {"turf": (r, g, b), ...} for the specs that resolve

    python texcolor.py [<module folder>]  # print them
"""
import os
import struct
import sys

import numpy as np

# ground spec -> diffuse texture, as resolved from the materials in x_materials_flora.brf
# (`brf_tool.py find <material>`).  Used when the BRF lookup is not available.
DIFFUSE = {
    "gray_stone": "rock_b", "brown_stone": "rock_c", "turf": "ground1", "steppe": "dry_grass",
    "snow": "medeterranian_gras", "earth": "ground_earth", "desert": "desert",
    "forest": "ground_forest", "pebbles": "pebbles", "village": "ground_village",
    "path": "ground_path",
}


def _565(c):
    return np.array([((c >> 11) & 31) * 255 // 31, ((c >> 5) & 63) * 255 // 63, (c & 31) * 255 // 31],
                    np.float64)


def _color_block(b, dxt1):
    c0, c1, bits = struct.unpack_from("<HHI", b, 0)
    p0, p1 = _565(c0), _565(c1)
    if dxt1 and c0 <= c1:
        pal = [p0, p1, (p0 + p1) / 2, np.zeros(3)]
    else:
        pal = [p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3]
    return np.mean([pal[(bits >> (2 * i)) & 3] for i in range(16)], axis=0)


def dds_mean(path):
    """Average RGB (0..255) of a DDS, from its smallest mip level of at least 4 x 4."""
    with open(path, "rb") as fh:
        d = fh.read()
    if d[:4] != b"DDS ":
        raise ValueError(f"{path}: not a DDS file")
    h, w = struct.unpack_from("<II", d, 12)
    mips = max(1, struct.unpack_from("<I", d, 28)[0])
    four = d[84:88]
    bits = struct.unpack_from("<I", d, 88)[0]
    rmask, gmask, bmask = struct.unpack_from("<III", d, 92)
    o = 128
    if four in (b"DXT1", b"DXT3", b"DXT5"):
        bs = 8 if four == b"DXT1" else 16
        level = 0
        while level + 1 < mips and max(w >> (level + 1), 1) >= 4 and max(h >> (level + 1), 1) >= 4:
            o += max(1, (max(w >> level, 1) + 3) // 4) * max(1, (max(h >> level, 1) + 3) // 4) * bs
            level += 1
        lw, lh = max(w >> level, 1), max(h >> level, 1)
        n = max(1, (lw + 3) // 4) * max(1, (lh + 3) // 4)
        cols = [_color_block(d[o + i * bs + (bs - 8):o + i * bs + bs], four == b"DXT1") for i in range(n)]
        return tuple(float(v) for v in np.mean(cols, axis=0))
    if bits in (24, 32) and rmask:
        bpp = bits // 8
        level = 0
        while level + 1 < mips and max(w >> (level + 1), 1) >= 4:
            o += max(w >> level, 1) * max(h >> level, 1) * bpp
            level += 1
        lw, lh = max(w >> level, 1), max(h >> level, 1)
        px = np.frombuffer(d[o:o + lw * lh * bpp], np.uint8).reshape(-1, bpp).astype(np.uint32)
        v = sum(px[:, i] << (8 * i) for i in range(bpp))

        def chan(mask):
            shift = (mask & -mask).bit_length() - 1
            return ((v & mask) >> shift).astype(np.float64) * 255.0 / (mask >> shift)
        return float(chan(rmask).mean()), float(chan(gmask).mean()), float(chan(bmask).mean())
    raise ValueError(f"{path}: unsupported DDS format {four!r}/{bits} bit")


def ground_colours(module, native=()):
    """{spec: (r, g, b)} for every spec whose diffuse texture is found (in the module's Textures
    first, then in the folders native, e.g. paths.native_textures(module))."""
    out = {}
    folders = ([os.path.join(module, "Textures")] if module else []) + list(native)
    for spec, tex in DIFFUSE.items():
        for folder in folders:
            p = os.path.join(folder, tex + ".dds")
            if os.path.exists(p):
                try:
                    out[spec] = dds_mean(p)
                except (ValueError, struct.error):
                    pass
                break
    return out


if __name__ == "__main__":
    import paths
    mod = sys.argv[1] if len(sys.argv) > 1 else paths.export_dir()
    for k, v in ground_colours(mod, paths.native_textures(mod)).items():
        print(f"{k:12s} {v[0]:6.1f} {v[1]:6.1f} {v[2]:6.1f}")
