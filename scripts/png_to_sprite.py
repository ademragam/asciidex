"""Turn your own pixel-art PNG into an asciidex sprite.

Draw the Pokémon in any pixel editor (Piskel, Aseprite, LibreSprite, ...),
export a PNG with a transparent background, then run:

    python3 scripts/png_to_sprite.py drawing.png src/asciidex/data/pokemon/0004-charmander

This writes sprite.txt and the matching palette into entry.json. If you
exported the drawing scaled up (e.g. 4x), pass --scale 4.

Only convert art you made yourself: traced, downloaded or official artwork
is not accepted (see CONTRIBUTING.md).
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path

LETTERS = "kwrgbyopcmtnslehdafijquvxzKWRGBYOPCMTNSLEHDAFIJQUVXZ0123456789"
MAX_SIZE = 64


def read_png(path: Path) -> list[list[tuple[int, int, int, int]]]:
    """Decode a non-interlaced 8-bit PNG into rows of RGBA tuples."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    pos, idat, plte, trns = 8, b"", b"", b""
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            plte = body
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat += body
    if depth != 8 or interlace:
        raise ValueError("export as 8-bit, non-interlaced PNG")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = width * channels
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(height):
        kind, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - channels] if x >= channels else 0
            b = prev[x]
            c = prev[x - channels] if x >= channels else 0
            if kind == 1:
                line[x] = (line[x] + a) & 255
            elif kind == 2:
                line[x] = (line[x] + b) & 255
            elif kind == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif kind == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        pixels = []
        for x in range(width):
            px = line[x * channels:(x + 1) * channels]
            if ctype == 6:
                pixels.append(tuple(px))
            elif ctype == 2:
                pixels.append((*px, 255))
            elif ctype == 3:
                idx = px[0]
                alpha = trns[idx] if idx < len(trns) else 255
                pixels.append((*plte[idx * 3:idx * 3 + 3], alpha))
            elif ctype == 4:
                pixels.append((px[0], px[0], px[0], px[1]))
            else:
                pixels.append((px[0], px[0], px[0], 255))
        rows.append(pixels)
    return rows


def convert(rows, scale: int) -> tuple[list[str], dict[str, str]]:
    rows = [row[::scale] for row in rows[::scale]]
    colors: dict[tuple[int, int, int], str] = {}
    sprite = []
    for row in rows:
        line = ""
        for r, g, b, a in row:
            if a < 128:
                line += "."
                continue
            if (r, g, b) not in colors:
                if len(colors) == len(LETTERS):
                    raise ValueError(f"more than {len(LETTERS)} colors - reduce the palette")
                colors[(r, g, b)] = LETTERS[len(colors)]
            line += colors[(r, g, b)]
        sprite.append(line.rstrip("."))
    while sprite and not sprite[0]:
        sprite.pop(0)
    while sprite and not sprite[-1]:
        sprite.pop()
    left = min(len(r) - len(r.lstrip(".")) for r in sprite if r)
    sprite = [r[left:] for r in sprite]
    palette = {v: "#{:02x}{:02x}{:02x}".format(*k) for k, v in colors.items()}
    return sprite, palette


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Convert your own pixel-art PNG to a sprite.")
    parser.add_argument("png", type=Path)
    parser.add_argument("entry", type=Path, help="the entry folder, e.g. .../0004-charmander")
    parser.add_argument("--scale", type=int, default=1, help="export scale of the PNG")
    args = parser.parse_args(argv)

    sprite, palette = convert(read_png(args.png), args.scale)
    width, height = max(map(len, sprite)), len(sprite)
    if width > MAX_SIZE or height > MAX_SIZE:
        print(f"Sprite is {width}x{height}; the limit is {MAX_SIZE}x{MAX_SIZE}. Use --scale?")
        return 1
    (args.entry / "sprite.txt").write_text("\n".join(sprite) + "\n", encoding="utf-8")
    meta_path = args.entry / "entry.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    meta["palette"] = palette
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote a {width}x{height} sprite with {len(palette)} colors to {args.entry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
