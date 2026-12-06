# asciidex

A community-drawn Pokédex for your terminal. Look up a Pokémon by name or
number, or start each shell with a random one.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/evolution-dark.svg">
  <img src="docs/evolution.svg" alt="The Bulbasaur, Ivysaur and Venusaur sprites from asciidex" width="882">
</picture>

## Install and try

Requires Python 3.11+. No runtime dependencies.

```sh
pipx install \
  git+https://github.com/ademragam/asciidex
asciidex show bulbasaur
```

Already cloned the repo? Run `PYTHONPATH=src python3 -m asciidex show bulbasaur`
from the project directory.

## Commands

| Command | Output |
| --- | --- |
| `asciidex show 3` | Venusaur's card with sprite, types and description |
| `asciidex list` | All available entries |
| `asciidex random` | A random card |
| `asciidex --plain show 1` | Just the sprite, drawn with Unicode half blocks |
| `asciidex --color 256 show 1` | The card with a 256-color palette |
| `asciidex --help` | All options, including border and color settings |

Add a random card to each new shell with this line in `~/.zshrc` or `~/.bashrc`.

```sh
command -v asciidex >/dev/null && asciidex random
```

## Draw the next entry

[Claim a Pokémon](../../issues/new?template=claim-pokemon.yml) and follow
[the contributor guide](CONTRIBUTING.md). Each entry pairs a `sprite.txt` pixel
grid with an `entry.json` palette and original Pokédex text. You can draw the grid
by hand or convert a transparent PNG of your own pixel art.

These commands validate entries, run the tests and rebuild the gallery from the
actual sprites.

```sh
PYTHONPATH=src python3 -m asciidex validate
PYTHONPATH=src python3 -m unittest discover -s tests
PYTHONPATH=src python3 scripts/render_svg.py gallery docs/evolution.svg docs/evolution-dark.svg
```

## Credits and license

The Bulbasaur, Ivysaur and Venusaur sprites are by the asciidex maintainers.
asciidex is an unofficial fan project. Pokémon and its character names are
trademarks of their respective owners. The project code and original
contributions are available under the [MIT License](LICENSE).
