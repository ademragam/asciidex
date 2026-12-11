"""``asciidex browse``: flip through the dex in a full-screen terminal view.

The screen is built by :func:`screen`, a pure function, so it can be tested
without a terminal. :func:`run` owns the terminal: alternate screen, raw keys
and a redraw after every key or resize.
"""

from __future__ import annotations

import os
import random
import select
import signal
import sys
import time
from dataclasses import dataclass, replace

from .dex import Entry, evolution_line, find
from .palette import TYPE_COLORS
from .render import MUTED, Style, card, evolution_frames, logo, visible_len

KEYS = (
    ("←→", "flip"),
    ("s", "shiny"),
    ("e", "evolve"),
    ("r", "random"),
    ("/", "search"),
    ("q", "quit"),
)


@dataclass
class State:
    entries: list[Entry]
    index: int = 0
    shiny: bool = False
    query: str | None = None  # text typed after "/", None when not searching
    message: str = ""

    @property
    def entry(self) -> Entry:
        entry = self.entries[self.index]
        return shiny(entry) if self.shiny else entry

    def move(self, step: int) -> None:
        self.index = (self.index + step) % len(self.entries)
        self.message = ""

    def jump(self, entry: Entry) -> None:
        self.index = next(i for i, e in enumerate(self.entries) if e.slug == entry.slug)
        self.message = ""


def shiny(entry: Entry) -> Entry:
    return replace(entry, palette=entry.palette | entry.shiny_palette) if entry.shiny_palette else entry


