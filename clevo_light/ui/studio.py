import os
import subprocess
import threading
import time
from dataclasses import replace
from functools import partial
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk, Pango

from ..effects import (
    FADE_SECONDS,
    FRAME_INTERVAL,
    IDLE_SECONDS,
    MODES,
    PALETTES,
    crossfade,
    frame,
)
from ..engine import commit, devices
from ..i18n import LANGUAGES, translate
from ..profiles import CONFIG, edit_preset, load, presets, store
from .art import Keyboard, effect_icon

PERMISSION_HELPER = Path("/usr/libexec/clevo-light/grant-backlight")

THEMES = {"graphite": "Графит", "ocean": "Океан", "paper": "Светлая"}


def label(text, style=None, **kwargs):
    w = Gtk.Label(label=text, xalign=0, **kwargs)
    if style:
        w.add_css_class(style)
    return w


def box(vertical=False, spacing=0, **kwargs):
    return Gtk.Box(
        orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
        spacing=spacing,
        **kwargs,
    )


def picture(paintable, width, height):
    w = Gtk.Picture.new_for_paintable(paintable)
    w.set_size_request(width, height)
    w.set_content_fit(Gtk.ContentFit.COVER)
    w.set_overflow(Gtk.Overflow.HIDDEN)
    w.add_css_class("thumb")
    return w


