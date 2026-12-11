"""Render asciidex sprites and terminal output as SVG.

Usage: PYTHONPATH=src python3 scripts/render_svg.py gallery docs/dex-light.svg docs/dex-dark.svg
       PYTHONPATH=src python3 scripts/render_svg.py terminal docs/terminal-light.svg docs/terminal-dark.svg
       PYTHONPATH=src python3 scripts/render_svg.py evolve docs/evolve-dark.svg docs/evolve-light.svg
       PYTHONPATH=src python3 scripts/render_svg.py browse docs/browse-dark.svg docs/browse-light.svg
       PYTHONPATH=src python3 scripts/render_svg.py header docs/header-dark.svg docs/header-light.svg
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

from asciidex.browse import State, screen
from asciidex.dex import Entry, evolution_line, family, find, load_all
from asciidex.palette import TYPE_COLORS
from asciidex.render import LOGO_GRADIENT, Style, card, evolution_frames, logo

CHAR_W, LINE_H, PAD, TOP = 8.4, 17, 22, 34
NATIONAL_DEX = 1025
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


def sprite_paths(entry: Entry) -> list[str]:
    """One SVG path per palette color, in sprite pixel units."""
    pixels: dict[str, list[str]] = {}
    for r, line in enumerate(entry.sprite):
        column = 0
        for key, group in groupby(line):
            run = len(list(group))
            if key != ".":
                pixels.setdefault(key, []).append(f"M{column} {r}h{run}v1h-{run}z")
            column += run
    return [f'<path fill="{entry.palette[key]}" d="{"".join(runs)}"/>' for key, runs in pixels.items()]


def header(entries: list[Entry], *, dark: bool, width: int = 960) -> str:
    """The README masthead: the name in the logo gradient over a parade of every sprite."""
    bg, ground, muted = ("#0f1513", "#24322c", "#9fb4a8") if dark else ("#f4f8f1", "#d9e5da", "#4f6b5f")
    gap, side = 10, 40
    scale = min(4, (width - 2 * side - gap * (len(entries) - 1)) / sum(e.width for e in entries))
    parade = sum(e.width for e in entries) * scale + gap * (len(entries) - 1)
    tallest = max(e.height for e in entries) * scale
    base = 150 + tallest
    height = round(base + 34)
    stops = "".join(f'<stop offset="{i / (len(LOGO_GRADIENT) - 1):.2f}" stop-color="{c}"/>'
                    for i, c in enumerate(LOGO_GRADIENT))
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="asciidex: '
        f'{escape(", ".join(e.name for e in entries))}">',
        f'<defs><linearGradient id="g" x1="0" x2="1">{stops}</linearGradient></defs>',
        f'<rect width="{width}" height="{height}" rx="20" fill="{bg}"/>',
        f'<text x="{width / 2:g}" y="86" text-anchor="middle" fill="url(#g)" font-size="64" '
        'font-weight="800" letter-spacing="2" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">'
        'asciidex</text>',
        f'<text x="{width / 2:g}" y="120" text-anchor="middle" fill="{muted}" font-size="17" '
        'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">'
        'hand-drawn pixel Pokémon for your terminal</text>',
        f'<rect x="{side / 2:g}" y="{base - 2:g}" width="{width - side:g}" height="4" rx="2" fill="{ground}"/>',
    ]
    x = (width - parade) / 2
    for entry in entries:
        out.append(f'<g transform="translate({x:.1f} {base - entry.height * scale:.1f}) scale({scale:.3f})" '
                   'shape-rendering="crispEdges">')
        out += sprite_paths(entry)
        out.append("</g>")
        x += entry.width * scale + gap
    out.append("</svg>")
    return "\n".join(out) + "\n"


def lines_of(entries: list[Entry]) -> list[list[Entry]]:
    """Every evolution family in the dex, first stages in dex order, branches included."""
    later = {slug for entry in entries for slug in entry.evolves_to}
    return [family(entry, entries) for entry in entries if entry.slug not in later]


def gallery(rows: list[list[Entry]], *, dark: bool) -> str:
    """A grid of sprite panels, one evolution line per row."""
    frame, surface, rule, muted, text = (
        ("#161e1c", "#35473e", "#62766b", "#bad2c3", "#f1f8f2") if dark else
        ("#dce8df", "#f7faf4", "#ceddd1", "#42665a", "#17362f")
    )
    panel, panel_h, gap = 274, 258, 12
    entries = [entry for row in rows for entry in row]
    scale = min(6, (panel - 32) // max(entry.width for entry in entries),
                164 // max(entry.height for entry in entries))
    width = 24 + max(len(row) for row in rows) * (panel + gap)
    bar = 30  # title bar with window buttons above the panels
    footer = 44
    height = bar + 18 + len(rows) * (panel_h + gap) + 6 + footer
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{escape("asciidex sprites: " + ", ".join(e.name for e in entries))}">',
        f'<rect width="100%" height="100%" rx="18" fill="{frame}"/>',
        window_controls(x=26, y=24, r=6, gap=20),
        f'<g font-family="ui-monospace, Menlo, Consolas, monospace" '
        f'transform="translate(0 {bar})">',
    ]
    for line_index, row in enumerate(rows):
        y = 18 + line_index * (panel_h + gap)
        for index, entry in enumerate(row):
            x = 18 + index * (panel + gap)
            origin_x = x + (panel - entry.width * scale) // 2
            origin_y = y + 208 - entry.height * scale
            out.extend([
                f'<rect x="{x}" y="{y}" width="{panel}" height="{panel_h}" rx="10" fill="{surface}"/>',
                f'<text x="{x + 16}" y="{y + 30}" font-size="17" fill="{muted}">#{entry.number:04d}</text>',
                f'<path d="M{x + 16} {y + 222}h{panel - 32}" stroke="{rule}"/>',
                f'<text x="{x + 16}" y="{y + 246}" font-size="23" font-weight="bold" '
                f'fill="{text}">{escape(entry.name)}</text>',
                f'<g transform="translate({origin_x} {origin_y}) scale({scale})" '
                'shape-rendering="crispEdges">',
            ])
            out += sprite_paths(entry)
            out.append("</g>")
            right = x + panel - 14
            for type_name in reversed(entry.types):
                pill = len(type_name) * 7.2 + 14
                right -= pill
                out.append(f'<rect x="{right:g}" y="{y + 14}" width="{pill:g}" height="22" rx="11" '
                           f'fill="{TYPE_COLORS[type_name]}"/>'
                           f'<text x="{right + pill / 2:g}" y="{y + 29}" font-size="12" font-weight="bold" '
                           f'fill="#ffffff" text-anchor="middle">{type_name.upper()}</text>')
                right -= 6
    count = len(entries)
    out.append(f'<text x="{width / 2:g}" y="{height - bar - footer + 8:g}" text-anchor="middle" font-size="16" '
               f'fill="{muted}">{count} of {NATIONAL_DEX:,} drawn by hand so far. '
               'The next one could be yours.</text>')
    out.extend(["</g>", "</svg>"])
    return "\n".join(out) + "\n"


def browse_frames(entries: list[Entry], columns: int = 100, rows: int = 26) -> list[tuple[str, float]]:
    """The browse screen flipping through the dex, then opening a search."""
    state = State(entries)
    style = Style("truecolor")
    frames = []
    for index in range(len(entries)):
        state.index = index
        frames.append((screen(state, style, "round", columns, rows, brand=False), 1.4))
    state.index = 0
    frames.append((screen(state, style, "round", columns, rows, brand=False), 1.6))
    return frames


def main(argv: list[str]) -> int:
    if argv[0] == "gallery":
        rows = lines_of(load_all())
        Path(argv[1]).write_text(gallery(rows, dark=False), encoding="utf-8")
        Path(argv[2]).write_text(gallery(rows, dark=True), encoding="utf-8")
        return 0

    if argv[0] == "header":
        entries = load_all()
        Path(argv[1]).write_text(header(entries, dark=True), encoding="utf-8")
        Path(argv[2]).write_text(header(entries, dark=False), encoding="utf-8")
        return 0

    if argv[0] == "browse":
        frames = browse_frames(load_all())
        for target, dark in ((argv[1], True), (argv[2], False)):
            Path(target).write_text(animate(frames, dark=dark, prompt="$ asciidex browse",
                                            label="asciidex browse flipping through the dex"),
                                    encoding="utf-8")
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
