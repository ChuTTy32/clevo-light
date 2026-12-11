"""Drive Linux keyboard LEDs and manage the animation service."""

import fcntl
import json
import os
import re
import socket
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

from . import profiles
from .effects import (
    FADE_SECONDS,
    FRAME_INTERVAL,
    IDLE_FADE,
    IDLE_SECONDS,
    crossfade,
    ease,
    frame,
)

UNIT = "clevo-light-effect.service"
LED_NAME = re.compile(r"(?:rgb|white):kbd_backlight(?:_[1-9][0-9]*)?")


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
    profiles.CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with (profiles.CONFIG_DIR / ".apply.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        previous = profiles.load()
        original = profiles.CONFIG.read_bytes() if profiles.CONFIG.exists() else None
        profiles.store((json.dumps(asdict(profile)) + "\n").encode())
        try:
            activate(profile)
        except (OSError, ValueError, subprocess.SubprocessError) as failure:
            if original is None:
                profiles.CONFIG.unlink(missing_ok=True)
            else:
                profiles.store(original)
            try:
                activate(previous)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                # The profile is already restored on disk. Keep the original error as context.
                raise OSError(
                    f"{failure}. Не удалось восстановить подсветку · {error}"
                ) from failure
            raise


def restore():
    if profiles.CONFIG.is_file():
        for attempt in range(20):
            try:
                Lights(devices())
                break
            except OSError:
                if attempt == 19:
                    raise
                time.sleep(0.5)
        with (profiles.CONFIG_DIR / ".apply.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            activate(profiles.load())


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
    profile = profiles.load()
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
