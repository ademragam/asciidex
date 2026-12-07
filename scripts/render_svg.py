"""Render asciidex sprites and terminal output as SVG.

Usage: PYTHONPATH=src python3 scripts/render_svg.py gallery docs/evolution.svg docs/evolution-dark.svg
       PYTHONPATH=src python3 scripts/render_svg.py terminal docs/terminal-light.svg docs/terminal-dark.svg
       PYTHONPATH=src python3 scripts/render_svg.py evolve docs/evolve-dark.svg docs/evolve-light.svg
       PYTHONPATH=src python3 scripts/render_svg.py logo docs/logo.svg
       PYTHONPATH=src python3 scripts/render_svg.py show bulbasaur docs/bulbasaur.svg docs/bulbasaur-light.svg
"""

from __future__ import annotations

import re
import subprocess
import sys
from html import escape
from itertools import groupby
from pathlib import Path

from asciidex.dex import Entry, evolution_line, find, load_all
from asciidex.render import Style, card, evolution_frames, logo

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


def window_controls(*, x: float, y: float, r: float, gap: float) -> str:
    """Red, yellow and green macOS-style window buttons, left to right."""
    return "".join(
        f'<circle cx="{x + i * gap:g}" cy="{y:g}" r="{r:g}" fill="{color}"/>'
        for i, color in enumerate(("#ff5f57", "#febc2e", "#28c840"))
    )


def draw_lines(lines: list[str], top: float, fg_default: str) -> list[str]:
    """SVG elements for ANSI-colored lines: half blocks as merged rects, glyphs as text."""
    out = []
    half = LINE_H / 2
    for row, line in enumerate(lines):
        y = top + row * LINE_H
        runs: list[list] = []  # [first column, length, y offset, height, color]
        glyphs = []
        col = 0
        for chunk, fg, bg, bold in spans(line):
            for i, ch in enumerate(chunk):
                c = col + i
                if ch in "▀▄█":
                    top_color = fg if ch in "▀█" else bg
                    bottom_color = fg if ch in "▄█" else bg
                    cells = [(top_color, 0, half), (bottom_color, half, half)]
                elif bg:
                    cells = [(bg, 0, LINE_H)]
                else:
                    cells = []
                for color, dy, h in cells:
                    if not color:
                        continue
                    last = next((r for r in reversed(runs) if r[2] == dy and r[3] == h), None)
                    if last and last[4] == color and last[0] + last[1] == c:
                        last[1] += 1
                    else:
                        runs.append([c, 1, dy, h, color])
                if ch not in "▀▄█" and not ch.isspace():
                    weight = ' font-weight="bold"' if bold else ""
                    glyphs.append(f'<text x="{PAD + c * CHAR_W:.1f}" y="{y + 13}" '
                                  f'fill="{fg or fg_default}"{weight}>{escape(ch)}</text>')
            col += len(chunk)
        for c, n, dy, h, color in runs:
            out.append(f'<rect x="{PAD + c * CHAR_W:.1f}" width="{n * CHAR_W + 0.3:.1f}" '
                       f'y="{y + dy:.1f}" height="{h + 0.3:.1f}" fill="{color}"/>')
        out += glyphs
    return out


def frame(text: str, prompt: str, dark: bool) -> tuple[list[str], int, int, str, str]:
    """Measure a terminal screen and draw its lines, without the outer svg element."""
    lines = text.split("\n")
    cols = max(len(prompt), *(len(ANSI.sub("", line)) for line in lines))
    content_top = TOP + LINE_H + 8 if prompt else TOP
    width = round(cols * CHAR_W + 2 * PAD)
    height = len(lines) * LINE_H + content_top + PAD
    fg_default, bg_default = (DEFAULT_FG, BG) if dark else ("#25332b", "#f8faf5")
    return draw_lines(lines, content_top, fg_default), width, height, fg_default, bg_default


def window(width: int, height: int, prompt: str, fg: str, bg: str, body: list[str],
           style: str = "", label: str = "") -> str:
    aria = f' role="img" aria-label="{escape(label)}"' if label else ""
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}"{aria}>',
        *([f"<style>{style}</style>"] if style else []),
        f'<rect width="{width}" height="{height}" rx="10" fill="{bg}"/>',
        window_controls(x=20, y=17, r=5, gap=16),
        '<g font-family="SFMono-Regular,Menlo,Consolas,monospace" font-size="14" '
        'shape-rendering="crispEdges">',
    ]
    if prompt:
        out.append(f'<text x="{PAD}" y="{TOP + LINE_H - 3}" fill="{fg}" '
                   f'font-weight="bold">{escape(prompt)}</text>')
    out += body + ["</g>", "</svg>"]
    return "\n".join(out) + "\n"


def to_svg(text: str, *, dark: bool = True, prompt: str = "") -> str:
    body, width, height, fg, bg = frame(text, prompt, dark)
    return window(width, height, prompt, fg, bg, body)


