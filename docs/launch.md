# Launch kit

The [social preview](social-preview.png) is 1280 × 640. Use it as the GitHub
repository's social preview. The [terminal demo](demo.gif) shows the output of
`asciidex show` for Bulbasaur, Ivysaur, and Venusaur.

## Show HN

**Show HN: asciidex, a hand-drawn Pokédex for your terminal**

I built a small terminal Pokédex around original pixel art. It has all three
Kanto starter lines, nine sprites drawn pixel by pixel as plain text files. The
CLI uses Unicode half blocks to draw each one in true color beside its Pokédex
entry. You can flip through the dex full screen, watch a Pokémon evolve, play
a silhouette quiz or put a sprite beside your Fastfetch system info.

Try it without installing. Requires Python 3.11+ and pipx, no other dependencies.

```sh
pipx run --spec git+https://github.com/ademragam/asciidex@v0.3.0 asciidex browse
```

I would love to hear how it looks in your terminal, especially with a light
theme or a narrow window. Anyone can claim a Pokémon and draw the next one.
[Project and contribution guide](https://github.com/ademragam/asciidex)

## Reddit

**I drew the three Kanto starter lines as pixel art for the terminal**

I made a little Pokédex that draws Bulbasaur, Charmander, Squirtle and their
evolutions with Unicode half blocks. `asciidex browse` flips through them with
the arrow keys, `s` switches to shiny colors and `e` plays the evolution.
`asciidex fetch` puts one beside your Fastfetch system info.

Every sprite is original and lives in a plain text file, so anyone can draw the
next one. [asciidex on GitHub](https://github.com/ademragam/asciidex)
