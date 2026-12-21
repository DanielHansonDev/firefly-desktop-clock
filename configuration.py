"""Validate and atomically persist desktop clock preferences."""

import json
import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from PySide6.QtCore import QIODevice, QObject, QSaveFile, QStandardPaths, Signal

from display_styles import DISPLAY_STYLES, SEVEN_SEGMENT
from identity import APP_ID
from scheduler import EVERY_DAY, Overrides, Profile, Schedule, validate_schedule


FOREGROUNDS = {
    "Green": "#50ff62",
    "White": "#ffffff",
    "Amber": "#ffbf47",
    "Rose": "#ff8fa3", "Lilac": "#c8abff", "Ink": "#182133",
    "Cyan": "#5ce8ff",
}
BACKGROUNDS = {"Black": "#000000", "Charcoal": "#262626", "Ivory": "#fff6df", "Plum": "#36253e", "Forest": "#103931", "Navy": "#101d36"}
SIZE_RANGE = (192, 768)
PADDING_RANGE = (0, 32)
VERSION = 1


@dataclass(frozen=True)
class Appearance:
    size: int = 384
    padding: int = 11
    foreground: str = "Green"
    background: str = "Black"
    use_24_hour: bool = False
    show_seconds: bool = False
    style: str = SEVEN_SEGMENT
    family: str = "Arial"
    weight: str = "Regular"
    italic: bool = False
    fill: str = "Solid"
    accent: str = "Navy"
    opacity: int = 100
    radius: int = 0
    border: int = 0
    effect: str = "None"


DEFAULT_APPEARANCE = Appearance()
OPTIONS = {
    "weight": ("Light", "Regular", "Medium", "Bold", "Black"),
    "fill": ("Solid", "Gradient", "Transparent"),
    "effect": ("None", "Shadow", "Outline", "Glow"),
}
LIMITS = {"opacity": (0, 100), "radius": (0, 64), "border": (0, 6)}
PRESETS = {
    "Arcade": {},
    "Midnight": dict(style="Bold sans-serif", foreground="Cyan", background="Navy",
                     fill="Gradient", accent="Plum", radius=18, effect="Glow"),
    "Parchment": dict(style="Classic serif", foreground="Ink", background="Ivory",
                      radius=12, border=2),
    "Pine": dict(style="Modern monospace", foreground="White", background="Forest",
                 radius=16, opacity=85, effect="Shadow"),
    "Afterglow": dict(foreground="Amber", background="Plum", effect="Glow", radius=10),
    "Overlay": dict(style="Bold sans-serif", foreground="White", fill="Transparent",
                    effect="Outline"),
}


def styled(base, name):
    return replace(DEFAULT_APPEARANCE, size=base.size, padding=base.padding,
                   use_24_hour=base.use_24_hour, show_seconds=base.show_seconds,
                   **PRESETS[name])


def valid_appearance_value(key, value):
    if key in ("size", "padding"):
        minimum, maximum = SIZE_RANGE if key == "size" else PADDING_RANGE
        return type(value) is int and minimum <= value <= maximum
    if key in LIMITS:
        low, high = LIMITS[key]
        return type(value) is int and low <= value <= high
    if key in OPTIONS:
        return isinstance(value, str) and value in OPTIONS[key]
    if key == "family":
        return isinstance(value, str) and 0 < len(value.strip()) <= 200
    if key == "style":
        return isinstance(value, str) and value in DISPLAY_STYLES
    if key in ("foreground", "background", "accent"):
        colors = FOREGROUNDS if key == "foreground" else BACKGROUNDS
        return isinstance(value, str) and (value in colors or bool(re.fullmatch(r"#[0-9a-fA-F]{6}", value)))
    return key in ("use_24_hour", "show_seconds", "italic") and type(value) is bool


def valid_position(value):
    return isinstance(value, (list, tuple)) and len(value) == 2 and all(
        type(coordinate) is int and abs(coordinate) <= 1_000_000 for coordinate in value
    )


def read_schedule(raw):
    if not isinstance(raw, dict) or not isinstance(raw.get("profiles"), list):
        raise ValueError("Invalid schedule")
    profiles = []
    for item in raw["profiles"]:
        if not isinstance(item, dict):
            raise ValueError("Invalid profile")
        overrides = Overrides(**item.get("overrides", {}))
        profiles.append(Profile(item["name"], item["start"], item["end"],
                                item.get("enabled", True), overrides, item.get("theme", ""),
                                tuple(item.get("days", EVERY_DAY))))
    schedule = Schedule(raw["enabled"], tuple(profiles), tuple(raw.get("skipped", ())),
                        raw.get("pause_until", ""))
    if schedule_error(schedule):
        raise ValueError("Invalid schedule")
    return schedule


