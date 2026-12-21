"""Tray actions and the clock's single settings window."""

from identity import APP_NAME
from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from desktop_controls import DesktopControls
from settings_window import SettingsWindow


def clock_icon(size=32):
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 32, size / 32)
    painter.setPen(QPen(QColor("#5ce8ff"), 2))
    painter.setBrush(QColor("#151515"))
    painter.drawEllipse(3, 3, 26, 26)
    painter.drawLine(16, 8, 16, 16)
    painter.drawLine(16, 16, 22, 19)
    painter.end()
    return QIcon(pixmap)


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

        self.tray = QSystemTrayIcon(clock_icon(), self)
        self.tray.setToolTip(APP_NAME)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.handle_activation)
        app.aboutToQuit.connect(self.tray.hide)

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
