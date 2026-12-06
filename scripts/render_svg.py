"""Render asciidex output to an SVG "terminal screenshot" for the README.

Usage: PYTHONPATH=src python3 scripts/render_svg.py logo docs/logo.svg
       PYTHONPATH=src python3 scripts/render_svg.py show bulbasaur docs/bulbasaur.svg
"""

from __future__ import annotations

import re
import sys
from html import escape

from asciidex.dex import find, load_all
from asciidex.render import Style, card, logo

CHAR_W, LINE_H, PAD, TOP = 8.4, 17, 22, 34
DEFAULT_FG, BG = "#e6e9ef", "#16181d"
ANSI = re.compile(r"\x1b\[([\d;]*)m")


def spans(line: str):
    """Yield (text, fg, bg, bold) runs from a line with truecolor escapes."""
    fg = bg = None
    bold, pos = False, 0
    for m in ANSI.finditer(line + "\x1b[0m"):
        if m.start() > pos:
            yield line[pos:m.start()], fg, bg, bold
        codes = [int(c) for c in m.group(1).split(";") if c] or [0]
        i = 0
        while i < len(codes):
            c = codes[i]
            if c == 0:
                fg = bg = None
                bold = False
            elif c == 1:
                bold = True
            elif c in (38, 48) and codes[i + 1] == 2:
                color = "#{:02x}{:02x}{:02x}".format(*codes[i + 2:i + 5])
                fg, bg = (color, bg) if c == 38 else (fg, color)
                i += 4
            i += 1
        pos = m.end()


def to_svg(text: str) -> str:
    lines = text.split("\n")
    cols = max(len(ANSI.sub("", line)) for line in lines)
    width = round(cols * CHAR_W + 2 * PAD)
    height = len(lines) * LINE_H + TOP + PAD
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        f'<rect width="100%" height="100%" rx="10" fill="{BG}"/>',
        '<circle cx="20" cy="17" r="5" fill="#ff5f57"/>'
        '<circle cx="36" cy="17" r="5" fill="#febc2e"/>'
        '<circle cx="52" cy="17" r="5" fill="#28c840"/>',
        '<g font-family="SFMono-Regular,Menlo,Consolas,monospace" font-size="14" '
        'shape-rendering="crispEdges">',
    ]
    for row, line in enumerate(lines):
        y = TOP + row * LINE_H
        col = 0
        for chunk, fg, bg, bold in spans(line):
            for i, ch in enumerate(chunk):
                x = PAD + (col + i) * CHAR_W
                cell = f'x="{x:.1f}" width="{CHAR_W + 0.3:.1f}"'
                half = LINE_H / 2
                if ch in "▀▄█":
                    top = fg if ch in "▀█" else bg
                    bottom = fg if ch in "▄█" else bg
                    for color, dy in ((top, 0), (bottom, half)):
                        if color:
                            out.append(f'<rect {cell} y="{y + dy:.1f}" height="{half + 0.3:.1f}" '
                                       f'fill="{color}"/>')
                    continue
                if bg:
                    out.append(f'<rect {cell} y="{y}" height="{LINE_H}" fill="{bg}"/>')
                if not ch.isspace():
                    weight = ' font-weight="bold"' if bold else ""
                    out.append(f'<text x="{x:.1f}" y="{y + 13}" fill="{fg or DEFAULT_FG}"'
                               f'{weight}>{escape(ch)}</text>')
            col += len(chunk)
    out += ["</g>", "</svg>"]
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    style = Style("truecolor")
    if argv[0] == "logo":
        text, target = logo(style), argv[1]
    else:
        text, target = card(find(argv[1], load_all()), style), argv[2]
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(to_svg(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
