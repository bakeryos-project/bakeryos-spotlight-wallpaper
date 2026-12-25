import hashlib
import os
import random
import re
import shutil
from dataclasses import dataclass

import gi

gi.require_version("Gio", "2.0")
gi.require_version("GLib", "2.0")
from gi.repository import GLib

IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".bmp",
    ".tif",
    ".tiff",
    ".gif",
}


class LibraryError(Exception):
    pass


@dataclass(frozen=True)
class Photo:
    path: str
    name: str


def is_image(filename):
    return os.path.splitext(filename)[1].lower() in IMAGE_EXTENSIONS


def sanitize_name(name):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-._")
    return cleaned or "photo"


def unique_destination(directory, filename):
    stem, ext = os.path.splitext(sanitize_name(filename))
    candidate = os.path.join(directory, stem + ext)
    counter = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, f"{stem}-{counter}{ext}")
        counter += 1
    return candidate


def collect_photos(directory):
    if not os.path.isdir(directory):
        return []

    photos = []
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if os.path.isfile(path) and is_image(name):
            photos.append(Photo(path=path, name=name))
    return sorted(photos, key=lambda photo: photo.name.lower())


def import_photos(paths, library_dir):
    os.makedirs(library_dir, exist_ok=True)
    library_real = os.path.realpath(library_dir)

    added = []
    for source in paths:
        if not os.path.isfile(source):
            raise LibraryError(f"Not a file: {source}")

        source_real = os.path.realpath(source)
        if os.path.dirname(source_real) == library_real:
            added.append(
                Photo(path=source_real, name=os.path.basename(source_real))
            )
            continue

        destination = unique_destination(library_dir, os.path.basename(source))
        shutil.copy2(source, destination)

        if os.path.dirname(os.path.realpath(destination)) != library_real:
            raise LibraryError(f"Outside library: {destination}")

        added.append(Photo(path=destination, name=os.path.basename(destination)))

    return added


def remove_photo(path, library_dir):
    if not os.path.isfile(path):
        raise LibraryError(f"Photo not found: {path}")

    library_real = os.path.realpath(library_dir)
    if os.path.dirname(os.path.realpath(path)) != library_real:
        raise LibraryError("Refusing to remove a file outside the library")

    os.remove(path)


def photo_id(path):
    return hashlib.sha256(os.path.realpath(path).encode("utf-8")).hexdigest()[:16]


def seeded_pick(photos, seed):
    if not photos:
        return None
    return random.Random(seed).choice(photos)


def pick_next(photos, last_id):
    candidates = list(photos)
    if len(candidates) > 1 and last_id:
        filtered = [photo for photo in candidates if photo_id(photo.path) != last_id]
        if filtered:
            candidates = filtered
    return candidates[0] if candidates else None


def order_key(seed, photo):
    return hashlib.sha256(f"{seed}:{photo_id(photo.path)}".encode("utf-8")).hexdigest()


def daily_pick(photos, day, last_id):
    if not photos:
        return None

    same_day = [photo for photo in photos if photo_id(photo.path) == last_id]
    if same_day:
        return same_day[0]

    return min(photos, key=lambda photo: order_key(day, photo))
