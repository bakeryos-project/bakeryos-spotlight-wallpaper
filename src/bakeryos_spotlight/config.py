import gettext
import json
import os
from dataclasses import dataclass, field

import gi

gi.require_version("GLib", "2.0")
from gi.repository import GLib

_ = gettext.gettext


def config_path():
    return os.path.join(
        GLib.get_user_config_dir(), "bakeryos-spotlight", "config.json"
    )


def library_dir():
    return os.path.join(
        GLib.get_user_data_dir(), "bakeryos-spotlight", "photos"
    )


ROTATION_INTERVALS = [
    ("manual", "Manually", 0),
    ("hourly", "Every hour", 3600),
    ("4h", "Every 4 hours", 14400),
    ("daily", "Every day", 86400),
    ("2days", "Every 2 days", 172800),
    ("weekly", "Every week", 604800),
    ("biweekly", "Every 2 weeks", 1209600),
    ("monthly", "Every month", 2592000),
]


def rotation_label(key):
    for name, label, _seconds in ROTATION_INTERVALS:
        if name == key:
            return label
    return "Manually"


@dataclass
class Config:
    library_dir: str = ""
    last_photo_id: str = ""
    last_day: str = ""
    rotation: str = "daily"
    enabled: bool = True
    previous_wallpaper: dict = field(default_factory=dict)


def load_config(path=None):
    path = path or config_path()
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        data = {}

    return Config(
        library_dir=str(data.get("library_dir") or library_dir()),
        last_photo_id=str(data.get("last_photo_id") or ""),
        last_day=str(data.get("last_day") or ""),
        rotation=str(data.get("rotation") or "daily"),
        enabled=bool(data.get("enabled", True)),
        previous_wallpaper={
            str(key): value
            for key, value in (
                data.get("previous_wallpaper")
                if isinstance(data.get("previous_wallpaper"), dict)
                else {}
            ).items()
            if isinstance(value, str)
        },
    )


def save_config(config, path=None):
    path = path or config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(config.__dict__, handle, indent=2, sort_keys=True)
        handle.write("\n")
