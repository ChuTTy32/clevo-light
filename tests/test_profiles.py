import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from clevo_light import engine, profiles
from clevo_light.effects import PALETTES, Profile


class ProfileFilesTest(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.config = directory / "profile.json"
        self.library = directory / "presets.json"
        self.enterContext(
            patch.multiple(profiles, CONFIG_DIR=directory, CONFIG=self.config, LIBRARY=self.library)
        )

    def test_legacy_static_color_stays_on_its_zones(self):
        colors = ["#ffaabb", "#ffaabb", "#ffaabb"]
        profile = profiles.decode({"level": 35, "colors": colors})
        self.assertEqual(profile.zones, tuple(colors))
        self.assertEqual(profile.colors, PALETTES["Полярная"])

    def test_repeated_custom_colors_survive_round_trip(self):
        colors = ["#ffaabb", "#ffaabb", "#7799ff"]
        profile = profiles.decode({"mode": "watercolor", "level": 60, "colors": colors})
        profiles.edit_preset("Пастель", profile)
        self.assertEqual(profiles.presets()["Пастель"].colors, tuple(colors))

    def test_invalid_preset_library_is_reported_without_rewriting(self):
        for raw in ([], {"A": None}, {"A": {"mode": [], "level": 15}}, {"A": {}}):
            with self.subTest(raw=raw):
                text = json.dumps(raw)
                self.library.write_text(text)
                with self.assertRaisesRegex(ValueError, "Файл пресетов повреждён"):
                    profiles.edit_preset("Новый", Profile())
                self.assertEqual(self.library.read_text(), text)

    def test_profile_file_is_restored_even_when_hardware_recovery_fails(self):
        legacy = b'{"level": 35, "colors": ["#ffaabb", "#ffaabb", "#ffaabb"]}'
        self.config.write_bytes(legacy)
        with (
            patch.object(engine, "activate", side_effect=[OSError("new"), OSError("old")]),
            self.assertRaisesRegex(OSError, "new.*old"),
        ):
            engine.commit(replace(Profile(), level=60))
        self.assertEqual(self.config.read_bytes(), legacy)
