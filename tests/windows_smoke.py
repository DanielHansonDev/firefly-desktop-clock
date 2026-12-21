"""Run from the project root with the preview closed on a Windows desktop."""
import ctypes
from datetime import datetime, timedelta
from dataclasses import replace
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import clock
from schedule_window import ThemeEditor, local_minute
from scheduler import Schedule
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
            controls = self.controls
            controls.game.click()
            QTest.qWait(180)
            assert self.clock.locked and controls.keys and controls.transparent, controls.info.text()
            hwnd = ctypes.c_void_p(int(self.clock.winId()))
            flags = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
            assert flags & 0x20 and flags & 8, hex(flags)
            def chord(key):
                user = ctypes.windll.user32
                keys = [0x11, 0x12, 0x10, ord(key)]
                for vk in keys:
                    user.keybd_event(vk, 0, 0, 0)
                for vk in reversed(keys):
                    user.keybd_event(vk, 0, 2, 0)
                QTest.qWait(180)
            chord("C")
            assert not self.clock.isVisible()
            chord("L")
            assert self.clock.isVisible() and not self.clock.locked and not controls.transparent
            hwnd = ctypes.c_void_p(int(self.clock.winId()))
            assert not ctypes.windll.user32.GetWindowLongW(hwnd, -20) & 0x20
            controls.passthrough.click()
            controls.rescue.trigger()
            assert not controls.transparent
            print("Gaming mode, input transparency, global shortcuts and tray recovery passed")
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
            self.settings.tabs.setCurrentIndex(1)
            tab = self.settings.pages.currentWidget().widget()
            minute = local_minute()
            tab.timeline.setValue((minute - 25) % 1440)
            editor = ThemeEditor(tab)
            editor.show()
            QTest.qWait(150)
            editor.cards[0].click()
            editor.save.click()
            assert editor.result()
            assert tab.master.isChecked()
            QTest.qWait(150)
            assert self.clock.appearance == appearance
            tab.pause_to(datetime.now() + timedelta(hours=1))
            assert self.clock.appearance == self.preferences.appearance
            assert "Scheduling paused" in tab.live.text()
            tab.pause.click()
            assert self.clock.appearance == appearance
            rules = self.preferences.schedule
            tab.save_schedule(replace(rules, skipped=(datetime.now().date().isoformat(),)))
            assert self.clock.appearance == self.preferences.appearance
            tab.save_schedule(rules)
            assert self.clock.appearance == appearance
            print("Automatic activation, pause, resume and skipped date passed")
            assert tab.timeline.height() >= 66
            tab.timeline.setValue((minute + 360) % 1440)
            assert tab.preview.appearance == self.preferences.appearance
            assert self.clock.appearance == appearance
            assert not self.preferences.change_schedule(Schedule())
            assert self.clock.appearance == self.preferences.appearance
            print("Theme scheduling, preview isolation and base restoration passed")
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
