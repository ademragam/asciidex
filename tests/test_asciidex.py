import importlib.util
import json
import shutil
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from asciidex.cli import main
from asciidex.dex import DATA_DIR, entry_folders, find, load_all, validate_folder
from asciidex.render import Style, card, plain, sprite_lines, visible_len

ROOT = Path(__file__).resolve().parent.parent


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
                    text = card(entry, Style(mode), border)
                    widths = {visible_len(line) for line in text.split("\n")}
                    self.assertEqual(len(widths), 1, (entry.name, mode, border))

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


class CliTest(unittest.TestCase):
    def test_commands_exit_cleanly(self):
        for argv in (["list"], ["show", "3"], ["random"], ["--plain", "show", "2"],
                     ["--color", "256", "show", "1"], ["validate"]):
            with self.subTest(argv=argv):
                self.assertEqual(main(argv), 0)

    def test_unknown_pokemon_fails(self):
        self.assertEqual(main(["show", "missingno"]), 1)


if __name__ == "__main__":
    unittest.main()
