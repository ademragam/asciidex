<div align="center">

<picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/header-light.svg">
  <img src="docs/header-dark.svg" alt="asciidex: original pixel-art Pokémon standing in a row" width="860">
</picture>

**A Pokédex that lives in your terminal.** Every sprite is original pixel art,<br>
drawn by hand for asciidex and rendered in true color with Unicode half blocks.

[![CI](https://github.com/ademragam/asciidex/actions/workflows/ci.yml/badge.svg)](https://github.com/ademragam/asciidex/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/ademragam/asciidex?color=5fc08a)](https://github.com/ademragam/asciidex/releases)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-58b3a8)
![Zero dependencies](https://img.shields.io/badge/dependencies-0-a4e86c)
[![MIT](https://img.shields.io/badge/license-MIT-5aa0c8)](LICENSE)

[Install](#install) · [Commands](#commands) · [The dex](#the-dex-so-far) · [Draw one](#draw-the-next-one)

</div>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/evolve-dark.svg">
  <img src="docs/evolve-light.svg" alt="asciidex evolve bulbasaur: the Bulbasaur card turns into Ivysaur, then into Venusaur" width="100%">
</picture>

## Install

Python 3.11 or newer, nothing else. With [pipx](https://pipx.pypa.io/stable/installation/):

```sh
pipx install git+https://github.com/ademragam/asciidex
asciidex browse
```

Just looking? `pipx run --spec git+https://github.com/ademragam/asciidex asciidex evolve`

## Commands

| | |
|---|---|
| `asciidex browse` | Flip through the whole dex. ←/→ to flip, `/` to search, `s` for shiny colors, `e` to evolve. |
| `asciidex show charizard` | One card, by name or number. `asciidex random` picks one for you. |
| `asciidex evolve squirtle` | Watch a Pokémon grow through its evolution line. |
| `asciidex guess` | Who's that silhouette? Three tries, with hints. |
| `asciidex fetch` | Your system info from [Fastfetch](https://github.com/fastfetch-cli/fastfetch), with a Pokémon beside it. |
| `asciidex list` | Every Pokémon drawn so far. |

Options go before the command: `--shiny` for alternate colors, `--plain` for
the sprite alone, `--border double` or `ascii` for another frame, as in
`asciidex --shiny show 3`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/browse-dark.svg">
  <img src="docs/browse-light.svg" alt="asciidex browse: a full-screen card with neighbors on a dial above and the keys below" width="100%">
</picture>

## A Pokémon every time you open a terminal

Put one of these at the end of your `~/.zshrc` or `~/.bashrc`:

```sh
asciidex --plain random      # just a sprite
asciidex fetch               # sprite beside your system info (needs Fastfetch)
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/terminal-dark.svg">
  <img src="docs/terminal-light.svg" alt="asciidex fetch bulbasaur: a Bulbasaur sprite beside Fastfetch system info" width="100%">
</picture>

`fetch` uses a compact preset that leaves out your local IP. `--preset own` loads
your own Fastfetch config. Already have [pokeget](https://github.com/talwat/pokeget-rs)?
`asciidex fetch mimikyu --art pokeget` uses it for the Pokémon we have not drawn yet.

## The dex so far

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/evolution-dark.svg">
  <img src="docs/evolution.svg" alt="Every sprite in asciidex, one evolution line per row" width="100%">
</picture>

Each sprite is one plain text file: one letter per pixel, a palette in JSON.
No converted game sprites, no traced official art. That is the whole point.

## Draw the next one

There are 1,025 Pokémon and a lot of empty slots. Drawing one takes an evening
and no Python:

1. [Claim a Pokémon](../../issues/new?template=claim-pokemon.yml) so nobody draws it twice.
2. Draw it in Piskel, Aseprite or a text editor. 24 to 36 pixels wide is the sweet spot.
3. Run `asciidex validate` and open a pull request. One Pokémon per PR.

The [contributor guide](CONTRIBUTING.md) has the details and a sprite checklist.

<sub>asciidex is an unofficial fan project, not affiliated with Nintendo, Game Freak
or The Pokémon Company. Pokémon names are trademarks of their owners. The code and
original artwork are available under the [MIT License](LICENSE).</sub>
