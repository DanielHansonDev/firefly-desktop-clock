import unittest
from unittest.mock import Mock, patch

from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication

from configuration import Preferences
from linux_desktop import LinuxDesktop
from platform_services import QtDesktop, WindowsDesktop, desktop_for
from settings_window import SettingsWindow


class PlatformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_generic_desktop_needs_no_linux_services(self):
        with patch("platform_services.sys.platform", "darwin"):
            desktop = desktop_for(self.app)
        self.assertIs(type(desktop), QtDesktop)
        self.assertIsNone(desktop.startup)
        desktop.request_workspaces(None)

    def test_windows_selection(self):
        with patch("platform_services.sys.platform", "win32"):
            self.assertIsInstance(desktop_for(self.app), WindowsDesktop)

    def test_workspace_command_only_selected_for_xcb(self):
        with patch("linux_desktop.which", return_value="/usr/bin/wmctrl"):
            self.assertIsNone(LinuxDesktop("wayland").wmctrl)
            self.assertIsNotNone(LinuxDesktop("xcb").wmctrl)
        with patch("linux_desktop.which", return_value=None):
            self.assertIsNone(LinuxDesktop("xcb").wmctrl)

    def test_standalone_settings_preserve_access_and_quit(self):
        window = SettingsWindow(Preferences(), lambda: None)
        action = QAction(window)
        quit_requested = Mock()
        action.triggered.connect(quit_requested)
        window.enable_standalone_controls(action)
        window.show()
        window.close()
        self.assertTrue(window.isMinimized())
        window.close_button.click()
        quit_requested.assert_called_once()
        window.hide()
        window.deleteLater()
