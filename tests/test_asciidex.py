import json
import shutil
import tempfile
import unittest
from pathlib import Path

from asciidex.cli import main
from asciidex.dex import DATA_DIR, entry_folders, find, load_all, validate_folder
from asciidex.render import card, plain, visible_len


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
            for color in (True, False):
                for border in ("round", "double", "ascii"):
                    widths = {visible_len(l) for l in card(entry, color, border).split("\n")}
                    self.assertEqual(len(widths), 1, (entry.name, color, border))

    def test_no_escape_codes_without_color(self):
        entry = load_all()[0]
        self.assertNotIn("\x1b", card(entry, color=False))
        self.assertNotIn("\x1b", plain(entry, color=False))

    def test_plain_keeps_art(self):
        entry = load_all()[0]
        self.assertEqual(plain(entry, color=False).split("\n"), list(entry.art))


class ValidateTest(unittest.TestCase):
    def broken_copy(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        target = tmp / "0001-bulbasaur"
        shutil.copytree(DATA_DIR / "0001-bulbasaur", target)
        return target

    def test_uncolored_character_is_reported(self):
        folder = self.broken_copy()
        (folder / "colors.txt").write_text("")
        self.assertTrue(any("no color" in p for p in validate_folder(folder)))

    def test_bad_type_is_reported(self):
        folder = self.broken_copy()
        meta = json.loads((folder / "entry.json").read_text())
        meta["types"] = ["cheese"]
        (folder / "entry.json").write_text(json.dumps(meta))
        self.assertTrue(any("unknown type" in p for p in validate_folder(folder)))

    def test_scaffold_placeholders_are_reported(self):
        folder = self.broken_copy()
        meta = json.loads((folder / "entry.json").read_text())
        meta["category"] = "TODO"
        (folder / "entry.json").write_text(json.dumps(meta))
        self.assertTrue(any("placeholder" in p for p in validate_folder(folder)))

    def test_bad_folder_name(self):
        folder = self.broken_copy()
        renamed = folder.with_name("bulbasaur")
        folder.rename(renamed)
        self.assertTrue(validate_folder(renamed))


class CliTest(unittest.TestCase):
    def test_commands_exit_cleanly(self):
        for argv in (["list"], ["show", "3"], ["random"], ["--plain", "show", "2"], ["validate"]):
            with self.subTest(argv=argv):
                self.assertEqual(main(["--color", "never", *argv]), 0)

    def test_unknown_pokemon_fails(self):
        self.assertEqual(main(["show", "missingno"]), 1)


if __name__ == "__main__":
    unittest.main()
