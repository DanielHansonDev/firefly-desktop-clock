import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from PySide6.QtWidgets import QApplication

from clock_display import ClockDisplay
from configuration import DEFAULT_APPEARANCE, PRESETS, Preferences, styled
from settings_window import SettingsWindow


class AppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "settings.json"
        self.prefs = Preferences(self.path)

    def test_legacy_and_custom(self):
        self.path.write_text('{"version":1,"appearance":{"foreground":"Amber"}}')
        prefs = Preferences(self.path)
        self.assertEqual(prefs.appearance.foreground, "Amber")
        self.assertTrue(prefs.change_appearance(style="Installed font", family="Arial",
            weight="Bold", italic=True, foreground="#03aBC1", accent="#050505",
            fill="Gradient", opacity=60, radius=14, border=2, effect="Shadow"))
        self.assertEqual(Preferences(self.path).appearance, prefs.appearance)
        for key, bad in (("weight","Heavy"),("effect","Blur"),("radius",-1),
                         ("opacity",101),("family",""),("accent","#xyz"),("border",True)):
            self.assertFalse(prefs.change_appearance(**{key:bad}))

    def test_presets_and_extremes(self):
        base = replace(DEFAULT_APPEARANCE, show_seconds=True, use_24_hour=True, padding=0)
        display = ClockDisplay(base)
        for name in PRESETS:
            for width in (192,768):
                a = styled(replace(base, size=width), name)
                self.assertTrue(a.show_seconds and a.use_24_hour)
                self.assertEqual(a.padding,0)
                display.apply_appearance(a)
                image = display.grab().toImage()
                self.assertEqual(display.width(),width-22)
                self.assertFalse(image.isNull())
                if a.fill == "Transparent":
                    self.assertEqual(image.pixelColor(0,0).alpha(),0)

    def test_controls_and_persistence(self):
        w = SettingsWindow(self.prefs, lambda: None)
        w.controls["style"][0].setCurrentText("Installed font")
        w.controls["italic"][0].click()
        w.controls["foreground"][0].choose("#476298")
        w.controls["fill"][0].setCurrentText("Gradient")
        w.ranges["opacity"].setValue(55)
        self.assertTrue(w.preview.appearance.italic)
        self.assertEqual(w.preview.foreground.name(),"#476298")
        self.assertEqual(Preferences(self.path).appearance, w.preview.appearance)
        w.close()

    def test_gallery_navigation_and_undo(self):
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        w = SettingsWindow(self.prefs, lambda: None)
        w.show()
        self.app.processEvents()
        initial = self.prefs.appearance
        QTest.keyClick(w.tabs, Qt.Key_Right)
        self.assertEqual(w.pages.currentIndex(), 1)
        QTest.keyClick(w.tabs, Qt.Key_Left)
        QTest.keyClick(w.looks["Pine"], Qt.Key_Space)
        self.assertTrue(w.looks["Pine"].isChecked())
        w.undo.click()
        self.assertTrue(w.timer.isActive())
        self.assertFalse(w.controls["foreground"][0].isVisible())
        for name, button in w.looks.items():
            button.click()
            self.assertEqual(w.preview.appearance, styled(initial, name))
            self.assertTrue(button.isChecked())
            self.assertEqual(sum(b.isChecked() for b in w.looks.values()), 1)
        w.undo.click()
        self.assertEqual(Preferences(self.path).appearance, styled(initial, "Afterglow"))
        w.customize.click()
        self.assertTrue(w.controls["foreground"][0].isVisible())
        w.controls["show_seconds"][0].click()
        w.undo.click()
        self.assertEqual(w.preview.appearance, styled(initial, "Afterglow"))
        w.customize.click()
        for index in (1, 2, 0):
            w.tabs.setCurrentIndex(index)
            self.assertEqual(w.pages.currentIndex(), index)
        w.resize(460, 440)
        self.app.processEvents()
        self.assertEqual(w.modes.currentWidget().horizontalScrollBar().maximum(), 0)
        w.close()
        self.assertFalse(w.timer.isActive())
