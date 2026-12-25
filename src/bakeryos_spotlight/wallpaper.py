import gettext
import os

import gi

gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

_ = gettext.gettext

BACKGROUND_SCHEMA = "org.gnome.desktop.background"
SCREENSAVER_SCHEMA = "org.gnome.desktop.screensaver"


def file_uri(path):
    return Gio.File.new_for_path(os.path.abspath(path)).get_uri()


def parse_file_uri(uri):
    if not uri:
        return None
    if not uri.startswith("file://"):
        return None
    return Gio.File.new_for_uri(uri).get_path()


BACKGROUND_STRING_KEYS = (
    "picture-options",
    "picture-uri",
    "picture-uri-dark",
    "primary-color",
    "secondary-color",
    "color-shading-type",
)


def current_wallpaper_path():
    settings = Gio.Settings.new(BACKGROUND_SCHEMA)
    return parse_file_uri(settings.get_string("picture-uri"))


def is_in_directory(path, directory):
    if not path or not directory:
        return False
    try:
        return os.path.commonpath(
            [os.path.realpath(path), os.path.realpath(directory)]
        ) == os.path.realpath(directory)
    except ValueError:
        return False


def get_wallpaper_state():
    try:
        background = Gio.Settings.new(BACKGROUND_SCHEMA)
        state = {key: background.get_string(key) for key in BACKGROUND_STRING_KEYS}
    except GLib.Error:
        return {}
    try:
        screensaver = Gio.Settings.new(SCREENSAVER_SCHEMA)
        state["screensaver_picture_uri"] = screensaver.get_string("picture-uri")
    except GLib.Error:
        pass
    return state


def set_wallpaper_state(state):
    background = Gio.Settings.new(BACKGROUND_SCHEMA)
    for key in BACKGROUND_STRING_KEYS:
        value = state.get(key)
        if isinstance(value, str):
            background.set_string(key, value)
    uri = state.get("screensaver_picture_uri")
    if isinstance(uri, str):
        try:
            screensaver = Gio.Settings.new(SCREENSAVER_SCHEMA)
            screensaver.set_string("picture-uri", uri)
        except GLib.Error:
            pass


def set_wallpaper(path):
    uri = file_uri(path)
    background = Gio.Settings.new(BACKGROUND_SCHEMA)
    background.set_string("picture-uri", uri)
    background.set_string("picture-uri-dark", uri)

    try:
        screensaver = Gio.Settings.new(SCREENSAVER_SCHEMA)
        screensaver.set_string("picture-uri", uri)
    except GLib.Error:
        pass
