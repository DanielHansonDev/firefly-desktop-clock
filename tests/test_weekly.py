import tempfile
import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta
from pathlib import Path
from PySide6.QtCore import QDate
from PySide6.QtWidgets import QApplication
from configuration import Preferences, read_schedule
from scheduler import (EVERY_DAY, Profile, Schedule, active_profile, next_change,
                       profile_at, validate_schedule)
from schedule_window import ScheduleTab, ThemeEditor
from themes import Library


class WeeklyTests(unittest.TestCase):
    def setUp(self):
        self.night = Profile("Sunday", 1320, 360, days=(6,))
        self.rules = Schedule(True, (self.night,))
        self.sunday = datetime(2026,12,27,23)

    def test_overnight_and_week_boundary(self):
        self.assertIs(profile_at(self.rules,self.sunday),self.night)
        self.assertIs(profile_at(self.rules,self.sunday+timedelta(hours=6)),self.night)
        self.assertIsNone(profile_at(self.rules,self.sunday+timedelta(hours=7)))
        self.assertIsNone(profile_at(self.rules,self.sunday-timedelta(hours=20)))
        self.assertEqual(next_change(self.rules,self.sunday),(datetime(2026,12,28,6),None))
        self.assertEqual(next_change(self.rules,datetime(2026,12,28,7)),
                         (datetime(2027,1,3,22),self.night))

    def test_day_specific_overlap(self):
        for day, problem in [(0,True),(6,False),(1,False)]:
            slot = Profile("Early",340,400,days=(day,))
            self.assertEqual(bool(validate_schedule(Schedule(True,(self.night,slot)))),problem)
        adjacent = Profile("Early",360,390,days=(0,))
        self.assertFalse(validate_schedule(Schedule(True,(self.night,adjacent))))
        self.assertTrue(validate_schedule(Schedule(True,(replace(adjacent,days=()),))))

    def test_skip_calendar_date(self):
        rules = replace(self.rules,skipped=("2026-12-28",))
        self.assertEqual(next_change(rules,self.sunday),(datetime(2026,12,28),None))
        self.assertIsNone(profile_at(rules, datetime(2026,12,28,1)))
        self.assertEqual(next_change(rules,datetime(2026,12,28,1)),
                         (datetime(2027,1,3,22),self.night))

    def test_pause_expiry(self):
        rules = replace(self.rules,pause_until="2026-12-28T01:15")
        self.assertIsNone(profile_at(rules,self.sunday))
        self.assertEqual(next_change(rules,self.sunday),(datetime(2026,12,28,1,15),self.night))
        self.assertEqual(profile_at(rules,datetime(2026,12,28,1,15)),self.night)
        self.assertIsNone(next_change(replace(rules,enabled=False),self.sunday))

    def test_migration_and_invalid_data(self):
        legacy = dict(enabled=True,profiles=[dict(name="Old",start=50,end=65)])
        self.assertEqual(read_schedule(legacy).profiles[0].days,EVERY_DAY)
        for days in [[],[0,0],[True],[7],[-1]]:
            with self.assertRaises(ValueError):
                read_schedule(dict(enabled=True,profiles=[dict(legacy["profiles"][0],days=days)]))
        for extra in [dict(skipped=["bad"]),dict(pause_until="bad")]:
            with self.assertRaises(ValueError):
                read_schedule(dict(legacy,**extra))


class WeekEditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_schedule_reopens_at_current_minute(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"settings.json"
            tab = ScheduleTab(Preferences(path), Library(path.with_name("themes.json")))
            with patch("schedule_window.local_minute", return_value=537):
                tab.show()
                self.assertEqual(tab.timeline.value(), 537)
                tab.calendar.setDate(QDate.currentDate().addDays(2))
                tab.timeline.setValue(900)
                tab.refresh_live(force=True)
                self.assertEqual(tab.timeline.value(), 900)
                tab.hide()
            with patch("schedule_window.local_minute", return_value=542):
                tab.show()
                self.assertEqual(tab.calendar.date(), QDate.currentDate())
                self.assertEqual(tab.timeline.value(), 542)
            tab.close()

    def test_create_pause_restart_and_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"settings.json"
            prefs = Preferences(path)
            tab = ScheduleTab(prefs,Library(path.with_name("themes.json")))
            editor = ThemeEditor(tab)
            editor.repeat.select(1)
            editor.submit()
            self.assertTrue(tab.master.isChecked())
            self.assertEqual(prefs.schedule.profiles[0].days, (0,1,2,3,4))
            tab.pause_to(datetime.now()+timedelta(hours=1))
            self.assertIn("Scheduling paused",tab.live.text())
            self.assertEqual(Preferences(path).schedule,prefs.schedule)
            tab.pause.click()
            self.assertFalse(prefs.schedule.pause_until)
            tab.master.click()
            self.assertIn("Scheduling paused",tab.live.text())
            tab.replace_profile(None,Profile("Other",1,2,enabled=False))
            self.assertFalse(prefs.schedule.enabled)
            tab.close()

    def test_disabled_first_then_enabled_and_exception(self):
        with tempfile.TemporaryDirectory() as folder:
            prefs = Preferences(Path(folder)/"settings.json")
            tab = ScheduleTab(prefs,Library(Path(folder)/"themes.json"))
            off = Profile("Morning",360,600,enabled=False)
            tab.replace_profile(None,off)
            self.assertFalse(prefs.schedule.enabled)
            tab.replace_profile(0,replace(off,enabled=True))
            self.assertTrue(prefs.schedule.enabled)
            tab.timeline.setValue(420)
            tab.save_schedule(replace(prefs.schedule,skipped=("2027-01-01",)))
            tab.calendar.setDate(QDate(2027,1,1))
            self.assertIn("usual look",tab.preview_status.text())
            self.assertFalse(tab.timeline.profiles)
            tab.calendar.setDate(QDate(2027,1,2))
            self.assertIn("Morning",tab.preview_status.text())
            tab.close()

    def test_manager_returns_to_now_after_edit_and_reentry(self):
        from unittest.mock import patch
        from PySide6.QtCore import QTimer
        from settings_window import SettingsWindow
        from system_tray import SystemTray
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as folder, patch(
                "schedule_window.local_minute", return_value=563):
            prefs = Preferences(Path(folder)/"settings.json")
            prefs.change_schedule(Schedule(True, (Profile("Arcade",1080,420,theme="Arcade"),)))
            window = SettingsWindow(prefs, lambda: None)
            self.addCleanup(window.close)
            window.show()
            window.tabs.setCurrentIndex(1)
            tab = window.pages.currentWidget().widget()
            self.app.processEvents()
            self.assertEqual(tab.timeline.value(), 563)
            saved = []
            def save():
                dialog = self.app.activeModalWidget()
                dialog.save.click()
                saved.append(dialog.result())
                if dialog.isVisible():
                    dialog.reject()
            QTimer.singleShot(0, save)
            tab.edit_profile()
            self.assertEqual(saved, [1])
            self.app.processEvents()
            self.assertEqual(tab.timeline.value(), 563)
            tab.timeline.setValue(1080)
            window.tabs.setCurrentIndex(0)
            window.tabs.setCurrentIndex(1)
            self.assertEqual(tab.timeline.value(), 563)
            tab.timeline.setValue(1080)
            SystemTray.open_settings(SimpleNamespace(settings=window))
            self.app.processEvents()
            self.assertEqual(tab.timeline.value(), 563)
