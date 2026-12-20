"""Run from the project root with the preview closed on a Windows desktop."""
import ctypes
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clock
from themes import Library, import_theme, export_theme
from configuration import PRESETS, Preferences, styled
from platform_services import WindowsDesktop
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication


class TestTray(clock.SystemTray):
    def start(self):
        super().start()
        QTimer.singleShot(750, self.verify)

    def verify(self):
        try:
            print(platform.platform(), QApplication.platformName(), self.clock.devicePixelRatioF())
            assert isinstance(self.desktop, WindowsDesktop)
            assert self.clock.isVisible() and self.clock.grab().width()
            assert self.tray.isVisible() and self.tray.isSystemTrayAvailable()
            assert not self.clock.isActiveWindow()
            hwnd = ctypes.c_void_p(int(self.clock.winId()))
            assert ctypes.windll.user32.GetWindowLongW(hwnd, -20) & 8  # WS_EX_TOPMOST
            other = subprocess.run([sys.executable, clock.__file__], timeout=15,
                                   text=True, capture_output=True)
            assert other.returncode == 1 and "already running" in other.stderr, other.stderr
            print("Tray, topmost flag, inactive clock and duplicate rejection passed")
            self.menu.actions()[0].trigger()
            QTest.qWait(200)
            assert self.settings.isVisible()
            sample = Path(clock.__file__).parent / "examples" / "Aurora.clocktheme"
            name, appearance = import_theme(sample)
            gallery = self.settings.themes
            assert gallery.change(name=name, appearance=appearance)
            gallery.cards[name].click()
            QTest.qWait(250)
            assert self.clock.appearance == appearance
            saved = Library(gallery.library.path).items[name]
            output = gallery.library.path.with_name("roundtrip.clocktheme")
            export_theme(output, name, saved)
            assert import_theme(output) == (name, appearance)
            print("Theme import, application, persistence and export passed")
            self.settings.undo.click()
            self.visibility_action.trigger()
            assert not self.clock.isVisible()
            self.visibility_action.trigger()
            assert self.clock.isVisible()
            assert self.preferences.change_appearance(size=420)
            assert self.clock.width() == 420
            for name in PRESETS:
                prefs = self.preferences
                assert prefs.save(styled(prefs.appearance, name), None)
                QTest.qWait(80)
                assert self.clock.appearance == Preferences(prefs.path).appearance
                start = time.perf_counter()
                for _ in range(12):
                    assert not self.clock.grab().isNull()
                print(name, round((time.perf_counter()-start)*1000/12, 2), "ms/grab")
            print("Settings, visibility, resizing, preset rendering and reload passed")
            self.quit_action.trigger()
        except Exception:
            traceback.print_exc()
            QApplication.exit(1)


if __name__ == "__main__":
    if sys.platform != "win32" or not __debug__:
        raise SystemExit("Use Windows Python with assertions enabled")
    with tempfile.TemporaryDirectory() as directory:
        clock.Preferences = lambda: Preferences(Path(directory) / "test.json")
        clock.SystemTray = TestTray
        raise SystemExit(clock.main())