class Studio(Adw.ApplicationWindow):
    def __init__(self, app, *, draft=None, saved=None, size=(1060, 754)):
        super().__init__(
            application=app, title="Clevo Light", default_width=size[0], default_height=size[1]
        )
        self.set_size_request(350, 360)
        self.language_file = CONFIG.with_name("language")
        try:
            language = self.language_file.read_text().strip()
        except OSError:
            language = "ru"
        self.language = language if language in LANGUAGES else "ru"
        self.tr = partial(translate, self.language)
        self.leds = devices()
        self.zones = max(1, min(3, len(self.leds)))
        self.rgb = not self.leds or (self.leds[0] / "multi_intensity").exists()
        self.modes = list(MODES) if self.rgb else ["breath", "idle", "solid", "off"]
        self.profile = draft if draft is not None else load()
        if self.profile.mode not in self.modes:
            self.profile = replace(self.profile, mode="solid")
        self.saved = saved if saved is not None else self.profile
        self.keyboard = Keyboard(self.zones)
        self.start = time.monotonic()
        self.timer = None
        self.next_frame = 0
        self.last_frame = None
        self.fade_from = None
        self.fade_at = 0
        self.loading = False
        self.applying = False
        self.sidebar_preference = CONFIG.with_name("sidebar")
        self.theme_preference = CONFIG.with_name("theme")
        self.theme = None
        self.icons = {}
        try:
            self.sidebar_expanded = self.sidebar_preference.read_text().strip() != "compact"
        except OSError:
            self.sidebar_expanded = True
        self.sidebar_labels = []

        self.add_css_class("studio-window")
        view = Adw.ToolbarView()
        view.add_css_class("studio-shell")
        self.set_content(view)
        bar = Adw.HeaderBar()
        bar.add_css_class("studio-header")
        bar.set_title_widget(label(""))
        brand = box(spacing=9, valign=Gtk.Align.CENTER)
        mark = picture(effect_icon("brand"), 26, 26)
        mark.add_css_class("brand-mark")
        brand.append(mark)
        brand_name = label("Clevo Light", "brand")
        brand.append(brand_name)
        bar.pack_start(brand)
        status = (
            self.tr("Клавиатура")
            + "  ·  "
            + (f"RGB × {self.zones}" if self.rgb else self.tr("белый свет"))
        )
        self.status = label(status if self.leds else self.tr("Клавиатура недоступна"), "device")
        bar.pack_end(self.status)
        library = Gtk.MenuButton(tooltip_text=self.tr("Сохранённые наборы настроек"))
        library.add_css_class("preset-menu")
        library.update_property([Gtk.AccessibleProperty.LABEL], [self.tr("Мои пресеты")])
        library_content = box(spacing=7)
        library_content.append(Gtk.Image.new_from_icon_name("folder-symbolic"))
        library_label = label(self.tr("Мои пресеты"))
        library_content.append(library_label)
        library.set_child(library_content)
        self.presets_popup = Gtk.Popover()
        library.set_popover(self.presets_popup)
        self.presets_popup.connect("show", lambda *_: self.build_presets())
        bar.pack_end(library)
        appearance = Gtk.MenuButton(
            icon_name="color-select-symbolic", tooltip_text=self.tr("Тема оформления")
        )
        appearance.add_css_class("theme-menu")
        appearance.update_property([Gtk.AccessibleProperty.LABEL], [self.tr("Тема оформления")])
        theme_popup = Gtk.Popover()
        theme_list = box(True, 3, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        theme_popup.set_child(theme_list)
        appearance.set_popover(theme_popup)
        self.theme_options = {}
        for key, name in THEMES.items():
            choice = Gtk.CheckButton(label=self.tr(name))
            if self.theme_options:
                choice.set_group(next(iter(self.theme_options.values())))
            choice.connect("toggled", self.choose_theme, key, theme_popup)
            theme_list.append(choice)
            self.theme_options[key] = choice
        bar.pack_end(appearance)
        self.language_menu = Gtk.MenuButton(
            icon_name="preferences-desktop-locale-symbolic", tooltip_text=self.tr("Язык интерфейса")
        )
        self.language_menu.add_css_class("theme-menu")
        self.language_menu.update_property(
            [Gtk.AccessibleProperty.LABEL], [self.tr("Язык интерфейса")]
        )
        language_popup = Gtk.Popover()
        language_list = box(True, 3, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        for code, name in LANGUAGES.items():
            choice = Gtk.Button(label=name)
            choice.add_css_class("flat")
            choice.connect("clicked", self.choose_language, code, language_popup)
            language_list.append(choice)
        language_popup.set_child(language_list)
        self.language_menu.set_popover(language_popup)
        bar.pack_end(self.language_menu)
        view.add_top_bar(bar)

        split = box(spacing=8, margin_start=15, margin_end=12, margin_top=9, margin_bottom=10)
        split.add_css_class("desktop")
        view.set_content(split)
        self.side = box(True, 9, hexpand=False)
        self.side.add_css_class("library")
        sidebar_header = box(valign=Gtk.Align.CENTER)
        self.sidebar_toggle = Gtk.Button()
        self.sidebar_toggle.add_css_class("rail-toggle")
        self.sidebar_toggle.set_size_request(40, 35)
        self.sidebar_toggle.connect("clicked", self.toggle_sidebar)
        sidebar_header.append(self.sidebar_toggle)
        title = label(self.tr("Эффекты"), "caption", margin_start=6)
        sidebar_header.append(self.rail_label(title))
        self.side.append(sidebar_header)
        rail = Gtk.ScrolledWindow(
            hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, propagate_natural_width=True
        )
        self.side.append(rail)
        entries = box(True, 3)
        rail.set_child(entries)
        self.side.append(Gtk.Separator())
        basic = box(True, 3)
        self.side.append(basic)
        split.append(self.side)
        self.buttons = {}
        self.checks = {}
        for mode in self.modes:
            tile = Gtk.Button()
            tile.add_css_class("effect")
            content = box()
            icon = picture(effect_icon(mode), 22, 22)
            icon.add_css_class("effect-icon")
            self.icons[mode] = icon
            content.append(icon)
            title = self.tr(MODES[mode][0])
            text = box(spacing=6, width_request=147, margin_start=9)
            text.append(
                label(title, "effect-name", hexpand=True, ellipsize=Pango.EllipsizeMode.END)
            )
            tile.set_tooltip_text(title)
            tile.update_property([Gtk.AccessibleProperty.LABEL], [title])
            check = Gtk.Box(width_request=5, height_request=5, valign=Gtk.Align.CENTER)
            check.add_css_class("selection-mark")
            text.append(check)
            content.append(self.rail_label(text))
            self.checks[mode] = check
            tile.set_child(content)
            tile.connect("clicked", lambda _, m=mode: self.select(m))
            (basic if mode in ("solid", "off") else entries).append(tile)
            self.buttons[mode] = tile

        scroll = Gtk.ScrolledWindow(hexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        split.append(scroll)
        main = box(True, 16, margin_top=11, margin_bottom=12, margin_start=14, margin_end=14)
        scroll.add_css_class("workspace")
        scroll.set_child(main)
        self.compact = Gtk.DropDown.new_from_strings([self.tr(MODES[m][0]) for m in self.modes])
        self.compact.set_visible(False)
        self.compact.add_css_class("compact-picker")
        self.compact.connect("notify::selected", self.dropdown_changed)
        main.append(self.compact)
        narrow = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 600px"))
        medium = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 820px"))
        narrow.add_setter(self.side, "visible", False)
        narrow.add_setter(self.compact, "visible", True)
        narrow.add_setter(self.status, "visible", False)
        narrow.add_setter(brand_name, "visible", False)
        narrow.add_setter(library_label, "visible", False)
        heading = box(True, 4)
        self.title_text = label("", "hero-title", wrap=True)
        self.desc = label("", "body", wrap=True)
        heading.append(self.title_text)
        heading.append(self.desc)
        main.append(heading)
        stage = box(True)
        stage.set_hexpand(True)
        stage.add_css_class("stage")
        stage.set_overflow(Gtk.Overflow.HIDDEN)
        self.preview = self.keyboard
        aspect = Gtk.AspectFrame(
            ratio=self.keyboard.W / self.keyboard.H, obey_child=False, height_request=232
        )
        narrow.add_setter(aspect, "height-request", 136)
        medium.add_setter(aspect, "height-request", 174)
        aspect.set_child(self.preview)
        stage.append(aspect)
        preview_info = box(spacing=8)
        preview_info.add_css_class("stage-label")
        self.preview_heading = label(self.tr("Предпросмотр"), "preview-heading", hexpand=True)
        preview_info.append(self.preview_heading)
        preview_info.append(
            label(
                self.tr("Одна зона")
                if self.zones == 1
                else self.tr("Зон: {count}", count=self.zones),
                "hint",
            )
        )
        stage.append(preview_info)
        main.append(stage)
        self.controls = box(spacing=12)
        self.controls.add_css_class("controls")
        sliders = box(True, 9, hexpand=True)
        sliders.add_css_class("panel")
        sliders.append(label(self.tr("Параметры"), "card-heading"))
        self.controls.append(sliders)
        narrow.add_setter(self.controls, "orientation", Gtk.Orientation.VERTICAL)
        medium.add_setter(self.controls, "orientation", Gtk.Orientation.VERTICAL)
        self.add_breakpoint(medium)
        self.add_breakpoint(narrow)
        main.append(self.controls)
        self.level_row, self.level = self.slider(
            self.tr("Яркость"), 0, 100, self.profile.level, "%", "level", sliders
        )
        self.speed_row, self.speed = self.slider(
            self.tr("Длительность цикла"),
            3,
            40,
            self.profile.period,
            self.tr(" с"),
            "period",
            sliders,
        )
        self.colors_row = box(True, 11, hexpand=True)
        self.colors_row.add_css_class("panel")
        self.colors_row.add_css_class("colors-card")
        self.controls.append(self.colors_row)
        self.color_head = box(spacing=8)
        self.colors_row.append(self.color_head)
        self.color_title = label(self.tr("Цвет"), "card-heading", hexpand=True)
        self.color_head.append(self.color_title)
        self.choosers = []
        for i in range(3):
            chooser = Gtk.ColorDialogButton(
                dialog=Gtk.ColorDialog(with_alpha=False, title=self.tr("Цвет"))
            )
            chooser.connect("notify::rgba", lambda btn, _, n=i: self.color_change(btn, n))
            self.choosers.append(chooser)
            self.color_head.append(chooser)
        self.presets = Gtk.FlowBox(
            selection_mode=Gtk.SelectionMode.NONE,
            max_children_per_line=2,
            min_children_per_line=1,
            column_spacing=6,
            row_spacing=5,
            halign=Gtk.Align.START,
        )
        swatches = Gtk.CssProvider()
        swatch_rules = []
        for i, (name, palette) in enumerate(PALETTES.items()):
            b = Gtk.Button(tooltip_text=self.tr(name))
            chip = box(spacing=5)
            swatch = box(width_request=18, height_request=10, valign=Gtk.Align.CENTER)
            swatch.add_css_class(f"swatch-{i}")
            swatch_rules.append(
                f".swatch-{i} {{ border-radius: 5px; background: linear-gradient(90deg, {', '.join(palette)}); }}"
            )
            chip.append(swatch)
            chip.append(label(self.tr(name), ellipsize=Pango.EllipsizeMode.END))
            b.set_child(chip)
            b.add_css_class("palettebtn")
            b.connect("clicked", lambda _, p=palette: self.palette(p))
            self.presets.insert(b, -1)
        swatches.load_from_data("\n".join(swatch_rules).encode())
        Gtk.StyleContext.add_provider_for_display(self.get_display(), swatches, 601)
        self.colors_row.append(self.presets)
        self.off_note = label(
            self.tr("Чтобы снова включить подсветку, выбери любой цветовой эффект."),
            "body",
            wrap=True,
        )
        main.append(self.off_note)
        footer = box(spacing=10, margin_start=15, margin_end=15, margin_bottom=13)
        footer.add_css_class("footer")
        self.feedback = label("", "hint", wrap=True, hexpand=True)
        footer.append(self.feedback)
        self.apply = Gtk.Button(
            label=self.tr("Применить"),
            tooltip_text=self.tr("Применить и сохранить для следующего входа"),
        )
        self.apply.set_name("clevo-apply")
        self.apply.add_css_class("suggested-action")
        self.apply.connect("clicked", self.apply_or_grant)
        footer.append(self.apply)
        view.add_bottom_bar(footer)
        self.connect("map", self.preview_mapped)
        self.connect("unmap", self.preview_unmapped)
        self.preview_signals = []
        try:
            theme = self.theme_preference.read_text().strip()
        except OSError:
            theme = "graphite"
        self.theme_options.get(theme, self.theme_options["graphite"]).set_active(True)
        self.sync_sidebar()
        self.sync()

    def choose_language(self, button, code, popup):
        popup.popdown()
        if code == self.language or self.applying:
            return
        try:
            store(f"{code}\n".encode(), self.language_file)
        except OSError as error:
            self.feedback.set_label(self.tr("Не удалось сохранить язык · {error}", error=error))
            return
        window = Studio(
            self.get_application(),
            draft=self.profile,
            saved=self.saved,
            size=self.get_default_size()
            if self.is_maximized()
            else (self.get_width(), self.get_height()),
        )
        if self.is_maximized():
            window.maximize()
        window.present()
        self.close()

    def localized_error(self, error):
        detail = str(error)
        if detail == "Файл пресетов повреждён · presets.json":
            return self.tr("Файл пресетов повреждён · {file}", file="presets.json")
        return self.tr(detail)

    def choose_theme(self, button, key, popup):
        if not button.get_active() or key == self.theme:
            return
        if self.theme:
            self.remove_css_class(f"theme-{self.theme}")
        self.theme = key
        self.add_css_class(f"theme-{key}")
        style = Adw.ColorScheme.FORCE_LIGHT if key == "paper" else Adw.ColorScheme.FORCE_DARK
        Adw.StyleManager.get_default().set_color_scheme(style)
        for mode, icon in self.icons.items():
            icon.set_paintable(effect_icon(mode, dark_ink=key == "paper"))
        if self.get_mapped():
            popup.popdown()
            try:
                store(f"{key}\n".encode(), self.theme_preference)
            except OSError as error:
                self.feedback.set_label(self.tr("Не удалось сохранить тему · {error}", error=error))

    def rail_label(self, widget):
        revealer = Gtk.Revealer(
            transition_type=Gtk.RevealerTransitionType.SLIDE_RIGHT, transition_duration=180
        )
        revealer.set_child(widget)
        revealer.set_reveal_child(self.sidebar_expanded)
        self.sidebar_labels.append(revealer)
        return revealer

    def toggle_sidebar(self, *_):
        self.sidebar_expanded = not self.sidebar_expanded
        self.sync_sidebar()
        try:
            store(b"expanded\n" if self.sidebar_expanded else b"compact\n", self.sidebar_preference)
        except OSError:
            pass

    def sync_sidebar(self):
        for revealer in self.sidebar_labels:
            revealer.set_reveal_child(self.sidebar_expanded)
        hint = self.tr("Свернуть панель") if self.sidebar_expanded else self.tr("Развернуть панель")
        self.sidebar_toggle.set_tooltip_text(hint)
        self.sidebar_toggle.set_icon_name(
            "go-previous-symbolic" if self.sidebar_expanded else "sidebar-show-symbolic"
        )
        self.sidebar_toggle.update_property([Gtk.AccessibleProperty.LABEL], [hint])

    def build_presets(self):
        content = box(True, 7, margin_top=8, margin_bottom=8, margin_start=6, margin_end=6)
        self.presets_popup.set_child(content)
        try:
            entries = presets()
        except (OSError, ValueError) as err:
            content.append(label(self.localized_error(err), "hint", wrap=True))
            return
        if entries:
            listing = box(True, 4)
            scroll = Gtk.ScrolledWindow(
                max_content_height=220,
                propagate_natural_height=True,
                hscrollbar_policy=Gtk.PolicyType.NEVER,
            )
            scroll.set_child(listing)
            content.append(scroll)
        for name, saved in entries.items():
            row = box(spacing=4)
            select = Gtk.Button(label=name, hexpand=True)
            select.set_sensitive(saved.mode in self.modes)
            select.connect("clicked", lambda _, p=saved: self.open_preset(p))
            remove = Gtk.Button(
                icon_name="edit-delete-symbolic",
                tooltip_text=self.tr("Удалить «{name}»", name=name),
            )
            remove.connect("clicked", lambda _, n=name: self.update_preset(n, None))
            row.append(select)
            row.append(remove)
            listing.append(row)
        name_entry = Gtk.Entry(placeholder_text=self.tr("Название пресета"), max_length=40)
        content.append(name_entry)
        add = Gtk.Button(label=self.tr("Сохранить текущие настройки"), sensitive=False)

        def rename(entry):
            name = entry.get_text().strip()
            add.set_sensitive(bool(name))
            add.set_label(
                self.tr("Обновить пресет")
                if name in entries
                else self.tr("Сохранить текущие настройки")
            )

        name_entry.connect("changed", rename)
        add.connect("clicked", lambda *_: self.update_preset(name_entry.get_text(), self.profile))
        content.append(add)

    def update_preset(self, name, profile):
        try:
            edit_preset(name, profile)
        except (OSError, ValueError) as err:
            self.feedback.set_label(self.localized_error(err))
            self.presets_popup.popdown()
            return
        self.build_presets()

    def open_preset(self, profile):
        self.profile = profile
        self.start = time.monotonic()
        self.sync()
        self.presets_popup.popdown()

    def slider(self, title, low, high, initial, unit, field, parent):
        group = box(True, 2)
        top = box()
        top.append(label(title, "setting", hexpand=True))
        value = label(f"{initial}{unit}", "value")
        top.append(value)
        group.append(top)
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, 1)
        scale.set_value(initial)
        scale.set_tooltip_text(title)

        def changed(widget):
            v = round(widget.get_value())
            value.set_label(f"{v}{unit}")
            if not self.loading:
                if field == "period":
                    now = time.monotonic()
                    self.start = now - (now - self.start) * v / self.profile.period
                self.profile = replace(self.profile, **{field: v})
                self.reflect()

        scale.connect("value-changed", changed)
        group.append(scale)
        parent.append(group)
        return group, scale

    def dropdown_changed(self, dropdown, _):
        index = dropdown.get_selected()
        if index < len(self.modes):
            self.select(self.modes[index])

    def select(self, mode):
        if self.loading or mode == self.profile.mode:
            return
        self.profile = replace(self.profile, mode=mode)
        self.start = time.monotonic()
        self.sync()

    def color_change(self, button, index):
        if self.loading:
            return
        field = "zones" if self.profile.mode in ("solid", "idle") else "colors"
        colors = list(getattr(self.profile, field))
        c = button.get_rgba()
        colors[index] = "#" + "".join(f"{round(255 * x):02x}" for x in (c.red, c.green, c.blue))
        self.profile = replace(self.profile, **{field: tuple(colors)})
        self.reflect()

    def palette(self, palette):
        field = "zones" if self.profile.mode in ("solid", "idle") else "colors"
        self.profile = replace(self.profile, **{field: palette})
        self.sync()

    def sync(self):
        self.loading = True
        p = self.profile
        self.level.set_value(p.level)
        self.speed.set_value(p.period)
        self.compact.set_selected(self.modes.index(p.mode))
        self.title_text.set_label(self.tr(MODES[p.mode][0]))
        self.desc.set_label(self.tr(MODES[p.mode][1], seconds=IDLE_SECONDS))
        self.preview_heading.set_label(
            self.tr("Демонстрация затемнения") if p.mode == "idle" else self.tr("Предпросмотр")
        )
        for mode, btn in self.buttons.items():
            self.checks[mode].set_opacity(1 if mode == p.mode else 0)
            if mode == p.mode:
                btn.add_css_class("selected")
            else:
                btn.remove_css_class("selected")
        self.controls.set_visible(p.mode != "off")
        self.off_note.set_visible(p.mode == "off")
        self.speed_row.set_visible(p.mode not in ("solid", "off", "idle"))
        count = (
            {
                "solid": self.zones,
                "idle": self.zones,
                "breath": 1,
                "gradient": 3,
                "tide": 2,
                "aurora": 3,
                "pulse": 3,
                "watercolor": 3,
                "starlight": 2,
            }.get(p.mode, 0)
            if self.rgb
            else 0
        )
        self.colors_row.set_visible(count > 0)
        self.color_title.set_label(self.tr("Цвет") if count == 1 else self.tr("Палитра"))
        for i, button in enumerate(self.choosers):
            button.set_visible(i < count)
            button.set_tooltip_text(self.tr("Цвет {index}", index=i + 1))
            color = Gdk.RGBA()
            color.parse((p.zones if p.mode in ("solid", "idle") else p.colors)[i])
            button.set_rgba(color)
        self.loading = False
        self.reflect()

    def reflect(self):
        self.feedback.set_label(
            self.tr("Изменения в предпросмотре")
            if self.profile != self.saved
            else self.tr("Профиль сохранён · восстановится при входе")
            if CONFIG.exists()
            else self.tr("Выбери эффект для клавиатуры")
        )
        if not self.leds:
            self.feedback.set_label(self.tr("Драйвер подсветки недоступен"))
        needs_access = self.needs_access()
        self.apply.set_label(self.tr("Разрешить доступ") if needs_access else self.tr("Применить"))
        self.apply.set_sensitive(
            bool(self.leds)
            and not self.applying
            and (needs_access or self.profile != self.saved or not CONFIG.exists())
        )
        if self.get_settings().get_property("gtk-enable-animations"):
            self.fade_from = self.last_frame
            self.fade_at = time.monotonic()
        self.sync_preview()

    def preview_mapped(self, *_):
        surface = self.get_surface()
        settings = self.get_settings()
        self.preview_signals = [
            (surface, surface.connect("notify::state", self.sync_preview)),
            (settings, settings.connect("notify::gtk-enable-animations", self.sync_preview)),
            (self, self.connect("notify::is-active", self.sync_preview)),
        ]
        self.draw()
        self.sync_preview()

    def preview_unmapped(self, *_):
        self.stop_timer()
        for source, handler in self.preview_signals:
            source.disconnect(handler)
        self.preview_signals.clear()

    def sync_preview(self, *_):
        surface = self.get_surface()
        if (
            not self.get_mapped()
            or not self.is_active()
            or surface.get_state() & (Gdk.ToplevelState.MINIMIZED | Gdk.ToplevelState.SUSPENDED)
        ):
            self.stop_timer()
            return
        self.draw()
        if self.get_settings().get_property("gtk-enable-animations") and (
            self.profile.animated or self.fade_from
        ):
            if self.timer is None:
                self.next_frame = 0
                self.timer = self.keyboard.add_tick_callback(self.tick)
        else:
            self.stop_timer()

    def tick(self, widget, clock):
        now = clock.get_frame_time()
        if now < self.next_frame:
            return GLib.SOURCE_CONTINUE
        interval = round(FRAME_INTERVAL * 1_000_000)
        self.next_frame = max(now + interval // 2, self.next_frame + interval)
        self.draw()
        if not self.profile.animated and not self.fade_from:
            self.timer = None
            return GLib.SOURCE_REMOVE
        return GLib.SOURCE_CONTINUE

    def draw(self):
        now = time.monotonic()
        motion = self.get_settings().get_property("gtk-enable-animations")
        frames = [
            frame(self.profile, now - self.start if motion else 0, i) for i in range(self.zones)
        ]
        if not self.rgb:
            frames = [((255, 255, 255), level) for _, level in frames]
        amount = (now - self.fade_at) / FADE_SECONDS
        if not motion or amount >= 1:
            self.fade_from = None
        if self.fade_from:
            frames = [crossfade(a, b, amount) for a, b in zip(self.fade_from, frames)]
        self.last_frame = frames
        self.keyboard.set_frames(frames)

    def stop_timer(self):
        if self.timer is not None:
            self.keyboard.remove_tick_callback(self.timer)
            self.timer = None

    def needs_access(self):
        return PERMISSION_HELPER.is_file() and any(
            path.exists() and not os.access(path, os.W_OK)
            for led in self.leds
            for path in (led / "brightness", led / "multi_intensity")
        )

    def apply_or_grant(self, *_):
        if self.applying:
            return
        if not self.needs_access():
            self.save()
            return
        app = self.get_application()
        app.hold()
        self.applying = True
        self.apply.set_sensitive(False)
        self.language_menu.set_sensitive(False)

        def finished(authorized):
            self.applying = False
            if self.get_application():
                self.language_menu.set_sensitive(True)
                self.reflect()
                if not authorized or self.needs_access():
                    self.feedback.set_label(self.tr("Доступ к подсветке не выдан."))
            app.release()
            return GLib.SOURCE_REMOVE

        def request_access():
            try:
                result = subprocess.run(
                    ["pkexec", str(PERMISSION_HELPER)], check=False, timeout=120
                )
                GLib.idle_add(finished, result.returncode == 0)
            except (OSError, subprocess.SubprocessError):
                GLib.idle_add(finished, False)

        threading.Thread(target=request_access).start()

    def save(self, *_):
        if self.applying:
            return
        profile = self.profile
        app = self.get_application()
        app.hold()
        self.applying = True
        self.apply.set_sensitive(False)
        self.language_menu.set_sensitive(False)
        self.apply.set_label(self.tr("Применяем…"))

        def finished(error):
            self.applying = False
            self.language_menu.set_sensitive(True)
            self.apply.set_label(self.tr("Применить"))
            if error is None:
                self.saved = profile
            if self.get_application():
                self.reflect()
                if error is not None:
                    self.feedback.set_label(
                        self.tr("Не удалось применить · {error}", error=self.localized_error(error))
                    )
            app.release()
            return GLib.SOURCE_REMOVE

        def apply_in_background():
            try:
                commit(profile)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                GLib.idle_add(finished, error)
            else:
                GLib.idle_add(finished, None)

        threading.Thread(target=apply_in_background).start()


def run():
    app = Adw.Application(application_id="io.github.local.ClevoLight")

    def activate(application):
        window = application.get_active_window()
        if not window:
            css = Gtk.CssProvider()
            css.load_from_path(str(Path(__file__).with_name("studio.css")))
            Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 600)
            window = Studio(application)
        window.present()

    app.connect("activate", activate)
    return app.run([])
