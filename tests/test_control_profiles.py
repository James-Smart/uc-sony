"""Tests for advanced and basic remote control profiles."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from driver import show_device_confirmation
from remote_entity import (
    CONTROL_PROFILE_ADVANCED,
    CONTROL_PROFILE_BASIC,
    create_button_mappings,
    create_simple_commands,
    create_ui_pages,
    normalize_control_profile,
)

SOURCES = [
    {"source": "extInput:tv", "title": "TV"},
    {"source": "extInput:hdmi?port=1", "title": "HDMI 1"},
    {"source": "extInput:game", "title": "Game"},
]


class FakeSettingsCache:
    """Expose representative advanced capabilities to entity builders."""

    sound_settings = {"soundField": {}}
    zones = [1, 2]

    @staticmethod
    def get_available_sound_field_values():
        return [("movie", "Movie")]

    @staticmethod
    def get_available_boolean_settings():
        return [("nightMode", "Night", ["on", "off"])]

    @staticmethod
    def get_available_speaker_controls():
        return [("frontLevel", "Front", -10, 10, 1)]


class ControlProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.settings_cache = FakeSettingsCache()

    def test_basic_commands_keep_essentials_and_inputs_only(self) -> None:
        commands = create_simple_commands(SOURCES, self.settings_cache, CONTROL_PROFILE_BASIC)

        self.assertEqual(
            commands[:8],
            [
                "POWER_ON",
                "POWER_OFF",
                "POWER_TOGGLE",
                "VOLUME_UP",
                "VOLUME_DOWN",
                "MUTE_ON",
                "MUTE_OFF",
                "MUTE_TOGGLE",
            ],
        )
        self.assertIn("INPUT_TV", commands)
        self.assertIn("INPUT_HDMI1", commands)
        self.assertIn("INPUT_GAME", commands)
        self.assertFalse(any(command.startswith(("SOUND_", "SPEAKER_", "ZONE")) for command in commands))
        self.assertNotIn("REFRESH_SETTINGS", commands)

    def test_basic_profile_reserves_non_audio_physical_buttons(self) -> None:
        mappings = create_button_mappings(SOURCES, CONTROL_PROFILE_BASIC)

        self.assertEqual(
            [mapping.button for mapping in mappings],
            ["POWER", "VOLUME_UP", "VOLUME_DOWN", "MUTE"],
        )

    def test_basic_profile_has_controls_and_inputs_pages_only(self) -> None:
        pages = create_ui_pages(SOURCES, "Sony Audio", self.settings_cache, CONTROL_PROFILE_BASIC)

        self.assertEqual([page.page_id for page in pages], ["main", "inputs"])

    def test_advanced_remains_the_default_profile(self) -> None:
        default_commands = create_simple_commands(SOURCES, self.settings_cache)
        advanced_commands = create_simple_commands(SOURCES, self.settings_cache, CONTROL_PROFILE_ADVANCED)
        pages = create_ui_pages(SOURCES, "Sony Audio", self.settings_cache)

        self.assertEqual(default_commands, advanced_commands)
        self.assertIn("SOUND_FIELD_MOVIE", default_commands)
        self.assertIn("SPEAKER_FRONT_UP", default_commands)
        self.assertIn("ZONE2_VOLUME_UP", default_commands)
        self.assertIn("REFRESH_SETTINGS", default_commands)
        self.assertEqual(
            [page.page_id for page in pages],
            ["main", "inputs", "sound", "speakers", "zones", "system"],
        )

    def test_unknown_or_missing_profile_falls_back_to_advanced(self) -> None:
        self.assertEqual(normalize_control_profile(None), CONTROL_PROFILE_ADVANCED)
        self.assertEqual(normalize_control_profile("unknown"), CONTROL_PROFILE_ADVANCED)


class SetupProfileTests(unittest.IsolatedAsyncioTestCase):
    async def test_confirmation_defaults_to_advanced_and_offers_basic(self) -> None:
        action = await show_device_confirmation({"ip": "192.0.2.20", "model": "Sony Audio", "version": "1.0"})
        profile_setting = next(setting for setting in action.settings if setting["id"] == "control_profile")
        dropdown = profile_setting["field"]["dropdown"]

        self.assertEqual(dropdown["value"], CONTROL_PROFILE_ADVANCED)
        self.assertEqual(
            [item["id"] for item in dropdown["items"]],
            [CONTROL_PROFILE_ADVANCED, CONTROL_PROFILE_BASIC],
        )


if __name__ == "__main__":
    unittest.main()
