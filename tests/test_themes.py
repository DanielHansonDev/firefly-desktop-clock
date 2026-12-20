import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QMessageBox, QMenu, QFileDialog
from configuration import DEFAULT_APPEARANCE, Preferences, styled
from settings_window import SettingsWindow
from themes import Library, export_theme, import_theme, snapshot


class ThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "themes.json"
        self.file = self.root / "shared.clocktheme"
        self.look = replace(styled(DEFAULT_APPEARANCE, "Midnight"), size=511,
                            foreground="#487A1F", padding=21, show_seconds=True)
        self.lib = Library(self.path)

    def test_roundtrip_and_minimal_export(self):
        export_theme(self.file, "Café", self.look)
        name, value = import_theme(self.file)
        self.assertEqual((name, value), ("Café", self.look))
        self.assertEqual(set(json.loads(self.file.read_text(encoding="utf8"))["theme"]),
                         {"name", "appearance"})
        self.lib.change(name=name, appearance=value)
        self.assertEqual(Library(self.path).items, {"Café": self.look})

    def test_conflicts_and_immutable_builtins(self):
        self.lib.change(name="Café", appearance=self.look)
        for name in (" Cafe\u0301 ", "CAFÉ", "arcade", "", "a"*49, "a\nb"):
            with self.assertRaises(ValueError):
                self.lib.change(name=name, appearance=self.look)
        self.assertEqual(Library(self.path).items, {"Café": self.look})

    def test_invalid_files(self):
        for data in (b"{}", b"[]", b"{", b"\xff", b" "*16385, b"["*2000+b"]"*2000,
                     b'{"version":1,"version":1,"theme":{}}'):
            self.file.write_bytes(data)
            with self.assertRaises(ValueError):
                import_theme(self.file)
        for key, value in (("opacity", 101), ("size", True), ("style", []),
                           ("font_file", "x"), ("family", "bad\x00font"), ("radius", -5),
                           ("effect", "bad"), ("foreground", "#gghh11")):
            doc = {"version":1, "theme":snapshot("Bad", self.look)}
            doc["theme"]["appearance"][key] = value
            self.file.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                import_theme(self.file)
        for key, value in (("version", True), ("version", 2), ("schedule", {}),
                           ("position", [2,4]), ("command", "run")):
            doc = {"version":1, "theme":snapshot("Bad", self.look)}
            doc[key] = value
            self.file.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                import_theme(self.file)

    def test_corrupt_library_preserved(self):
        self.path.write_bytes(b"broken")
        lib = Library(self.path)
        self.assertTrue(lib.error)
        with self.assertRaises(ValueError):
            lib.change(name="Keep", appearance=self.look)
        self.assertEqual(self.path.read_bytes(), b"broken")

    def test_failed_write_preserves_memory_and_disk(self):
        self.lib.change(name="Keep", appearance=self.look)
        with patch("themes.write_text", side_effect=OSError("full")):
            with self.assertRaises(OSError):
                self.lib.change(old="Keep")
        self.assertEqual(self.lib.items, {"Keep": self.look})
        self.assertEqual(Library(self.path).items, self.lib.items)

    def test_gallery_save_apply_undo_and_import(self):
        prefs = Preferences(self.root / "settings.json")
        prefs.save(self.look, (30,40))
        w = SettingsWindow(prefs, lambda: None)
        self.addCleanup(w.close)
        w.show()
        w.customize.click()
        with patch("theme_gallery.QInputDialog.getText", return_value=("Work",True)):
            w.save_theme.click()
        self.assertTrue(w.themes.isVisible())
        self.assertTrue(w.themes.cards["Work"].isChecked())
        w.apply_preset("Pine")
        self.app.processEvents()
        self.assertTrue(w.collections.rect().contains(w.collections.tabRect(1)))
        before = prefs.appearance
        export_theme(self.file, "New", self.look)
        with patch("theme_gallery.QFileDialog.getOpenFileName", return_value=(str(self.file),"")), \
             patch("theme_gallery.QInputDialog.getText", return_value=("Imported",True)):
            w.themes.import_button.click()
        self.assertEqual(prefs.appearance,before)
        w.themes.cards["Imported"].click()
        self.assertEqual(prefs.appearance,self.look)
        self.assertEqual(tuple(prefs.position),(30,40))
        w.undo.click()
        self.assertEqual(prefs.appearance,before)
        self.assertEqual(Library(self.path).items["Imported"], self.look)

    def test_manage_menu(self):
        prefs = Preferences(self.root / "settings.json")
        w = SettingsWindow(prefs, lambda: None)
        self.addCleanup(w.close)
        w.show()
        gallery = w.themes
        gallery.change(name="First", appearance=self.look)

        class AcceptBox(QMessageBox):
            def exec(self):
                return QMessageBox.Yes

        class ExportDialog(QFileDialog):
            def exec(dialog):
                return 1

            def selectedFiles(dialog):
                return [str(self.file)]

        def choose(name, action, new=""):
            class TestMenu(QMenu):
                def exec(menu, pos):
                    return next(a for a in menu.actions() if a.text().startswith(action))
            with patch("theme_gallery.QMenu", TestMenu), \
                 patch("theme_gallery.QInputDialog.getText", return_value=(new,True)), \
                 patch("theme_gallery.QMessageBox", AcceptBox):
                gallery.options(name)

        choose("First", "Rename", "Second")
        choose("Second", "Duplicate", "Third")
        choose("Third", "Replace")
        self.assertEqual(Library(self.path).items["Third"], DEFAULT_APPEARANCE)
        with patch("theme_gallery.QFileDialog", ExportDialog):
            choose("Second","Export")
        self.assertEqual(import_theme(self.file), ("Second", self.look))
        choose("Third", "Delete")
        self.assertEqual(Library(self.path).items, {"Second":self.look})
