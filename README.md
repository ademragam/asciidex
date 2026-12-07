<h1><img src="docs/banner.svg" alt="asciidex — a Pokédex for your terminal" width="720"></h1>

A community-drawn Pokédex with original color sprites and details beside the art.

## Install

Requires Python 3.11+.

```sh
pipx install git+https://github.com/ademragam/asciidex
asciidex show bulbasaur
```

<img src="docs/bulbasaur.svg" alt="Bulbasaur in color on the left, with its types, measurements, and description on the right" width="720">

Try `asciidex list` to browse the dex, `asciidex random` for a surprise,
`asciidex guess` to name a Pokémon from its silhouette, or
`asciidex --plain show bulbasaur` for just the sprite. See `asciidex --help` for
color and border options.

## Fastfetch

With [Fastfetch](https://github.com/fastfetch-cli/fastfetch#installation) installed,
`asciidex fetch bulbasaur` shows system info beside the sprite. Omit the name to
pick a random entry. Add `--art pokeget` to use your installed
[pokeget](https://github.com/talwat/pokeget-rs).
Use `--preset own` to load your Fastfetch configuration.

## Contribute

Draw an original sprite and write a short entry. [Claim a Pokémon](../../issues/new?template=claim-pokemon.yml)
or follow the [contributor guide](CONTRIBUTING.md).

asciidex is an unofficial fan project. The code and original contributions are
available under the [MIT License](LICENSE).
