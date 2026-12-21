"""Weekly appearance rules based on system local wall-clock minutes."""

from dataclasses import dataclass, fields, replace
from datetime import date, datetime, timedelta


MINUTES_PER_DAY = 24 * 60
EVERY_DAY = tuple(range(7))
DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def day_label(days):
    if days == EVERY_DAY:
        return "Daily"
    if days == EVERY_DAY[:5]:
        return "Weekdays"
    if days == EVERY_DAY[5:]:
        return "Weekends"
    return " ".join(DAY_NAMES[i] for i in days)


@dataclass(frozen=True)
class Overrides:
    foreground: str | None = None
    background: str | None = None
    style: str | None = None
    size: int | None = None
    padding: int | None = None
    family: str | None = None
    weight: str | None = None
    italic: bool | None = None
    fill: str | None = None
    accent: str | None = None
    opacity: int | None = None
    radius: int | None = None
    border: int | None = None
    effect: str | None = None
    use_24_hour: bool | None = None
    show_seconds: bool | None = None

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
    theme: str = ""
    days: tuple[int, ...] = EVERY_DAY

    def on_day(self, weekday):
        """An overnight slot belongs to the day it starts."""
        if self.start < self.end:
            return self.ranges() if weekday in self.days else ()
        result = []
        if (weekday-1) % 7 in self.days and self.end:
            result.append((0, self.end))
        if weekday in self.days:
            result.append((self.start, MINUTES_PER_DAY))
        return tuple(result)

    def ranges(self):
        if self.start < self.end:
            return ((self.start, self.end),)
        return ((self.start, MINUTES_PER_DAY), (0, self.end))


@dataclass(frozen=True)
class Schedule:
    enabled: bool = False
    profiles: tuple[Profile, ...] = ()
    skipped: tuple[str, ...] = ()
    pause_until: str = ""


def format_minute(minute, use_24_hour=True, *, tick=False):
    hour, minute = divmod(minute, 60)
    if use_24_hour:
        return f"{hour:02d}:{minute:02d}"
    suffix = "AM" if hour % 24 < 12 else "PM"
    minutes = "" if tick and minute == 0 else f":{minute:02d}"
    return f"{hour % 12 or 12}{minutes} {suffix}"


def validate_schedule(schedule, use_24_hour=True):
    if type(schedule.enabled) is not bool:
        return "The schedule enable switch must be on or off."
    try:
        if not isinstance(schedule.pause_until, str):
            return "Invalid pause time."
        if schedule.pause_until:
            pause = datetime.fromisoformat(schedule.pause_until)
            if (pause.tzinfo is not None or pause.year == 9999 or
                    pause.isoformat(timespec="minutes") != schedule.pause_until):
                return "Invalid pause time."
        if any(date.fromisoformat(day).isoformat() != day for day in schedule.skipped):
            return "Invalid skipped date."
    except (TypeError, ValueError):
        return "Invalid schedule date."
    for profile in schedule.profiles:
        if (not profile.days or any(type(i) is not int or not 0 <= i < 7 for i in profile.days)
                or len(set(profile.days)) != len(profile.days)):
            return "Choose at least one valid day."
        if not isinstance(profile.name, str) or not profile.name.strip():
            return "Enter a profile name."
        if not isinstance(profile.theme, str) or len(profile.theme) > 48:
            return "Invalid scheduled theme name."
        if type(profile.enabled) is not bool:
            return f'The enable switch for “{profile.name}” must be on or off.'
        if not all(type(value) is int and 0 <= value < MINUTES_PER_DAY
                   for value in (profile.start, profile.end)):
            return f'Enter valid times for “{profile.name}”.'
        if profile.start == profile.end:
            return f'Choose different start and end times for “{profile.name}”.'

    # Overnight slots can intersect the following day's first slot. Split
    # before sorting so only adjacent start times need to be compared.
    for weekday in EVERY_DAY:
        intervals = [(start, end, i) for i, profile in enumerate(schedule.profiles)
                     if profile.enabled for start, end in profile.on_day(weekday)]
        intervals.sort()
        for previous, following in zip(intervals, intervals[1:]):
            if previous[1] <= following[0]:
                continue
            first, second = (schedule.profiles[i] for i in sorted((previous[2], following[2])))
            return (
                f'“{first.name}” ({format_minute(first.start, use_24_hour)}–{format_minute(first.end, use_24_hour)}) '
                f'overlaps “{second.name}” ({format_minute(second.start, use_24_hour)}–'
                f'{format_minute(second.end, use_24_hour)}).'
            )
    return ""


def active_profile(schedule, minute, day=None):
    day = day or date.today()
    if not schedule.enabled or day.isoformat() in schedule.skipped:
        return None
    if schedule.pause_until:
        when = datetime.combine(day, datetime.min.time()) + timedelta(minutes=minute)
        if when < datetime.fromisoformat(schedule.pause_until):
            return None
    for profile in schedule.profiles:
        if profile.enabled and any(start <= minute < end for start, end in profile.on_day(day.weekday())):
            return profile
    return None


def profile_at(schedule, when):
    return active_profile(schedule, when.hour * 60 + when.minute, when.date())


def next_change(schedule, now):
    """Check only boundaries, including midnight, exceptions and pause expiry."""
    enabled = [p for p in schedule.profiles if p.enabled]
    if not schedule.enabled or not enabled:
        return None
    current = profile_at(schedule, now)
    start = now
    if schedule.pause_until:
        start = max(now, datetime.fromisoformat(schedule.pause_until))
    midnight = start.replace(hour=0, minute=0, second=0, microsecond=0)
    skipped = set(schedule.skipped)
    # Each exception can suppress at most one full weekly occurrence.
    horizon = min(8 + 7 * len(skipped), (date.max - midnight.date()).days + 1)
    for offset in range(horizon):
        day = midnight + timedelta(days=offset)
        if day.date().isoformat() in skipped:
            if current is not None and day > now:
                return day, None
            continue
        boundaries = {day}
        if offset == 0:
            boundaries.add(start)
        for profile in enabled:
            for begin, end in profile.on_day(day.weekday()):
                boundaries.add(day + timedelta(minutes=begin))
                if end < MINUTES_PER_DAY:  # Midnight is checked on the next day.
                    boundaries.add(day + timedelta(minutes=end))
        for when in sorted(boundaries):
            if when > now and when >= start:
                upcoming = profile_at(schedule, when)
                if upcoming != current:
                    return when, upcoming
    return None


def effective_appearance(base, profile):
    if profile is None:
        return base
    changes = profile.overrides.values()
    # A daily style change should never switch the user's time convention.
    changes.pop("use_24_hour", None)
    return replace(base, **changes)
