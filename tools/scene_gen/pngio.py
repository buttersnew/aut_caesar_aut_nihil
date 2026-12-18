"""Read and write the image formats the scene generator takes and produces.

PNG needs no third-party package: 8/16-bit greyscale, 8-bit RGB/RGBA and palette images are
decoded here, and 8-bit RGB/greyscale or 16-bit greyscale images are written.  GeoTIFF is read
through `tifffile` when it is installed (`pip install tifffile`); nothing else is required.

    img = read_image("dem.tif")        # 2-D (height) or (h, w, 3|4) uint8/uint16
    write_png("out.png", rgb_uint8)    # (h, w, 3) uint8, (h, w) uint8, or (h, w) uint16

Rows run top to bottom and columns left to right, as stored in the file.
"""
import struct
import zlib

import numpy as np

PNG_SIG = b"\x89PNG\r\n\x1a\n"


# --------------------------------------------------------------------------- read

def _chunks(d):
    o = 8
    while o < len(d):
        ln, = struct.unpack_from(">I", d, o)
        typ = d[o + 4:o + 8]
        yield typ, d[o + 8:o + 8 + ln]
        o += 12 + ln


def _unfilter(raw, h, stride, bpp):
    """PNG scanline filters; bpp is the byte distance to the left pixel."""
    out = np.empty((h, stride), np.uint8)
    prev = np.zeros(stride, np.int32)
    rows = memoryview(raw)
    for y in range(h):
        base = y * (stride + 1)
        f = raw[base]
        line = np.frombuffer(rows, np.uint8, stride, base + 1).astype(np.int32)
        if f == 0:
            cur = line
        elif f == 1:                       # Sub
            cur = np.cumsum(line.reshape(-1, bpp), axis=0).ravel() & 0xFF
        elif f == 2:                       # Up
            cur = (line + prev) & 0xFF
        elif f == 3:                       # Average
            buf = bytearray(stride)
            buf[:] = raw[base + 1:base + 1 + stride]
            for i in range(bpp):
                buf[i] = (buf[i] + (prev[i] >> 1)) & 0xFF
            for i in range(bpp, stride):
                buf[i] = (buf[i] + ((buf[i - bpp] + prev[i]) >> 1)) & 0xFF
            cur = np.frombuffer(bytes(buf), np.uint8).astype(np.int32)
        elif f == 4:                       # Paeth
            buf = bytearray(stride)
            buf[:] = raw[base + 1:base + 1 + stride]
            for i in range(bpp):
                buf[i] = (buf[i] + prev[i]) & 0xFF
            for i in range(bpp, stride):
                a, b, c = buf[i - bpp], prev[i], prev[i - bpp]
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                buf[i] = (buf[i] + pred) & 0xFF
            cur = np.frombuffer(bytes(buf), np.uint8).astype(np.int32)
        else:
            raise ValueError(f"unknown PNG filter {f} in row {y}")
        out[y] = cur
        prev = cur
    return out


