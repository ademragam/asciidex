# Launch kit

The [social preview](social-preview.png) is 1280 × 640. Use it as the GitHub
repository's social preview. The [terminal demo](demo.gif) shows the output of
`asciidex show` for Bulbasaur, Ivysaur, and Venusaur.

## Show HN

**Show HN: asciidex, a community-drawn Pokédex for your terminal**

I built a small terminal Pokédex around original pixel art. It starts with
Bulbasaur, Ivysaur, and Venusaur. The CLI uses Unicode half blocks to draw each
sprite in full color beside its Pokédex entry. It also has a silhouette quiz and
can send the sprites to Fastfetch.

Watch all three stages in about seven seconds. Requires Python 3.11+ and pipx.

```sh
pipx run --spec git+https://github.com/ademragam/asciidex@v0.2.0 asciidex evolve bulbasaur
```

I would love to hear how it looks in your terminal, especially with a light
theme or a narrow window. [Project and contribution guide](https://github.com/ademragam/asciidex)

## Reddit

**Bulbasaur's evolution line as color pixel art in the terminal**

I made a little Pokédex that draws Bulbasaur, Ivysaur, and Venusaur with Unicode
half blocks. The normal view puts the Pokédex entry beside the sprite.
`asciidex fetch bulbasaur` puts it beside your Fastfetch system info.

The demo shows the three original sprites. You can install the CLI or claim a
Pokémon to draw here. [asciidex on GitHub](https://github.com/ademragam/asciidex)
