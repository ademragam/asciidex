# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `asciidex browse [name]` flips through the dex full screen: arrow keys or
  `h`/`l`, `/` to search, `s` for shiny colors, `e` to evolve, `r` for random.

## [0.2.0] - 2026-12-07

### Added
- `asciidex evolve [name]` plays an evolution line: each card holds, turns into
  its silhouette, then into the next stage. Pipes get every card in order.
- `asciidex guess`, a silhouette quiz with hints after each miss.
- `asciidex fetch` puts a sprite beside your Fastfetch system info, with a
  compact preset (no local IP). `--preset own` keeps your own Fastfetch config;
  `--art pokeget` or `--art auto` uses an installed pokeget.
- Optional `evolves_to` field in `entry.json` to link evolution stages.
- `scripts/png_to_sprite.py` converts your own pixel-art PNG into an entry.
- `--color truecolor|256` to force a color depth.
- Animated README preview, light and dark, that respects reduced motion.
- Launch kit in `docs/launch.md` with a social preview and a demo GIF.
- `--shiny` selects original alternate sprite colors for Bulbasaur, Ivysaur and Venusaur.

### Changed
- Pokémon are now pixel-art sprites drawn with half blocks in truecolor
  (256-color fallback) instead of line ASCII art. **Breaking:** an entry is
  now `entry.json` with a `palette` plus `sprite.txt`; `art.txt` and
  `colors.txt` are gone.
- Cards show the sprite beside its Pokédex details and stack on narrow
  terminals.
- Refined sprites for #0001 Bulbasaur, #0002 Ivysaur and #0003 Venusaur.
- Preview SVGs are about 70% smaller.

## [0.1.0] - 2026-12-06

### Added
- `asciidex` CLI with `show`, `random`, `list` and `validate`.
- Framed, colored Pokédex cards with round, double and ASCII borders.
- Entries #0001 Bulbasaur, #0002 Ivysaur and #0003 Venusaur.
- Contribution guide, claim issue template and CI that validates every entry.

[Unreleased]: https://github.com/ademragam/asciidex/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/ademragam/asciidex/releases/tag/v0.2.0
