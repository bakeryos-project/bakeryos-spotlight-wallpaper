# BakeryOS Spotlight Wallpaper

A small GTK4/libadwaita wallpaper manager for BakeryOS, written in
Python, in the style of Windows Spotlight: keep a library of photos and
let the desktop pick a new background every day.

## Interface

- Preview pane on the left with the current photo name.
- Photo grid on the right. Click a thumbnail to preview it.
- **Add photos** button in the header imports one or more image files
  (JPG, PNG, WebP, BMP, TIFF, GIF) into the private library at
  `~/.local/share/bakeryos-spotlight/photos/`. Originals are copied,
  never moved or modified, and name collisions get a numeric suffix.
- **Use Now** applies the previewed photo as the desktop background
  (light, dark and lock screen) immediately.
- **Remove** deletes the previewed photo from the library after a
  confirmation. It refuses paths outside the library directory.
- Header refresh button asks for today's Spotlight photo right away.

Imported files are copied into the library, so deleting or moving the
original afterwards does not break the wallpaper.

## Daily rotation

A systemd user timer runs `bakeryos-spotlight --rotate` every day (and
a couple of minutes after login, with `Persistent=true` catching up
after sleep or shutdown). The photo for a day is chosen by a seeded
hash of the date, so the same day always shows the same photo, and
different days shuffle through the whole library without immediate
repeats. The choice is recorded in
`~/.config/bakeryos-spotlight/config.json`.

Enable the daily rotation with:

```bash
systemctl --user enable --now bakeryos-spotlight.timer
```

To preview what today would pick, without changing anything:

```bash
bakeryos-spotlight --dry-run
```

## Requirements

- Python 3 with PyGObject (`python-gobject`)
- GTK 4 and libadwaita
- systemd user session for the optional daily timer

Example for Arch Linux:

```bash
sudo pacman -S --needed python python-gobject gtk4 libadwaita meson ninja
```

## Build and run

```bash
meson setup build
meson compile -C build
meson test -C build
./build/src/bakeryos-spotlight
```

To install it on the system:

```bash
meson install -C build
```

## Command line

```text
bakeryos-spotlight
bakeryos-spotlight --rotate
bakeryos-spotlight --dry-run [--library DIR]
bakeryos-spotlight --version
```

`--rotate` applies today's photo and is what the timer runs.
`--dry-run` prints the photo, library path, and count without touching
the background. `--library` overrides the library directory for the
current run and is saved for GUI launches.

## Packaging

The project includes a `PKGBUILD` in the BakeryOS `PKGBUILDS`
repository (`bakeryos-spotlight-wallpaper`). Build and install with:

```bash
makepkg -si
```

The package installs the application, its desktop entry and icons, and
the systemd user service/timer templates. The timer is not enabled
automatically; users opt in with the `systemctl --user enable` command
above.

## License

This project is released under the GNU GPL v3.0 or later.
