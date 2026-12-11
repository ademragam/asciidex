"""Load and validate Pokédex entries from the data folder.

Every entry lives in its own folder named ``<4-digit number>-<slug>`` and
holds two files: ``entry.json`` (facts and color palette) and ``sprite.txt``
(the pixel art, one palette letter per pixel, ``.`` for transparent).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Callable
from pathlib import Path

from .palette import TYPE_COLORS

DATA_DIR = Path(__file__).parent / "data" / "pokemon"
FOLDER_RE = re.compile(r"^(\d{4})-([a-z0-9]+(?:-[a-z0-9]+)*)$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
OPTIONAL_FIELDS = {"evolves_to", "shiny_palette"}
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
FILES = {"entry.json", "sprite.txt"}
TRANSPARENT = "."
MAX_WIDTH = 64
MAX_HEIGHT = 64
REQUIRED_FIELDS = {
    "number": int,
    "name": str,
    "category": str,
    "types": list,
    "height_m": (int, float),
    "weight_kg": (int, float),
    "description": str,
    "artist": str,
    "palette": dict,
}


@dataclass(frozen=True)
class Entry:
    number: int
    slug: str
    name: str
    category: str
    types: tuple[str, ...]
    height_m: float
    weight_kg: float
    description: str
    artist: str
    palette: dict[str, str]
    sprite: tuple[str, ...]
    evolves_to: tuple[str, ...] = ()
    shiny_palette: dict[str, str] | None = None

    @property
    def width(self) -> int:
        return max((len(row) for row in self.sprite), default=0)

    @property
    def height(self) -> int:
        return len(self.sprite)


class DexError(ValueError):
    """Raised when an entry folder breaks the format."""


def read_sprite(path: Path) -> tuple[str, ...]:
    """Read sprite rows, padded to equal width, without empty trailing rows."""
    rows = [row.rstrip() for row in path.read_text(encoding="utf-8").split("\n")]
    while rows and not rows[-1].strip(TRANSPARENT):
        rows.pop()
    width = max((len(r) for r in rows), default=0)
    return tuple(r.ljust(width, TRANSPARENT) for r in rows)


def validate_folder(folder: Path) -> list[str]:
    """Return every problem found in one entry folder (empty if valid)."""
    match = FOLDER_RE.match(folder.name)
    if not match:
        return [f"folder name must look like 0001-bulbasaur, got {folder.name!r}"]

    files = {p.name for p in folder.iterdir()}
    problems = [f"missing {name}" for name in sorted(FILES - files)]
    if files - FILES:
        problems.append(f"unexpected files: {', '.join(sorted(files - FILES))}")
    if problems:
        return problems

    try:
        meta = json.loads((folder / "entry.json").read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"entry.json is not valid JSON: {exc}"]

    for field, kind in REQUIRED_FIELDS.items():
        if field not in meta:
            problems.append(f"entry.json: missing field {field!r}")
        elif not isinstance(meta[field], kind) or isinstance(meta[field], bool):
            problems.append(f"entry.json: field {field!r} has the wrong type")
    if "evolves_to" in meta:
        targets = meta["evolves_to"]
        targets = [targets] if isinstance(targets, str) else targets
        if not (isinstance(targets, list) and targets
                and all(isinstance(t, str) and SLUG_RE.match(t) for t in targets)):
            problems.append("entry.json: evolves_to must be a folder slug like 'ivysaur' "
                            "or a list of slugs")
        elif len(set(targets)) != len(targets):
            problems.append("entry.json: evolves_to lists a slug twice")
    if "shiny_palette" in meta and not isinstance(meta["shiny_palette"], dict):
        problems.append("entry.json: shiny_palette must be an object")
    unknown = set(meta) - set(REQUIRED_FIELDS) - OPTIONAL_FIELDS
    if unknown:
        problems.append(f"entry.json: unknown fields {sorted(unknown)}")
    if problems:
        return problems

    if meta["number"] != int(match.group(1)):
        problems.append("entry.json: number does not match the folder name")
    if not 1 <= len(meta["types"]) <= 2:
        problems.append("entry.json: types must list one or two types")
    for t in meta["types"]:
        if t not in TYPE_COLORS:
            problems.append(f"entry.json: unknown type {t!r}")
    if meta["height_m"] <= 0 or meta["weight_kg"] <= 0:
        problems.append("entry.json: height_m and weight_kg must be greater than 0")
    texts = [meta[k] for k in ("name", "category", "description", "artist")]
    if any("TODO" in t for t in texts) or meta["artist"] == "your GitHub handle":
        problems.append("entry.json: replace the placeholder values from the scaffold")
    if len(meta["description"]) > 240:
        problems.append("entry.json: description is longer than 240 characters")

    palette = meta["palette"]
    for key, value in palette.items():
        if len(key) != 1 or key in (TRANSPARENT, " "):
            problems.append(f"palette: key {key!r} must be one character other than '.'")
        if not isinstance(value, str) or not HEX_RE.match(value):
            problems.append(f"palette: {key!r} must be a color like #5cba4c")
    for key, value in meta.get("shiny_palette", {}).items():
        if key not in palette:
            problems.append(f"shiny_palette: {key!r} is missing from the base palette")
        if not isinstance(value, str) or not HEX_RE.match(value):
            problems.append(f"shiny_palette: {key!r} must be a color like #5cba4c")

    sprite = read_sprite(folder / "sprite.txt")
    if not sprite or not any(r.strip(TRANSPARENT) for r in sprite):
        problems.append("sprite.txt has no pixels")
    if len(sprite) > MAX_HEIGHT:
        problems.append(f"sprite.txt is taller than {MAX_HEIGHT} rows")
    if sprite and len(sprite[0]) > MAX_WIDTH:
        problems.append(f"sprite.txt is wider than {MAX_WIDTH} columns")
    used = set()
    for i, row in enumerate(sprite, 1):
        bad = sorted({c for c in row if c != TRANSPARENT and c not in palette})
        if bad:
            problems.append(f"sprite.txt row {i} uses letters missing from the palette: {bad}")
        used.update(row)
    unused = sorted(set(palette) - used)
    if unused:
        problems.append(f"palette: unused colors {unused}")
    return problems


def load_entry(folder: Path) -> Entry:
    problems = validate_folder(folder)
    if problems:
        raise DexError(f"{folder.name}: " + "; ".join(problems))
    meta = json.loads((folder / "entry.json").read_text(encoding="utf-8"))
    return Entry(
        number=meta["number"],
        slug=FOLDER_RE.match(folder.name).group(2),
        name=meta["name"],
        category=meta["category"],
        types=tuple(meta["types"]),
        height_m=float(meta["height_m"]),
        weight_kg=float(meta["weight_kg"]),
        description=meta["description"],
        artist=meta["artist"],
        palette=dict(meta["palette"]),
        sprite=read_sprite(folder / "sprite.txt"),
        evolves_to=evolution_targets(meta),
        shiny_palette=meta.get("shiny_palette"),
    )


def entry_folders(data_dir: Path = DATA_DIR) -> list[Path]:
    return sorted(p for p in data_dir.iterdir() if p.is_dir())


def load_all(data_dir: Path = DATA_DIR) -> list[Entry]:
    return [load_entry(folder) for folder in entry_folders(data_dir)]


def evolution_targets(meta: dict) -> tuple[str, ...]:
    """``evolves_to`` from entry.json as a tuple: one slug, several, or none."""
    targets = meta.get("evolves_to", ())
    return (targets,) if isinstance(targets, str) else tuple(targets)


def next_stages(entry: Entry, entries: list[Entry]) -> list[Entry]:
    """The stages this entry evolves into that are already in the dex."""
    by_slug = {e.slug: e for e in entries}
    return [by_slug[slug] for slug in entry.evolves_to if slug in by_slug]


def evolution_line(entry: Entry, entries: list[Entry],
                   choose: Callable[[list[Entry]], Entry] = lambda options: options[0]) -> list[Entry]:
    """The entry followed by every later stage in the dex.

    Where a Pokémon can evolve into several others (Eevee), ``choose`` picks
    the branch; by default the first one listed.
    """
    line = [entry]
    while options := [e for e in next_stages(line[-1], entries) if e not in line]:
        line.append(choose(options))
    return line


def family(entry: Entry, entries: list[Entry]) -> list[Entry]:
    """The entry and every stage it can reach, branches included, stage by stage."""
    members = [entry]
    for member in members:
        members += [e for e in next_stages(member, entries) if e not in members]
    return members


def find(query: str, entries: list[Entry]) -> Entry | None:
    q = query.strip().lower().lstrip("#")
    for entry in entries:
        if q.isdigit() and int(q) == entry.number:
            return entry
        if q in (entry.slug, entry.name.lower()):
            return entry
    return None
