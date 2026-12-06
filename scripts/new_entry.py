"""Create the folder and starter files for a new Pokédex entry.

Usage: python3 scripts/new_entry.py 4 charmander
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "src" / "asciidex" / "data" / "pokemon"


def main(argv: list[str]) -> int:
    if len(argv) != 2 or not argv[0].isdigit():
        print(__doc__.strip())
        return 2
    number, slug = int(argv[0]), argv[1].lower()
    folder = DATA_DIR / f"{number:04d}-{slug}"
    if any(p.name.startswith(f"{number:04d}-") for p in DATA_DIR.iterdir()):
        print(f"#{number:04d} already exists - pick another number or improve that entry.")
        return 1
    folder.mkdir()
    entry = {
        "number": number,
        "name": slug.replace("-", " ").title(),
        "category": "TODO",
        "types": ["normal"],
        "height_m": 0.0,
        "weight_kg": 0.0,
        "description": "TODO: one to three sentences, in your own words.",
        "artist": "your GitHub handle",
    }
    (folder / "entry.json").write_text(json.dumps(entry, indent=2) + "\n", encoding="utf-8")
    (folder / "art.txt").write_text("  draw here\n", encoding="utf-8")
    (folder / "colors.txt").write_text("  kkkk kkkk\n", encoding="utf-8")
    print(f"Created {folder}")
    print("Next: draw art.txt, paint colors.txt, then run `asciidex validate`.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
