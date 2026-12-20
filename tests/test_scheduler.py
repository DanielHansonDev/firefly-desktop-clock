from dataclasses import dataclass, replace
from unittest import TestCase

from scheduler import Overrides, Profile, Schedule, active_profile, effective_appearance, validate_schedule


class ScheduleTests(TestCase):
    def test_start_inclusive_end_exclusive_and_gap(self):
        evening = Profile("Evening", 1080, 1320)
        schedule = Schedule(True, (evening,))
        self.assertIsNone(active_profile(schedule, 1079))
        self.assertEqual(active_profile(schedule, 1080), evening)
        self.assertEqual(active_profile(schedule, 1319), evening)
        self.assertIsNone(active_profile(schedule, 1320))

    def test_midnight_crossing(self):
        night = Profile("Night", 1320, 360)
        schedule = Schedule(True, (night,))
        for minute in (1320, 1439, 0, 359):
            self.assertEqual(active_profile(schedule, minute), night)
        for minute in (360, 1319):
            self.assertIsNone(active_profile(schedule, minute))

    def test_disabled_master_and_disabled_profiles(self):
        first = Profile("First", 600, 720, enabled=False)
        second = Profile("Second", 630, 750)
        self.assertEqual(validate_schedule(Schedule(True, (first, second))), "")
        self.assertIsNone(active_profile(Schedule(True, (first, second)), 600))
        self.assertEqual(active_profile(Schedule(True, (first, second)), 630), second)
        self.assertIsNone(active_profile(Schedule(False, (first, second)), 630))

    def test_adjacent_ranges_and_midnight_endpoint(self):
        night = Profile("Night", 1320, 0)
        morning = Profile("Morning", 0, 360)
        schedule = Schedule(True, (night, morning))
        self.assertEqual(validate_schedule(schedule), "")
        self.assertEqual(active_profile(schedule, 1439), night)
        self.assertEqual(active_profile(schedule, 0), morning)

    def test_overlap_rejected_with_master_disabled(self):
        night = Profile("Night", 1320, 360)
        morning = Profile("Morning", 359, 720)
        error = validate_schedule(Schedule(False, (night, morning)))
        self.assertIn("Night", error)
        self.assertIn("Morning", error)
        self.assertIn("overlaps", error)

    def test_equal_and_invalid_times_are_rejected(self):
        self.assertIn("different", validate_schedule(Schedule(True, (Profile("Zero", 600, 600),))))
        self.assertIn("valid times", validate_schedule(Schedule(True, (Profile("Bad", 0, 1440),))))

    def test_partial_override_inherits_and_defaults_return_outside_range(self):
        @dataclass(frozen=True)
        class Appearance:
            foreground: str = "Green"
            background: str = "Black"
            padding: int = 11

        base = Appearance()
        profile = Profile("Evening", 1080, 1200, overrides=Overrides(foreground="Amber", padding=0))
        schedule = Schedule(True, (profile,))
        active = effective_appearance(base, active_profile(schedule, 1080))
        self.assertEqual(active, replace(base, foreground="Amber", padding=0))
        self.assertEqual(active.background, "Black")
        self.assertEqual(base, Appearance())
        self.assertIs(effective_appearance(base, active_profile(schedule, 1200)), base)
