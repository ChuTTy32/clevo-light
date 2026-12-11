"""Lighting profiles, palettes, and hardware-independent effect sampling."""

import colorsys
import math
from dataclasses import dataclass
from functools import lru_cache

FRAME_INTERVAL = 1 / 25
FADE_SECONDS = 0.42
IDLE_SECONDS = 60
IDLE_FADE = 0.85
MODES = {
    "spectrum": ("Спектр", "Плавный круг по всем цветам RGB."),
    "breath": ("Дыхание", "Один цвет медленно гаснет и разгорается."),
    "gradient": ("Градиент", "Три выбранных цвета перетекают друг в друга."),
    "tide": ("Прилив", "Два оттенка чередуются с мягким спадом яркости."),
    "aurora": ("Сияние", "Цвета палитры движутся в разном ритме с лёгкой пульсацией."),
    "ember": ("Угли", "Тёплые оттенки медленно мерцают, как угли в камине."),
    "moon": ("Лунный свет", "Три холодных оттенка проходят через глубокое затемнение."),
    "pulse": ("Цветовой пульс", "Три цвета по очереди разгораются и мягко затихают."),
    "watercolor": ("Акварель", "Три оттенка растворяются друг в друге в пастельных тонах."),
    "starlight": ("Звёздный свет", "На глубоком фоне появляются короткие мягкие проблески."),
    "idle": (
        "Автозатемнение",
        "Через {seconds} секунд простоя свет плавно тускнеет и возвращается при активности.",
    ),
    "solid": ("Постоянный", "Ровный свет выбранного оттенка."),
    "off": ("Выключено", "Подсветка клавиатуры погашена."),
}
PALETTES = {
    "Полярная": ("#4de2c6", "#5999ff", "#ab77ff"),
    "Закат": ("#ff784e", "#eb4da4", "#8658ff"),
    "Лёд": ("#c5efff", "#6285ff", "#a48aff"),
    "Янтарь": ("#ffdeae", "#ffae6d", "#d66447"),
}


@dataclass(frozen=True)
class Profile:
    mode: str = "solid"
    level: int = 45
    period: int = 12
    colors: tuple = PALETTES["Полярная"]
    zones: tuple = ("#716bff", "#38bdf8", "#53e9df")

    @property
    def animated(self):
        return self.level > 0 and self.mode not in ("solid", "off")


@lru_cache(maxsize=64)
def rgb(color):
    return tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def ease(amount):
    t = max(0, min(1, amount))
    return t * t * (3 - 2 * t)


def crossfade(before, after, amount):
    a, low = before
    b, high = after
    t = ease(amount)
    if low == 0:
        a = b
    if high == 0:
        b = a
    return mix(a, b, t), low + (high - low) * t


def frame(profile, elapsed, zone=0, idle_blend=None):
    """Return one color and the brightness fraction for the given zone."""
    mode = profile.mode
    level = profile.level / 100
    t = (elapsed / profile.period) % 1
    wave = (1 - math.cos(math.tau * t)) / 2
    if mode == "off":
        return rgb(profile.zones[zone]), 0
    if mode == "solid":
        return rgb(profile.zones[zone]), level
    if mode == "idle":
        # The preview plays a short demo; the service supplies actual idle state.
        if idle_blend is None:
            demo = elapsed % 6
            idle_blend = ease((demo - 1.4) / IDLE_FADE) * ease((5.5 - demo) / IDLE_FADE)
        return rgb(profile.zones[zone]), level * (1 - 0.86 * idle_blend)
    if mode == "spectrum":
        return tuple(round(v * 255) for v in colorsys.hsv_to_rgb((t + 0.53) % 1, 0.88, 1)), level
    palette = [rgb(c) for c in profile.colors]
    if mode == "breath":
        return palette[0], level * (1 - 0.90 * wave)
    if mode == "tide":
        return mix(palette[0], palette[1], wave), level * (1 - 0.48 * math.sin(math.tau * t) ** 2)
    if mode == "ember":
        warmth = 0.48 + 0.24 * math.sin(math.tau * t) + 0.18 * math.sin(3 * math.tau * t)
        pulse = 0.73 + 0.15 * math.cos(2 * math.tau * t) + 0.10 * math.sin(5 * math.tau * t)
        return mix((255, 54, 7), (255, 193, 81), warmth), level * pulse
    if mode == "pulse":
        # Fade between colors while the output is near the bottom of each pulse.
        phase = t * len(palette)
        i = int(phase)
        step = phase - i
        pulse = math.sin(math.pi * step) ** 2
        before = mix(palette[i - 1], palette[i], 0.5 + 0.5 * ease(step * 4))
        after = mix(palette[i], palette[(i + 1) % 3], 0.5 * ease(step * 4 - 3))
        return (before if step < 0.5 else after), level * (0.07 + 0.93 * pulse)
    if mode == "watercolor":
        palette = [mix(color, (245, 237, 255), 0.50) for color in palette]
        t += 0.055 * math.sin(math.tau * t + 0.8)
        level *= 0.92 + 0.08 * math.cos(math.tau * t)
    if mode == "starlight":
        # Keep the pulses periodic, and leave space between them for steady light.
        spark = max(
            gain * (1 - ease(abs((t - center + 0.5) % 1 - 0.5) / width))
            for center, width, gain in ((0.14, 0.09, 0.69), (0.41, 0.07, 0.42), (0.74, 0.11, 1))
        )
        return mix(palette[0], palette[1], spark), level * (0.14 + 0.66 * spark)
    if mode == "moon":
        palette = [rgb(c) for c in PALETTES["Лёд"]]
        level *= 0.16 + 0.84 * (1 - wave) ** 1.5
    if mode == "aurora":
        t += 0.09 * math.sin(math.tau * t)
        level *= 0.84 + 0.16 * math.cos(2 * math.tau * t)
    phase = (t % 1) * len(palette)
    i = int(phase)
    blend = (1 - math.cos(math.pi * (phase - i))) / 2
    return mix(palette[i], palette[(i + 1) % len(palette)], blend), level