def schedule_error(schedule, use_24_hour=True):
    error = validate_schedule(schedule, use_24_hour)
    if error:
        return error
    for profile in schedule.profiles:
        if not all(valid_appearance_value(key, value)
                   for key, value in profile.overrides.values().items()):
            return f'“{profile.name}” has an invalid appearance override.'
    return ""


class Preferences(QObject):
    appearance_changed = Signal(object)
    schedule_changed = Signal(object)
    placement_changed = Signal()
    message_changed = Signal(str)

    def __init__(self, path=None):
        super().__init__()
        if path is None:
            config_home = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.GenericConfigLocation
            )
            path = Path(config_home) / APP_ID / "settings.json"
        self.path = path
        self.appearance = DEFAULT_APPEARANCE
        self.locked = self.snap = False
        self.position = None
        self.schedule = Schedule()
        self.message = ""
        self.load()

    def load(self):
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        except (OSError, ValueError, RecursionError):
            self.message = "Saved settings could not be read. Defaults are in use."
            return

        if not isinstance(raw, dict) or type(raw.get("version")) is not int or raw["version"] != VERSION:
            self.message = "Saved settings have an unsupported format. Defaults are in use."
            return

        saved_appearance = raw.get("appearance", {})
        if not isinstance(saved_appearance, dict):
            self.message = "Some saved settings were invalid. Defaults replaced those values."
            saved_appearance = {}
        values = {}
        for key in asdict(DEFAULT_APPEARANCE):
            if key in saved_appearance:
                value = saved_appearance[key]
                if valid_appearance_value(key, value):
                    values[key] = value
                else:
                    self.message = "Some saved settings were invalid. Defaults replaced those values."
        self.appearance = replace(DEFAULT_APPEARANCE, **values)

        self.locked = raw.get("locked") is True
        self.snap = raw.get("snap") is True
        position = raw.get("position")
        if valid_position(position):
            self.position = tuple(position)
        elif position is not None:
            self.message = "Some saved settings were invalid. Defaults replaced those values."

        if "schedule" in raw:
            try:
                self.schedule = read_schedule(raw["schedule"])
            except (AttributeError, KeyError, TypeError, ValueError):
                self.message = "Saved schedule was invalid. Scheduling is disabled."

    def change_schedule(self, schedule):
        error = schedule_error(schedule, self.appearance.use_24_hour)
        if error:
            return error
        if not self.save(self.appearance, self.position, schedule):
            return self.message
        return ""

    def change_appearance(self, **changes):
        if not all(valid_appearance_value(key, value) for key, value in changes.items()):
            return False
        return self.save(replace(self.appearance, **changes), self.position)

    def save_position(self, position):
        coordinates = (position.x(), position.y())
        if valid_position(coordinates):
            self.save(self.appearance, coordinates)

    def clear_position(self):
        return self.save(self.appearance, None)

    def restore_defaults(self):
        return self.save(DEFAULT_APPEARANCE, None, placement=(False, False))

    def save(self, appearance, position, schedule=None, placement=None):
        placement = placement if placement is not None else (self.locked, self.snap)
        moved = placement != (self.locked, self.snap)
        if schedule is None:
            schedule = self.schedule
        if (appearance == self.appearance and position == self.position
                and not moved and schedule == self.schedule and not self.message):
            return True

        payload = {
            "version": VERSION,
            "appearance": asdict(appearance),
            "position": position,
            "locked": placement[0], "snap": placement[1],
            "schedule": asdict(schedule),
        }
        data = (json.dumps(payload, indent=2) + "\n").encode("utf-8")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            return self.save_failed(str(error))

        output = QSaveFile(str(self.path))
        if not output.open(QIODevice.OpenModeFlag.WriteOnly):
            return self.save_failed(output.errorString())
        if output.write(data) != len(data):
            detail = output.errorString()
            output.cancelWriting()
            return self.save_failed(detail)
        if not output.commit():
            return self.save_failed(output.errorString())

        appearance_changed = appearance != self.appearance
        schedule_changed = schedule != self.schedule
        self.appearance = appearance
        self.position = position
        self.schedule = schedule
        self.locked, self.snap = placement
        if moved:
            self.placement_changed.emit()
        self.message = ""
        self.message_changed.emit(self.message)
        if appearance_changed:
            self.appearance_changed.emit(appearance)
        if schedule_changed:
            self.schedule_changed.emit(schedule)
        return True

    def save_failed(self, detail):
        self.message = f"Could not save settings. {detail}"
        self.message_changed.emit(self.message)
        return False
