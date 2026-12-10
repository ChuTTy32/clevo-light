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
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "clevo-light"
CONFIG = CONFIG_DIR / "profile.json"
UNIT = "clevo-light-effect.service"
LED_NAME = re.compile(r"(?:rgb|white):kbd_backlight(?:_[1-9][0-9]*)?")
MODES = {
    "spectrum": ("Спектр", "Плавный круг по всем цветам RGB."),
    "breath": ("Дыхание", "Один цвет медленно гаснет и разгорается."),
    "gradient": ("Градиент", "Три выбранных цвета перетекают друг в друга."),
    "tide": ("Прилив", "Два оттенка чередуются с мягким спадом яркости."),
    "solid": ("Постоянный", "Ровный свет выбранного оттенка."),
    "off": ("Выключено", "Подсветка клавиатуры погашена."),
}
PALETTES = {
    "Полярная": ("#4de2c6", "#5999ff", "#ab77ff"),
    "Закат": ("#ff784e", "#eb4da4", "#8658ff"),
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
    mode, level, period = raw.get("mode", "solid"), raw["level"], raw.get("period", 12)
    if mode not in MODES or type(level) is not int or not 0 <= level <= 100:
        raise ValueError("Некорректный профиль")
    if type(period) is not int or not 3 <= period <= 40:
        raise ValueError("Некорректная длительность цикла")
    colors = triplet(raw["colors"])
    return Profile(mode, level, period, colors, triplet(raw.get("zones", colors)))


def store(data, destination=CONFIG):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CONFIG_DIR, delete=False) as out:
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
    return {name: decode(raw) for name, raw in json.loads(LIBRARY.read_text()).items()}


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


def rgb(color):
    return tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def frame(profile, elapsed, zone=0):
    """Return one color and the brightness fraction for the given zone."""
    mode = profile.mode
    level = profile.level / 100
    t = (elapsed / profile.period) % 1
    wave = (1 - math.cos(math.tau * t)) / 2
    if mode == "off":
        return rgb(profile.zones[zone]), 0
    if mode == "solid":
        return rgb(profile.zones[zone]), level
    if mode == "spectrum":
        return tuple(round(v * 255) for v in colorsys.hsv_to_rgb((t + 0.53) % 1, 0.88, 1)), level
    palette = [rgb(c) for c in profile.colors]
    if mode == "breath":
        return palette[0], level * (1 - 0.90 * wave)
    if mode == "tide":
        return mix(palette[0], palette[1], wave), level * (1 - 0.48 * math.sin(math.tau * t) ** 2)
    phase = t * len(palette)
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

    def show(self, profile, elapsed):
        for index, (led, limit, channels) in enumerate(self.targets):
            color, level = frame(profile, elapsed, min(index, 2))
            if channels and level > 0:
                self.write(
                    led / "multi_intensity",
                    " ".join(str(round(color[c] * limit / 255)) for c in channels),
                )
            self.write(led / "brightness", str(round(level * limit)))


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
        lights.show(profile, 0)


def commit(profile):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with (CONFIG_DIR / ".apply.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = load()
        original = CONFIG.read_bytes() if CONFIG.exists() else None
        store((json.dumps(asdict(profile)) + "\n").encode())
        try:
            activate(profile)
        except Exception:
            if original is None:
                CONFIG.unlink(missing_ok=True)
            else:
                store(original)
            activate(previous)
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


def animate():
    profile = load()
    lights = Lights(devices())
    lights.show(profile, 0)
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
            lights.show(profile, now - start)
        time.sleep(1 if closed else 0.125)
