import argparse
import gettext
import sys

import gi

gi.require_version("Adw", "1")
gi.require_version("Gio", "2.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Adw, Gio, GLib

from . import APP_ID, __version__
from .config import Config, load_config, save_config
from .library import collect_photos
from .rotation import restore_previous_wallpaper, rotate
from .window import SpotlightWindow

_ = gettext.gettext

gettext.bindtextdomain("bakeryos-spotlight-wallpaper", None)
gettext.textdomain("bakeryos-spotlight-wallpaper")


class SpotlightApplication(Adw.Application):
    def __init__(self):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.HANDLES_OPEN,
        )
        self._window = None

    def do_activate(self):
        if self._window is None:
            self._window = SpotlightWindow(application=self)
            self._window.connect("destroy", self._on_window_destroy)
        self._window.present()

    def _on_window_destroy(self, _window):
        self._window = None


def build_parser():
    parser = argparse.ArgumentParser(
        prog="bakeryos-spotlight",
        description=_("Manage a daily rotating desktop wallpaper library."),
    )
    parser.add_argument(
        "--rotate",
        action="store_true",
        help=_("apply today's photo and exit (used by the daily service)"),
    )
    parser.add_argument(
        "--restore",
        action="store_true",
        help=_("restore the wallpaper used before Spotlight, and exit"),
    )
    parser.add_argument(
        "--dry-run",
        "--print-action",
        action="store_true",
        dest="dry_run",
        help=_("print the photo that would be shown today and exit"),
    )
    parser.add_argument(
        "--library",
        metavar="DIR",
        help=_("override the photo library directory"),
    )
    parser.add_argument(
        "--version", action="store_true", help=_("print the version and exit")
    )
    return parser


def main(argv=None):
    argv = list(sys.argv if argv is None else argv)
    parser = build_parser()
    args, _unknown = parser.parse_known_args(argv[1:])

    if args.version:
        print(f"bakeryos-spotlight {__version__}")
        return 0

    config = load_config()
    if args.library:
        config.library_dir = args.library

    if args.restore:
        restored, error = restore_previous_wallpaper(config)
        if error:
            print(error, file=sys.stderr)
            return 1
        print(restored or "")
        return 0

    if args.rotate:
        photo, error = rotate(config)
        if error:
            print(error, file=sys.stderr)
            return 1
        print(photo.path)
        return 0

    if args.dry_run:
        photos = collect_photos(config.library_dir)
        if not photos:
            print(
                _("No photos in %s") % config.library_dir,
                file=sys.stderr,
            )
            return 1

        from .library import daily_pick
        from .rotation import today_string

        photo = daily_pick(photos, today_string(), config.last_photo_id)
        print(f"photo: {photo.path}")
        print(f"library: {config.library_dir}")
        print(f"count: {len(photos)}")
        return 0

    if args.library:
        config.library_dir = args.library
        save_config(config)

    app = SpotlightApplication()
    return app.run(argv)