def center(line: str, width: int) -> str:
    return " " * max(0, (width - visible_len(line)) // 2) + line


def strip(state: State, style: Style, width: int) -> str:
    """Neighbors on both sides of the current entry, dimmed, like a dial."""
    current = state.entries[state.index]
    accent = TYPE_COLORS[current.types[0]]
    middle = style.paint(f" Nº {current.number:04d} {current.name} ", fg="#ffffff", bg=accent, bold=True) \
        if style.mode != "none" else f"[ Nº {current.number:04d} {current.name} ]"
    left: list[str] = []
    right: list[str] = []
    room = (width - visible_len(middle)) // 2 - 2
    count = len(state.entries)
    for step in range(1, count // 2 + 1):
        before = state.entries[(state.index - step) % count].name
        after = state.entries[(state.index + step) % count].name
        if sum(len(n) + 3 for n in left) + len(before) + 3 > room:
            break
        left.insert(0, before)
        if step * 2 < count and sum(len(n) + 3 for n in right) + len(after) + 3 <= room:
            right.append(after)
    dim = lambda names: style.paint("   ".join(names), fg=MUTED)  # noqa: E731
    parts = [dim(left) + "   " if left else "", middle, "   " + dim(right) if right else ""]
    return center("".join(parts), width)


def footer(state: State, style: Style, width: int) -> str:
    if state.query is not None:
        return center(f"search: {state.query}" + style.paint("▏", fg=MUTED), width)
    if state.message:
        return center(style.paint(state.message, fg=MUTED), width)
    keys = [(key, label) for key, label in KEYS if key != "s" or state.entries[state.index].shiny_palette]
    position = style.paint(f"{state.index + 1}/{len(state.entries)}", fg=MUTED)
    short = [(key, label) for key, label in keys if key in ("←→", "/", "q")]
    for choice in (keys, short):
        line = "   ".join(style.paint(key, bold=True) + " " + style.paint(label, fg=MUTED)
                          for key, label in choice) + "   " + position
        if visible_len(line) <= width:
            return center(line, width)
    return center(position, width)


def screen(state: State, style: Style, border: str, columns: int, rows: int,
           body: str | None = None, *, brand: bool = True) -> str:
    """The whole browse view as text: dial on top, card centered, keys below."""
    body = body if body is not None else card(state.entry, style, border, columns=columns)
    lines = body.split("\n")
    room = rows - 4
    art = logo(style).split("\n") if brand else []
    if art and len(lines) + len(art) + 2 <= room:
        width = max(visible_len(line) for line in art)
        lines = [line + " " * (width - visible_len(line)) for line in art] + ["", ""] + lines
    top = max(0, (room - len(lines)) // 2)
    view = [strip(state, style, columns), ""]
    view += [""] * top + [center(line, columns) for line in lines[:max(room, 1)]]
    view += [""] * (rows - 1 - len(view))
    view.append(footer(state, style, columns))
    return "\n".join(view[:rows])


def read_key(fd: int, timeout: float = 0.25) -> str | None:
    """One key press; arrow keys come back as 'left', 'right', 'up', 'down'."""
    if not select.select([fd], [], [], timeout)[0]:
        return None
    data = os.read(fd, 1)
    if data == b"\x1b":
        if select.select([fd], [], [], 0.03)[0]:
            data += os.read(fd, 8)
        return {b"\x1b[D": "left", b"\x1b[C": "right", b"\x1b[A": "up",
                b"\x1b[B": "down", b"\x1bOD": "left", b"\x1bOC": "right"}.get(data, "esc")
    return data.decode("utf-8", "ignore")


def handle(state: State, key: str) -> str | None:
    """Apply one key to the state. Returns 'quit' or 'evolve' when the loop should act."""
    if state.query is not None:
        if key in ("\r", "\n"):
            match = find(state.query, state.entries) or next(
                (e for e in state.entries if e.name.lower().startswith(state.query.lower())), None)
            if match:
                state.jump(match)
            else:
                state.message = f"No {state.query!r} in the dex yet. Draw it: CONTRIBUTING.md"
            state.query = None
        elif key == "esc":
            state.query = None
        elif key in ("\x7f", "\b"):
            state.query = state.query[:-1]
        elif key.isprintable():
            state.query += key
        return None
    if key in ("q", "esc", "\x03", "\x04"):
        return "quit"
    if key in ("right", "down", "l", "j", "n", " "):
        state.move(1)
    elif key in ("left", "up", "h", "k", "p"):
        state.move(-1)
    elif key == "r" and len(state.entries) > 1:
        state.move(random.randrange(1, len(state.entries)))
    elif key == "s":
        if state.entries[state.index].shiny_palette:
            state.shiny = not state.shiny
            state.message = "Shiny colors on." if state.shiny else "Shiny colors off."
        else:
            state.message = f"{state.entries[state.index].name} has no shiny colors yet."
    elif key == "/":
        state.query = ""
    elif key == "e":
        return "evolve"
    return None


def run(entries: list[Entry], start: Entry, style: Style, border: str, *, shiny_first: bool = False) -> int:
    import termios
    import tty

    state = State(entries, shiny=shiny_first)
    state.jump(start)
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    resized = [True]
    previous = signal.signal(signal.SIGWINCH, lambda *_: resized.__setitem__(0, True))
    out = sys.stdout

    def draw(body: str | None = None) -> None:
        size = os.get_terminal_size()
        out.write("\x1b[H\x1b[2J" + screen(state, style, border, size.columns, size.lines, body))
        out.flush()

    out.write("\x1b[?1049h\x1b[?25l")
    try:
        tty.setcbreak(fd)
        draw()
        while True:
            key = read_key(fd)
            if key is None:
                if resized[0]:
                    resized[0] = False
                    draw()
                continue
            action = handle(state, key)
            if action == "quit":
                break
            if action == "evolve":
                current = state.entries[state.index]
                line = evolution_line(current, entries, random.choice)[:2]
                if len(line) < 2:
                    state.message = f"{current.name} does not evolve further in this dex."
                else:
                    line = [shiny(e) if state.shiny else e for e in line]
                    columns = os.get_terminal_size().columns
                    for frame, seconds in evolution_frames(line, style, border)[1:]:
                        draw(frame if columns >= 80 else None)
                        time.sleep(seconds)
                    state.jump(line[1])
                    state.message = f"{line[0].name} evolved into {line[1].name}!"
            draw()
    except KeyboardInterrupt:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)
        signal.signal(signal.SIGWINCH, previous)
        out.write("\x1b[?25h\x1b[?1049l")
        out.flush()
    return 0
