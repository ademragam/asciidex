# Agent instructions

Instructions for coding agents (Claude Code, Codex and others) working on
asciidex. `AGENTS.md` and `CLAUDE.md` are identical copies; change both
together (a test fails if they differ).

## Project

asciidex is a community-made Pokédex for the terminal: hand-drawn pixel-art
sprites rendered with half blocks in truecolor, shown as a card or next to
Fastfetch system info. Python 3.11+, standard library only.
Repository: https://github.com/ademragam/asciidex

```
src/asciidex/
├── cli.py        # argparse CLI: show, browse, random, guess, evolve, fetch, list, validate
├── browse.py     # full-screen dex browser (arrow keys, search, shiny, evolve)
├── dex.py        # loads and validates entry folders, evolution lines
├── render.py     # card layout, plain sprite, silhouette, evolution frames, table, logo
├── palette.py    # type colors, hex and 256-color helpers
└── data/
    ├── fastfetch.jsonc  # compact preset used by `asciidex fetch`
    └── pokemon/NNNN-name/
        ├── entry.json   # facts, artist, palette
        └── sprite.txt   # one palette letter per pixel, "." = transparent
scripts/          # new_entry.py, png_to_sprite.py, render_svg.py
tests/            # unittest, no third-party packages
docs/             # README SVG previews and fastfetch-demo.jsonc
```

`asciidex fetch` pipes a community sprite into Fastfetch by default. Explicit
`--art pokeget` uses the user's installed pokeget. Explicit `--art auto` prefers
it in truecolor terminals and falls back to community sprites. Fastfetch and
pokeget are optional external tools. Without `--config`, `fetch` uses the
compact preset in `data/fastfetch.jsonc` (no `LocalIp`); `--preset own` lets
Fastfetch load the user's own config. Keep `docs/fastfetch-demo.jsonc` in step
with the preset's display settings; a test checks this.

## Commands

```sh
PYTHONPATH=src python3 -m unittest discover -s tests   # tests
PYTHONPATH=src python3 -m asciidex validate            # check every entry
PYTHONPATH=src python3 -m asciidex fetch bulbasaur     # try it (needs Fastfetch)
PYTHONPATH=src python3 scripts/render_svg.py gallery docs/dex-light.svg docs/dex-dark.svg
PYTHONPATH=src python3 scripts/render_svg.py terminal docs/terminal-light.svg docs/terminal-dark.svg
PYTHONPATH=src python3 scripts/render_svg.py evolve docs/evolve-dark.svg docs/evolve-light.svg
PYTHONPATH=src python3 scripts/render_svg.py header docs/header-dark.svg docs/header-light.svg
PYTHONPATH=src python3 scripts/render_svg.py browse docs/browse-dark.svg docs/browse-light.svg
```

Run tests and `validate` before every code commit. After changing rendering
or sprites, regenerate the SVGs in `docs/` and look at them. The masthead,
browse preview and dex grid show every entry, so regenerate them when a
Pokémon is added.

## Rules

- No runtime dependencies. Keep it standard library only.
- Art must be original. Never download, trace or convert official artwork,
  game sprites or art from other sites, not even through `png_to_sprite.py`.
  Descriptions are written in our own words, never copied from a Pokédex or wiki.
  Calling a tool the user installed themselves (pokeget) at runtime is fine;
  committing its output is not.
- Keep the card and plain layouts aligned in all color modes
  (`truecolor`, `256`, `none`); the tests check this.
- New entries follow `CONTRIBUTING.md`: one Pokémon per pull request.

## Git workflow

- Never commit or push directly to `main`. Branch from `origin/main`:
  `git switch --no-track -c <type>/<short-description> origin/main`.
- Branch names, commit messages and pull request titles follow
  [Conventional Commits](https://www.conventionalcommits.org/):
  `<type>(<optional scope>): <imperative description>`, English, lowercase,
  no trailing period. Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`,
  `test`, `build`, `ci`, `chore`, `revert`. Mark breaking changes with `!`.
- Small commits, one logical change each; stage files explicitly.
- Changes reach `main` only through a pull request with green CI.
  Committing, pushing, opening a PR and merging each need the owner's go-ahead.
- PR descriptions use the sections Goal, Changes, Validation, Notes and list
  only checks that actually ran.
- Open pull requests against `main`. Do not stack a PR on another feature
  branch unless that branch is still open; a branch merged into an already
  merged branch never reaches `main`.
- After a merge, delete the branch on GitHub and locally, and remove its
  worktree: `gh pr merge <n> --merge --delete-branch`, then
  `git worktree remove <path>` and `git branch -d <branch>`.
  The repository also deletes merged head branches automatically.
- Keep the repository tidy: before starting, run `git fetch --prune` and delete
  local branches whose work is already in `main`. Never delete a branch that
  has commits missing from `main` without integrating them first or the
  owner's confirmation.
- When several agents work at once, each uses its own branch and worktree.
  Do not edit another agent's worktree; hand off through pull requests and
  PR comments.
- Commits in this repo are unsigned (`commit.gpgsign=false` locally); do not
  use another identity's signing key.

## Project log

- 2026-12-06: Initial import (CLI, three entries, docs, CI) pushed to `main`.
- 2026-12-06: PR #1 `fix/ci-python-versions` merged: CI on Python 3.11, 3.13, 3.14.
- 2026-12-06: PR #2 `feat/pixel-sprites` merged: truecolor pixel sprites,
  new card design, `png_to_sprite.py`.
- 2026-12-06: PR #3 `docs/refresh-readme` merged: README and themed previews.
- 2026-12-06: PR #4 `feat/terminal-fetch` merged: `asciidex fetch` with Fastfetch,
  refined starter sprites.
- 2026-12-06: PR #6 `feat/pokeget-fetch` merged: optional pokeget art for `fetch`
  (first merged as #5 into the already merged `feat/terminal-fetch`).
- 2026-12-06: Dropped `feat/side-layout` (sprite left, entry right), superseded
  by `fetch`; last commit `1bc1e6c` if it is ever needed again.
- 2026-12-06: PR #7 agent instructions, #8 `fetch` defaults to community
  sprites (breaking), #9 window controls in the gallery preview.
- 2026-12-07: Claude and Codex work as a team over herdr, each in its own
  worktree. PR #10 compact Fastfetch preset (`--preset own`), #11 card with the
  sprite beside the details and a short README, #12 refined Bulbasaur, #13
  `asciidex guess`, #14 light and dark README previews, #15 `asciidex evolve`
  with the animated README hero and `evolves_to`, #16 calmer evolve transition
  (no rapid flashes), #17 launch kit in `docs/launch.md`.
- 2026-12-07: PR #18 changelog and project log, #19 `--shiny` with shiny
  Bulbasaur, #20 shiny Ivysaur, #21 shiny Venusaur, then release 0.2.0.
- 2026-12-11: Sprint with three agents over herdr (lead Claude, `fire` pcodex,
  `water` pclaude). PR #27 `asciidex browse`, #28-#34 the Charmander and
  Squirtle lines (#33 was auto-closed when its stacked base merged and came back
  as #34), #35 README redesign with masthead, browse preview and dex grid,
  then release 0.3.0.
- Lesson: merging a stacked PR's base with `--delete-branch` closes the stacked
  PR; open each entry PR against `main`.
