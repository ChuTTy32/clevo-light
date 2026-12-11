"""Translations for the application. Lighting profiles use stable mode IDs."""

import json
from functools import lru_cache
from pathlib import Path

LANGUAGES = {
    "ru": "Русский",
    "en": "English",
    "es": "Español",
    "fr": "Français",
    "de": "Deutsch",
    "pt": "Português",
    "zh": "简体中文",
}


@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name("translations.json").read_text(encoding="utf-8"))


def translate(language, message, **values):
    localized = catalog().get(message, {}).get(language, message) if language != "ru" else message
    return localized.format(**values) if values else localized
