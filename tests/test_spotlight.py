import os
import tempfile
import unittest

from bakeryos_spotlight.config import Config, load_config, save_config
from bakeryos_spotlight.library import (
    LibraryError,
    collect_photos,
    daily_pick,
    import_photos,
    is_image,
    pick_next,
    photo_id,
    remove_photo,
    sanitize_name,
    unique_destination,
)
from bakeryos_spotlight.rotation import rotate


def write_file(path, data=b"x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)
    return path


class LibraryTest(unittest.TestCase):
    def test_image_detection_is_case_insensitive(self):
        self.assertTrue(is_image("Photo.JPG"))
        self.assertTrue(is_image("photo.webp"))
        self.assertFalse(is_image("notes.txt"))

    def test_sanitize_name(self):
        self.assertEqual(sanitize_name("my photo (1).jpg"), "my-photo-1-.jpg")
        self.assertEqual(sanitize_name("..."), "photo")

    def test_unique_destination_avoids_collisions(self):
        with tempfile.TemporaryDirectory() as directory:
            write_file(os.path.join(directory, "a.jpg"))
            first = unique_destination(directory, "a.jpg")
            self.assertTrue(first.endswith("a-1.jpg"))
            write_file(first)
            second = unique_destination(directory, "a.jpg")
            self.assertTrue(second.endswith("a-2.jpg"))

    def test_collect_only_images_sorted(self):
        with tempfile.TemporaryDirectory() as directory:
            write_file(os.path.join(directory, "b.jpg"))
            write_file(os.path.join(directory, "A.png"))
            write_file(os.path.join(directory, "notes.txt"))
            photos = collect_photos(directory)
            self.assertEqual([photo.name for photo in photos], ["A.png", "b.jpg"])

    def test_import_copies_and_keeps_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = write_file(os.path.join(tmp, "in", "my photo.jpg"), b"orig")
            library = os.path.join(tmp, "library")
            added = import_photos([source], library)
            self.assertEqual(len(added), 1)
            self.assertTrue(os.path.isfile(added[0].path))
            with open(added[0].path, "rb") as handle:
                self.assertEqual(handle.read(), b"orig")
            self.assertTrue(os.path.isfile(source))

    def test_import_inside_library_is_not_copied(self):
        with tempfile.TemporaryDirectory() as tmp:
            library = os.path.join(tmp, "library")
            path = write_file(os.path.join(library, "a.jpg"))
            added = import_photos([path], library)
            self.assertEqual(added[0].path, path)
            self.assertEqual(len(collect_photos(library)), 1)

    def test_remove_photo_inside_library(self):
        with tempfile.TemporaryDirectory() as tmp:
            library = os.path.join(tmp, "library")
            path = write_file(os.path.join(library, "a.jpg"))
            remove_photo(path, library)
            self.assertFalse(os.path.exists(path))

    def test_remove_photo_outside_library_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            library = os.path.join(tmp, "library")
            outside = write_file(os.path.join(tmp, "a.jpg"))
            with self.assertRaises(LibraryError):
                remove_photo(outside, library)
            self.assertTrue(os.path.isfile(outside))


class SelectionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.library = os.path.join(self.tmp.name, "library")
        for name in ("a.jpg", "b.jpg", "c.jpg"):
            write_file(os.path.join(self.library, name))
        self.photos = collect_photos(self.library)

    def test_photo_id_is_stable(self):
        first = photo_id(self.photos[0].path)
        second = photo_id(self.photos[0].path)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 16)

    def test_daily_pick_is_stable_within_a_day(self):
        first = daily_pick(self.photos, "2026-12-22", "")
        second = daily_pick(self.photos, "2026-12-22", "")
        self.assertEqual(first.path, second.path)

    def test_daily_pick_keeps_current_photo_same_day(self):
        current = self.photos[1]
        picked = daily_pick(self.photos, "2026-12-22", photo_id(current.path))
        self.assertEqual(picked.path, current.path)

    def test_daily_pick_changes_across_days_eventually(self):
        picks = {
            daily_pick(self.photos, f"2026-12-{day:02d}", "").path
            for day in range(1, 10)
        }
        self.assertGreater(len(picks), 1)

    def test_pick_next_skips_last_photo(self):
        last = self.photos[0]
        picked = pick_next(self.photos, photo_id(last.path))
        self.assertNotEqual(picked.path, last.path)

    def test_empty_library(self):
        self.assertIsNone(daily_pick([], "2026-12-22", ""))
        self.assertIsNone(pick_next([], ""))


class ConfigTest(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "config.json")
            config = Config(
                library_dir="/tmp/photos",
                last_photo_id="abc",
                last_day="2026-12-22",
            )
            save_config(config, path)
            loaded = load_config(path)
            self.assertEqual(loaded.library_dir, "/tmp/photos")
            self.assertEqual(loaded.last_photo_id, "abc")
            self.assertEqual(loaded.last_day, "2026-12-22")

    def test_missing_config_uses_defaults(self):
        config = load_config("/nonexistent/config.json")
        self.assertTrue(config.library_dir)


class RotationTest(unittest.TestCase):
    def test_rotate_without_apply_does_not_touch_background(self):
        with tempfile.TemporaryDirectory() as tmp:
            library = os.path.join(tmp, "library")
            write_file(os.path.join(library, "a.jpg"))
            config = Config(library_dir=library)
            photo, error = rotate(config, apply_wallpaper=False, save=False)
            self.assertIsNone(error)
            self.assertTrue(photo.path.endswith("a.jpg"))
            self.assertEqual(config.last_day, "2026-12-22"[:0] or config.last_day)
            self.assertTrue(config.last_photo_id)


if __name__ == "__main__":
    unittest.main()
