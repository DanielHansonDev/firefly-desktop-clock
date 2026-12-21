"""Run on an isolated display with the preview closed. No real profile is used."""
import argparse
import os
from pathlib import Path
import sys
import tempfile
from dataclasses import replace
from datetime import datetime, timedelta
from time import perf_counter, process_time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtCore import QEvent, QEventLoop, QTimer, Qt
from PySide6.QtWidgets import QApplication
from clock import Clock
from configuration import DEFAULT_APPEARANCE, PRESETS, Preferences, styled
from platform_services import QtDesktop
from system_tray import SystemTray
from window_manager import WindowManager


def memory():
    if sys.platform == 'win32':
        import ctypes as c
        class Counters(c.Structure):
            _fields_ = [('size', c.c_uint32), ('faults', c.c_uint32),
                        ('peak', c.c_size_t), ('rss', c.c_size_t), ('other', c.c_size_t*6)]
        stats = Counters()
        if not c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(-1), c.byref(stats), c.sizeof(stats)):
            raise OSError("No process memory counters")
        return stats.rss / 1048576
    return int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')/1048576


class ObservedClock(Clock):
    paints = 0
    ticks = 0

    def paintEvent(self, event):
        self.paints += 1
        super().paintEvent(event)

    def refresh_time(self):
        self.ticks += 1
        super().refresh_time()


def run(seconds, loops):
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    temp = tempfile.TemporaryDirectory()
    prefs = Preferences(Path(temp.name)/'settings.json')
    clock = ObservedClock()
    wm = WindowManager(app, clock)
    tray = SystemTray(app, clock, wm, prefs, QtDesktop())
    tray.show_clock()
    app.processEvents()
    print('Platform', app.platformName(), 'DPR', clock.devicePixelRatioF(), flush=True)
    for show in (False, True):
        clock.apply_appearance(replace(DEFAULT_APPEARANCE, show_seconds=show))
        app.processEvents()
        clock.paints = clock.ticks = 0
        start = perf_counter()
        cpu = process_time()
        loop = QEventLoop()
        end = QTimer()
        end.setTimerType(Qt.PreciseTimer)
        end.setSingleShot(True)
        end.timeout.connect(loop.quit)
        end.start(seconds*1000)
        loop.exec()
        elapsed = perf_counter()-start
        print(f'seconds={show} {elapsed:.1f}s cpu={(process_time()-cpu)*100/elapsed:.3f}% '
              f'rss={memory():.1f}MiB ticks={clock.ticks} paints={clock.paints}', flush=True)
        tray.show_clock()
    clock.timer.stop()
    start = datetime(2026, 1, 1)
    for name in PRESETS:
        clock.apply_appearance(replace(styled(DEFAULT_APPEARANCE, name), show_seconds=True))
        times = []
        for i in range(100):
            clock.set_clock_time(start+timedelta(seconds=i))
            begin = perf_counter()
            assert not clock.grab().isNull()
            times.append((perf_counter()-begin)*1000)
        print(f'{name} ms/frame median={sorted(times)[49]:.3f} p95={sorted(times)[94]:.3f}',flush=True)
    print('Stress cycles, MiB', flush=True)
    presets = list(PRESETS)
    for i in range(1, loops+1):
        clock.apply_appearance(styled(DEFAULT_APPEARANCE, presets[i%len(presets)]))
        clock.set_clock_time(start + timedelta(minutes=i*17))
        if i%10 == 0:
            tray.settings.show()
            tray.settings.tabs.setCurrentIndex((i//10)%3)
            app.processEvents()
            tray.settings.close()
        app.processEvents()
        app.sendPostedEvents(None, QEvent.DeferredDelete)
        if i in (10,100) or i % 500 == 0 or i == loops:
            print(i,round(memory(),1),flush=True)
    assert not tray.settings.timer.isActive()
    assert not tray.settings.schedule_tab.timer.isActive()
    print('Probe finished',flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seconds', type=int, default=30)
    parser.add_argument('--loops', type=int, default=2000)
    args = parser.parse_args()
    run(args.seconds, args.loops)
