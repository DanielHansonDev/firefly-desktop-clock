"""Floating local-time clock for an X11 desktop."""

import signal
import sys
from datetime import datetime

from PySide6.QtCore import QLockFile, Qt, QTimer, Signal
from PySide6.QtWidgets import QApplication

from clock_display import ClockDisplay
from configuration import DEFAULT_APPEARANCE, Preferences
from identity import APP_ID, APP_NAME, APP_VERSION
from scheduler import active_profile, effective_appearance
from platform_services import desktop_for
from system_tray import SystemTray, application_icon
from window_manager import WindowManager


def tick_delay(now, show_seconds):
    """Align with the next displayed boundary, checking for wall-time jumps."""
    ms = 1000 - now.microsecond // 1000
    if not show_seconds:
        ms += (59 - now.second) * 1000
    # Bound resume, timezone change and Python signal handling latency.
    return min(ms, 5000)


class Clock(ClockDisplay):
    drag_finished = Signal()
    minute_changed = Signal(int)

    def __init__(self, appearance=DEFAULT_APPEARANCE):
        super().__init__(
            appearance,
            flags=Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setWindowTitle(APP_NAME)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.locked = False
        self.drag_offset = None
        now = self.display_time
        self.last_minute = (now.date(), now.hour * 60 + now.minute)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_time)
        self.timer.setSingleShot(True)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.arm_timer()

    def arm_timer(self):
        seconds = self.isVisible() and self.appearance.show_seconds
        self.timer.start(tick_delay(datetime.now(), seconds))

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_time()

    def apply_appearance(self, appearance):
        super().apply_appearance(appearance)
        if hasattr(self, "timer"):
            self.set_clock_time(datetime.now())
            self.arm_timer()

    def refresh_time(self):
        now = datetime.now()
        self.set_clock_time(now)
        minute = now.hour * 60 + now.minute
        if (now.date(), minute) != self.last_minute:
            self.last_minute = (now.date(), minute)
            self.minute_changed.emit(minute)
        self.arm_timer()

    def mousePressEvent(self, event):
        if not self.locked and event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = event.position().toPoint()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_offset)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.drag_offset is not None:
            self.drag_offset = None
            self.drag_finished.emit()
            event.accept()
        else:
            super().mouseReleaseEvent(event)


def main():
    if sys.argv[1:] == ["--version"]:
        print(f"{APP_NAME} {APP_VERSION}")
        return 0
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(application_icon())
    app.setDesktopFileName(APP_ID)
    app.setQuitOnLastWindowClosed(False)
    desktop = desktop_for(app)
    try:
        lock = QLockFile(str(desktop.instance_lock_path()))
    except OSError as error:
        print(f"{APP_NAME} could not prepare its instance lock. {error}", file=sys.stderr)
        return 1
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        if lock.error() == QLockFile.LockError.LockFailedError:
            print(f"{APP_NAME} is already running. Use its system tray icon.", file=sys.stderr)
        else:
            print(f"{APP_NAME} could not create its instance lock.", file=sys.stderr)
        return 1

    preferences = Preferences()
    clock = Clock(preferences.appearance)
    window_manager = WindowManager(app, clock)

    def save_recovered_position():
        if preferences.position is not None:
            preferences.save_position(clock.pos())

    def save_drag_position():
        window_manager.finish_drag(preferences.snap)
        preferences.save_position(clock.pos())

    def apply_scheduled_appearance(save_position=False):
        now = datetime.now()
        profile = active_profile(preferences.schedule, now.hour * 60 + now.minute, now.date())
        appearance = effective_appearance(preferences.appearance, profile)
        window_manager.apply_appearance(
            appearance, scheduled=profile is not None, save_position=save_position
        )

    preferences.appearance_changed.connect(lambda: apply_scheduled_appearance(save_position=True))
    preferences.schedule_changed.connect(lambda: apply_scheduled_appearance())
    clock.minute_changed.connect(lambda: apply_scheduled_appearance())
    window_manager.position_recovered.connect(save_recovered_position)
    clock.drag_finished.connect(save_drag_position)
    if preferences.position is None:
        window_manager.reset_position()
    else:
        clock.move(*preferences.position)
        window_manager.recover_position()
    apply_scheduled_appearance()
    signal.signal(signal.SIGINT, lambda *_: app.exit(0))
    tray = SystemTray(app, clock, window_manager, preferences, desktop)
    tray.show_clock()
    tray.start()
    if sys.argv[1:] == ["--settings"]:
        tray.open_settings()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
