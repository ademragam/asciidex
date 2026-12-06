"""Load and validate Pokédex entries from the data folder.

Every entry lives in its own folder named ``<4-digit number>-<slug>`` and
holds three files: ``entry.json``, ``art.txt`` and ``colors.txt``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .palette import NO_COLOR, PALETTE, TYPE_COLORS

DATA_DIR = Path(__file__).parent / "data" / "pokemon"
FOLDER_RE = re.compile(r"^(\d{4})-([a-z0-9]+(?:-[a-z0-9]+)*)$")
MAX_WIDTH = 60
MAX_HEIGHT = 30
REQUIRED_FIELDS = {
    "number": int,
    "name": str,
    "category": str,
    "types": list,
    "height_m": (int, float),
    "weight_kg": (int, float),
    "description": str,
    "artist": str,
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
    art: tuple[str, ...]
    colors: tuple[str, ...]

    @property
    def width(self) -> int:
        return max((len(line) for line in self.art), default=0)


class DexError(ValueError):
    """Raised when an entry folder breaks the format."""


def _read_lines(path: Path) -> tuple[str, ...]:
    text = path.read_text(encoding="utf-8")
    lines = [line.rstrip() for line in text.split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return tuple(lines)


def validate_folder(folder: Path) -> list[str]:
    """Return every problem found in one entry folder (empty if valid)."""
    problems: list[str] = []
    match = FOLDER_RE.match(folder.name)
    if not match:
        return [f"folder name must look like 0001-bulbasaur, got {folder.name!r}"]

    files = {p.name for p in folder.iterdir()}
    for name in ("entry.json", "art.txt", "colors.txt"):
        if name not in files:
            problems.append(f"missing {name}")
    extra = files - {"entry.json", "art.txt", "colors.txt"}
    if extra:
        problems.append(f"unexpected files: {', '.join(sorted(extra))}")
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
    unknown = set(meta) - set(REQUIRED_FIELDS)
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
    if any("TODO" in str(v) for v in meta.values()) or meta["artist"] == "your GitHub handle":
        problems.append("entry.json: replace the placeholder values from the scaffold")
    if len(meta["description"]) > 240:
        problems.append("entry.json: description is longer than 240 characters")

    art = _read_lines(folder / "art.txt")
    colors = _read_lines(folder / "colors.txt")
    if not art:
        problems.append("art.txt is empty")
    if len(art) > MAX_HEIGHT:
        problems.append(f"art.txt is taller than {MAX_HEIGHT} lines")
    for i, line in enumerate(art, 1):
        if len(line) > MAX_WIDTH:
            problems.append(f"art.txt line {i} is wider than {MAX_WIDTH} columns")
        if not line.isascii() or "\t" in line:
            problems.append(f"art.txt line {i} must be plain ASCII without tabs")
    if len(colors) > len(art):
        problems.append("colors.txt has more lines than art.txt")
    for i, line in enumerate(colors, 1):
        bad = sorted({c for c in line if c not in PALETTE and c not in NO_COLOR})
        if bad:
            problems.append(f"colors.txt line {i} uses unknown color codes {bad}")
    for i, line in enumerate(art, 1):
        mask = colors[i - 1] if i <= len(colors) else ""
        for col, ch in enumerate(line):
            if ch != " " and (col >= len(mask) or mask[col] in NO_COLOR):
                problems.append(
                    f"colors.txt line {i}, column {col + 1}: no color for {ch!r}"
                )
                break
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
        art=_read_lines(folder / "art.txt"),
        colors=_read_lines(folder / "colors.txt"),
    )


def entry_folders(data_dir: Path = DATA_DIR) -> list[Path]:
    return sorted(p for p in data_dir.iterdir() if p.is_dir())


def load_all(data_dir: Path = DATA_DIR) -> list[Entry]:
    return [load_entry(folder) for folder in entry_folders(data_dir)]


def find(query: str, entries: list[Entry]) -> Entry | None:
    q = query.strip().lower().lstrip("#")
    for entry in entries:
        if q.isdigit() and int(q) == entry.number:
            return entry
        if q in (entry.slug, entry.name.lower()):
            return entry
    return None
