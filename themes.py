"""Versioned appearance snapshots, isolated from schedules and desktop state."""

import json
import unicodedata
from dataclasses import asdict
from pathlib import Path

from configuration import Appearance, PRESETS, valid_appearance_value
from desktop_integration import write_text


THEME_LIMIT = 16384
MAX_THEMES = 100
FIELDS = set(asdict(Appearance()))


def clean_text(value, limit):
    return (isinstance(value, str) and 0 < len(value) <= limit and value.strip()
            and value.isprintable())


def clean_name(value):
    if not clean_text(value, 48):
        raise ValueError("Choose a name with 1 to 48 printable characters.")
    return unicodedata.normalize("NFC", value.strip())


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("The file contains a repeated field.")
        result[key] = value
    return result


def read_document(path, kind, limit):
    if not path.is_file():
        raise ValueError("Choose a regular file.")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("This file is too large.")
    try:
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique_fields)
    except (ValueError, RecursionError) as error:
        raise ValueError("This file is not valid theme data.") from error
    if (not isinstance(obj, dict) or set(obj) != {"version", kind}
            or type(obj["version"]) is not int or obj["version"] != 1):
        raise ValueError("Unrecognized file type or theme version.")
    return obj[kind]


def snapshot(name, appearance):
    return {"name": name, "appearance": asdict(appearance)}


def unpack(record):
    if not isinstance(record, dict) or set(record) != {"name", "appearance"}:
        raise ValueError("Expected a theme name and appearance.")
    values = record["appearance"]
    if (not isinstance(values, dict) or set(values) != FIELDS
            or not clean_text(values["family"], 200)
            or not all(valid_appearance_value(k, v) for k, v in values.items())):
        raise ValueError("The clock settings in this theme are invalid.")
    return clean_name(record["name"]), Appearance(**values)


def import_theme(path):
    return unpack(read_document(Path(path), "theme", THEME_LIMIT))


def save_document(path, kind, data):
    text = json.dumps({"version": 1, kind: data}, indent=2, ensure_ascii=False)
    write_text(Path(path), text + "\n", mode=0o600)


def export_theme(path, name, appearance):
    name, appearance = unpack(snapshot(name, appearance))
    save_document(path, "theme", snapshot(name, appearance))


def validate_library(records):
    if not isinstance(records, list) or len(records) > MAX_THEMES:
        raise ValueError(f"Keep up to {MAX_THEMES} themes in your collection.")
    taken = {name.casefold() for name in PRESETS}
    items = {}
    for record in records:
        name, appearance = unpack(record)
        if name.casefold() in taken:
            raise ValueError("That name is already in use. Try another name.")
        taken.add(name.casefold())
        items[name] = appearance
    return items


class Library:
    def __init__(self, path):
        self.path = Path(path)
        self.items = {}
        self.error = ""
        try:
            if self.path.exists():
                records = read_document(self.path, "themes", MAX_THEMES * THEME_LIMIT)
                self.items = validate_library(records)
        except (ValueError, OSError) as error:
            self.error = f"Cannot open {self.path}. Your file has been kept. {error}"

    def change(self, old=None, name=None, appearance=None):
        """Add, replace, rename or remove. Publish only after atomic write."""
        if self.error:
            raise ValueError(self.error)
        if old is not None and old not in self.items:
            raise ValueError("Choose a saved theme first.")
        records = [snapshot(key, value) for key, value in self.items.items() if key != old]
        if name is not None:
            records.insert(0, snapshot(name, appearance))
        updated = validate_library(records)
        save_document(self.path, "themes", [snapshot(k, v) for k, v in updated.items()])
        self.items = updated
