import json
import tempfile
import unittest
from pathlib import Path

import foldertidy as ft


class FolderTidyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        for name in ["photo.JPG", "song.mp3", "report.pdf", "setup.exe", "weird.xyz", ".hidden"]:
            (self.dir / name).write_text(name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_category(self):
        self.assertEqual(ft.category_for(Path("a.PNG")), "Images")
        self.assertEqual(ft.category_for(Path("a.unknown")), "Other")

    def test_dry_run_moves_nothing(self):
        moves = ft.tidy(self.dir, dry_run=True)
        self.assertEqual(len(moves), 5)
        self.assertTrue((self.dir / "photo.JPG").exists())

    def test_tidy_and_undo(self):
        ft.tidy(self.dir)
        self.assertTrue((self.dir / "Images" / "photo.JPG").exists())
        self.assertTrue((self.dir / "Other" / "weird.xyz").exists())
        self.assertTrue((self.dir / ".hidden").exists())  # hidden files are left alone
        self.assertEqual(ft.undo(self.dir), 5)
        self.assertTrue((self.dir / "photo.JPG").exists())
        self.assertFalse((self.dir / "Images").exists())
        self.assertFalse((self.dir / ft.LOG_NAME).exists())

    def test_name_collision(self):
        (self.dir / "Images").mkdir()
        (self.dir / "Images" / "photo.JPG").write_text("old")
        ft.tidy(self.dir)
        self.assertTrue((self.dir / "Images" / "photo (1).JPG").exists())
        self.assertEqual((self.dir / "Images" / "photo.JPG").read_text(), "old")

    def test_by_date(self):
        moves = ft.plan(self.dir, by="date")
        self.assertRegex(moves[0][1].parent.name, r"^\d{4}-\d{2}$")

    def test_custom_config(self):
        cfg = self.dir / ".rules.json"
        cfg.write_text(json.dumps({"Weird": ["xyz"]}))
        rules = ft.load_rules(cfg)
        self.assertEqual(ft.category_for(Path("a.xyz"), rules), "Weird")

    def test_cli_bad_path(self):
        self.assertEqual(ft.main([str(self.dir / "nope")]), 2)


if __name__ == "__main__":
    unittest.main()
