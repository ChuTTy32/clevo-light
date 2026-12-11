"""Artwork for the effect library and the illuminated keyboard preview."""

import colorsys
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


def artwork(mode, w=126, h=78):
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surface)
    c.scale(w / 126, h / 78)
    c.set_source_rgb(0.075, 0.085, 0.10)
    c.paint()
    c.set_line_width(1.7)
    if mode == "spectrum":
        for i in range(90):
            t = i / 90
            c.set_source_rgb(*colorsys.hsv_to_rgb(0.80 - 0.78 * t, 0.70, 0.98))
            c.move_to(-34 + i * 2.15, 86)
            c.curve_to(-58 + i * 2.15, 46, 61 + i * 1.35, 28, 12 + i * 1.47, -9)
            c.stroke()
    elif mode == "breath":
        c.translate(69, 38)
        c.scale(1.53, 0.89)
        for i in range(19):
            v = (math.cos(i * 0.48) + 1) / 2
            c.set_source_rgb(0.24 + 0.73 * v, 0.11 + 0.25 * v, 0.32 + 0.51 * v)
            c.arc(0, 0, 3 + i * 3.6, 0, math.tau)
            c.stroke()
    elif mode in ("tide", "gradient", "aurora", "ember", "moon"):
        hue_start, hue_span = {
            "tide": (0.48, 0.16),
            "gradient": (0.77, 0.35),
            "aurora": (0.37, 0.39),
            "ember": (0.01, 0.12),
            "moon": (0.56, 0.12),
        }[mode]
        for i in range(52):
            t = i / 51
            c.set_source_rgb(
                *colorsys.hsv_to_rgb(
                    (hue_start + hue_span * t) % 1,
                    0.72,
                    0.35 + 0.65 * math.sin(math.pi * t),
                )
            )
            y = i * 1.9
            c.move_to(-3, y - 7)
            c.curve_to(
                30, y + 22, 68, y - 55 if mode in ("tide", "aurora", "moon") else y + 36, 130, y - 8
            )
            c.stroke()
    elif mode == "pulse":
        for i, hue in enumerate((0.92, 0.68, 0.47)):
            c.set_source_rgb(*colorsys.hsv_to_rgb(hue, 0.59, 0.97))
            c.move_to(i * 42, 59)
            c.curve_to(i * 42 + 14, 59, i * 42 + 9, 20, i * 42 + 21, 20)
            c.curve_to(i * 42 + 33, 20, i * 42 + 28, 59, (i + 1) * 42, 59)
            c.stroke()
    elif mode == "watercolor":
        for x, y, channels in (
            (29, 22, (0.98, 0.42, 0.62)),
            (99, 22, (0.44, 0.53, 0.98)),
            (62, 70, (0.35, 0.9, 0.88)),
        ):
            wash = cairo.RadialGradient(x, y, 0, x, y, 69)
            wash.add_color_stop_rgba(0, *channels, 0.98)
            wash.add_color_stop_rgba(1, *channels, 0)
            c.set_source(wash)
            c.paint()
    elif mode == "starlight":
        for x, y, r in ((24, 25, 2), (45, 54, 3.5), (68, 32, 6), (97, 51, 2.5), (109, 16, 2)):
            glow = cairo.RadialGradient(x, y, 0, x, y, 4 * r)
            glow.add_color_stop_rgba(0, 0.66, 0.64, 0.98, 0.72)
            glow.add_color_stop_rgba(1, 0.32, 0.36, 1, 0)
            c.set_source(glow)
            c.paint()
            c.set_source_rgb(0.81, 0.80, 1)
            c.arc(x, y, r * 0.34, 0, math.tau)
            c.fill()
    elif mode == "idle":
        for i in range(13):
            alpha = 1 - i / 13
            c.set_source_rgba(0.74, 0.80, 1, alpha)
            rounded(c, 9 + i * 8.5, 39 - 20 * alpha, 4, 40 * alpha, 1.8)
            c.fill()
    elif mode == "solid":
        c.set_source_rgb(0.63, 0.35, 0.15)
        c.paint()
        for i in range(26):
            t = i / 25
            c.set_source_rgb(0.97 - 0.31 * t, 0.84 - 0.45 * t, 0.64 - 0.45 * t)
            c.move_to(-15 + i * 7, 0)
            c.line_to(-72 + i * 7, 78)
            c.set_line_width(8)
            c.stroke()
    else:
        for x in range(4, 126, 8):
            for y in range(3, 78, 8):
                c.set_source_rgb(0.27, 0.29, 0.31)
                c.arc(x, y, 1, 0, math.tau)
                c.fill()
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
        gradient.add_color_stop_rgb(0, 0.094, 0.105, 0.122)
        gradient.add_color_stop_rgb(1, 0.052, 0.059, 0.073)
        base.set_source(gradient)
        base.paint()
        for y in range(14, self.H, 16):
            for x in range(12, self.W, 16):
                base.set_source_rgba(0.75, 0.80, 0.85, 0.115)
                base.rectangle(x, y, 1.3, 1.3)
                base.fill()
        for ctx in [base] + masks:
            ctx.transform(cairo.Matrix(1, -0.032, -0.13, 0.86, 74, 74))
        rounded(base, 6, 9, 928, 242, 14)
        base.set_source_rgba(0, 0, 0, 0.40)
        base.fill()
        rounded(base, 0, 0, 928, 242, 14)
        base.set_source_rgb(0.17, 0.18, 0.20)
        base.fill_preserve()
        base.set_source_rgb(0.36, 0.38, 0.40)
        base.set_line_width(1.5)
        base.stroke()
        rounded(base, 8, 7, 912, 226, 10)
        base.set_source_rgb(0.075, 0.081, 0.093)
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
            base.set_source_rgb(0.125, 0.134, 0.15)
            base.fill_preserve()
            base.set_line_width(1.15)
            base.set_source_rgb(0.285, 0.30, 0.32)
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
