"""Alpha regressions for timing, weekly boundaries, keyboard and drawing."""
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from clock import Clock, tick_delay
from configuration import DEFAULT_APPEARANCE, PRESETS, Preferences, styled
from schedule_window import RepeatDays
from scheduler import Profile, Schedule, next_change, profile_at, validate_schedule
from settings_window import SettingsWindow


class BoundaryTests(unittest.TestCase):
    def test_tick_boundaries(self):
        now = datetime(2028, 2, 29, 23, 59, 59, 999999)
        for seconds in (True, False):
            self.assertEqual(tick_delay(now, seconds), 1)
        self.assertEqual(tick_delay(now.replace(second=12), False), 5000)
        self.assertEqual(tick_delay(now.replace(second=58, microsecond=0), False), 2000)
        self.assertEqual(tick_delay(now.replace(microsecond=0), True), 1000)

    def test_adjacent_minutes_and_disabled_conflict(self):
        slots = tuple(Profile(str(i), i, (i+1)%1440) for i in range(1440))
        disabled = Profile("disabled", 1439, 1, False)
        rules = Schedule(True, slots+(disabled,))
        self.assertEqual(validate_schedule(rules), "")
        self.assertIn("overlaps", validate_schedule(replace(rules, profiles=slots+(replace(disabled, enabled=True),))))

    def test_randomized_overlap_against_minute_sets(self):
        rng = random.Random(720)
        for _ in range(100):
            slots = []
            occupied = set()
            clash = False
            for i in range(4):
                start = rng.randrange(1440)
                length = rng.randrange(1, 600)
                days = tuple(rng.sample(range(7), rng.randrange(1, 4)))
                slots.append(Profile(str(i), start, (start+length)%1440, days=days))
                minutes = {(day*1440+start+m)%10080 for day in days for m in range(length)}
                clash |= bool(minutes & occupied)
                occupied.update(minutes)
            self.assertEqual(bool(validate_schedule(Schedule(True, tuple(slots)))), clash)

    def test_skip_midnight_and_resume_overnight(self):
        night = Profile("Night", 1320, 360)
        rules = Schedule(True, (night,), ("2028-02-29",))
        before = datetime(2028, 2, 28, 23, 30)
        self.assertEqual(next_change(rules, before), (datetime(2028, 2, 29), None))
        self.assertEqual(next_change(rules, datetime(2028, 2, 29)), (datetime(2028, 3, 1), night))
        self.assertEqual(next_change(replace(rules, pause_until="2028-03-01T02:45"), before),
                         (datetime(2028, 3, 1, 2, 45), night))

    def test_many_consecutive_skips(self):
        start = datetime(2028, 1, 1)
        skipped = tuple((start+timedelta(days=i)).date().isoformat() for i in range(366))
        slot = Profile("Morning", 540, 720)
        self.assertEqual(next_change(Schedule(True, (slot,), skipped), start),
                         (datetime(2029, 1, 1, 9), slot))

    def test_reported_changes_match_minute_scan(self):
        rules = Schedule(True, (Profile("Night", 1380, 120, days=(5,6)),
                                Profile("Day", 120, 900)), ("2027-01-03",))
        cursor = datetime(2026, 12, 31)
        current = profile_at(rules, cursor)
        reported = next_change(rules, cursor)
        for _ in range(14*1440):
            cursor += timedelta(minutes=1)
            slot = profile_at(rules, cursor)
            if slot != current:
                self.assertEqual(reported, (cursor, slot))
                reported = next_change(rules, cursor)
                current = slot


class AlphaUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_clock_follows_jump_and_rearms(self):
        clock = Clock()
        self.addCleanup(clock.close)
        clock.show()
        events = []
        clock.minute_changed.connect(events.append)
        clock.apply_appearance(replace(DEFAULT_APPEARANCE, show_seconds=True))
        self.assertLessEqual(clock.timer.interval(), 1000)
        with patch("clock.datetime") as local:
            for day in (22, 21, 21):
                local.now.return_value = datetime(2028, 5, day, 23, 59, 59)
                clock.refresh_time()
        self.assertEqual(events, [1439,1439])
        self.assertEqual(clock.accessibleName(), "11:59:59 PM")

    def test_settings_focus_and_hidden_timers(self):
        with tempfile.TemporaryDirectory() as directory:
            w = SettingsWindow(Preferences(Path(directory)/"settings.json"), lambda: None)
            self.addCleanup(w.close)
            w.show()
            for key in ("style","effect","weight","fill"):
                self.assertTrue(w.controls[key][0].accessibleName())
            w.tabs.setCurrentIndex(1)
            self.assertFalse(w.timer.isActive())
            self.assertTrue(w.schedule_tab.timer.isActive())
            w.tabs.setCurrentIndex(2)
            self.assertFalse(w.schedule_tab.timer.isActive())
            w.tabs.setCurrentIndex(0)
            self.assertTrue(w.timer.isActive())
            days = RepeatDays((0,))
            self.assertEqual(days.buttons[0].accessibleName(), "Monday")
            QTest.keyClick(days.buttons[0], Qt.Key_Space)
            self.assertFalse(days.buttons[0].isChecked())

    def test_preset_frames_and_rollover(self):
        c = Clock()
        self.addCleanup(c.close)
        for name in PRESETS:
            for use24 in (True,False):
                for seconds in (True,False):
                    c.apply_appearance(replace(styled(DEFAULT_APPEARANCE,name),
                                               use_24_hour=use24,show_seconds=seconds))
                    frames = []
                    for hour in (23,0,12):
                        c.set_clock_time(datetime(2028,1,1,hour,0,0))
                        frame = c.grab().toImage()
                        self.assertFalse(frame.isNull())
                        frames.append(frame)
                    self.assertNotEqual(frames[0],frames[1])
                    self.assertNotEqual(frames[1],frames[2])
