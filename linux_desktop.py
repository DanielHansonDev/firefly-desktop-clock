"""Linux-only workspace and XDG login integration."""

from shutil import which

from PySide6.QtCore import QProcess, QTimer

import desktop_integration as xdg
from platform_services import QtDesktop


class LinuxDesktop(QtDesktop):
    def __init__(self, backend):
        self.startup = xdg if xdg.is_installed_copy() else None
        self.wmctrl = which("wmctrl") if backend == "xcb" else None
        self.command = QProcess()
        self.timer = QTimer()
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._apply_workspace_request)

    def request_workspaces(self, clock):
        if self.wmctrl:
            self.clock = clock
            # Wait until the X11 window manager has processed the map.
            self.timer.start(120)

    def _apply_workspace_request(self):
        if self.clock.isVisible() and self.command.state() == QProcess.ProcessState.NotRunning:
            self.command.start(self.wmctrl, [
                "-i", "-r", hex(int(self.clock.winId())), "-b", "add,sticky",
            ])
