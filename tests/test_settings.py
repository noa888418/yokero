from pathlib import Path
import re
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

import game_settings


class SettingsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.external = Path(directory.name) / "settings.toml"

    def load_as_exe(self):
        exe = self.external.with_name("yokero.exe")
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", str(exe)):
            return runpy.run_path(game_settings.__file__)

    def write_settings(self, **changes):
        text = game_settings.SETTINGS_PATH.read_text(encoding="utf-8-sig")
        for key, value in changes.items():
            text, count = re.subn(rf"^{key}\s*=.*", f"{key} = {value}", text, flags=re.MULTILINE)
            self.assertEqual(count, 1, key)
        self.external.write_text(text, encoding="utf-8-sig")

    def test_exe_uses_bundled_settings_without_external_file(self):
        settings = self.load_as_exe()
        self.assertEqual(settings["SETTINGS_PATH"], game_settings.SETTINGS_PATH)

    def test_exe_prefers_external_settings_and_converts_units(self):
        self.write_settings(FPS=30, HARD_MODE_LEVEL=3, HARD_MODE_SCORE_MULTIPLIER=7,
                            SPEED_UP_SECONDS=10, OPENING_SPAWN_SECONDS=2.5,
                            RESULT_DURATION_MS=3500, PURPLE="[120, 50, 190]")
        settings = self.load_as_exe()
        self.assertEqual(settings["SETTINGS_PATH"], self.external)
        self.assertEqual(settings["HARD_MODE_LEVEL"], 3)
        self.assertEqual(settings["HARD_MODE_SCORE_MULTIPLIER"], 7)
        self.assertIn("7倍", "".join(settings["INSTRUCTIONS_TEXT"]))
        self.assertEqual(settings["SPEED_UP_INTERVAL"], 300)
        self.assertEqual(settings["OPENING_SPAWN_INTERVAL"], 75)
        self.assertEqual(settings["RESULT_DURATION_MS"], 3500)
        self.assertEqual(settings["PURPLE"], (120, 50, 190))

    def test_invalid_setting_reports_key_instead_of_using_bundled_value(self):
        for key, invalid in [
            ("FPS", 0), ("HARD_MODE_SCORE_MULTIPLIER", '"x4"'), ("ITEM_SPEED", "nan"),
            ("PURPLE", "[0, 0, 256]"), ("ITEM_SPAWN_CHANCE", 1.1), ("BGM_VOLUME", "true"),
        ]:
            with self.subTest(key=key):
                self.write_settings(**{key: invalid})
                with self.assertRaisesRegex(ValueError, key):
                    self.load_as_exe()

    def test_missing_setting_reports_name(self):
        self.external.write_text("[game]\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SCREEN_WIDTH"):
            self.load_as_exe()
