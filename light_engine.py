"""Saved lighting profiles, effect sampling and scoped Linux LED control."""

import colorsys
import fcntl
import json
import math
import os
import re
import socket
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "clevo-light"
CONFIG = CONFIG_DIR / "profile.json"
UNIT = "clevo-light-effect.service"
FRAME_INTERVAL = 1 / 25
FADE_SECONDS = 0.42
IDLE_SECONDS = 60
IDLE_FADE = 0.85
LED_NAME = re.compile(r"(?:rgb|white):kbd_backlight(?:_[1-9][0-9]*)?")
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
        f"Через {IDLE_SECONDS} секунд простоя свет плавно тускнеет и возвращается при активности.",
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


def triplet(raw):
    if (
        not isinstance(raw, (list, tuple))
        or len(raw) != 3
        or not all(isinstance(c, str) and re.fullmatch(r"#[a-fA-F0-9]{6}", c) for c in raw)
    ):
        raise ValueError("Некорректная палитра")
    return tuple(c.lower() for c in raw)


def load():
    if not CONFIG.exists():
        return Profile()
    try:
        return decode(json.loads(CONFIG.read_text()))
    except (TypeError, ValueError, KeyError, AttributeError):
        return Profile()


def decode(raw):
    if not isinstance(raw, dict):
        raise TypeError("Некорректный профиль")
    mode, level, period = raw.get("mode", "solid"), raw.get("level"), raw.get("period", 12)
    if (
        not isinstance(mode, str)
        or mode not in MODES
        or type(level) is not int
        or not 0 <= level <= 100
    ):
        raise ValueError("Некорректный профиль")
    if type(period) is not int or not 3 <= period <= 40:
        raise ValueError("Некорректная длительность цикла")
    colors = triplet(raw.get("colors"))
    if mode == "solid" and "mode" not in raw:
        return Profile(mode, level, period, PALETTES["Полярная"], colors)
    return Profile(mode, level, period, colors, triplet(raw.get("zones", colors)))


def store(data, destination=None):
    if destination is None:
        destination = CONFIG
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as out:
        temp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.replace(temp, destination)
        finally:
            temp.unlink(missing_ok=True)


LIBRARY = CONFIG_DIR / "presets.json"


def presets():
    if not LIBRARY.exists():
        return {}
    try:
        raw = json.loads(LIBRARY.read_text())
        if not isinstance(raw, dict):
            raise TypeError("Документ должен содержать объект JSON")
        return {name: decode(profile) for name, profile in raw.items()}
    except (TypeError, ValueError) as error:
        raise ValueError(f"Файл пресетов повреждён · {LIBRARY.name}") from error


