"""Render asciidex output to an SVG "terminal screenshot" for the README.

Usage: PYTHONPATH=src python3 scripts/render_svg.py logo docs/logo.svg
       PYTHONPATH=src python3 scripts/render_svg.py show bulbasaur docs/bulbasaur.svg
"""

from __future__ import annotations

import re
import sys
from html import escape

from asciidex.dex import find, load_all
from asciidex.render import card, logo

CHAR_W, LINE_H, PAD = 8.4, 17, 24
DEFAULT_FG, BG = "#d7dae0", "#16181d"
ANSI = re.compile(r"\x1b\[([\d;]*)m")


def xterm(n: int) -> str:
    base = ["#000000", "#cd0000", "#00cd00", "#cdcd00", "#0000ee", "#cd00cd",
            "#00cdcd", "#e5e5e5", "#7f7f7f", "#ff0000", "#00ff00", "#ffff00",
            "#5c5cff", "#ff00ff", "#00ffff", "#ffffff"]
    if n < 16:
        return base[n]
    if n < 232:
        n -= 16
        steps = [0, 95, 135, 175, 215, 255]
        r, g, b = steps[n // 36], steps[n // 6 % 6], steps[n % 6]
        return f"#{r:02x}{g:02x}{b:02x}"
    v = 8 + (n - 232) * 10
    return f"#{v:02x}{v:02x}{v:02x}"


def spans(line: str):
    fg, bg, bold, pos = None, None, False, 0
    for m in ANSI.finditer(line + "\x1b[m"):
        if m.start() > pos:
            yield line[pos:m.start()], fg, bg, bold
        codes = [int(c) for c in m.group(1).split(";") if c] or [0]
        i = 0
        while i < len(codes):
            c = codes[i]
            if c == 0:
                fg, bg, bold = None, None, False
            elif c == 1:
                bold = True
            elif c in (38, 48) and codes[i + 1] == 5:
                if c == 38:
                    fg = xterm(codes[i + 2])
                else:
                    bg = xterm(codes[i + 2])
                i += 2
            i += 1
        pos = m.end()


def to_svg(text: str) -> str:
    lines = text.split("\n")
    width = max(len(ANSI.sub("", l)) for l in lines) * CHAR_W + 2 * PAD
    height = len(lines) * LINE_H + 2 * PAD + 20
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height}" '
        f'viewBox="0 0 {width:.0f} {height}">',
        f'<rect width="100%" height="100%" rx="10" fill="{BG}"/>',
        '<circle cx="20" cy="18" r="5" fill="#ff5f57"/>'
        '<circle cx="36" cy="18" r="5" fill="#febc2e"/>'
        '<circle cx="52" cy="18" r="5" fill="#28c840"/>',
        '<g font-family="SFMono-Regular,Menlo,Consolas,monospace" font-size="14">',
    ]
    for row, line in enumerate(lines):
        y = PAD + 20 + row * LINE_H
        col = 0
        for chunk, fg, bg, bold in spans(line):
            x = PAD + col * CHAR_W
            if bg:
                out.append(f'<rect x="{x:.1f}" y="{y - 13}" width="{len(chunk) * CHAR_W:.1f}" '
                           f'height="{LINE_H}" fill="{bg}"/>')
            weight = ' font-weight="bold"' if bold else ""
            for run in re.finditer(r"\S+", chunk):
                xs = " ".join(f"{PAD + (col + run.start() + i) * CHAR_W:.1f}"
                              for i in range(len(run.group())))
                out.append(f'<text x="{xs}" y="{y}" fill="{fg or DEFAULT_FG}"{weight}>'
                           f'{escape(run.group())}</text>')
            col += len(chunk)
    out += ["</g>", "</svg>"]
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    if argv[0] == "logo":
        text, target = logo(color=True), argv[1]
    else:
        entry = find(argv[1], load_all())
        text, target = card(entry, color=True), argv[2]
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(to_svg(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
