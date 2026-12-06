<p align="center">
  <img src="docs/logo.svg" alt="asciidex logo" width="520">
</p>

<p align="center">
  <b>A community-made Pokédex of colored ASCII art, right in your terminal.</b><br>
  One folder per Pokémon. Zero dependencies. Every entry drawn by a contributor.
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#usage">Usage</a> ·
  <a href="#the-dex-so-far">The dex so far</a> ·
  <a href="CONTRIBUTING.md">Add a Pokémon</a>
</p>

---

<p align="center">
  <img src="docs/bulbasaur.svg" alt="asciidex show bulbasaur" width="32%">
  <img src="docs/ivysaur.svg" alt="asciidex show ivysaur" width="32%">
  <img src="docs/venusaur.svg" alt="asciidex show venusaur" width="32%">
</p>

## Why

Your terminal deserves a companion. `asciidex` prints a framed Pokédex card
with hand-drawn, colored ASCII art, type badges and a short entry. Put it in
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
asciidex --plain random      # art only, no card
asciidex --border double show 2
asciidex --border ascii show 1   # for terminals without Unicode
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

## How an entry works

```
src/asciidex/data/pokemon/0001-bulbasaur/
├── entry.json   # name, number, types, size, a short description, artist
├── art.txt      # the drawing, plain ASCII
└── colors.txt   # same shape as art.txt, one color letter per character
```

`colors.txt` is a paint layer: each letter colors the character at the same
spot in `art.txt`.

```
art.txt      (@)        colors.txt   krk
              '                       w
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
character names are trademarks of their respective owners. All ASCII art and
descriptions in this repository are original works by their contributors.

## License

Code and art are released under the [MIT License](LICENSE).
