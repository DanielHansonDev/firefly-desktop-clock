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


class WindowsStartup:
    key = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def __init__(self, launcher):
        import winreg
        self.registry = winreg
        self.command = f'"{launcher}"'

    def current(self):
        reg = self.registry
        try:
            with reg.OpenKey(reg.HKEY_CURRENT_USER, self.key) as key:
                return reg.QueryValueEx(key, APP_ID)[0]
        except FileNotFoundError:
            return None

    def autostart_enabled(self):
        try:
            return self.current() == self.command
        except OSError:
            return False

    def set_autostart(self, enabled):
        reg = self.registry
        value = self.current()
        if value not in (None, self.command):
            raise OSError("Another startup command already uses this name.")
        with reg.CreateKeyEx(reg.HKEY_CURRENT_USER, self.key, 0, reg.KEY_SET_VALUE) as key:
            if enabled:
                reg.SetValueEx(key, APP_ID, 0, reg.REG_SZ, self.command)
            elif value is not None:
                reg.DeleteValue(key, APP_ID)


class WindowsDesktop(QtDesktop):
    def __init__(self):
        root = Path(__file__).resolve().parents[1]
        launcher = root / "Desktop Clock.exe"
        if (root / "installed.flag").is_file() and launcher.is_file():
            self.startup = WindowsStartup(launcher)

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
