"""Daily appearance rules based on system local wall-clock minutes."""

from dataclasses import dataclass, fields, replace
from itertools import combinations


MINUTES_PER_DAY = 24 * 60


@dataclass(frozen=True)
class Overrides:
    foreground: str | None = None
    background: str | None = None
    style: str | None = None
    size: int | None = None
    padding: int | None = None

    def values(self):
        return {field.name: value for field in fields(self)
                if (value := getattr(self, field.name)) is not None}


@dataclass(frozen=True)
class Profile:
    name: str
    start: int
    end: int
    enabled: bool = True
    overrides: Overrides = Overrides()

    def ranges(self):
        if self.start < self.end:
            return ((self.start, self.end),)
        return ((self.start, MINUTES_PER_DAY), (0, self.end))


@dataclass(frozen=True)
class Schedule:
    enabled: bool = False
    profiles: tuple[Profile, ...] = ()


def format_minute(minute):
    hour, minute = divmod(minute, 60)
    return f"{hour:02d}:{minute:02d}"


def validate_schedule(schedule):
    if type(schedule.enabled) is not bool:
        return "The schedule enable switch must be on or off."
    for profile in schedule.profiles:
        if not isinstance(profile.name, str) or not profile.name.strip():
            return "Enter a profile name."
        if type(profile.enabled) is not bool:
            return f'The enable switch for “{profile.name}” must be on or off.'
        if not all(type(value) is int and 0 <= value < MINUTES_PER_DAY
                   for value in (profile.start, profile.end)):
            return f'Enter valid times for “{profile.name}”.'
        if profile.start == profile.end:
            return f'Choose different start and end times for “{profile.name}”.'

    enabled = (profile for profile in schedule.profiles if profile.enabled)
    for first, second in combinations(enabled, 2):
        if any(max(start_a, start_b) < min(end_a, end_b)
               for start_a, end_a in first.ranges()
               for start_b, end_b in second.ranges()):
            return (
                f'“{first.name}” ({format_minute(first.start)}–{format_minute(first.end)}) '
                f'overlaps “{second.name}” ({format_minute(second.start)}–'
                f'{format_minute(second.end)}).'
            )
    return ""


def active_profile(schedule, minute):
    if schedule.enabled:
        for profile in schedule.profiles:
            if profile.enabled and any(start <= minute < end for start, end in profile.ranges()):
                return profile
    return None


def effective_appearance(base, profile):
    if profile is None:
        return base
    return replace(base, **profile.overrides.values())
