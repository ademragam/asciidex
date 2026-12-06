"""Turn entries into framed, colored terminal output."""

from __future__ import annotations

import textwrap
from dataclasses import dataclass

from .dex import Entry
from .palette import NO_COLOR, PALETTE, TYPE_COLORS

RESET = "\x1b[0m"

LOGO = (
    "                   _  _      _",
    "  __ _  ___   ___ (_)(_)  __| |  ___ __  __",
    r" / _` |/ __| / __|| || | / _` | / _ \\ \/ /",
    r"| (_| |\__ \| (__ | || || (_| ||  __/ >  <",
    r" \__,_||___/ \___||_||_| \__,_| \___|/_/\_\ ",
)
LOGO_GRADIENT = (46, 47, 48, 49, 50, 51)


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


def fg(code: int, text: str, color: bool) -> str:
    return f"\x1b[38;5;{code}m{text}{RESET}" if color else text


def bold(text: str, color: bool) -> str:
    return f"\x1b[1m{text}{RESET}" if color else text


def badge(type_name: str, color: bool) -> str:
    label = f" {type_name.upper()} "
    if not color:
        return f"[{type_name.upper()}]"
    return f"\x1b[1;38;5;255;48;5;{TYPE_COLORS[type_name]}m{label}{RESET}"


def visible_len(text: str) -> int:
    out, i = 0, 0
    while i < len(text):
        if text[i] == "\x1b":
            i = text.index("m", i) + 1
            continue
        out += 1
        i += 1
    return out


def colorize_art(entry: Entry, color: bool) -> list[str]:
    lines = []
    for row, line in enumerate(entry.art):
        if not color:
            lines.append(line)
            continue
        mask = entry.colors[row] if row < len(entry.colors) else ""
        out, current = [], None
        for col, ch in enumerate(line):
            code = mask[col] if col < len(mask) else " "
            want = None if ch == " " or code in NO_COLOR else PALETTE[code]
            if want != current and ch != " ":
                out.append(RESET if want is None else f"\x1b[38;5;{want}m")
                current = want
            out.append(ch)
        if current is not None:
            out.append(RESET)
        lines.append("".join(out))
    return lines


def logo(color: bool = True) -> str:
    rows = []
    for i, line in enumerate(LOGO):
        rows.append(fg(LOGO_GRADIENT[i % len(LOGO_GRADIENT)], line.rstrip(), color))
    return "\n".join(rows)


def card(entry: Entry, color: bool = True, border: str = "round") -> str:
    """Render one Pokédex card: header, art, stats and description."""
    b = BORDERS[border]
    inner = max(entry.width, 44) + 4

    def row(content: str = "") -> str:
        pad = inner - visible_len(content)
        return f"{fg(240, b.v, color)}{content}{' ' * pad}{fg(240, b.v, color)}"

    def rule(left: str, right: str) -> str:
        return fg(240, left + b.h * inner + right, color)

    number = fg(245, f"#{entry.number:04d}", color)
    name = bold(entry.name.upper(), color)
    badges = " ".join(badge(t, color) for t in entry.types)
    left = f"  {number}  {name}"
    gap = inner - visible_len(left) - visible_len(badges) - 2
    header = f"{left}{' ' * max(gap, 1)}{badges}  "

    art_pad = (inner - entry.width) // 2
    art = [row(" " * art_pad + line) for line in colorize_art(entry, color)]

    stats = (
        f"  {entry.category} Pokémon"
        f"  {fg(240, '·', color)}  {entry.height_m:.1f} m"
        f"  {fg(240, '·', color)}  {entry.weight_kg:.1f} kg"
    )
    desc = textwrap.wrap(entry.description, inner - 4)
    credit = fg(240, f"  art by {entry.artist}", color)

    parts = [rule(b.tl, b.tr), row(header), rule(b.lt, b.rt), row()]
    parts += art
    parts += [row(), rule(b.lt, b.rt), row(stats), row()]
    parts += [row("  " + line) for line in desc]
    parts += [row(), row(credit), rule(b.bl, b.br)]
    return "\n".join(parts)


def plain(entry: Entry, color: bool = True) -> str:
    """Only the art, for shell greetings."""
    return "\n".join(colorize_art(entry, color))


def table(entries: list[Entry], color: bool = True) -> str:
    lines = []
    for e in entries:
        badges = " ".join(badge(t, color) for t in e.types)
        lines.append(f"  {fg(245, f'#{e.number:04d}', color)}  {e.name:<14} {badges}")
    return "\n".join(lines)
