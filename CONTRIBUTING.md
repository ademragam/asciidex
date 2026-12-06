# Contributing to asciidex

Thanks for helping fill the dex. Most contributions are a new Pokémon, which
takes three small files and no Python knowledge.

## Add a Pokémon in five steps

1. **Claim it.** Open a [claim issue](../../issues/new?template=claim-pokemon.yml)
   so nobody draws the same Pokémon at the same time. Claims with no pull
   request after 14 days are released.
2. **Scaffold it.**
   ```sh
   python3 scripts/new_entry.py 4 charmander
   ```
   This creates `src/asciidex/data/pokemon/0004-charmander/` with starter files.
3. **Draw `art.txt`.** Plain ASCII only (no tabs, no Unicode), at most
   60 columns wide and 30 lines tall. Around 40 × 16 looks best on a card.
4. **Paint `colors.txt`.** Copy `art.txt`, then replace every character with a
   color letter from the palette below. Spaces and `.` mean "no color".
   Every visible character in `art.txt` needs a color.
5. **Check it and open a pull request.**
   ```sh
   PYTHONPATH=src python3 -m asciidex validate
   PYTHONPATH=src python3 -m asciidex show charmander
   ```
   Paste a screenshot of the card into the pull request.

## The palette

| Code | Color       | Code | Color       | Code | Color        |
| ---- | ----------- | ---- | ----------- | ---- | ------------ |
| `k`  | dark gray   | `o`  | orange      | `t`  | teal         |
| `w`  | white       | `y`  | yellow      | `T`  | dark teal    |
| `s`  | light gray  | `n`  | brown       | `b`  | light blue   |
| `r`  | red         | `g`  | light green | `B`  | blue         |
| `R`  | dark red    | `G`  | green       | `p`  | pink         |
| `m`  | lilac       | `P`  | purple      |      |              |

Need a color that is missing? Open an issue first: a small shared palette keeps
the whole dex looking consistent.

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
  "artist": "your-github-handle"
}
```

- `types`: one or two of `normal fire water grass electric ice fighting poison
  ground flying psychic bug rock ghost dragon dark steel fairy`.
- `description`: **write it in your own words.** Do not copy official Pokédex
  text or text from wikis; pull requests with copied text are closed.

## Art rules

- Draw it yourself. No traced or converted images, no image-to-ASCII tools,
  no art copied from other sites.
- Keep it friendly; this ends up in people's terminals at work.
- One Pokémon per pull request, so reviews stay quick.
- Improving an existing entry is welcome. Keep the original artist and add
  yourself: `"artist": "original-artist, you"`.

## Pull request checklist

- [ ] Folder is named `NNNN-name` and matches `number` in `entry.json`.
- [ ] `asciidex validate` passes.
- [ ] Screenshot of the card is in the pull request.
- [ ] Art and description are my own work.

## Code changes

Bug fixes and features are welcome too. Open an issue before larger changes.
Run the tests before you push:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests
```

The project has no runtime dependencies and should stay that way.

## Commit messages

We use [Conventional Commits](https://www.conventionalcommits.org/):
`feat(dex): add #0004 charmander`, `fix(render): align badges`,
`docs: clarify palette`.

By contributing you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md)
and to license your contribution under the [MIT License](LICENSE).
