"""Qt desktop capabilities with optional native integrations."""

import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QSystemTrayIcon

from identity import APP_ID


class QtDesktop:
    startup = None

    def instance_lock_path(self):
        directory = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.RuntimeLocation)
        if not directory:
            directory = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
            if not directory:
                raise OSError("No local application directory available")
            Path(directory).mkdir(parents=True, exist_ok=True)
        return Path(directory) / f"{APP_ID}.lock"

    def tray_available(self):
        return QSystemTrayIcon.isSystemTrayAvailable()

    def request_workspaces(self, clock):
        """Qt has no generic sticky-workspace request."""


class WindowsDesktop(QtDesktop):
    def instance_lock_path(self):
        # Keep the lock local to this user and machine, outside roaming settings.
        location = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
        if not location:
            raise OSError("Windows local application data is unavailable")
        directory = Path(location) / APP_ID
        directory.mkdir(parents=True, exist_ok=True)
        return directory / "instance.lock"


def desktop_for(app):
    if sys.platform == "win32":
        return WindowsDesktop()
    if sys.platform.startswith("linux"):
        from linux_desktop import LinuxDesktop
        return LinuxDesktop(app.platformName())
    return QtDesktop()
