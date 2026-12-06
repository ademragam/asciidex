"""Turn entries into framed, colored terminal output.

Sprites are drawn with half blocks: one terminal cell shows two pixels,
the upper one as the foreground of ``▀`` and the lower one as its background.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass

from .dex import TRANSPARENT, Entry
from .palette import TYPE_COLORS, hex_to_rgb, rgb_to_256

RESET = "\x1b[0m"
COLOR_MODES = ("truecolor", "256", "none")

LOGO = (
    "                   _  _      _",
    "  __ _  ___   ___ (_)(_)  __| |  ___ __  __",
    r" / _` |/ __| / __|| || | / _` | / _ \\ \/ /",
    r"| (_| |\__ \| (__ | || || (_| ||  __/ >  <",
    r" \__,_||___/ \___||_||_| \__,_| \___|/_/\_\ ",
)
LOGO_GRADIENT = ("#a4e86c", "#7fd46a", "#5fc08a", "#58b3a8", "#5aa0c8")
MUTED = "#7a828e"
TEXT = "#e6e9ef"


@dataclass(frozen=True)
class Border:
    tl: str
    tr: str
    bl: str
    br: str
    h: str
    v: str
    lt: str
    rt: str


BORDERS = {
    "round": Border("╭", "╮", "╰", "╯", "─", "│", "├", "┤"),
    "double": Border("╔", "╗", "╚", "╝", "═", "║", "╠", "╣"),
    "ascii": Border("+", "+", "+", "+", "-", "|", "+", "+"),
}


@dataclass(frozen=True)
class Style:
    mode: str = "truecolor"

    def _code(self, layer: int, color: str) -> str:
        r, g, b = hex_to_rgb(color)
        if self.mode == "truecolor":
            return f"{layer};2;{r};{g};{b}"
        return f"{layer};5;{rgb_to_256(r, g, b)}"

    def paint(self, text: str, fg: str | None = None, bg: str | None = None,
              bold: bool = False) -> str:
        if self.mode == "none" or not text:
            return text
        codes = (["1"] if bold else []) + ([self._code(38, fg)] if fg else [])
        codes += [self._code(48, bg)] if bg else []
        return f"\x1b[{';'.join(codes)}m{text}{RESET}" if codes else text


def visible_len(text: str) -> int:
    out, i = 0, 0
    while i < len(text):
        if text[i] == "\x1b":
            i = text.index("m", i) + 1
            continue
        out += 1
        i += 1
    return out


def sprite_lines(entry: Entry, style: Style) -> list[str]:
    """Render the sprite with half blocks, two pixel rows per line."""
    rows = list(entry.sprite)
    if len(rows) % 2:
        rows.append(TRANSPARENT * entry.width)
    color = entry.palette
    lines = []
    for y in range(0, len(rows), 2):
        line = []
        for top, bottom in zip(rows[y], rows[y + 1]):
            if top == TRANSPARENT and bottom == TRANSPARENT:
                line.append(" ")
            elif style.mode == "none":
                line.append("█" if top != TRANSPARENT and bottom != TRANSPARENT
                            else "▀" if top != TRANSPARENT else "▄")
            elif bottom == TRANSPARENT:
                line.append(style.paint("▀", fg=color[top]))
            elif top == TRANSPARENT:
                line.append(style.paint("▄", fg=color[bottom]))
            else:
                line.append(style.paint("▀", fg=color[top], bg=color[bottom]))
        lines.append("".join(line))
    return lines


def badge(type_name: str, style: Style) -> str:
    if style.mode == "none":
        return f"[{type_name.upper()}]"
    return style.paint(f" {type_name.upper()} ", fg="#ffffff",
                       bg=TYPE_COLORS[type_name], bold=True)


def logo(style: Style) -> str:
    return "\n".join(
        style.paint(line.rstrip(), fg=LOGO_GRADIENT[i % len(LOGO_GRADIENT)], bold=True)
        for i, line in enumerate(LOGO)
    )


def card(entry: Entry, style: Style, border: str = "round") -> str:
    """Render one Pokédex card: sprite on top, facts below."""
    b = BORDERS[border]
    accent = TYPE_COLORS[entry.types[0]]
    inner = max(entry.width, 52) + 6

    def edge(text: str) -> str:
        return style.paint(text, fg=accent)

    def row(content: str = "") -> str:
        pad = inner - visible_len(content)
        return f"{edge(b.v)}{content}{' ' * max(pad, 0)}{edge(b.v)}"

    def rule(left: str, right: str, label: str = "", label_right: str = "") -> str:
        fill = inner - visible_len(label) - visible_len(label_right)
        return edge(left) + label + edge(b.h * fill) + label_right + edge(right)

    number = style.paint(f" Nº {entry.number:04d} ", fg=TEXT, bold=True)
    badges = " ".join(badge(t, style) for t in entry.types)
    top = rule(b.tl, b.tr, edge(b.h) + number, " " + badges + " " + edge(b.h))

    pad = (inner - entry.width) // 2
    art = [row(" " * pad + line) for line in sprite_lines(entry, style)]

    name = style.paint(entry.name.upper(), fg=TEXT, bold=True)
    category = style.paint(f"{entry.category} Pokémon", fg=MUTED)
    gap = inner - 4 - visible_len(name) - visible_len(category)
    title = f"  {name}{' ' * gap}{category}  "
    label = lambda text: style.paint(text, fg=MUTED)  # noqa: E731
    facts = (f"  {label('Height')} {entry.height_m:.1f} m"
             f"     {label('Weight')} {entry.weight_kg:.1f} kg")
    desc = [row("  " + line) for line in textwrap.wrap(entry.description, inner - 4)]
    credit = style.paint(f" art by {entry.artist} ", fg=MUTED)

    return "\n".join(
        [top, row()] + art + [row(), rule(b.lt, b.rt), row(title), row(facts), row()]
        + desc + [row(), rule(b.bl, b.br, "", credit + edge(b.h))]
    )


def plain(entry: Entry, style: Style) -> str:
    """Only the sprite, for shell greetings."""
    return "\n".join(line.rstrip() for line in sprite_lines(entry, style))


def table(entries: list[Entry], style: Style) -> str:
    lines = []
    for e in entries:
        badges = " ".join(badge(t, style) for t in e.types)
        number = style.paint(f"Nº {e.number:04d}", fg=MUTED)
        lines.append(f"  {number}  {e.name:<14} {badges}")
    return "\n".join(lines)
