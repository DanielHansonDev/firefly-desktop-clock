from dataclasses import replace
from unittest import TestCase

from PySide6.QtCore import QPoint, QRect
from PySide6.QtWidgets import QApplication

from clock import Clock
from configuration import DEFAULT_APPEARANCE
from window_manager import WindowManager, recovered_position


class WindowManagerTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.clock = Clock()
        self.clock.timer.stop()
        self.manager = WindowManager(self.app, self.clock)
        self.screen = self.app.primaryScreen().availableGeometry()
        self.anchor = QPoint(self.screen.right() - self.clock.width() + 1, self.screen.top() + 16)
        self.clock.move(self.anchor)
        self.expanded = replace(DEFAULT_APPEARANCE, size=700)

    def tearDown(self):
        self.clock.close()

    def test_scheduled_resize_restores_position_when_override_ends(self):
        self.manager.apply_appearance(self.expanded, scheduled=True)
        self.assertNotEqual(self.clock.pos(), self.anchor)
        self.manager.apply_appearance(DEFAULT_APPEARANCE, scheduled=False)
        self.assertEqual(self.clock.pos(), self.anchor)

    def test_manual_move_replaces_temporary_anchor(self):
        self.manager.apply_appearance(self.expanded, scheduled=True)
        moved = self.screen.topLeft()
        self.clock.move(moved)
        self.manager.finish_drag()
        self.manager.apply_appearance(DEFAULT_APPEARANCE, scheduled=False)
        self.assertEqual(self.clock.pos(), moved)

    def test_recover_position_after_secondary_screen_is_removed(self):
        remaining = QRect(0, 0, 1920, 1080)
        removed = QRect(-1600, 200, 1600, 900)
        clock = QRect(-500, 300, 384, 111)
        self.assertEqual(recovered_position(clock, [remaining, removed]), clock.topLeft())
        self.assertEqual(recovered_position(clock, [remaining]), QPoint(0, 300))
