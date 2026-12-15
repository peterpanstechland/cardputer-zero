import unittest
import os
import tempfile
from unittest.mock import patch
import xml.etree.ElementTree as ET
from pathlib import Path

from pocket.help import CATALOG, NUMBERS, TOPICS, navigate, language, preference_path, switch_language


class TestHelp(unittest.TestCase):
    def test_bilingual_topics(self):
        self.assertEqual(set(CATALOG), {"zh", "en"})
        for lang, topics in CATALOG.items():
            self.assertEqual(len(topics), len(NUMBERS))
            for title, rows in topics:
                self.assertEqual(len(rows), 5)
                self.assertTrue(title and all(key and text for key, text in rows))
                if lang == "en":
                    self.assertTrue(title.isascii())
                    self.assertTrue(all(key.isascii() and text.isascii() for key, text in rows))

    def test_remember_language(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"XDG_CONFIG_HOME":directory}):
            self.assertEqual(language(), "zh")
            self.assertEqual(switch_language(language()), "en")
            self.assertEqual(language(), "en")
            self.assertEqual(switch_language(language()), "zh")
            self.assertEqual(language(), "zh")
            preference_path().write_bytes(b"\xff")
            self.assertEqual(language(), "zh")
            with patch("pocket.help.os.replace", side_effect=PermissionError):
                self.assertEqual(switch_language("zh"), "en")
            self.assertEqual(list(preference_path().parent.iterdir()), [preference_path()])

    def test_digits_and_index(self):
        self.assertEqual(len(NUMBERS), len(TOPICS))
        for index, digit in enumerate(NUMBERS):
            self.assertEqual(len(TOPICS[index][1]), 5)
            self.assertEqual(navigate(None, 0, digit), (index, index))
            self.assertEqual(navigate(index, index, "Tab"), (None, index))
            self.assertEqual(navigate(None, index, "Return"), (index, index))

    def test_paging_and_exit(self):
        self.assertEqual(navigate(None, 0, "Right"), (None, 1))
        self.assertEqual(navigate(None, 0, "Up"), (None, 8))
        for key in ("a", "Prior", "Page_Up", "Left"):
            self.assertEqual(navigate(0, 0, key), (9, 9))
        for key in ("d", "Next", "Page_Down", "Right"):
            self.assertEqual(navigate(9, 9, key), (0, 0))
        for key in ("Help", "Escape", "q"):
            self.assertEqual(navigate(None, 0, key)[0], -1)
        self.assertEqual(navigate(1, 1, "unknown"), (1, 1))

    def test_desktop_shortcut(self):
        root = ET.parse(Path(__file__).parent/"pocket"/"rc.xml")
        bindings = [el.get("key") for el in root.iter("keybind")]
        self.assertEqual(len(bindings),len(set(bindings)))
        self.assertIn("A-h", bindings)
        self.assertIsNotNone(root.find(".//keybind[@key='Help']/action[@command='pocket help']"))


if __name__ == "__main__":
    unittest.main()
