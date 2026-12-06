# asciidex

A community-drawn Pokédex for your terminal. Bulbasaur, Ivysaur and Venusaur
are the first three entries. Each uses an original, compact sprite drawn with
Unicode half blocks.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/terminal-dark.svg">
  <img src="docs/terminal-light.svg" alt="Terminal running asciidex fetch bulbasaur, with Bulbasaur on the left and sample Fastfetch system details on the right" width="650">
</picture>

## Install and try

Requires Python 3.11+. Install Fastfetch to see your OS, shell, CPU, memory and
other system details next to the sprite. On macOS, run `brew install fastfetch`.
[Fastfetch installation guide](https://github.com/fastfetch-cli/fastfetch#installation)

```sh
pipx install \
  git+https://github.com/ademragam/asciidex
asciidex fetch bulbasaur
```

Already cloned the repo? Run `PYTHONPATH=src python3 -m asciidex fetch bulbasaur`
from the project directory.

## Show your system info with a sprite

Run `asciidex fetch ivysaur` or `asciidex fetch venusaur` to try the other two.
Run `asciidex fetch` to pick a random sprite from the community dex. Fastfetch
supplies the system details using your existing configuration. `asciidex show
bulbasaur` opens the Pokédex card and runs with Python alone.

Add this to `~/.zshrc` or `~/.bashrc` to see a random sprite and system info in
each new interactive shell.

```sh
if [[ $- == *i* && -t 1 ]] && command -v asciidex >/dev/null && command -v fastfetch >/dev/null; then
  asciidex fetch
fi
```

### Optional personal setup

If you already use `pokeget`, try `asciidex fetch bulbasaur --art pokeget` to
show a sprite from that installation. Explicitly choosing `--art auto` prefers
`pokeget` in truecolor terminals and falls back to the community dex.
[pokeget](https://github.com/talwat/pokeget-rs)

## Commands

| Command | Output |
| --- | --- |
| `asciidex show 3` | Venusaur's card with sprite, types and description |
| `asciidex list` | All available entries |
| `asciidex random` | A random card |
| `asciidex fetch [name or ID]` | A sprite next to your Fastfetch system info |
| `asciidex --plain show 1` | Just the sprite, drawn with Unicode half blocks |
| `asciidex --color 256 show 1` | The card with a 256-color palette |
| `asciidex --help` | All options, including border and color settings |

## Draw the next entry

Each new entry appears in `asciidex list` and can be shown with `asciidex fetch`.
Pick a Pokémon to add and submit one entry per pull request. Each entry pairs a
`sprite.txt` pixel grid with an `entry.json` palette and original Pokédex text.
[Claim a Pokémon](../../issues/new?template=claim-pokemon.yml) ·
[Contributor guide](CONTRIBUTING.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/evolution-dark.svg">
  <img src="docs/evolution.svg" alt="The Bulbasaur, Ivysaur and Venusaur sprites from asciidex" width="882">
</picture>

These commands validate entries, run the tests and rebuild both previews with
community sprites. The terminal preview uses sample system data and requires
Fastfetch to regenerate.

```sh
PYTHONPATH=src python3 -m asciidex validate
PYTHONPATH=src python3 -m unittest discover -s tests
PYTHONPATH=src python3 scripts/render_svg.py gallery docs/evolution.svg docs/evolution-dark.svg
PYTHONPATH=src python3 scripts/render_svg.py terminal docs/terminal-light.svg docs/terminal-dark.svg
```

## Credits and license

The Bulbasaur, Ivysaur and Venusaur sprites are by the asciidex maintainers.
asciidex is an unofficial fan project. Pokémon and its character names are
trademarks of their respective owners. The project code and original
contributions are available under the [MIT License](LICENSE).
