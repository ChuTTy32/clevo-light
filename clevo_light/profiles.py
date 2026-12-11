"""Load and save profiles, named presets, and user preferences."""

import fcntl
import json
import os
import re
import tempfile
from dataclasses import asdict
from pathlib import Path

from .effects import MODES, PALETTES, Profile

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "clevo-light"
CONFIG = CONFIG_DIR / "profile.json"
LIBRARY = CONFIG_DIR / "presets.json"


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
