"""Artwork for the effect library and the illuminated keyboard preview."""

import math

import cairo
from gi.repository import Gdk, GLib, Graphene, Gsk, Gtk


def texture(surface):
    surface.flush()
    w, h = surface.get_width(), surface.get_height()
    return Gdk.MemoryTexture.new(
        w,
        h,
        Gdk.MemoryFormat.B8G8R8A8_PREMULTIPLIED,
        GLib.Bytes.new(bytes(surface.get_data())),
        surface.get_stride(),
    )


def rounded(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    for cx, cy, angle in (
        (x + w - r, y + r, -90),
        (x + w - r, y + h - r, 0),
        (x + r, y + h - r, 90),
        (x + r, y + r, 180),
    ):
        ctx.arc(cx, cy, r, math.radians(angle), math.radians(angle + 90))
    ctx.close_path()


def effect_icon(mode, dark_ink=False):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 24, 24)
    c = cairo.Context(surface)
    c.set_source_rgba(*((0.18, 0.21, 0.24) if dark_ink else (0.94, 0.95, 0.96)), 0.94)
    c.set_line_width(1.45)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)

    if mode == "brand":
        c.move_to(13, 3.5)
        for x, y in ((6.6, 12.9), (12, 12.9), (10.9, 20.5), (17.5, 10.8), (12.1, 10.8)):
            c.line_to(x, y)
        c.close_path()
    elif mode in ("breath", "solid", "gradient", "idle"):
        c.arc(12, 12, 7.7, 0, math.tau)
        c.stroke()
        if mode == "breath":
            c.arc(12, 12, 3.6, 0, math.tau)
        elif mode == "solid":
            c.arc(12, 12, 2.45, 0, math.tau)
            c.fill()
        elif mode == "gradient":
            c.move_to(6.8, 17.2)
            c.line_to(17.2, 6.8)
        else:
            c.move_to(12, 7)
            c.line_to(12, 12)
            c.line_to(15.7, 13.8)
    elif mode in ("spectrum", "tide", "aurora"):
        for y in (8, 13, 18) if mode != "tide" else (9, 16):
            c.move_to(3, y)
            if mode == "spectrum":
                c.curve_to(6, y - 4, 18, y - 4, 21, y)
            else:
                c.curve_to(8, y - 7, 15, y + 6, 21, y - 1)
    elif mode == "pulse":
        c.move_to(2.6, 13)
        for x, y in ((7, 13), (9.5, 6), (12.8, 17.7), (15.4, 10.6), (17, 13), (21.4, 13)):
            c.line_to(x, y)
    elif mode == "off":
        c.arc(12, 12, 7.8, -math.pi / 4, 5 * math.pi / 4)
        c.move_to(12, 3.4)
        c.line_to(12, 11.6)
    elif mode == "moon":
        c.move_to(19.8, 14.2)
        c.curve_to(10.5, 17.3, 6.5, 8.6, 13, 4)
        c.curve_to(4.5, 2.4, 1.8, 12.8, 6.5, 17.1)
        c.curve_to(11, 22.6, 18.7, 19.8, 19.8, 14.2)
    elif mode == "ember":
        c.move_to(12, 3.3)
        c.curve_to(18.5, 9.2, 20, 12.3, 18.8, 15.5)
        c.curve_to(17, 22.3, 6, 22.3, 5.2, 15.3)
        c.curve_to(4.8, 12.5, 7.1, 8.8, 9.1, 7.5)
        c.curve_to(9.4, 11.4, 12.2, 9.8, 12, 3.3)
    elif mode == "watercolor":
        c.move_to(12, 3.5)
        c.curve_to(9, 8, 5.4, 11.4, 5.4, 15)
        c.curve_to(5.4, 22.5, 18.6, 22.5, 18.6, 15)
        c.curve_to(18.6, 11.4, 15, 8, 12, 3.5)
        c.move_to(8.7, 15)
        c.curve_to(8.7, 17.6, 10.1, 18, 11.7, 18)
    elif mode == "starlight":
        for x, y, size in ((10, 13, 6), (18.2, 5.7, 2.3)):
            c.move_to(x, y - size)
            for dx, dy in (
                (0.22, -0.22),
                (1, 0),
                (0.22, 0.22),
                (0, 1),
                (-0.22, 0.22),
                (-1, 0),
                (-0.22, -0.22),
                (0, -1),
            ):
                c.line_to(x + dx * size, y + dy * size)
    c.stroke()
    return texture(surface)


ROWS = [
    "Esc F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 Del",
    "` 1 2 3 4 5 6 7 8 9 0 − = ⌫:1.75",
    r"Tab:1.45 Q W E R T Y U I O P [ ] \:1.30",
    "Caps:1.75 A S D F G H J K L ; ' Enter:2.00",
    "Shift:2.15 Z X C V B N M , . / Shift:2.60",
    "Ctrl:1.20 Fn ⊞ Alt _:5.7 Alt Ctrl ← ↑ →",
]
PAD = ["Home End PgUp PgDn", "Num / × −", "7 8 9 +", "4 5 6 ↵", "1 2 3 ↓", "0:2 . ↵"]


