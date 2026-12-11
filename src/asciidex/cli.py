"""Command-line interface: ``asciidex [show|browse|random|guess|evolve|fetch|list|validate]``."""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from dataclasses import replace

from . import __version__
from .dex import (DATA_DIR, FOLDER_RE, Entry, entry_folders, evolution_line, evolution_targets, family,
                  find, load_all, next_stages, validate_folder)
from .render import BORDERS, Style, badge, card, evolution_frames, logo, plain, silhouette, table

FASTFETCH_PRESET = DATA_DIR.parent / "fastfetch.jsonc"


def pick_style(flag: str) -> Style:
    """Choose truecolor, 256 colors or no color for this terminal."""
    if flag in ("truecolor", "256"):
        return Style(flag)
    if flag == "always":
        flag = "auto"
    elif flag == "never" or os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return Style("none")
    deep = os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit")
    return Style("truecolor" if deep else "256")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="asciidex",
        description="A community-made Pokédex of pixel art for your terminal.",
    )
    parser.add_argument("--version", action="version", version=f"asciidex {__version__}")
    parser.add_argument("--color", default="auto",
                        choices=("auto", "always", "truecolor", "256", "never"))
    parser.add_argument("--border", choices=sorted(BORDERS), default="round")
    parser.add_argument("--plain", action="store_true", help="print only the sprite, no card")
    parser.add_argument("--shiny", action="store_true",
                        help="use alternate colors for community sprites when available")
    sub = parser.add_subparsers(dest="command")

    show = sub.add_parser("show", help="show one Pokémon by name or number")
    show.add_argument("query", help="name or Pokédex number, e.g. bulbasaur or 1")
    browse_cmd = sub.add_parser("browse", help="flip through the dex with the arrow keys")
    browse_cmd.add_argument("query", nargs="?", default="1", help="where to start (default: 1)")
    sub.add_parser("random", help="show a random Pokémon")
    sub.add_parser("guess", help="name the Pokémon from its silhouette")
    evolve_cmd = sub.add_parser("evolve", help="watch a Pokémon evolve through the dex")
    evolve_cmd.add_argument("query", nargs="?", default="1", help="name or Pokédex number (default: 1)")
    evolve_cmd.add_argument("--into", help="at a branch, evolve toward this Pokémon (default: random)")
    fetch = sub.add_parser("fetch", help="show a sprite next to your Fastfetch system info")
    fetch.add_argument("query", nargs="?", help="name or Pokédex number (defaults to random)")
    fetch.add_argument("--config", help="use a specific Fastfetch configuration file")
    fetch.add_argument(
        "--preset", choices=("compact", "own"), default="compact",
        help="system info to show without --config (default: compact asciidex preset). "
             "With own, Fastfetch loads your own config or its defaults.",
    )
    fetch.add_argument(
        "--art", choices=("asciidex", "pokeget", "auto"), default="asciidex",
        help="sprite source (default: asciidex community art). "
             "With auto, prefer an installed pokeget in truecolor terminals.",
    )
    sub.add_parser("list", help="list every Pokémon in the dex")
    sub.add_parser("validate", help="check every entry folder (used by CI)")
    return parser


