import importlib.util
from dataclasses import replace
import json
import re
import os
import shutil
import struct
import tempfile
import unittest
import zlib
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from asciidex.browse import State, handle, screen
from asciidex.cli import FASTFETCH_PRESET, evolve, main
from asciidex.dex import DATA_DIR, entry_folders, evolution_line, family, find, load_all, validate_folder
from asciidex.palette import hex_to_rgb
from asciidex.render import (COLOR_MODES, FLASH, SHADOW, Style, card, evolution_frames, plain, recolor,
                             silhouette, sprite_lines, visible_len)

ROOT = Path(__file__).resolve().parent.parent
DEMO_CONFIG = ROOT / "docs" / "fastfetch-demo.jsonc"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_png(path, rows):
    """Write a tiny RGBA PNG from rows of (r, g, b, a) tuples."""
    height, width = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(v for px in row for v in px) for row in rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(
            ">I", zlib.crc32(kind + body))

    path.write_bytes(b"\x89PNG\r\n\x1a\n"
                     + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class DataTest(unittest.TestCase):
    def test_every_entry_is_valid(self):
        for folder in entry_folders():
            with self.subTest(folder=folder.name):
                self.assertEqual(validate_folder(folder), [])

    def test_numbers_are_unique(self):
        numbers = [e.number for e in load_all()]
        self.assertEqual(len(numbers), len(set(numbers)))

    def test_first_three_are_present(self):
        names = [e.name for e in load_all()[:3]]
        self.assertEqual(names, ["Bulbasaur", "Ivysaur", "Venusaur"])


class FindTest(unittest.TestCase):
    def setUp(self):
        self.entries = load_all()

    def test_by_number_name_and_hash(self):
        for query in ("1", "#001", "Bulbasaur", "bulbasaur"):
            self.assertEqual(find(query, self.entries).slug, "bulbasaur")

    def test_unknown(self):
        self.assertIsNone(find("missingno", self.entries))


class RenderTest(unittest.TestCase):
    def test_card_lines_have_equal_width(self):
        for entry in load_all():
            for mode in ("truecolor", "256", "none"):
                for border in ("round", "double", "ascii"):
                    for columns in (42, 80):
                        with self.subTest(entry=entry.name, mode=mode, border=border, columns=columns):
                            text = card(entry, Style(mode), border, columns=columns)
                            widths = {visible_len(line) for line in text.splitlines()}
                            self.assertEqual(len(widths), 1)
                            self.assertLessEqual(max(widths), columns)

    def test_two_pixel_rows_per_line(self):
        entry = load_all()[0]
        lines = sprite_lines(entry, Style("none"))
        self.assertEqual(len(lines), (entry.height + 1) // 2)
        self.assertTrue(all(visible_len(line) == entry.width for line in lines))

    def test_truecolor_uses_palette(self):
        entry = load_all()[0]
        r, g, b = (int(entry.palette["r"][i:i + 2], 16) for i in (1, 3, 5))
        self.assertIn(f"2;{r};{g};{b}", plain(entry, Style("truecolor")))

    def test_no_escape_codes_without_color(self):
        entry = load_all()[0]
        self.assertNotIn("\x1b", card(entry, Style("none")))
        self.assertNotIn("\x1b", plain(entry, Style("none")))


class ValidateTest(unittest.TestCase):
    def broken_copy(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        target = tmp / "0001-bulbasaur"
        shutil.copytree(DATA_DIR / "0001-bulbasaur", target)
        return target

    def edit_meta(self, folder, **changes):
        meta = json.loads((folder / "entry.json").read_text())
        meta.update(changes)
        (folder / "entry.json").write_text(json.dumps(meta))

    def test_letter_missing_from_palette(self):
        folder = self.broken_copy()
        (folder / "sprite.txt").write_text("..Z..\n")
        problems = validate_folder(folder)
        self.assertTrue(any("missing from the palette" in p for p in problems))

    def test_bad_palette_color(self):
        folder = self.broken_copy()
        meta = json.loads((folder / "entry.json").read_text())
        meta["palette"]["k"] = "green"
        (folder / "entry.json").write_text(json.dumps(meta))
        self.assertTrue(any("must be a color" in p for p in validate_folder(folder)))

    def test_bad_shiny_palette(self):
        folder = self.broken_copy()
        for value, error in (
            ([], "must be an object"),
            ({"?": "#000000"}, "missing from the base palette"),
            ({"t": "purple"}, "must be a color"),
        ):
            with self.subTest(value=value):
                self.edit_meta(folder, shiny_palette=value)
                self.assertTrue(any(error in problem for problem in validate_folder(folder)))

    def test_bad_type(self):
        folder = self.broken_copy()
        self.edit_meta(folder, types=["cheese"])
        self.assertTrue(any("unknown type" in p for p in validate_folder(folder)))

    def test_scaffold_placeholders(self):
        folder = self.broken_copy()
        self.edit_meta(folder, category="TODO")
        self.assertTrue(any("placeholder" in p for p in validate_folder(folder)))

    def test_bad_folder_name(self):
        folder = self.broken_copy()
        renamed = folder.with_name("bulbasaur")
        folder.rename(renamed)
        self.assertTrue(validate_folder(renamed))


class PngToSpriteTest(unittest.TestCase):
    def test_converts_scaled_png(self):
        tool = load_script("png_to_sprite")
        clear, red, green = (0, 0, 0, 0), (255, 0, 0, 255), (0, 255, 0, 255)
        small = [[clear, red, clear], [red, green, red]]
        scaled = [[px for px in row for _ in range(2)] for row in small for _ in range(2)]
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "art.png"
            write_png(png, scaled)
            sprite, palette = tool.convert(tool.read_png(png), scale=2)
        self.assertEqual(sprite, [".k", "kwk"])
        self.assertEqual(palette, {"k": "#ff0000", "w": "#00ff00"})


class RepoTest(unittest.TestCase):
    def test_agent_instructions_are_identical(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        claude = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertEqual(agents, claude, "AGENTS.md and CLAUDE.md must stay identical")


class CliTest(unittest.TestCase):
    def test_shiny_uses_alternate_sprite_colors_only_when_selected(self):
        entry = find("bulbasaur", load_all())
        color = "2;" + ";".join(map(str, hex_to_rgb(entry.shiny_palette["t"])))
        for flags in ([], ["--shiny"]):
            with self.subTest(flags=flags), redirect_stdout(StringIO()) as output:
                self.assertEqual(main(["--color", "truecolor", *flags, "show", "bulbasaur"]), 0)
                self.assertEqual(color in output.getvalue(), bool(flags))

    def test_show_reflows_the_card_for_terminal_width(self):
        entry = load_all()[0]
        for columns in (42, 80):
            with self.subTest(columns=columns), patch.dict(os.environ, {"COLUMNS": str(columns)}):
                with redirect_stdout(StringIO()) as output:
                    self.assertEqual(main(["--color", "never", "show", "1"]), 0)
                lines = output.getvalue().splitlines()
                title_row, title = next((i, line) for i, line in enumerate(lines) if entry.name in line)
                last_art_row = max(i for i, line in enumerate(lines) if any(pixel in line for pixel in "▀▄█"))
                if columns == 80:
                    self.assertGreater(title.index(entry.name), entry.width)
                    self.assertLess(title_row, last_art_row)
                else:
                    self.assertGreater(title_row, last_art_row)

    def test_commands_exit_cleanly(self):
        for argv in (["list"], ["show", "3"], ["random"], ["--plain", "show", "2"],
                     ["--color", "256", "show", "1"], ["validate"]):
            with self.subTest(argv=argv):
                self.assertEqual(main(argv), 0)

    def test_unknown_pokemon_links_to_the_claim_template(self):
        for command in ("show", "fetch"):
            with self.subTest(command=command), redirect_stderr(StringIO()) as errors:
                self.assertEqual(main([command, "missingno"]), 1)
                self.assertIn(
                    "https://github.com/ademragam/asciidex/issues/new?template=claim-pokemon.yml",
                    errors.getvalue(),
                )

    @patch("asciidex.cli.shutil.which", return_value="/usr/bin/pokeget")
    @patch("asciidex.cli.subprocess.run")
    def test_fetch_defaults_to_community_art_even_with_pokeget_installed(self, run, which):
        run.return_value.returncode = 0
        entry = find("3", load_all())
        self.assertEqual(main(["--color", "truecolor", "fetch", "3", "--config", "demo.jsonc"]), 0)
        which.assert_not_called()
        run.assert_called_once()
        command = run.call_args.args[0]
        self.assertEqual(command[:3], ["fastfetch", "--config", "demo.jsonc"])
        self.assertEqual(command[-2:], ["--pipe", "false"])
        self.assertEqual(run.call_args.kwargs["env"]["FFTS_IGNORE_PARENT"], "1")
        self.assertEqual(run.call_args.kwargs["input"], plain(entry, Style("truecolor")) + "\n")

    @patch("asciidex.cli.subprocess.run")
    def test_fetch_uses_random_sprite_without_color(self, run):
        entry = load_all()[0]
        run.return_value.returncode = 0
        run.return_value.stdout = "OS: macOS\n\x1b[41m  \x1b[m\n"
        with patch("asciidex.cli.random.choice", return_value=entry), redirect_stdout(StringIO()) as output:
            self.assertEqual(main(["--color", "never", "fetch"]), 0)
        self.assertEqual(run.call_args.args[0][-2:], ["--pipe", "true"])
        self.assertEqual(run.call_args.kwargs["input"], plain(entry, Style("none")) + "\n")
        self.assertEqual(output.getvalue(), "OS: macOS\n  \n")

    @patch("asciidex.cli.subprocess.run", side_effect=FileNotFoundError)
    def test_fetch_reports_missing_fastfetch(self, run):
        with redirect_stderr(StringIO()) as errors:
            self.assertEqual(main(["fetch", "bulbasaur"]), 127)
        self.assertIn("requires Fastfetch on your PATH", errors.getvalue())

    @patch("asciidex.cli.subprocess.run")
    def test_fetch_uses_compact_preset_unless_told_otherwise(self, run):
        run.return_value.returncode = 0
        for extra, expected in (
            ([], ["--config", str(FASTFETCH_PRESET)]),
            (["--preset", "own"], ["--file-raw", "-"]),
            (["--preset", "own", "--config", "mine.jsonc"], ["--config", "mine.jsonc"]),
        ):
            with self.subTest(extra=extra):
                self.assertEqual(main(["--color", "256", "fetch", "1", *extra]), 0)
                self.assertEqual(run.call_args.args[0][1:3], expected)

    def test_compact_preset_skips_local_ip_and_matches_the_demo(self):
        def read(path):
            lines = path.read_text(encoding="utf-8").splitlines()
            return json.loads("\n".join(line for line in lines if not line.lstrip().startswith("//")))

        preset, demo = read(FASTFETCH_PRESET), read(DEMO_CONFIG)
        modules = [m if isinstance(m, str) else m["type"] for m in preset["modules"]]
        self.assertNotIn("localip", [m.lower() for m in modules])
        self.assertEqual(modules[-1], "colors")
        self.assertEqual(preset["display"], demo["display"])


    @patch("asciidex.cli.shutil.which", return_value="/usr/bin/pokeget")
    @patch("asciidex.cli.subprocess.run")
    def test_fetch_uses_installed_pokeget_art_when_auto_is_selected(self, run, which):
        pokeget = type("Done", (), {"returncode": 0, "stdout": "\x1b[38;2;1;2;3m▄\x1b[0m\n"})()
        fastfetch = type("Done", (), {"returncode": 0})()
        run.side_effect = [pokeget, fastfetch]
        # Pikachu is not in the dex, but pokeget can draw it.
        self.assertEqual(main(["--color", "truecolor", "fetch", "pikachu", "--art", "auto"]), 0)
        self.assertEqual(run.call_args_list[0].args[0], ["pokeget", "pikachu", "--hide-name"])
        self.assertEqual(run.call_args_list[1].args[0][0], "fastfetch")
        self.assertEqual(run.call_args_list[1].kwargs["input"], "\x1b[38;2;1;2;3m▄\x1b[0m\n")

    @patch("asciidex.cli.shutil.which", return_value="/usr/bin/pokeget")
    @patch("asciidex.cli.subprocess.run")
    def test_fetch_falls_back_to_own_art_when_pokeget_fails(self, run, which):
        failed = type("Done", (), {"returncode": 1, "stdout": ""})()
        fastfetch = type("Done", (), {"returncode": 0})()
        run.side_effect = [failed, fastfetch]
        entry = find("bulbasaur", load_all())
        self.assertEqual(main(["--color", "truecolor", "fetch", "bulbasaur", "--art", "auto"]), 0)
        self.assertEqual(run.call_args_list[1].kwargs["input"], plain(entry, Style("truecolor")) + "\n")

    @patch("asciidex.cli.shutil.which", return_value="/usr/bin/pokeget")
    @patch("asciidex.cli.subprocess.run")
    def test_fetch_keeps_own_art_outside_truecolor_and_when_asked(self, run, which):
        run.return_value.returncode = 0
        for color, art in (("256", "auto"), ("truecolor", "asciidex")):
            argv = ["--color", color, "fetch", "1", "--art", art]
            with self.subTest(argv=argv):
                run.reset_mock()
                self.assertEqual(main(argv), 0)
                self.assertEqual([call.args[0][0] for call in run.call_args_list], ["fastfetch"])

    @patch("asciidex.cli.shutil.which", return_value=None)
    def test_fetch_requires_pokeget_when_forced(self, which):
        with redirect_stderr(StringIO()) as errors:
            self.assertEqual(main(["fetch", "1", "--art", "pokeget"]), 1)
        self.assertIn("pokeget is not installed", errors.getvalue())


class GuessTest(unittest.TestCase):
    def setUp(self):
        self.entry = find("venusaur", load_all())

    def test_silhouette_keeps_the_shape_in_one_color(self):
        shadow = silhouette(self.entry, Style("truecolor"))
        r, g, b = (int(SHADOW[i:i + 2], 16) for i in (1, 3, 5))
        colors = set(re.findall(r"\x1b\[(?:38|48);2;(\d+;\d+;\d+)m", shadow))
        self.assertEqual(colors, {f"{r};{g};{b}"})
        self.assertEqual(silhouette(self.entry, Style("none")), plain(self.entry, Style("none")))

    def play(self, answers):
        with patch("asciidex.cli.random.choice", return_value=self.entry), \
                patch("builtins.input", side_effect=answers), redirect_stdout(StringIO()) as output:
            self.assertEqual(main(["--color", "never", "guess"]), 0)
        return output.getvalue()

    def test_guess_gives_hints_and_accepts_a_number(self):
        text = self.play(["pikachu", "#3"])
        self.assertIn("Not quite. Type: [GRASS] [POISON]", text)
        self.assertIn("Yes, it's Venusaur!", text)

    def test_guess_reveals_after_three_misses_or_end_of_input(self):
        for answers in (["a", "b", "c"], EOFError):
            with self.subTest(answers=answers):
                text = self.play(answers)
                self.assertIn("It was Venusaur.", text)
                self.assertIn("Seed Pokémon", text)


class EvolveTest(unittest.TestCase):
    def setUp(self):
        self.entries = load_all()
        self.line = evolution_line(find("bulbasaur", self.entries), self.entries)

    def test_evolution_line_follows_evolves_to(self):
        self.assertEqual([e.slug for e in self.line], ["bulbasaur", "ivysaur", "venusaur"])
        self.assertEqual(evolution_line(find("venusaur", self.entries), self.entries), [self.line[-1]])

    def test_evolves_to_must_be_a_slug(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "0001-bulbasaur"
            shutil.copytree(DATA_DIR / "0001-bulbasaur", folder)
            meta = json.loads((folder / "entry.json").read_text(encoding="utf-8"))
            meta["evolves_to"] = "Ivysaur!"
            (folder / "entry.json").write_text(json.dumps(meta), encoding="utf-8")
            self.assertIn("entry.json: evolves_to must be a folder slug like 'ivysaur' or a list of slugs",
                          validate_folder(folder))
            meta["evolves_to"] = ["ivysaur", "ivysaur"]
            (folder / "entry.json").write_text(json.dumps(meta), encoding="utf-8")
            self.assertIn("entry.json: evolves_to lists a slug twice", validate_folder(folder))
            meta["evolves_to"] = ["ivysaur", "venusaur"]
            (folder / "entry.json").write_text(json.dumps(meta), encoding="utf-8")
            self.assertEqual(validate_folder(folder), [])

    def branching(self):
        """A made-up family: one base that can become either of two stages."""
        base, left, right = (replace(e, evolves_to=()) for e in self.line)
        return [replace(base, evolves_to=(left.slug, right.slug)), left, right]

    def test_branches_follow_the_choice_and_family_lists_every_stage(self):
        base, left, right = self.branching()
        entries = [base, left, right]
        self.assertEqual(evolution_line(base, entries), [base, left])
        self.assertEqual(evolution_line(base, entries, lambda options: options[-1]), [base, right])
        self.assertEqual(family(base, entries), [base, left, right])

    def test_evolve_into_picks_the_branch(self):
        base, left, right = entries = self.branching()
        for target in (left, right):
            with self.subTest(target=target.slug), redirect_stdout(StringIO()) as output:
                evolve(base, entries, Style("none"), "round", animate=False, into=target)
            self.assertIn(f"{base.name} evolved into {target.name}.", output.getvalue())

    def test_evolve_into_rejects_an_unrelated_pokemon(self):
        with redirect_stderr(StringIO()) as errors:
            self.assertEqual(main(["evolve", "ivysaur", "--into", "bulbasaur"]), 1)
        self.assertIn("does not evolve into", errors.getvalue())

    def test_frames_flash_between_stages_and_end_on_the_last_card(self):
        style = Style("truecolor")
        frames = evolution_frames(self.line, style)
        texts = [text for text, _ in frames]
        self.assertEqual(texts[0], card(self.line[0], style))
        self.assertEqual(texts[-1], card(self.line[-1], style))
        self.assertIn(card(recolor(self.line[1], FLASH), style), texts)
        self.assertLess(sum(seconds for _, seconds in frames), 10)
        # At most three screen changes in any second (photosensitivity guidance).
        self.assertGreaterEqual(min(seconds for _, seconds in frames), 1 / 3)

    def test_evolve_prints_each_stage_in_pipes(self):
        with redirect_stdout(StringIO()) as output:
            self.assertEqual(main(["--color", "never", "evolve", "bulbasaur"]), 0)
        text = output.getvalue()
        self.assertIn("Bulbasaur evolved into Ivysaur.", text)
        self.assertIn("Ivysaur evolved into Venusaur.", text)
        self.assertEqual(text.count("Seed Pokémon"), 3)
        self.assertNotIn("\x1b[", text)

    def test_animated_preview_plays_once_and_rests_on_the_last_frame(self):
        render_svg = load_script("render_svg")
        frames = [("first", 1.0), ("second", 1.0), ("first", 1.0), ("last", 1.0)]
        svg = render_svg.animate(frames, dark=True, prompt="$ demo", label="demo")
        self.assertEqual(svg.count("<g class="), 3)
        self.assertIn('<g class="f2" opacity="1">', svg)
        self.assertIn("step-end 1 both", svg)
        self.assertIn("prefers-reduced-motion", svg)

    def test_previews_show_every_entry_by_evolution_line(self):
        render_svg = load_script("render_svg")
        entries = load_all()
        rows = render_svg.lines_of(entries)
        self.assertEqual(sorted(e.slug for row in rows for e in row), sorted(e.slug for e in entries))
        for svg in (render_svg.gallery(rows, dark=True), render_svg.header(entries, dark=False)):
            for entry in entries:
                self.assertIn(entry.name, svg)


class BrowseTest(unittest.TestCase):
    def setUp(self):
        self.state = State(load_all())

    def test_screen_fills_the_terminal_in_every_color_mode(self):
        for mode in COLOR_MODES:
            for columns, rows in ((100, 40), (60, 50), (80, 12)):
                with self.subTest(mode=mode, columns=columns, rows=rows):
                    lines = screen(self.state, Style(mode), "round", columns, rows).split("\n")
                    self.assertEqual(len(lines), rows)
                    self.assertLessEqual(max(visible_len(line) for line in lines), columns)
                    self.assertIn("Bulbasaur", lines[0])
                    self.assertIn("quit", lines[-1])

    def test_keys_flip_wrap_and_quit(self):
        count = len(self.state.entries)
        handle(self.state, "left")
        self.assertEqual(self.state.index, count - 1)
        handle(self.state, "right")
        handle(self.state, "l")
        self.assertEqual(self.state.index, 1 % count)
        self.assertEqual(handle(self.state, "e"), "evolve")
        self.assertEqual(handle(self.state, "q"), "quit")

    def test_search_jumps_by_prefix_and_reports_misses(self):
        for key in "/ven\r":
            handle(self.state, key)
        self.assertEqual(self.state.entry.slug, "venusaur")
        for key in "/missingno\r":
            handle(self.state, key)
        self.assertEqual(self.state.entry.slug, "venusaur")
        self.assertIn("CONTRIBUTING.md", self.state.message)

    def test_shiny_toggle_swaps_the_palette(self):
        regular = self.state.entry.palette
        handle(self.state, "s")
        self.assertTrue(self.state.shiny)
        self.assertNotEqual(self.state.entry.palette, regular)

    def test_browse_needs_a_terminal(self):
        with redirect_stderr(StringIO()) as errors:
            self.assertEqual(main(["browse"]), 1)
        self.assertIn("asciidex list", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
