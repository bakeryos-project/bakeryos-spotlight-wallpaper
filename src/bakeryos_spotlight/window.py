from .rotation import (
    apply_spotlight_wallpaper,
    current_photo_path,
    restore_previous_wallpaper,
    rotate,
)
from .library import (
    LibraryError,
    collect_photos,
    import_photos,
    is_image,
    photo_id,
    remove_photo,
)
from .config import ROTATION_INTERVALS, load_config
from . import APP_ID
from gi.repository import Adw, GObject, Gdk, GdkPixbuf, Gio, GLib, Gtk
import gettext
import os

import gi

gi.require_version("Adw", "1")
gi.require_version("Gdk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Gtk", "4.0")


_ = gettext.gettext
ngettext = gettext.ngettext


class SpotlightWindow(Gtk.Window):
    def __init__(self, application):
        super().__init__(application=application)
        self._config = load_config()
        self._photos = []
        self._selected_path = None
        self._preview_path = None

        self.set_title(_("BakeryOS Spotlight"))
        self.set_default_size(760, 560)
        self.set_icon_name(APP_ID)

        header = Adw.HeaderBar()
        self.set_titlebar(header)

        add_button = Gtk.Button.new_from_icon_name("list-add-symbolic")
        add_button.set_tooltip_text(_("Add photos from files"))
        add_button.connect("clicked", lambda _b: self._add_files())
        header.pack_start(add_button)

        next_button = Gtk.Button.new_from_icon_name("view-refresh-symbolic")
        next_button.set_tooltip_text(_("Show another photo now"))
        next_button.connect("clicked", lambda _b: self._show_next())
        header.pack_start(next_button)

        self._enabled_button = Gtk.Switch()
        self._enabled_button.set_valign(Gtk.Align.CENTER)
        self._enabled_button.set_tooltip_text(
            _("Enable or disable automatic wallpaper rotation")
        )
        self._enabled_button.set_active(self._config.enabled)
        self._enabled_button.connect("state-set", self._on_enabled_toggled)
        header.pack_end(self._enabled_button)

        root = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=0,
            margin_top=18,
            margin_bottom=18,
            margin_start=22,
            margin_end=22,
        )
        self.set_child(root)

        heading = Gtk.Label(label=_("Daily Spotlight"))
        heading.add_css_class("title-2")
        heading.set_halign(Gtk.Align.START)
        root.append(heading)

        subtitle = Gtk.Label(
            label=_(
                "One photo from your library becomes the desktop "
                "background each day."
            )
        )
        subtitle.add_css_class("dim-label")
        subtitle.set_wrap(True)
        subtitle.set_halign(Gtk.Align.START)
        root.append(subtitle)

        self._paned = Gtk.Paned.new(Gtk.Orientation.HORIZONTAL)
        self._paned.set_wide_handle(False)
        root.append(self._paned)

        preview_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=16,
            margin_end=16,
        )
        self._paned.set_start_child(preview_box)

        self._preview = Gtk.Picture()
        self._preview.set_content_fit(Gtk.ContentFit.CONTAIN)
        self._preview.set_hexpand(True)
        self._preview.set_vexpand(True)
        self._preview.set_size_request(420, 280)
        preview_box.append(self._preview)

        self._preview_name = Gtk.Label(label="")
        self._preview_name.set_ellipsize(3)
        self._preview_name.set_halign(Gtk.Align.CENTER)
        preview_box.append(self._preview_name)

        self._preview_status = Gtk.Label(label="")
        self._preview_status.add_css_class("dim-label")
        self._preview_status.set_halign(Gtk.Align.CENTER)
        preview_box.append(self._preview_status)

        actions = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        preview_box.append(actions)

        self._use_button = Gtk.Button(label=_("Use Now"))
        self._use_button.add_css_class("suggested-action")
        self._use_button.connect("clicked", lambda _b: self._use_selected())
        actions.append(self._use_button)

        self._restore_button = Gtk.Button(label=_("Restore Previous"))
        self._restore_button.set_tooltip_text(
            _("Restore the wallpaper used before Spotlight"))
        self._restore_button.connect(
            "clicked", lambda _b: self._restore_previous())
        actions.append(self._restore_button)

        self._remove_button = Gtk.Button(label=_("Remove"))
        self._remove_button.add_css_class("destructive-action")
        self._remove_button.connect(
            "clicked", lambda _b: self._remove_selected())
        actions.append(self._remove_button)

        sidebar = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=8,
            margin_top=16,
            margin_end=4,
            margin_bottom=4,
            margin_start=16
        )
        self._paned.set_end_child(sidebar)

        sidebar_label = Gtk.Label(label=_("Library"))
        sidebar_label.add_css_class("heading")
        sidebar_label.set_halign(Gtk.Align.START)
        sidebar.append(sidebar_label)

        self._count_label = Gtk.Label(label="")
        self._count_label.add_css_class("dim-label")
        self._count_label.set_halign(Gtk.Align.START)
        sidebar.append(self._count_label)

        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._on_grid_setup)
        factory.connect("bind", self._on_grid_bind)

        self._grid = Gtk.GridView.new()
        self._grid.set_factory(factory)
        self._grid.set_hexpand(True)
        self._grid.set_vexpand(True)
        self._grid.set_min_columns(2)
        self._grid.set_max_columns(4)
        self._grid.set_single_click_activate(False)
        self._grid.connect("activate", self._on_grid_activate)

        scroll = Gtk.ScrolledWindow(
            propagate_natural_height=True,
            min_content_height=200,
        )
        scroll.set_child(self._grid)
        sidebar.append(scroll)

        rotation_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
            margin_top=8,
        )
        rotation_label = Gtk.Label(label=_("Change wallpaper"))
        rotation_label.add_css_class("heading")
        rotation_label.set_halign(Gtk.Align.START)
        rotation_box.append(rotation_label)

        self._rotation_combo = Gtk.ComboBoxText.new()
        self._rotation_combo.set_hexpand(True)
        for name, label, _seconds in ROTATION_INTERVALS:
            self._rotation_combo.append(name, label)
        current = self._config.rotation
        active_index = 0
        for index, (name, _label, _seconds) in enumerate(ROTATION_INTERVALS):
            if name == current:
                active_index = index
                break
        self._rotation_combo.set_active(active_index)
        self._rotation_combo.connect("changed", self._on_rotation_changed)
        rotation_box.append(self._rotation_combo)

        sidebar.append(rotation_box)

        self._status = Gtk.Label(label="")
        self._status.set_wrap(True)
        self._status.set_halign(Gtk.Align.START)
        root.append(self._status)

        self._refresh()

    def _refresh(self):
        self._photos = collect_photos(self._config.library_dir)
        self._count_label.set_text(
            ngettext(
                "%d photo",
                "%d photos",
                len(self._photos),
            )
            % len(self._photos)
        )

        model = Gio.ListStore.new(_PhotoItem)
        for photo in self._photos:
            model.append(_PhotoItem(photo.path, photo.name))
        selection = Gtk.SingleSelection.new(model)
        selection.set_autoselect(False)
        selection.set_can_unselect(True)
        self._grid.set_model(selection)

        current = current_photo_path(self._config)
        if current and os.path.isfile(current):
            self._show_preview(current, _("Currently showing"))
        elif self._photos:
            self._show_preview(self._photos[0].path, _("Preview"))
        else:
            self._preview.set_paintable(None)
            self._preview_name.set_text(_("No photos yet"))
            self._preview_status.set_text(
                _("Add photos from files to start Spotlight.")
            )
            self._selected_path = None
            self._update_buttons()

    def _show_preview(self, path, status):
        pixbuf = GdkPixbuf.Pixbuf.new_from_file(path)
        texture = Gdk.Texture.new_for_pixbuf(pixbuf)
        self._preview.set_paintable(texture)
        self._preview_name.set_text(os.path.basename(path))
        self._preview_status.set_text(status)
        self._preview_path = path
        self._selected_path = path
        self._update_buttons()

    def _update_buttons(self):
        enabled = bool(
            self._selected_path and os.path.isfile(self._selected_path))
        self._use_button.set_sensitive(enabled)
        self._remove_button.set_sensitive(enabled)
        self._restore_button.set_sensitive(bool(self._config.previous_wallpaper))

    def _add_files(self):
        filters = Gtk.FileFilter.new()
        filters.set_name(_("Images"))
        for pattern in ("*.jpg", "*.jpeg", "*.png", "*.webp", "*.bmp", "*.tif", "*.tiff", "*.gif"):
            filters.add_pattern(pattern)

        dialog = Gtk.FileDialog.new()
        dialog.set_title(_("Add photos"))
        dialog.set_modal(True)
        filter_model = Gio.ListStore.new(Gtk.FileFilter)
        filter_model.append(filters)
        dialog.set_filters(filter_model)

        def on_open(_dialog, result):
            try:
                files = dialog.open_multiple_finish(result)
            except GLib.Error:
                return

            paths = []
            for index in range(files.get_n_items()):
                path = files.get_item(index).get_path()
                if path and is_image(path):
                    paths.append(path)

            if not paths:
                return

            try:
                import_photos(paths, self._config.library_dir)
            except (LibraryError, OSError) as error:
                self._set_error(str(error))
                return

            self._set_status(_("Added %d photo(s).") % len(paths))
            self._refresh()

        dialog.open_multiple(self, None, on_open)

    def _show_next(self):
        try:
            photo, error = rotate(self._config)
        except (GLib.Error, OSError) as exc:
            self._set_error(str(exc))
            return

        if error:
            self._set_error(error)
            return

        self._set_status(_("Now showing: %s") % photo.name)
        self._refresh()

    def _use_selected(self):
        if not self._selected_path:
            return

        try:
            apply_spotlight_wallpaper(self._config, self._selected_path)
        except GLib.Error as error:
            self._set_error(error.message)
            return

        self._config.last_photo_id = photo_id(self._selected_path)
        self._config.last_day = ""
        from .config import save_config

        save_config(self._config)
        self._set_status(_("Now showing: %s") %
                         os.path.basename(self._selected_path))
        self._refresh()

    def _restore_previous(self):
        try:
            restored, error = restore_previous_wallpaper(self._config)
        except GLib.Error as exc:
            self._set_error(str(exc))
            return

        if error:
            self._set_error(error)
            return

        self._set_status(
            _("Restored previous wallpaper: %s")
            % (os.path.basename(restored) if restored else _("(solid color)")))
        self._refresh()

    def _remove_selected(self):
        if not self._selected_path:
            return

        path = self._selected_path
        dialog = Adw.AlertDialog.new(
            _("Remove this photo?"),
            _("“%s” will be deleted from your Spotlight library.")
            % os.path.basename(path),
        )
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("remove", _("Remove"))
        dialog.set_response_appearance(
            "remove", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")

        def on_response(_dialog, response):
            if response != "remove":
                return
            try:
                remove_photo(path, self._config.library_dir)
            except (LibraryError, OSError) as error:
                self._set_error(str(error))
                return

            if self._config.last_photo_id == photo_id(path):
                self._config.last_photo_id = ""
                self._config.last_day = ""
                from .config import save_config

                save_config(self._config)

            self._set_status(_("Removed: %s") % os.path.basename(path))
            self._refresh()

        dialog.connect("response", on_response)
        dialog.present(self)

    def _on_grid_setup(self, _factory, item):
        picture = Gtk.Picture()
        picture.set_content_fit(Gtk.ContentFit.COVER)
        picture.set_size_request(96, 96)
        picture.set_hexpand(True)
        item.set_child(picture)

    def _on_grid_bind(self, _factory, item):
        photo = item.get_item()
        picture = item.get_child()
        try:
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(
                photo.path, 160, 160, True
            )
            picture.set_paintable(Gdk.Texture.new_for_pixbuf(pixbuf))
        except GLib.Error:
            picture.set_paintable(None)

    def _on_grid_activate(self, _grid, position):
        if position < len(self._photos):
            photo = self._photos[position]
            self._show_preview(photo.path, _("Preview"))

    def _on_enabled_toggled(self, _switch, state):
        self._config.enabled = state
        from .config import save_config

        save_config(self._config)
        self._set_status(
            _("Automatic rotation enabled.")
            if state
            else _("Automatic rotation disabled.")
        )
        return False

    def _on_rotation_changed(self, combo):
        active = combo.get_active()
        if active < 0:
            return
        self._config.rotation = ROTATION_INTERVALS[active][0]
        from .config import save_config

        save_config(self._config)
        self._set_status(_("Rotation set to: %s") %
                         ROTATION_INTERVALS[active][1])

    def _set_status(self, text):
        self._status.set_text(text)
        self._status.remove_css_class("error")

    def _set_error(self, text):
        self._status.set_text(text)
        self._status.add_css_class("error")


class _PhotoItem(GObject.Object):
    __gtype_name__ = "BakeryOSSpotlightPhotoItem"

    def __init__(self, path, name):
        super().__init__()
        self.path = path
        self.name = name
