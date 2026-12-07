"""Turn entries into framed, colored terminal output.

Sprites are drawn with half blocks: one terminal cell shows two pixels,
the upper one as the foreground of ``▀`` and the lower one as its background.
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, replace
from itertools import zip_longest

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
SHADOW = "#3a4150"
FLASH = "#ffffff"
FLASH_HOLD = 0.6  # seconds per silhouette; well under three flashes a second


@dataclass(frozen=True)
class Border:
    tl: str
    tr: str
    bl: str
    br: str
    h: str
    v: str


BORDERS = {
    "round": Border("╭", "╮", "╰", "╯", "─", "│"),
    "double": Border("╔", "╗", "╚", "╝", "═", "║"),
    "ascii": Border("+", "+", "+", "+", "-", "|"),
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


def card(entry: Entry, style: Style, border: str = "round", *, columns: int = 80) -> str:
    """Render the sprite beside the facts, stacking them on narrow terminals."""
    b = BORDERS[border]
    accent = TYPE_COLORS[entry.types[0]]
    sprite_width = entry.width
    margin, gap = 2, 4
    types = " ".join(badge(t, style) for t in entry.types)
    available = columns - 2 * (margin + 1)
    info_width = min(40, available - sprite_width - gap)
    side_by_side = info_width >= 28
    if side_by_side:
        width = sprite_width + gap + info_width
    else:
        # shortcut: keep the original sprite width, scale only if ultra-narrow terminals need support.
        width = info_width = max(sprite_width, min(40, available), visible_len(types))
        margin = min(margin, max(0, (columns - width - 2) // 2))

    art = sprite_lines(entry, style)
    heading = f"{entry.name}  #{entry.number:04d}"
    measurements = f"Height {entry.height_m:.1f} m   Weight {entry.weight_kg:.1f} kg"
    info = [
        *(style.paint(line, bold=True) for line in textwrap.wrap(heading, info_width)),
        types,
        *textwrap.wrap(f"{entry.category} Pokémon", info_width),
        "",
        *textwrap.wrap(measurements, info_width),
        "",
        *textwrap.wrap(entry.description, info_width),
        "",
        *(style.paint(line, fg=MUTED) for line in textwrap.wrap(f"Art by {entry.artist}", info_width)),
    ]

    if side_by_side:
        height = max(len(art), len(info))
        art = [""] * ((height - len(art)) // 2) + art
        info = [""] * ((height - len(info)) // 2) + info
        rows = [
            left + " " * (sprite_width + gap - visible_len(left)) + right
            for left, right in zip_longest(art, info, fillvalue="")
        ]
    else:
        indent = " " * ((width - sprite_width) // 2)
        rows = [indent + line for line in art] + [""] + info

    edge = style.paint(b.v, fg=accent)
    padding = " " * margin
    rule = b.h * (width + margin * 2)
    body = [edge + padding + line + " " * (width - visible_len(line)) + padding + edge
            for line in ["", *rows, ""]]
    return "\n".join([style.paint(b.tl + rule + b.tr, fg=accent), *body,
                      style.paint(b.bl + rule + b.br, fg=accent)])


def plain(entry: Entry, style: Style) -> str:
    """Only the sprite, for shell greetings."""
    return "\n".join(line.rstrip() for line in sprite_lines(entry, style))


def recolor(entry: Entry, color: str) -> Entry:
    """The same entry with every pixel in one color."""
    return replace(entry, palette={key: color for key in entry.palette})


def silhouette(entry: Entry, style: Style, color: str = SHADOW) -> str:
    """The sprite in a single color, for the guessing game."""
    return plain(recolor(entry, color), style)


def evolution_frames(line: list[Entry], style: Style, border: str = "round",
                     flash: str = FLASH) -> list[tuple[str, float]]:
    """(card, seconds) pairs: each stage holds, turns into its silhouette, then the next one's.

    One calm silhouette per stage keeps the change readable and avoids rapid
    flashing, which can be uncomfortable or unsafe for photosensitive viewers.
    """
    frames = [(card(line[0], style, border), 1.6)]
    for before, after in zip(line, line[1:]):
        frames += [(card(recolor(before, flash), style, border), FLASH_HOLD),
                   (card(recolor(after, flash), style, border), FLASH_HOLD),
                   (card(after, style, border), 1.6)]
    return frames


def table(entries: list[Entry], style: Style) -> str:
    lines = []
    for e in entries:
        badges = " ".join(badge(t, style) for t in e.types)
        number = style.paint(f"Nº {e.number:04d}", fg=MUTED)
        lines.append(f"  {number}  {e.name:<14} {badges}")
    return "\n".join(lines)
