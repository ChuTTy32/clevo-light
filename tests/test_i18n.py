import ast
import string
import unittest
from pathlib import Path

from clevo_light.effects import MODES, PALETTES
from clevo_light.i18n import LANGUAGES, catalog, translate


class TranslationTest(unittest.TestCase):
    def test_all_messages_have_six_translations_and_preserve_placeholders(self):
        formatter = string.Formatter()
        for source, translations in catalog().items():
            with self.subTest(message=source):
                self.assertEqual(set(translations), LANGUAGES.keys() - {"ru"})
                expected = {key for _, key, _, _ in formatter.parse(source) if key is not None}
                for message in translations.values():
                    self.assertTrue(message.strip())
                    self.assertEqual(
                        {key for _, key, _, _ in formatter.parse(message) if key is not None},
                        expected,
                    )

    def test_interface_messages_have_catalog_entries(self):
        studio = Path(__file__).resolve().parents[1] / "clevo_light" / "ui" / "studio.py"
        direct_messages = {
            node.args[0].value
            for node in ast.walk(ast.parse(studio.read_text()))
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "tr"
            and node.args
            and isinstance(node.args[0], ast.Constant)
        }
        messages = (
            direct_messages | set(PALETTES) | {text for mode in MODES.values() for text in mode}
        )
        self.assertFalse(messages - catalog().keys())

    def test_dynamic_strings_keep_values_and_unknown_messages_fall_back(self):
        self.assertEqual(translate("zh", "Зон: {count}", count=3), "3 个区域")
        self.assertEqual(translate("en", "Пользовательский пресет"), "Пользовательский пресет")
