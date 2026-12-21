import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from clock import Clock
from configuration import Preferences
from platform_services import QtDesktop
from system_tray import SystemTray
from window_manager import WindowManager, snapped_position


class ControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.p = Preferences(Path(folder.name)/"settings.json")
        self.c = Clock()
        self.m = WindowManager(self.app, self.c)
        self.tray = SystemTray(self.app, self.c, self.m, self.p, QtDesktop())
        self.ui = self.tray.controls
        self.ui.supported = True
        for toggle in (self.ui.game, self.ui.passthrough, self.ui.hotkeys):
            toggle.setEnabled(True)
        self.addCleanup(self.tray.deleteLater)
        self.addCleanup(self.tray.settings.deleteLater)
        self.addCleanup(self.c.close)
        self.addCleanup(self.c.deleteLater)

    def test_lock_drag_and_persistence(self):
        self.ui.lock.click()
        self.ui.snap.click()
        QTest.mousePress(self.c, Qt.LeftButton)
        self.assertIsNone(self.c.drag_offset)
        QTest.mouseRelease(self.c, Qt.LeftButton)
        saved = Preferences(self.p.path)
        self.assertTrue(saved.locked and saved.snap)
        self.ui.rescue.trigger()
        self.assertFalse(Preferences(self.p.path).locked)
        QTest.mousePress(self.c, Qt.LeftButton)
        self.assertIsNotNone(self.c.drag_offset)
        QTest.mouseRelease(self.c, Qt.LeftButton)

    def test_snap_negative_origin(self):
        area = QRect(-1600, 100, 1600, 900)
        self.assertEqual(snapped_position(QRect(-1592,108,300,80),area), QPoint(-1600,100))
        self.assertEqual(snapped_position(QRect(-311,920,300,80),area), QPoint(-300,920))
        self.assertEqual(snapped_position(QRect(-350,300,300,80),area), QPoint(-350,300))

    @patch("desktop_controls.register")
    def test_game_restores_previous_choices(self, register):
        self.ui.lock.click()
        self.ui.game.click()
        flags = self.c.windowHandle().flags() if self.app.platformName() == "xcb" else self.c.windowFlags()
        self.assertTrue(flags & Qt.WindowTransparentForInput)
        self.assertFalse(self.c.isVisible())
        self.ui.game.click()
        self.assertTrue(self.c.locked)
        self.assertFalse(self.ui.transparent)
        register.return_value.close.assert_called_once()
        self.ui.game.click()
        self.ui.toggle_lock()
        self.assertTrue(self.c.isVisible())
        self.assertFalse(self.c.locked or self.ui.transparent or self.ui.game.isChecked())

    @patch("desktop_controls.register", side_effect=OSError)
    def test_conflict_has_tray_recovery(self, register):
        self.ui.game.click()
        self.assertIn("unavailable", self.ui.info.text())
        self.assertTrue(self.ui.rescue.isVisible())
        self.ui.rescue.trigger()
        self.assertFalse(self.ui.transparent or self.c.locked)

    def test_move_to_monitor(self):
        self.ui.move_here()
        area = self.app.primaryScreen().availableGeometry()
        self.assertTrue(area.contains(self.c.geometry()))
        self.assertEqual(self.p.position, self.c.pos().toTuple())

    @patch("desktop_controls.register")
    def test_x11_click_through_preserves_mapped_clock(self, register):
        if self.app.platformName() != "xcb":
            self.skipTest("Requires X11")
        from PySide6.QtTest import QSignalSpy
        self.tray.show_clock()
        handle = self.c.windowHandle()
        changes = QSignalSpy(handle.visibleChanged)
        for toggle in (self.ui.game, self.ui.passthrough):
            toggle.click()
            self.assertTrue(handle.flags() & Qt.WindowTransparentForInput)
            self.assertTrue(handle.flags() & Qt.WindowStaysOnTopHint)
            toggle.click()
            self.assertFalse(handle.flags() & Qt.WindowTransparentForInput)
        self.assertEqual(changes.count(), 0)
        self.ui.game.click()
        self.tray.toggle_clock()
        self.tray.toggle_clock()
        self.assertTrue(handle.flags() & Qt.WindowTransparentForInput)
        self.ui.rescue.trigger()
        self.assertFalse(handle.flags() & Qt.WindowTransparentForInput)
        self.assertTrue(self.c.isVisible())

    def test_firefly_identity_and_icons(self):
        from system_tray import application_icon, tray_icon
        self.assertEqual(self.c.windowTitle(), "Firefly Desktop Clock")
        self.assertEqual(self.tray.tray.toolTip(), self.c.windowTitle())
        self.assertEqual(self.tray.settings.windowTitle(), self.c.windowTitle() + " Settings")
        self.assertTrue({16, 128, 256}.issubset(s.width() for s in application_icon().availableSizes()))
        for light in (False, True):
            icon = tray_icon(light)
            for n in (16, 20, 22, 24, 32):
                image = icon.pixmap(QSize(n, n), 1.0).toImage()
                self.assertEqual(image.width(), n)
                self.assertEqual(image.pixelColor(int(n*.4), int(n*.63)).alpha(), 0)
                self.assertGreater(image.pixelColor(int(n*.4), int(n*.16)).alpha(), 0)

    def test_panel_change_keeps_the_same_tray(self):
        tray = self.tray.tray
        with patch("system_tray.panel_is_light", return_value=True):
            self.tray.refresh_icon()
        before = tray.icon().pixmap(32, 32).toImage()
        with patch("system_tray.panel_is_light", return_value=False):
            self.tray.refresh_icon()
        self.assertIs(self.tray.tray, tray)
        self.assertNotEqual(before, tray.icon().pixmap(32, 32).toImage())
