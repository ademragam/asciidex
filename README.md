<p align="center">
  <img src="docs/logo.svg" alt="asciidex logo" width="520">
</p>

<p align="center">
  <b>A community-made Pokédex of pixel art, right in your terminal.</b><br>
  One folder per Pokémon. Zero dependencies. Every sprite drawn by a contributor.
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#usage">Usage</a> ·
  <a href="#the-dex-so-far">The dex so far</a> ·
  <a href="CONTRIBUTING.md">Add a Pokémon</a>
</p>

---

<p align="center">
  <img src="docs/bulbasaur.svg" alt="asciidex show bulbasaur" width="560">
</p>

<p align="center">
  <img src="docs/ivysaur.svg" alt="asciidex show ivysaur" width="49%">
  <img src="docs/venusaur.svg" alt="asciidex show venusaur" width="49%">
</p>

## Why

Your terminal deserves a companion. `asciidex` prints a framed Pokédex card
with a hand-drawn pixel-art sprite, type badges and a short entry. Sprites are
drawn with half-block characters, so every terminal cell shows two pixels in
full color. Put it in
your shell startup and meet a different Pokémon every time you open a tab.

The art is the project: every Pokémon is drawn by someone from the community
and added through a pull request. There are 1025 to go.

## Install

Requires Python 3.11 or newer. No other dependencies.

```sh
pipx install git+https://github.com/ademragam/asciidex
# or
pip install git+https://github.com/ademragam/asciidex
```

Run it from a clone without installing:

```sh
git clone https://github.com/ademragam/asciidex && cd asciidex
PYTHONPATH=src python3 -m asciidex random
```

## Usage

```sh
asciidex random              # a random Pokémon card
asciidex show bulbasaur      # by name
asciidex show 3              # by Pokédex number
asciidex list                # everything in the dex
asciidex --plain random      # sprite only, no card
asciidex --border double show 2
asciidex --border ascii show 1   # plain frame characters
asciidex --color 256 show 1      # for terminals without truecolor
asciidex --color never show 1    # also honours NO_COLOR
```

### Greet yourself on every new shell

```sh
# ~/.zshrc or ~/.bashrc
command -v asciidex >/dev/null && asciidex random
```

## The dex so far

| #    | Pokémon   | Types          | Artist               |
| ---- | --------- | -------------- | -------------------- |
| 0001 | Bulbasaur | Grass · Poison | asciidex maintainers |
| 0002 | Ivysaur   | Grass · Poison | asciidex maintainers |
| 0003 | Venusaur  | Grass · Poison | asciidex maintainers |

Want #0004? Open a [claim issue](../../issues/new?template=claim-pokemon.yml)
so nobody draws it twice, then follow [CONTRIBUTING.md](CONTRIBUTING.md).

## Try it in 10 seconds

```sh
git clone https://github.com/ademragam/asciidex && cd asciidex
PYTHONPATH=src python3 -m asciidex show bulbasaur
```

## How an entry works

```
src/asciidex/data/pokemon/0001-bulbasaur/
├── entry.json   # name, number, types, size, description, artist, palette
└── sprite.txt   # the pixel art: one palette letter per pixel, "." is transparent
```

```
sprite.txt                 entry.json
..kkk..                    "palette": {
.kgggk.                      "k": "#1d302d",
kgglggk                      "g": "#5cba4c",
                             "l": "#a4e86c"
                           }
```

Draw `sprite.txt` by hand in any text editor, or draw in a pixel editor
(Piskel, Aseprite, LibreSprite) and convert your PNG automatically:

```sh
python3 scripts/png_to_sprite.py my-drawing.png src/asciidex/data/pokemon/0004-charmander
```

CI runs `asciidex validate` on every pull request, so a mistake shows up as a
clear message instead of a broken card.

## Development

```sh
PYTHONPATH=src python3 -m unittest discover -s tests   # tests
PYTHONPATH=src python3 -m asciidex validate            # check every entry
PYTHONPATH=src python3 scripts/render_svg.py show bulbasaur docs/bulbasaur.svg
```

## Disclaimer

asciidex is an unofficial fan project and is not affiliated with, endorsed or
sponsored by Nintendo, Game Freak or The Pokémon Company. Pokémon and Pokémon
character names are trademarks of their respective owners. All sprites and
descriptions in this repository are original works by their contributors.

## License

Code and art are released under the [MIT License](LICENSE).
