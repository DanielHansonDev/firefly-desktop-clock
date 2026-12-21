import json
import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from configuration import Preferences, styled
from scheduler import Profile, Schedule, effective_appearance, active_profile
from schedule_window import ScheduleTab, ThemeEditor
from themes import Library


class DayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "settings.json"
        self.prefs = Preferences(self.path)
        self.library = Library(self.path.with_name("themes.json"))
        self.tab = ScheduleTab(self.prefs, self.library)
        self.tab.resize(630, 600)
        self.tab.show()
        self.addCleanup(self.tab.close)
        self.app.processEvents()

    def test_timeline_keyboard_mouse_and_preview_isolation(self):
        day = self.tab.timeline
        self.assertGreaterEqual(day.height(), 66)
        self.assertFalse(self.path.exists())
        QTest.mouseClick(day, Qt.LeftButton, pos=QPoint(day.width()//2, 20))
        self.assertEqual(day.value(), 720)
        QTest.keyClick(day, Qt.Key_Right)
        self.assertEqual(day.value(), 721)
        day.seek(day.width())
        self.assertEqual(day.value(),1439)
        day.seek(0)
        self.assertEqual(day.value(),0)
        self.assertFalse(self.path.exists())

    def test_saved_theme_survives_removal_and_edit(self):
        look = styled(self.prefs.appearance, "Midnight")
        self.library.change(name="Evening", appearance=look)
        self.tab.timeline.setValue(1320)
        editor = ThemeEditor(self.tab)
        editor.time_range.end_slider.setValue(360)
        editor.submit()
        self.assertTrue(editor.result())
        self.library.change(old="Evening")
        self.tab.timeline.setValue(100)
        self.assertEqual(self.tab.preview.appearance,look)
        self.assertIsNotNone(active_profile(self.prefs.schedule,100))
        self.assertTrue(self.tab.master.isChecked())
        edited = ThemeEditor(self.tab,0)
        edited.time_range.end_slider.setValue(300)
        edited.submit()
        restored = Preferences(self.path)
        slot = active_profile(restored.schedule,299)
        self.assertEqual(slot.theme, "Evening")
        self.assertEqual(effective_appearance(restored.appearance,slot),look)
        self.assertIsNone(active_profile(restored.schedule,300))
        self.assertEqual(self.prefs.appearance,restored.appearance)

    def test_conflict_and_disabled_slot(self):
        self.prefs.change_schedule(Schedule(True,(Profile("Night",1320,360),)))
        self.tab.timeline.setValue(300)
        editor = ThemeEditor(self.tab)
        self.assertFalse(editor.save.isEnabled())
        self.assertIn("overlaps",editor.error.text())
        editor.time_range.start_slider.setValue(360)
        self.assertTrue(editor.save.isEnabled())
        editor.time_range.end_slider.setValue(360)
        self.assertFalse(editor.save.isEnabled())
        editor.time_range.end_slider.setValue(370)
        editor.time_range.start_slider.setValue(300)
        editor.enabled.click()
        editor.submit()
        item = self.tab.profiles.item(1)
        item.setCheckState(Qt.Checked)
        self.assertFalse(self.prefs.schedule.profiles[1].enabled)
        self.assertEqual(item.checkState(),Qt.Unchecked)

    def test_old_partial_appearance_remains_partial(self):
        self.path.write_text(json.dumps({"version":1,"schedule":{"enabled":True,
            "profiles":[{"name":"Old","start":1,"end":200,"overrides":{"size":450}}]}}))
        prefs = Preferences(self.path)
        tab = ScheduleTab(prefs,self.library)
        editor = ThemeEditor(tab,0)
        editor.time_range.start_slider.setValue(2)
        editor.submit()
        slot = Preferences(self.path).schedule.profiles[0]
        self.assertEqual(slot.overrides.values(),{"size":450})
        self.assertEqual(slot.name,"Old")
        self.assertEqual(slot.start,2)
        tab.close()

    def test_quarter_hours_and_control_drag(self):
        editor = ThemeEditor(self.tab)
        editor.show()
        self.app.processEvents()
        for slider in (editor.time_range.start_slider, editor.time_range.end_slider):
            slider.setValue(120)
            _, groove, thumb = slider.track_geometry()
            x = groove.left() + thumb.width()/2 + (groove.width()-thumb.width()) * .375
            click = QPoint(round(x), slider.height()//2)
            QTest.mouseClick(slider, Qt.LeftButton, Qt.NoModifier, click)
            self.assertEqual(slider.value(), 540)
            handle = slider.track_geometry()[2].center()
            QTest.mousePress(slider, Qt.LeftButton, Qt.ControlModifier, handle)
            QTest.mouseRelease(slider, Qt.LeftButton, Qt.ControlModifier, handle - QPoint(5,0))
            self.assertEqual(slider.value(), 535)
            QTest.keyClick(slider, Qt.Key_Left)
            self.assertEqual(slider.value(), 534)
            QTest.mouseClick(slider, Qt.LeftButton, Qt.NoModifier, click)
            self.assertEqual(slider.value(), 540)
        editor.close()

    def test_format_and_theme_labels(self):
        from scheduler import format_minute
        for minute, text in [(0,"12:00 AM"),(720,"12:00 PM"),(1439,"11:59 PM"),(1440,"12:00 AM")]:
            self.assertEqual(format_minute(minute,False),text)
        base = styled(self.prefs.appearance, "Midnight")
        self.library.change(name="Cherry Blossom", appearance=base)
        self.prefs.save(base,None)
        self.tab.timeline.setValue(555)
        self.assertIn("9:15 AM   ·   Cherry Blossom (usual look)",self.tab.preview_status.text())
        self.prefs.change_schedule(Schedule(True,(Profile("Arcade",1080,420),)))
        self.assertIn("6:00 PM – 7:00 AM", self.tab.profiles.item(0).text())
        self.tab.timeline.setValue(1080)
        self.assertIn("6:00 PM   ·   Arcade",self.tab.preview_status.text())
        self.prefs.change_appearance(use_24_hour=True)
        self.assertIn("18:00 – 07:00", self.tab.profiles.item(0).text())
        self.tab.timeline.setValue(555)
        self.assertIn("09:15   ·   Cherry Blossom",self.tab.preview_status.text())
        self.prefs.save(styled(base,"Pine"),None)
        self.assertIn("Pine (usual look)",self.tab.preview_status.text())

    def test_three_slots_and_format_precedence(self):
        from scheduler import Overrides
        slots = (Profile("Breakfast",420,555),Profile("Work",555,1020),
                 Profile("Night",1080,420,overrides=Overrides(use_24_hour=True)))
        for profile in slots:
            self.assertFalse(self.tab.replace_profile(None,profile))
        self.assertTrue(self.tab.master.isChecked())
        saved = Preferences(self.path)
        self.assertEqual(saved.schedule.profiles,slots)
        for minute, label in ((419,"Night"),(420,"Breakfast"),(555,"Work"),(1050,"usual look")):
            self.tab.timeline.setValue(minute)
            self.assertIn(label,self.tab.preview_status.text())
            self.assertFalse(self.tab.preview.appearance.use_24_hour)
        self.assertIn("6:00 PM",self.tab.replace_profile(None,Profile("Conflict",1020,1140)))
        self.assertEqual(Preferences(self.path).schedule.profiles,slots)
