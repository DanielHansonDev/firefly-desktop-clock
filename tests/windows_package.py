"""Exercise real packages only in a disposable Windows test account."""
import ctypes
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

if sys.platform != "win32" or sys.argv[1:] != ["--disposable-vm"] or not __debug__:
    raise SystemExit("Requires --disposable-vm in a temporary Windows desktop")

import winreg
from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication
from identity import APP_ID, APP_NAME
from platform_services import WindowsDesktop

app = QApplication([])
media = Path(__file__).resolve().parent
base = Path(os.environ["LOCALAPPDATA"])/"Programs"/"DesktopClockPreview"
installed = base/"Clock"
setup = media/"ClockInstall.exe"
arp = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_ID}"
run = r"Software\Microsoft\Windows\CurrentVersion\Run"
link = Path(os.environ["APPDATA"])/"Microsoft/Windows/Start Menu/Programs"/(APP_NAME+".lnk")
desk = Path(QStandardPaths.writableLocation(QStandardPaths.DesktopLocation))/(APP_NAME+".lnk")
lock = WindowsDesktop().instance_lock_path()


def reg(key, name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            return winreg.QueryValueEx(k, name)[0]
    except FileNotFoundError:
        return None


def until(test, timeout=40):
    end = time.monotonic()+timeout
    while not test():
        if time.monotonic() >= end:
            raise TimeoutError(test)
        time.sleep(.2)


def run_setup(expected=0):
    result = subprocess.run([setup, "/S"], timeout=180)
    assert result.returncode == expected, result.returncode


def remove():
    subprocess.run([base/"Uninstall.exe", "/S"], check=True, timeout=120)
    until(lambda: not (base/"Uninstall.exe").exists())
    assert not link.exists() and not desk.exists()
    assert reg(arp, "DisplayName") is None and reg(run, APP_ID) is None
    assert not installed.exists(), list(installed.iterdir())[:3]


def launch(root):
    # Exercise the actual shell launcher. Only end the new guest process
    # after matching its full executable path, lock ownership and window.
    assert not lock.exists()
    exe = root/"Desktop Clock.exe"
    subprocess.run([exe], check=True, timeout=20)
    until(lambda: lock.exists() and lock.stat().st_size)
    pid = int(lock.read_text().splitlines()[0])
    kernel = ctypes.WinDLL("kernel32")
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = ctypes.c_void_p(kernel.OpenProcess(0x101001, False, pid))
    assert handle
    path = ctypes.create_unicode_buffer(32768)
    size = ctypes.c_ulong(len(path))
    assert kernel.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size))
    assert Path(path.value) == root/"runtime"/"pythonw.exe", path.value
    user = ctypes.windll.user32
    user.FindWindowW.restype = ctypes.c_void_p
    def visible():
        win = ctypes.c_void_p(user.FindWindowW(None, APP_NAME))
        who = ctypes.c_ulong()
        user.GetWindowThreadProcessId(win, ctypes.byref(who))
        return who.value == pid and user.IsWindowVisible(win)
    until(visible)
    if root == installed:
        run_setup(10)
    subprocess.run([exe], timeout=20)
    time.sleep(1)
    assert int(lock.read_text().splitlines()[0]) == pid
    assert kernel.TerminateProcess(handle, 0)
    assert kernel.WaitForSingleObject(handle, 8000) == 0
    kernel.CloseHandle(handle)
    assert int(lock.read_text().splitlines()[0]) == pid
    lock.unlink()


def exercise(root):
    subprocess.run([root/"runtime"/"python.exe", "-B", "-c", """
import launch, clock
from PySide6.QtCore import QTimer
from pathlib import Path
import traceback
class Probe(clock.SystemTray):
    def start(self):
        QTimer.singleShot(500,self.verify)
    def verify(self):
        try:
            p=self.preferences
            if (launch.ROOT/'installed.flag').exists():
                assert self.desktop.startup
                self.desktop.startup.set_autostart(True)
                assert self.desktop.startup.autostart_enabled()
                self.desktop.startup.set_autostart(False)
                assert not self.desktop.startup.autostart_enabled()
                self.desktop.startup.set_autostart(True)
            else:
                assert not self.desktop.startup
                assert p.path == launch.ROOT/'Data'/'settings.json'
            assert p.change_appearance(size=423)
            self.settings.themes.change(name="Trial",appearance=p.appearance)
            assert p.path.with_name('themes.json').exists()
            self.quit_action.trigger()
        except Exception:
            traceback.print_exc()
            clock.QApplication.exit(4)
clock.SystemTray=Probe
raise SystemExit(launch.main())
"""], cwd=root/"runtime", timeout=40, check=True)


if __name__ == "__main__":
    print("Package tests", flush=True)
    assert installed.is_dir() and link.is_file() and desk.is_file(), (installed, link, desk)
    assert reg(arp, "DisplayName") == APP_NAME
    assert reg(run, APP_ID) == f'"{installed / "Desktop Clock.exe"}"'
    print("Wizard, menu, desktop, login, installed apps passed", flush=True)
    launch(installed)
    exercise(installed)
    print("EXE, duplicate guard, upgrade guard and startup toggle passed", flush=True)
    prefs = Path(QStandardPaths.writableLocation(QStandardPaths.GenericConfigLocation))/APP_ID
    saved = {p: p.read_bytes() for p in (prefs/"settings.json", prefs/"themes.json")}
    run_setup()
    assert all(p.read_bytes() == data for p,data in saved.items())
    assert reg(run, APP_ID) and desk.exists()
    print("Upgrade and preferences passed", flush=True)
    remove()
    assert all(p.read_bytes() == data for p,data in saved.items())
    run_setup()
    assert not desk.exists() and not reg(run, APP_ID)
    assert link.exists() and all(p.read_bytes() == data for p,data in saved.items())
    launch(installed)
    remove()
    print("Clean removal, reinstall, defaults and recovery passed", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        portable = Path(folder)/"Travel Clock"
        with zipfile.ZipFile(media/"Clock.zip") as z:
            z.extractall(portable)
        launch(portable)
        exercise(portable)
        assert (portable/"Data"/"themes.json").is_file()
        assert not link.exists() and not reg(run, APP_ID)
        assert all(p.read_bytes() == data for p,data in saved.items())
    print("Portable EXE, separate data and no shortcuts passed", flush=True)
