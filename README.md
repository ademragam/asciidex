# asciidex

A terminal Pokédex with community-drawn Pokémon pixel art. Get a full-color
Pokédex card in your shell or put a Pokémon next to your Fastfetch system info.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/evolve-dark.svg">
  <img src="docs/evolve-light.svg" alt="asciidex evolve bulbasaur: the Bulbasaur card flashes into Ivysaur, then into Venusaur" width="720">
</picture>

## Try it

Requires Python 3.11+ and [pipx](https://pipx.pypa.io/stable/installation/).

```sh
pipx install git+https://github.com/ademragam/asciidex
asciidex evolve bulbasaur
```

Run `asciidex show ivysaur` for one card, `asciidex list` to browse the sprites or
`asciidex guess` to play the silhouette quiz.
Try `asciidex --shiny show bulbasaur` for an alternate hand-picked palette.

## Fastfetch

With [Fastfetch](https://github.com/fastfetch-cli/fastfetch#installation) installed,
`asciidex fetch bulbasaur` puts a community sprite beside your system info.
Use `--preset own` to load your Fastfetch configuration. If you also have
[pokeget](https://github.com/talwat/pokeget-rs), try `asciidex fetch mimikyu --art pokeget`.

## Draw a Pokémon

Add an original sprite and a short Pokédex entry.
[Claim a Pokémon](../../issues/new?template=claim-pokemon.yml) or read the [contributor guide](CONTRIBUTING.md).

asciidex is an unofficial fan project. The code and original contributions are
available under the [MIT License](LICENSE).