class Keyboard(Gtk.Widget):
    W, H = 1040, 344
    SHELL = 52, 39, 936, 266

    def __init__(self, zones):
        super().__init__()
        self.zones = zones
        self.frames = ()
        background, case_surface = self.surface(), self.surface()
        mask_surfaces = [self.surface() for _ in range(zones)]
        base = cairo.Context(background)
        deck = cairo.Context(case_surface)
        masks = [cairo.Context(s) for s in mask_surfaces]
        ambient = cairo.LinearGradient(0, 0, self.W, self.H)
        ambient.add_color_stop_rgb(0, 0.105, 0.111, 0.120)
        ambient.add_color_stop_rgb(0.52, 0.064, 0.070, 0.079)
        ambient.add_color_stop_rgb(1, 0.050, 0.061, 0.071)
        base.set_source(ambient)
        base.paint()
        x, y, w, h = self.SHELL
        for offset in range(18, 0, -1):
            rounded(deck, x - offset, y + 8 - offset, w + offset * 2, h + offset * 2, 20 + offset)
            deck.set_source_rgba(0, 0, 0, 0.029)
            deck.fill()
        rounded(deck, x, y, w, h, 19)
        case = cairo.LinearGradient(0, y, 0, y + h)
        case.add_color_stop_rgb(0, 0.215, 0.198, 0.244)
        case.add_color_stop_rgb(0.07, 0.139, 0.127, 0.158)
        case.add_color_stop_rgb(0.94, 0.103, 0.096, 0.126)
        case.add_color_stop_rgb(1, 0.165, 0.144, 0.203)
        deck.set_source(case)
        deck.fill_preserve()
        deck.set_source_rgba(0.75, 0.70, 0.84, 0.40)
        deck.set_line_width(1.3)
        deck.stroke()
        rounded(deck, x + 7, y + 7, w - 14, h - 15, 13)
        deck.set_source_rgb(0.059, 0.054, 0.075)
        deck.fill()
        for row, (main, pad) in enumerate(zip(ROWS, PAD)):
            self.row(deck, masks, main, 70, 692, row)
            self.row(deck, masks, pad, 775, 195, row)
        self.background = texture(background)
        self.deck = texture(case_surface)
        self.masks = tuple(texture(surface) for surface in mask_surfaces)
        self.glows = tuple(self.glow(i) for i in range(zones))

    def surface(self):
        return cairo.ImageSurface(cairo.FORMAT_ARGB32, self.W, self.H)

    def row(self, deck, masks, layout, x, width, row):
        keys = [k.split(":") for k in layout.split()]
        weights = [float(k[1]) if len(k) > 1 else 1 for k in keys]
        unit = (width - 5 * (len(keys) - 1)) / sum(weights)
        y = 55 + row * 40
        for (name, *_), weight in zip(keys, weights):
            w = unit * weight
            mask = masks[min(self.zones - 1, int((x + w / 2 - 60) / 305))]
            rounded(deck, x, y + 1.8, w, 33, 6)
            deck.set_source_rgb(0.034, 0.032, 0.046)
            deck.fill()
            rounded(deck, x, y, w, 33, 6)
            deck.set_source_rgb(0.121, 0.114, 0.147)
            deck.fill_preserve()
            deck.set_line_width(0.75)
            deck.set_source_rgb(0.235, 0.217, 0.279)
            deck.stroke()

            # Tint the key face very lightly and keep the legends crisp.
            rounded(mask, x + 0.6, y + 0.6, w - 1.2, 31.7, 5.4)
            mask.set_source_rgba(1, 1, 1, 0.09)
            mask.fill()
            mask.set_source_rgba(1, 1, 1, 0.90)
            if name == "_":
                rounded(mask, x + w * 0.425, y + 20, w * 0.15, 1.4, 0.7)
                mask.fill()
            else:
                mask.select_font_face(
                    "DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL
                )
                mask.set_font_size(10 if len(name) > 1 or row == 0 else 13)
                bounds = mask.text_extents(name)
                mask.move_to(
                    x + (w - bounds.width) / 2 - bounds.x_bearing,
                    y + (33 - bounds.height) / 2 - bounds.y_bearing,
                )
                mask.show_text(name)
            x += w + 5

    def glow(self, zone):
        # A low-resolution mask is enough for the soft halo.
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.W // 4, self.H // 4)
        c = cairo.Context(surface)
        c.scale(0.25, 0.25)
        for i in range(3):
            if min(i, self.zones - 1) != zone:
                continue
            c.save()
            c.translate(209 + i * 311, 171)
            c.scale(1.38, 0.68)
            halo = cairo.RadialGradient(0, 0, 50, 0, 0, 256)
            halo.add_color_stop_rgba(0, 1, 1, 1, 0.21)
            halo.add_color_stop_rgba(1, 1, 1, 1, 0)
            c.set_source(halo)
            c.paint()
            c.restore()
        return texture(surface)

    def set_frames(self, frames):
        if self.frames != frames:
            self.frames = frames
            self.queue_draw()

    def do_snapshot(self, snapshot):
        bounds = Graphene.Rect().init(0, 0, self.get_width(), self.get_height())
        snapshot.append_texture(self.background, bounds)
        for mask, (color, level) in zip(self.glows, self.frames):
            if level > 0:
                self.tint(snapshot, bounds, mask, [v / 255 for v in color], level**0.5)
        snapshot.append_texture(self.deck, bounds)
        for mask, (color, level) in zip(self.masks, self.frames):
            self.tint(
                snapshot, bounds, mask, [0.42 + 0.58 * v / 255 * level**0.45 for v in color], 1
            )

    @staticmethod
    def tint(snapshot, bounds, mask, rgb, alpha):
        color = Gdk.RGBA()
        color.red, color.green, color.blue = rgb
        color.alpha = alpha
        snapshot.push_mask(Gsk.MaskMode.ALPHA)
        snapshot.append_texture(mask, bounds)
        snapshot.pop()
        snapshot.append_color(color, bounds)
        snapshot.pop()
