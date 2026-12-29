"""Pictures: their size, so that the page does not jump while loading, and no trace of where a photo was taken."""
from __future__ import annotations

import re
import struct

TYPES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"}


class ImageError(ValueError):
    pass


def prepare(data: bytes, suffix: str) -> tuple[bytes, int, int]:
    """The bytes to publish, the width and the height."""
    try:
        w, h = {".jpg": _jpeg, ".jpeg": _jpeg, ".png": _png, ".gif": _gif, ".webp": _webp, ".svg": _svg}[suffix](data)
        if suffix in (".jpg", ".jpeg"):
            data, turned = strip(data)
            w, h = (h, w) if turned else (w, h)
    except (struct.error, IndexError, KeyError) as e:
        raise ImageError("is not a complete picture") from e
    if not (0 < w <= 20000 and 0 < h <= 20000):
        raise ImageError("has no usable size")
    return data, w, h


def _png(d: bytes) -> tuple[int, int]:
    if d[:8] != b"\x89PNG\r\n\x1a\n":
        raise ImageError("is not a PNG picture")
    return struct.unpack_from(">II", d, 16)


def _gif(d: bytes) -> tuple[int, int]:
    if d[:4] != b"GIF8":
        raise ImageError("is not a GIF picture")
    return struct.unpack_from("<HH", d, 6)


def _webp(d: bytes) -> tuple[int, int]:
    if d[:4] != b"RIFF" or d[8:12] != b"WEBP":
        raise ImageError("is not a WebP picture")
    if d[12:16] == b"VP8X":
        return int.from_bytes(d[24:27], "little") + 1, int.from_bytes(d[27:30], "little") + 1
    if d[12:16] == b"VP8L":
        n = struct.unpack_from("<I", d, 21)[0]
        return (n & 0x3FFF) + 1, (n >> 14 & 0x3FFF) + 1
    w, h = struct.unpack_from("<HH", d, 26)
    return w & 0x3FFF, h & 0x3FFF


def _svg(d: bytes) -> tuple[int, int]:
    text = d[:20000].decode("utf-8", "replace")
    tag = re.search(r"<svg\b[^>]*>", text)
    if not tag:
        raise ImageError("is not an SVG picture")
    size = [re.search(rf"""\s{k}=["'](\d+(?:\.\d+)?)(?:px)?["']""", tag[0]) for k in ("width", "height")]
    if all(size):
        return round(float(size[0][1])), round(float(size[1][1]))
    box = re.search(r"""viewBox=["']\s*[-\d.]+[ ,]+[-\d.]+[ ,]+(\d+(?:\.\d+)?)[ ,]+(\d+(?:\.\d+)?)""", tag[0])
    if not box:
        raise ImageError("has neither a size nor a viewBox")
    return round(float(box[1])), round(float(box[2]))


def _segments(d: bytes):
    """(marker, start, end) of every part of a JPEG before the picture itself."""
    if d[:2] != b"\xff\xd8":
        raise ImageError("is not a JPEG picture")
    at = 2
    while True:
        if d[at] != 0xFF:
            raise ImageError("is not a complete picture")
        while d[at + 1] == 0xFF:
            at += 1
        marker, size = d[at + 1], struct.unpack_from(">H", d, at + 2)[0]
        if size < 2 or at + 2 + size > len(d):
            raise ImageError("is not a complete picture")
        yield marker, at, at + 2 + size
        if marker == 0xDA:
            return
        at += 2 + size


def _jpeg(d: bytes) -> tuple[int, int]:
    for marker, at, _ in _segments(d):
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack_from(">HH", d, at + 5)
            return w, h
    raise ImageError("has no size")


def strip(d: bytes) -> tuple[bytes, bool]:
    """Without place, time, camera and comments. Only which side is up is kept. Also says whether the picture lies on its side."""
    out, turn, rest = [b"\xff\xd8"], 1, len(d)
    for marker, at, end in _segments(d):
        rest = at
        if marker == 0xDA:
            break
        if marker == 0xE1 and d[at + 4:at + 10] == b"Exif\0\0":
            turn = _turn(d[at + 10:end])
        if marker in (0xE1, 0xED, 0xFE):            # Exif and XMP, IPTC, comment
            continue
        out.append(d[at:end])
    if turn != 1:
        tiff = b"MM\0*" + struct.pack(">IHHHIHHI", 8, 1, 0x0112, 3, 1, turn, 0, 0)
        place = 2 if len(out) > 1 and out[1][:2] == b"\xff\xe0" else 1
        out.insert(place, b"\xff\xe1" + struct.pack(">H", len(tiff) + 8) + b"Exif\0\0" + tiff)
    last = d.rfind(b"\xff\xd9")
    return b"".join(out) + d[rest:last + 2 if last > rest else len(d)], turn >= 5


def _turn(tiff: bytes) -> int:
    order = {b"II": "<", b"MM": ">"}.get(tiff[:2])
    if not order:
        return 1
    try:
        at = struct.unpack_from(order + "I", tiff, 4)[0]
        for i in range(min(struct.unpack_from(order + "H", tiff, at)[0], 200)):
            tag, _, _, value = struct.unpack_from(order + "HHIH", tiff, at + 2 + 12 * i)
            if tag == 0x0112:
                return value if 1 <= value <= 8 else 1
    except struct.error:
        pass
    return 1