def pokeget_art(query: str | None) -> str | None:
    """Draw a sprite with the user's own pokeget install, if there is one.

    asciidex ships no game sprites. pokeget fetches its own art on the user's
    machine, so this only hands its output to Fastfetch.
    """
    if shutil.which("pokeget") is None:
        return None
    try:
        result = subprocess.run(
            ["pokeget", query or "random", "--hide-name"],
            capture_output=True, encoding="utf-8", timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return result.stdout.rstrip("\n")


def guess(entry: Entry, entries: list[Entry], style: Style, border: str, tries: int = 3) -> int:
    """Show a silhouette and give a few tries to name it, with a hint after each miss."""
    hints = [
        "Type: " + " ".join(badge(t, style) for t in entry.types),
        f"It starts with {entry.name[0]!r} and has {len(entry.name)} letters.",
    ]
    print(silhouette(entry, style) + "\n")
    for attempt in range(tries):
        try:
            answer = input("Whose silhouette is this? ").strip()
        except EOFError:
            print()
            break
        if find(answer, entries) == entry:
            print(f"\nYes, it's {entry.name}!\n")
            print(card(entry, style, border))
            return 0
        if attempt < len(hints) and attempt < tries - 1:
            print(f"Not quite. {hints[attempt]}")
    print(f"\nIt was {entry.name}.\n")
    print(card(entry, style, border))
    return 0


def evolve(entry: Entry, entries: list[Entry], style: Style, border: str, *, animate: bool,
           into: Entry | None = None) -> int:
    """Play the evolution line in place on a terminal, or print each stage in pipes.

    At a branch (Eevee) the line heads for ``into`` when it is reachable,
    otherwise a random branch, so every run can end somewhere new.
    """
    def choose(options: list[Entry]) -> Entry:
        toward = [option for option in options if into in family(option, entries)]
        return toward[0] if toward else random.choice(options)

    line = evolution_line(entry, entries, choose)
    if not animate:
        for before, after in zip([None, *line], line):
            if before is not None:
                print(f"\n  {before.name} evolved into {after.name}.\n")
            print(card(after, style, border))
        return 0
    drawn = 0
    sys.stdout.write("\x1b[?25l")
    try:
        for frame, seconds in evolution_frames(line, style, border):
            sys.stdout.write((f"\x1b[{drawn}F\x1b[J" if drawn else "") + frame + "\n")
            sys.stdout.flush()
            drawn = frame.count("\n") + 1
            time.sleep(seconds)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h")
    if len(line) > 1:
        print(f"\n  {line[0].name} evolved into {line[-1].name}.")
    branches = [(stage, others) for stage in line
                if len(others := [e for e in next_stages(stage, entries) if e not in line]) > 0]
    for stage, others in branches:
        names = " or ".join(e.name for e in others)
        print(f"  {stage.name} could also become {names}: asciidex evolve {entry.slug} --into {others[0].slug}")
    return 0


def validate() -> int:
    failed = 0
    numbers: dict[int, str] = {}
    folders = entry_folders(DATA_DIR)
    slugs = {m.group(2) for m in map(FOLDER_RE.match, (f.name for f in folders)) if m}
    for folder in folders:
        problems = validate_folder(folder)
        if not problems:
            meta = json.loads((folder / "entry.json").read_text(encoding="utf-8"))
            for target in evolution_targets(meta):
                if target not in slugs:
                    problems.append(f"evolves_to: no entry folder for {target!r}")
        number = folder.name[:4]
        if number.isdigit():
            if int(number) in numbers:
                problems.append(f"number already used by {numbers[int(number)]}")
            numbers[int(number)] = folder.name
        status = "ok" if not problems else "FAIL"
        print(f"{status:>4}  {folder.name}")
        for problem in problems:
            print(f"        - {problem}")
        failed += bool(problems)
    print(f"\n{len(numbers)} entries checked, {failed} with problems")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    style = pick_style(args.color)

    if args.command == "validate":
        return validate()

    entries = load_all()
    if args.shiny:
        entries = [
            replace(entry, palette=entry.palette | entry.shiny_palette)
            if entry.shiny_palette else entry for entry in entries
        ]
    if args.command == "list":
        print(logo(style) + "\n")
        print(table(entries, style))
        print(f"\n  {len(entries)} Pokémon caught so far. Add the next one: CONTRIBUTING.md")
        return 0

    if args.command == "evolve":
        entry = find(args.query, entries)
        if entry is None:
            print(f"asciidex: no Pokémon called {args.query!r} in the community dex.", file=sys.stderr)
            return 1
        into = None
        if args.into is not None:
            into = find(args.into, entries)
            if into is None or into not in family(entry, entries):
                print(f"asciidex: {entry.name} does not evolve into {args.into!r} in this dex.", file=sys.stderr)
                return 1
        animate = sys.stdout.isatty() and style.mode != "none"
        return evolve(entry, entries, style, args.border, animate=animate, into=into)

    if args.command == "browse":
        entry = find(args.query, entries)
        if entry is None:
            print(f"asciidex: no Pokémon called {args.query!r} in the community dex.", file=sys.stderr)
            return 1
        if not (sys.stdin.isatty() and sys.stdout.isatty()) or os.name == "nt":
            print("asciidex browse needs an interactive terminal; try `asciidex list`.", file=sys.stderr)
            return 1
        from .browse import run
        # Browse toggles shiny colors itself, so it starts from the regular palettes.
        return run(load_all(), entry, style, args.border, shiny_first=args.shiny)

    if args.command == "guess":
        return guess(random.choice(entries), entries, style, args.border)

    art = None
    if args.command == "fetch" and not args.plain:
        wants_pokeget = args.art == "pokeget" or (args.art == "auto" and style.mode == "truecolor")
        if wants_pokeget:
            art = pokeget_art(args.query)
        if args.art == "pokeget" and art is None:
            print("asciidex: pokeget is not installed or does not know "
                  f"{args.query or 'that Pokémon'!r}.", file=sys.stderr)
            return 1

    if art is not None:
        entry = None
    elif args.command in ("show", "fetch") and args.query is not None:
        entry = find(args.query, entries)
        if entry is None:
            print(
                f"asciidex: no Pokémon called {args.query!r} in the community dex.\n"
                "Claim it to contribute a sprite: "
                "https://github.com/ademragam/asciidex/issues/new?template=claim-pokemon.yml",
                file=sys.stderr,
            )
            return 1
    else:
        entry = random.choice(entries)

    if args.command == "fetch" and not args.plain:
        command = ["fastfetch"]
        no_color = style.mode == "none"
        if args.config is not None:
            command.extend(["--config", args.config])
        elif args.preset == "compact":
            command.extend(["--config", str(FASTFETCH_PRESET)])
        command.extend([
            "--file-raw", "-", "--logo-position", "auto", "--logo-padding-left", "2",
            "--logo-padding-right", "4", "--logo-padding-top", "2", "--logo-print-remaining", "true",
            "--pipe", "true" if no_color else "false",
        ])
        try:
            result = subprocess.run(
                command, input=(art if art is not None else plain(entry, style)) + "\n", encoding="utf-8",
                stdout=subprocess.PIPE if no_color else None,
                # Fastfetch should detect the calling shell past the Python wrapper.
                env={**os.environ, "FFTS_IGNORE_PARENT": "1"},
            )
        except FileNotFoundError:
            print("asciidex fetch requires Fastfetch on your PATH.", file=sys.stderr)
            return 127
        if no_color:
            # Fastfetch's palette can emit colors even in pipe mode.
            print(re.sub(r"\x1b\[[0-9;]*m", "", result.stdout), end="")
        return result.returncode

    if args.plain:
        print(plain(entry, style))
    else:
        print(card(entry, style, args.border, columns=shutil.get_terminal_size().columns))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
