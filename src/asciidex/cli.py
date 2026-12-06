"""Command-line interface: ``asciidex [show|random|list|validate]``."""

from __future__ import annotations

import argparse
import os
import random
import sys

from . import __version__
from .dex import DATA_DIR, entry_folders, find, load_all, validate_folder
from .render import BORDERS, Style, card, logo, plain, table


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
    sub = parser.add_subparsers(dest="command")

    show = sub.add_parser("show", help="show one Pokémon by name or number")
    show.add_argument("query", help="name or Pokédex number, e.g. bulbasaur or 1")
    sub.add_parser("random", help="show a random Pokémon")
    sub.add_parser("list", help="list every Pokémon in the dex")
    sub.add_parser("validate", help="check every entry folder (used by CI)")
    return parser


def validate() -> int:
    failed = 0
    numbers: dict[int, str] = {}
    for folder in entry_folders(DATA_DIR):
        problems = validate_folder(folder)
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
    if args.command == "list":
        print(logo(style) + "\n")
        print(table(entries, style))
        print(f"\n  {len(entries)} Pokémon caught so far. Add the next one: CONTRIBUTING.md")
        return 0

    if args.command == "show":
        entry = find(args.query, entries)
        if entry is None:
            print(f"asciidex: no Pokémon called {args.query!r} yet - want to draw it?",
                  file=sys.stderr)
            return 1
    else:
        entry = random.choice(entries)

    print(plain(entry, style) if args.plain else card(entry, style, args.border))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
