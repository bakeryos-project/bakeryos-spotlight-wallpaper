import datetime
import gettext
import os

from .library import collect_photos, daily_pick, photo_id
from .wallpaper import (
    current_wallpaper_path,
    get_wallpaper_state,
    is_in_directory,
    parse_file_uri,
    set_wallpaper,
    set_wallpaper_state,
)

_ = gettext.gettext


def remember_previous_wallpaper(config):
    if is_in_directory(current_wallpaper_path(), config.library_dir):
        return False
    state = get_wallpaper_state()
    if not state:
        return False
    config.previous_wallpaper = state
    return True


def apply_spotlight_wallpaper(config, path):
    remember_previous_wallpaper(config)
    set_wallpaper(path)


def restore_previous_wallpaper(config, save=True):
    if not config.previous_wallpaper:
        return None, _(
            "No previous wallpaper saved yet. "
            "Apply a Spotlight photo first, then restore will be available."
        )
    set_wallpaper_state(config.previous_wallpaper)
    config.last_photo_id = ""
    config.last_day = ""
    if save:
        from .config import save_config

        save_config(config)
    return parse_file_uri(config.previous_wallpaper.get("picture-uri")), None


def today_string(day=None):
    return (day or datetime.date.today()).isoformat()


def rotate(config, day=None, apply_wallpaper=True, save=True):
    photos = collect_photos(config.library_dir)
    if not photos:
        return None, _(
            "No photos yet. Add some from the BakeryOS Spotlight interface."
        )

    day_text = today_string(day)
    photo = daily_pick(photos, day_text, config.last_photo_id)
    if photo is None:
        return None, _("No photo could be selected.")

    if apply_wallpaper:
        apply_spotlight_wallpaper(config, photo.path)

    config.last_photo_id = photo_id(photo.path)
    config.last_day = day_text

    if save:
        from .config import save_config

        save_config(config)

    return photo, None


def current_photo_path(config):
    photos = collect_photos(config.library_dir)
    for photo in photos:
        if photo_id(photo.path) == config.last_photo_id:
            return photo.path
    return None


def photo_exists(path):
    return bool(path) and os.path.isfile(path)
