# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Changed
- Pokémon are now pixel-art sprites drawn with half blocks in truecolor
  (256-color fallback) instead of line ASCII art. **Breaking:** an entry is
  now `entry.json` with a `palette` plus `sprite.txt`; `art.txt` and
  `colors.txt` are gone.
- New card design: frame in the primary type color, type badges in the top
  edge, name, category, height and weight below the sprite.
- New sprites for #0001 Bulbasaur, #0002 Ivysaur and #0003 Venusaur.

### Added
- `scripts/png_to_sprite.py` converts your own pixel-art PNG into an entry.
- `--color truecolor|256` to force a color depth.

## [0.1.0] - 2026-12-06

### Added
- `asciidex` CLI with `show`, `random`, `list` and `validate`.
- Framed, colored Pokédex cards with round, double and ASCII borders.
- Entries #0001 Bulbasaur, #0002 Ivysaur and #0003 Venusaur.
- Contribution guide, claim issue template and CI that validates every entry.