def edit_preset(name, profile):
    name = name.strip()
    if not name or len(name) > 40:
        raise ValueError("Введи название длиной до 40 символов.")
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with (CONFIG_DIR / ".presets.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        entries = presets()
        if profile is None:
            entries.pop(name, None)
        else:
            entries[name] = profile
        data = {n: asdict(p) for n, p in entries.items()}
        store((json.dumps(data, ensure_ascii=False) + "\n").encode(), LIBRARY)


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


def devices(base=Path("/sys/class/leds")):
    return sorted(
        (
            p
            for p in base.glob("*")
            if LED_NAME.fullmatch(p.name)
            and any(s.startswith("tuxedo_keyboard") for s in p.resolve().parts)
            and (p / "max_brightness").is_file()
        ),
        key=lambda p: int(p.name.split("_")[-1]) if p.name.split("_")[-1].isdigit() else 0,
    )


class Lights:
    def __init__(self, leds):
        if not leds:
            raise OSError("Драйвер ещё не предоставил устройство подсветки.")
        self.targets = []
        self.last = {}
        for path in leds:
            limit = int((path / "max_brightness").read_text())
            order = (
                (path / "multi_index").read_text().split()
                if (path / "multi_intensity").exists()
                else []
            )
            if order and sorted(order) != ["blue", "green", "red"]:
                raise ValueError("Драйвер вернул неизвестные каналы RGB.")
            for attr in ["brightness", "multi_intensity"] if order else ["brightness"]:
                if not os.access(path / attr, os.W_OK):
                    raise PermissionError("Нет доступа к подсветке клавиатуры.")
            self.targets.append((path, limit, [["red", "green", "blue"].index(c) for c in order]))

    def write(self, path, value):
        if self.last.get(path) != value:
            path.write_text(value + "\n")
            self.last[path] = value

    def current(self):
        for led, limit, channels in self.targets:
            level = int((led / "brightness").read_text()) / limit
            color = [255, 255, 255]
            if channels:
                values = (led / "multi_intensity").read_text().split()
                for channel, value in zip(channels, values, strict=True):
                    color[channel] = round(int(value) * 255 / limit)
            yield tuple(color), level

    def show(self, profile, elapsed, before=(), amount=1, rgb_ceiling=0, idle_blend=None):
        for index, (led, limit, channels) in enumerate(self.targets):
            color, level = frame(profile, elapsed, min(index, 2), idle_blend)
            if amount < 1:
                color, level = crossfade(before[index], (color, level), amount)
            if channels and rgb_ceiling:
                # Keep the firmware's global brightness fixed during an RGB effect.
                # A single userspace write then carries both hue and dimming.
                brightness = max(1, round(rgb_ceiling * limit))
                scale = min(1, level * limit / brightness)
                intensity = " ".join(str(round(color[c] * scale * limit / 255)) for c in channels)
                self.write(led / "multi_intensity", intensity)
                self.write(led / "brightness", str(brightness))
                continue
            brightness = round(level * limit)
            if channels and brightness:
                intensity = " ".join(str(round(color[c] * limit / 255)) for c in channels)
                self.write(led / "multi_intensity", intensity)
            self.write(led / "brightness", str(brightness))

    def fade_static(self, profile):
        before = tuple(self.current())
        start = time.monotonic()
        while (elapsed := time.monotonic() - start) < FADE_SECONDS:
            self.show(profile, 0, before, elapsed / FADE_SECONDS)
            time.sleep(FRAME_INTERVAL)
        self.show(profile, 0)


def run_unit(action):
    subprocess.run(
        ["systemctl", "--user", action, UNIT],
        check=True,
        timeout=16,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )


def activate(profile):
    if profile.animated:
        run_unit("restart")
    else:
        lights = Lights(devices())
        run_unit("stop")
        lights.fade_static(profile)


def commit(profile):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with (CONFIG_DIR / ".apply.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = load()
        original = CONFIG.read_bytes() if CONFIG.exists() else None
        store((json.dumps(asdict(profile)) + "\n").encode())
        try:
            activate(profile)
        except (OSError, ValueError, subprocess.SubprocessError) as failure:
            if original is None:
                CONFIG.unlink(missing_ok=True)
            else:
                store(original)
            try:
                activate(previous)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                # The profile is already restored on disk. Keep the original error as context.
                raise OSError(
                    f"{failure}. Не удалось восстановить подсветку · {error}"
                ) from failure
            raise


def restore():
    if CONFIG.is_file():
        for attempt in range(20):
            try:
                Lights(devices())
                break
            except OSError:
                if attempt == 19:
                    raise
                time.sleep(0.5)
        with (CONFIG_DIR / ".apply.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            activate(load())


class IdleFade:
    """Track only the compositor's elapsed time since the last activity."""

    def __init__(self):
        from gi.repository import Gio, GLib

        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.Gio, self.GLib = Gio, GLib
        self.last = self.start = 0
        self.source = self.target = 0

    def blend(self, now):
        value = self.source + (self.target - self.source) * ease((now - self.start) / IDLE_FADE)
        if now - self.last < 0.30:
            return value
        self.last = now
        try:
            (idle_ms,) = self.bus.call_sync(
                "org.gnome.Mutter.IdleMonitor",
                "/org/gnome/Mutter/IdleMonitor/Core",
                "org.gnome.Mutter.IdleMonitor",
                "GetIdletime",
                None,
                None,
                self.Gio.DBusCallFlags.NO_AUTO_START,
                130,
                None,
            ).unpack()
        except self.GLib.Error:
            idle_ms = 0
        target = int(idle_ms >= IDLE_SECONDS * 1000)
        if target != self.target:
            self.source, self.target, self.start = value, target, now
        return value


def animate():
    profile = load()
    lights = Lights(devices())
    before = tuple(lights.current())
    # Preserve the outgoing light level on a switch from a brighter profile.
    rgb_ceiling = (
        max(profile.level / 100, *(level for _, level in before)) if profile.animated else 0
    )
    idle = IdleFade() if profile.mode == "idle" and profile.animated else None
    lights.show(profile, 0, before, 0, rgb_ceiling, 0 if idle else None)
    address = os.environ.get("NOTIFY_SOCKET")
    if address:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.sendto(b"READY=1", ("\0" + address[1:]) if address.startswith("@") else address)
    start = time.monotonic()
    lid = next(Path("/proc/acpi/button/lid").glob("*/state"), None)
    next_check = start
    closed = False
    while profile.animated:
        now = time.monotonic()
        if lid and now >= next_check:
            try:
                was_closed = closed
                closed = lid.read_text().strip().endswith("closed")
                if was_closed and not closed:
                    lights.last.clear()
            except OSError:
                lid, closed = None, False
            next_check = now + 1
        if not closed:
            elapsed = now - start
            blend = idle.blend(now) if idle else None
            lights.show(profile, elapsed, before, elapsed / FADE_SECONDS, rgb_ceiling, blend)
        interval = FRAME_INTERVAL
        if closed:
            interval = 1
        elif idle and now - idle.start >= IDLE_FADE and now - start >= FADE_SECONDS:
            interval = 0.31
        time.sleep(max(0.005, interval - (time.monotonic() - now)))