def animate(frames: list[tuple[str, float]], *, dark: bool, prompt: str, label: str) -> str:
    """Play terminal frames once, then keep the last one on screen.

    Each distinct screen is drawn once and switched on and off with CSS, so the
    file stays small. Without animation (or with reduced motion) the last frame shows.
    """
    total = sum(seconds for _, seconds in frames)
    unique: dict[str, list[tuple[float, float]]] = {}
    at = 0.0
    for text, seconds in frames:
        unique.setdefault(text, []).append((at / total * 100, (at + seconds) / total * 100))
        at += seconds
    last = frames[-1][0]
    drawn = {text: frame(text, prompt, dark) for text in unique}
    width = max(d[1] for d in drawn.values())
    height = max(d[2] for d in drawn.values())
    fg, bg = next(iter(drawn.values()))[3:]
    css, body = [], []
    for n, (text, spans_) in enumerate(unique.items()):
        # step-end holds each keyframe's value until the next one: hard cuts, no fades.
        keys = [] if spans_[0][0] == 0 else ["0%{opacity:0}"]
        for start, end in spans_:
            keys.append(f"{start:.3f}%{{opacity:1}}")
            if end < 100:
                keys.append(f"{end:.3f}%{{opacity:0}}")
        keys.append("100%{opacity:1}" if text == last else "100%{opacity:0}")
        css.append(f"@keyframes f{n}{{{' '.join(keys)}}}"
                   f".f{n}{{animation:f{n} {total:.2f}s step-end 1 both}}")
        body.append(f'<g class="f{n}" opacity="{1 if text == last else 0}">')
        body += drawn[text][0]
        body.append("</g>")
    css.append("@media (prefers-reduced-motion:reduce){g[class]{animation:none!important}}")
    return window(width, height, prompt, fg, bg, body, "".join(css), label)


def gallery(entries: list[Entry], *, dark: bool) -> str:
    frame, surface, rule, muted, text = (
        ("#161e1c", "#35473e", "#62766b", "#bad2c3", "#f1f8f2") if dark else
        ("#dce8df", "#f7faf4", "#ceddd1", "#42665a", "#17362f")
    )
    panel = 274
    scale = min(6, (panel - 32) // max(entry.width for entry in entries),
                164 // max(entry.height for entry in entries))
    width = 24 + len(entries) * (panel + 12)
    bar = 30  # title bar with window buttons above the panels
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{294 + bar}" '
        f'viewBox="0 0 {width} {294 + bar}">',
        f'<rect width="100%" height="100%" rx="18" fill="{frame}"/>',
        window_controls(x=26, y=24, r=6, gap=20),
        f'<g font-family="ui-monospace, Menlo, Consolas, monospace" '
        f'transform="translate(0 {bar})">',
    ]
    for index, entry in enumerate(entries):
        x = 18 + index * (panel + 12)
        origin_x = x + (panel - entry.width * scale) // 2
        origin_y = 226 - entry.height * scale
        pixels: dict[str, list[str]] = {}
        for row, line in enumerate(entry.sprite):
            column = 0
            for key, group in groupby(line):
                run = len(list(group))
                if key != ".":
                    pixels.setdefault(key, []).append(f"M{column} {row}h{run}v1h-{run}z")
                column += run

        out.extend([
            f'<rect x="{x}" y="18" width="{panel}" height="258" rx="10" fill="{surface}"/>',
            f'<text x="{x + 16}" y="48" font-size="17" fill="{muted}">#{entry.number:04d}</text>',
            f'<path d="M{x + 16} 240h{panel - 32}" stroke="{rule}"/>',
            f'<text x="{x + 16}" y="264" font-size="23" font-weight="bold" '
            f'fill="{text}">{escape(entry.name)}</text>',
            f'<g transform="translate({origin_x} {origin_y}) scale({scale})" '
            'shape-rendering="crispEdges">',
        ])
        for key, runs in pixels.items():
            out.append(f'<path fill="{entry.palette[key]}" d="{"".join(runs)}"/>')
        out.append("</g>")
    out.extend(["</g>", "</svg>"])
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    if argv[0] == "gallery":
        entries = [entry for entry in load_all() if 1 <= entry.number <= 3]
        Path(argv[1]).write_text(gallery(entries, dark=False), encoding="utf-8")
        Path(argv[2]).write_text(gallery(entries, dark=True), encoding="utf-8")
        return 0

    if argv[0] == "evolve":
        entries = load_all()
        line = evolution_line(find("bulbasaur", entries), entries)
        label = "asciidex evolve: " + " evolves into ".join(entry.name for entry in line)
        # A white flash disappears on a light page, so the light preview flashes dark.
        for target, dark, flash in ((argv[1], True, "#ffffff"), (argv[2], False, "#25332b")):
            frames = evolution_frames(line, Style("truecolor"), flash=flash)
            Path(target).write_text(animate(frames, dark=dark, prompt="$ asciidex evolve bulbasaur",
                                            label=label), encoding="utf-8")
        return 0

    if argv[0] == "terminal":
        config = Path(__file__).resolve().parents[1] / "docs" / "fastfetch-demo.jsonc"
        lines = subprocess.run(
            [sys.executable, "-m", "asciidex", "--color", "truecolor", "fetch", "bulbasaur",
             "--art", "asciidex", "--config", str(config)],
            check=True, capture_output=True, encoding="utf-8",
        ).stdout.splitlines()
        while lines and not ANSI.sub("", lines[-1]).strip():
            lines.pop()
        text = "\n".join(lines)
        prompt = "$ asciidex fetch bulbasaur"
        Path(argv[1]).write_text(to_svg(text, dark=False, prompt=prompt), encoding="utf-8")
        Path(argv[2]).write_text(to_svg(text, dark=True, prompt=prompt), encoding="utf-8")
        return 0

    style = Style("truecolor")
    if argv[0] == "logo":
        text, target = logo(style), argv[1]
        prompt = ""
    else:
        entry = find(argv[1], load_all())
        text, target = card(entry, style), argv[2]
        prompt = f"$ asciidex show {entry.slug}"
        if len(argv) > 3:
            Path(argv[3]).write_text(to_svg(text, dark=False, prompt=prompt), encoding="utf-8")
    with open(target, "w", encoding="utf-8") as fh:
        fh.write(to_svg(text, prompt=prompt))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
