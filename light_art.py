"""Artwork for the effect library and the illuminated keyboard preview."""

import math

import cairo
from gi.repository import Gdk, GLib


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


def effect_icon(mode):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 24, 24)
    c = cairo.Context(surface)
    c.set_source_rgba(0.94, 0.93, 0.97, 0.94)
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
    "Esc F1 F2 F3 F4 F5 F6 F7 F8 F9 F10 F11 F12 Ins Del",
    "` 1 2 3 4 5 6 7 8 9 0 − = ⌫:1.9",
    "Tab:1.55 Q W E R T Y U I O P [ ] \\:1.35",
    "Caps:1.85 A S D F G H J K L ; ' Enter:2.05",
    "Shift:2.4 Z X C V B N M , . / Shift:2.5",
    "Ctrl:1.3 Fn:1.1 ❖:1.1 Alt:1.1 _:5.7 Alt Ctrl ← ↑ →",
]
PAD = ["Home End PgUp PgDn", "Num / * −", "7 8 9 +", "4 5 6 ↵", "1 2 3 ↓", "0:2 . ↵"]


class Keyboard:
    W, H = 1040, 330

    def __init__(self):
        self.base = self.surface()
        self.masks = [self.surface() for _ in range(3)]
        base = cairo.Context(self.base)
        masks = [cairo.Context(s) for s in self.masks]
        gradient = cairo.LinearGradient(0, 0, self.W, self.H)
        gradient.add_color_stop_rgb(0, 0.031, 0.031, 0.049)
        gradient.add_color_stop_rgb(0.47, 0.070, 0.045, 0.105)
        gradient.add_color_stop_rgb(1, 0.011, 0.026, 0.037)
        base.set_source(gradient)
        base.paint()
        for x, y, radius, color in (
            (324, 76, 550, (0.43, 0.14, 0.63)),
            (886, 292, 420, (0.07, 0.36, 0.44)),
        ):
            aura = cairo.RadialGradient(x, y, 0, x, y, radius)
            aura.add_color_stop_rgba(0, *color, 0.25)
            aura.add_color_stop_rgba(1, *color, 0)
            base.set_source(aura)
            base.paint()
        for i in range(90):
            t = i / 90
            base.set_line_width(2)
            base.set_source_rgba(
                0.46 - 0.35 * t,
                0.19 + 0.52 * t,
                0.62 + 0.24 * t,
                0.115 * math.sin(math.pi * t) ** 2,
            )
            base.move_to(-110 + 440 * t, self.H + 40)
            base.curve_to(
                165 + 600 * t,
                82 - 52 * t,
                638 + 320 * t,
                337 - 300 * t,
                self.W + 80,
                -145 + 270 * t,
            )
            base.stroke()
        for ctx in [base] + masks:
            ctx.transform(cairo.Matrix(1, -0.032, -0.13, 0.86, 74, 74))
        rounded(base, 6, 9, 928, 242, 14)
        base.set_source_rgba(0, 0, 0, 0.40)
        base.fill()
        rounded(base, 0, 0, 928, 242, 14)
        base.set_source_rgb(0.091, 0.083, 0.116)
        base.fill_preserve()
        base.set_source_rgb(0.30, 0.27, 0.38)
        base.set_line_width(1.5)
        base.stroke()
        rounded(base, 8, 7, 912, 226, 10)
        base.set_source_rgb(0.040, 0.038, 0.054)
        base.fill()
        for row, (main, pad) in enumerate(zip(ROWS, PAD)):
            self.row(base, masks, main, 18, 691, row)
            self.row(base, masks, pad, 729, 181, row)

    def surface(self):
        return cairo.ImageSurface(cairo.FORMAT_ARGB32, self.W, self.H)

    def row(self, base, masks, layout, x, width, row):
        keys = [k.split(":") for k in layout.split()]
        weights = [float(k[1]) if len(k) > 1 else 1 for k in keys]
        unit = (width - 4 * (len(keys) - 1)) / sum(weights)
        y = 16 + row * 35.7
        for parts, weight in zip(keys, weights):
            w = unit * weight
            mask = masks[min(2, int((x + w / 2) / 310))]
            rounded(base, x, y, w, 30, 4.2)
            base.set_source_rgb(0.085, 0.083, 0.102)
            base.fill_preserve()
            base.set_line_width(1.15)
            base.set_source_rgb(0.25, 0.237, 0.306)
            base.stroke()
            rounded(mask, x, y + 0.5, w, 29.8, 4.2)
            mask.set_source_rgba(1, 1, 1, 0.48)
            mask.set_line_width(1.6)
            mask.stroke()
            name = parts[0]
            if name == "_":
                mask.rectangle(x + w * 0.32, y + 21, w * 0.36, 1.7)
                mask.fill()
            else:
                mask.select_font_face(
                    "DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD
                )
                mask.set_font_size(10.6 if len(name) > 2 else 13)
                bounds = mask.text_extents(name)
                mask.move_to(x + (w - bounds.width) / 2 - bounds.x_bearing, y + 19.2)
                mask.set_source_rgba(1, 1, 1, 0.98)
                mask.show_text(name)
            x += w + 4

    def render(self, frames):
        surf = self.surface()
        c = cairo.Context(surf)
        c.set_source_surface(self.base, 0, 0)
        c.paint()
        for i, mask in enumerate(self.masks):
            color, level = frames[i]
            intensity = level**0.5
            channels = [v / 255 for v in color]
            glow = cairo.RadialGradient(195 + i * 308, 173, 0, 195 + i * 308, 173, 255)
            glow.add_color_stop_rgba(0, *channels, 0.18 * intensity)
            glow.add_color_stop_rgba(1, *channels, 0)
            c.set_source(glow)
            c.paint()
            c.set_source_rgb(*[0.19 + 0.81 * v * intensity for v in channels])
            c.mask_surface(mask, 0, 0)
        return texture(surf)
