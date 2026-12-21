"""Tray actions and the clock's single settings window."""

import sys
from pathlib import Path

from identity import APP_NAME
from PySide6.QtCore import QObject
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from desktop_controls import DesktopControls
from settings_window import SettingsWindow


def application_icon():
    return QIcon(str(Path(__file__).with_name("firefly.ico")))


def panel_is_light(app):
    # Windows can use a dark taskbar with light application windows.
    if sys.platform == "win32":
        import winreg
        try:
            key = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as handle:
                return bool(winreg.QueryValueEx(handle, "SystemUsesLightTheme")[0])
        except OSError:
            pass
    # Qt has no cross-platform API for the panel's background color.
    return app.palette().window().color().lightness() >= 128


def tray_icon(light):
    name = "tray-on-light.ico" if light else "tray-on-dark.ico"
    return QIcon(str(Path(__file__).with_name(name)))


class SystemTray(QObject):
    def __init__(self, app, clock, window_manager, preferences, desktop):
        super().__init__(app)
        self.desktop = desktop
        self.clock = clock
        self.window_manager = window_manager

        self.preferences = preferences
        self.settings = SettingsWindow(preferences, self.reset_position, desktop.startup)
        self.settings.toggle_clock_requested.connect(self.toggle_clock)

        self.menu = QMenu()
        self.menu.addAction("Settings", self.open_settings)
        self.visibility_action = self.menu.addAction("", self.toggle_clock)
        self.menu.addAction("Reset position", self.reset_position)
        self.controls = DesktopControls(app, self)
        clock.drag_finished.connect(self.controls.refresh_screens)
        self.menu.addSeparator()
        self.quit_action = self.menu.addAction("Quit", lambda: app.exit(0))

        self.tray = QSystemTrayIcon(tray_icon(panel_is_light(app)), self)
        app.paletteChanged.connect(self.refresh_icon)
        app.styleHints().colorSchemeChanged.connect(self.refresh_icon)
        self.tray.setToolTip(APP_NAME)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.handle_activation)
        app.aboutToQuit.connect(self.tray.hide)

    def refresh_icon(self, *_):
        self.tray.setIcon(tray_icon(panel_is_light(self.parent())))

    def start(self):
        self.tray.show()
        if not self.desktop.tray_available():
            self.settings.enable_standalone_controls(self.quit_action)
            self.open_settings()

    def show_clock(self):
        self.window_manager.recover_position()
        self.clock.show()
        self.desktop.request_workspaces(self.clock)
        self.update_visibility_label()

    def reset_position(self):
        if self.preferences.clear_position():
            self.window_manager.reset_position()
            self.controls.refresh_screens()

    def toggle_clock(self):
        if self.clock.isVisible():
            self.clock.hide()
            self.update_visibility_label()
        else:
            self.show_clock()

    def update_visibility_label(self):
        label = "Hide clock" if self.clock.isVisible() else "Show clock"
        self.settings.visibility_button.setText(label)
        self.visibility_action.setText(label)

    def handle_activation(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_settings()

    def open_settings(self):
        if self.settings.isMinimized():
            self.settings.showNormal()
        else:
            self.settings.show()
        if self.settings.schedule_tab.isVisible():
            self.settings.schedule_tab.jump_now()
        self.settings.raise_()
        self.settings.activateWindow()
