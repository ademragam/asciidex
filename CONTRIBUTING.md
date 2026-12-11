# Contributing to asciidex

Thanks for helping fill the dex. Most contributions are a new Pokémon, which
takes two small files and no Python knowledge.

## Add a Pokémon in five steps

1. **Claim it.** Open a [claim issue](../../issues/new?template=claim-pokemon.yml)
   so nobody draws the same Pokémon at the same time. Claims with no pull
   request after 14 days are released.
2. **Scaffold it.**
   ```sh
   python3 scripts/new_entry.py 4 charmander
   ```
   This creates `src/asciidex/data/pokemon/0004-charmander/` with starter files.
3. **Draw the sprite.** Pick one way:
   - **Pixel editor (easiest):** draw in Piskel, Aseprite or LibreSprite on a
     transparent background, export a PNG and convert it:
     ```sh
     python3 scripts/png_to_sprite.py charmander.png src/asciidex/data/pokemon/0004-charmander
     ```
     Exported at 4x? Add `--scale 4`. The script writes `sprite.txt` and the
     palette in `entry.json`.
   - **By hand:** edit `sprite.txt` in a text editor. One letter per pixel,
     `.` for transparent, every letter defined in the `palette`.
4. **Fill in `entry.json`** (see below).
5. **Check it and open a pull request.**
   ```sh
   PYTHONPATH=src python3 -m asciidex validate
   PYTHONPATH=src python3 -m asciidex show charmander
   ```
   Include a screenshot of the card or the terminal output in the pull request.
   The following command uses example system details for the screenshot.
   ```sh
   PYTHONPATH=src python3 -m asciidex fetch charmander --config docs/fastfetch-demo.jsonc
   ```

## Sprite guidelines

- Aim for 24–36 pixels wide and 20–32 pixels tall. This leaves space for system
  info in a split terminal. The file format supports up to 64 × 64 pixels.
- Check the outline on light and dark backgrounds. Two pixel rows share one
  terminal line, so make features like eyes and markings readable at that size.
- Use a small palette with two or three shades per area. Check the first three
  entries for examples of a shared light direction and distinct silhouettes.

## `entry.json`

```json
{
  "number": 4,
  "name": "Charmander",
  "category": "Lizard",
  "types": ["fire"],
  "height_m": 0.6,
  "weight_kg": 8.5,
  "description": "One to three sentences, max 240 characters.",
  "artist": "your-github-handle",
  "palette": {
    "k": "#1d302d",
    "o": "#f28a3a"
  }
}
```

- `types`: one or two of `normal fire water grass electric ice fighting poison
  ground flying psychic bug rock ghost dragon dark steel fairy`.
- `palette`: one character per color (anything except `.`), hex colors.
- `shiny_palette` (optional) overrides existing palette colors when `--shiny` is used.
- `evolves_to` (optional): the folder slug of the next stage, e.g. `"ivysaur"`,
  or a list when there are several, e.g. `["vaporeon", "jolteon", "flareon"]`.
  `asciidex evolve` follows it once that entry is in the dex.
- `description`: **write it in your own words.** Do not copy official Pokédex
  text or text from wikis; pull requests with copied text are closed.

## Art rules

- Draw it yourself. No traced or converted official artwork, no game sprites,
  no art copied from other sites. `png_to_sprite.py` is for your own
  drawings only.
- Keep it friendly; this ends up in people's terminals at work.
- One Pokémon per pull request, so reviews stay quick.
- Improving an existing entry is welcome. Keep the original artist and add
  yourself: `"artist": "original-artist, you"`.

## Pull request checklist

- [ ] Folder is named `NNNN-name` and matches `number` in `entry.json`.
- [ ] `asciidex validate` passes.
- [ ] Screenshot of the card or terminal output is in the pull request.
- [ ] Art and description are my own work.

## Code changes

Bug fixes and features are welcome too. Open an issue before larger changes.
Run the tests before you push:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests
```

Keep the package standard-library only. The optional `fetch` command uses
Fastfetch when installed.

## Commit messages

We use [Conventional Commits](https://www.conventionalcommits.org/):
`feat(dex): add #0004 charmander`, `fix(render): align badges`,
`docs: clarify palette`.

By contributing you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md)
and to license your contribution under the [MIT License](LICENSE).