def read_png(path):
    """Decode a non-interlaced PNG to uint8 or uint16.

    Greyscale gives (h, w), grey+alpha (h, w, 2), RGB (h, w, 3), RGBA (h, w, 4), palette
    (h, w, 3).  16-bit samples are returned as uint16.
    """
    d = open(path, "rb").read()
    if d[:8] != PNG_SIG:
        raise ValueError(f"{path}: not a PNG file")
    w = h = bd = ct = inter = None
    plte = None
    idat = []
    for typ, body in _chunks(d):
        if typ == b"IHDR":
            w, h, bd, ct, _, _, inter = struct.unpack(">IIBBBBB", body)
        elif typ == b"PLTE":
            plte = np.frombuffer(body, np.uint8).reshape(-1, 3)
        elif typ == b"IDAT":
            idat.append(body)
        elif typ == b"IEND":
            break
    if inter:
        raise ValueError(f"{path}: interlaced PNG is not supported")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ct)
    if channels is None:
        raise ValueError(f"{path}: unsupported PNG colour type {ct}")
    if bd not in (8, 16):
        if ct == 3:
            raise ValueError(f"{path}: {bd}-bit palette PNG is not supported")
        raise ValueError(f"{path}: {bd}-bit PNG is not supported")
    stride = (w * channels * bd + 7) // 8
    raw = zlib.decompress(b"".join(idat))
    if len(raw) != (stride + 1) * h:
        raise ValueError(f"{path}: unexpected PNG data length")
    pix = _unfilter(raw, h, stride, max(1, channels * bd // 8))
    if bd == 16:
        arr = pix.view(">u2").reshape(h, w * channels).astype(np.uint16)
    else:
        arr = pix.reshape(h, w * channels)
    arr = arr.reshape(h, w, channels) if channels > 1 else arr.reshape(h, w)
    if ct == 3:
        if plte is None:
            raise ValueError(f"{path}: palette PNG without PLTE")
        arr = plte[arr]
    return arr


def read_image(path):
    """Read a PNG or GeoTIFF.  A multi-page TIFF uses its first page.

    A single-band GeoTIFF with a GDAL nodata value is returned as float64 with NaN where the
    value is nodata; dem.fill_nodata() fills those for heightmaps.
    """
    low = path.lower()
    if low.endswith(".png"):
        return read_png(path)
    if low.endswith((".tif", ".tiff")):
        try:
            import tifffile
        except ImportError:
            raise SystemExit("GeoTIFF input needs the 'tifffile' package: python -m pip install tifffile")
        with tifffile.TiffFile(path) as tf:
            page = tf.pages[0]
            img = page.asarray()
            tag = page.tags.get(42113)              # GDAL_NODATA, stored as text
            nodata = None
            if tag is not None:
                try:
                    nodata = float(str(tag.value).strip("\x00 "))
                except ValueError:
                    nodata = None
        img = np.squeeze(img)
        if img.ndim == 3 and img.shape[-1] not in (3, 4):
            if img.shape[0] in (3, 4):
                img = np.moveaxis(img, 0, -1)        # planar RGB(A) -> interleaved
            else:
                img = img[0]                         # multi-band: first band
        if nodata is not None and img.ndim == 2:
            img = img.astype(np.float64)
            img[img == nodata] = np.nan
        return img
    raise ValueError(f"{path}: unsupported image format (use .png, .tif or .tiff)")


# --------------------------------------------------------------------------- write

def _write_chunks(path, w, h, bd, ct, rows):
    def chunk(typ, body):
        return (struct.pack(">I", len(body)) + typ + body
                + struct.pack(">I", zlib.crc32(typ + body) & 0xFFFFFFFF))
    raw = b"".join(b"\x00" + r for r in rows)
    open(path, "wb").write(PNG_SIG
                           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, bd, ct, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(raw, 6))
                           + chunk(b"IEND", b""))


def write_png(path, img):
    """Write (h,w,3)/(h,w,4) uint8, (h,w) uint8 as greyscale, or (h,w) uint16 as 16-bit grey."""
    img = np.asarray(img)
    if img.dtype == np.uint16:
        if img.ndim != 2:
            raise ValueError("16-bit output must be a single-channel image")
        _write_chunks(path, img.shape[1], img.shape[0], 16, 0,
                      [img[r].astype(">u2").tobytes() for r in range(img.shape[0])])
        return
    if img.dtype != np.uint8:
        raise ValueError("only uint8 and uint16 images can be written")
    if img.ndim == 2:
        _write_chunks(path, img.shape[1], img.shape[0], 8, 0,
                      [img[r].tobytes() for r in range(img.shape[0])])
    elif img.ndim == 3 and img.shape[2] in (3, 4):
        _write_chunks(path, img.shape[1], img.shape[0], 8, 2 if img.shape[2] == 3 else 6,
                      [img[r].tobytes() for r in range(img.shape[0])])
    else:
        raise ValueError("unsupported image shape for PNG output")


def to_rgb(img):
    """Any read image as (h, w, 3) uint8 for previews and classification."""
    img = np.asarray(img)
    if img.ndim == 2:
        img = img.astype(np.float64)
        lo, hi = float(img.min()), float(img.max())
        img = ((img - lo) * (255.0 / (hi - lo)) if hi > lo else img * 0) + 0
        return np.repeat(img.astype(np.uint8)[..., None], 3, axis=2)
    if img.dtype == np.uint16:
        img = (img >> 8).astype(np.uint8)
    if img.shape[2] == 2:
        img = np.repeat(img[..., :1], 3, axis=2)
    return np.ascontiguousarray(img[..., :3], dtype=np.uint8)
