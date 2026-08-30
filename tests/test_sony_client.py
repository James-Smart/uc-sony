"""Regression tests for Sony device API compatibility."""

import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, call

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from sony_client import MAIN_ZONE_OUTPUT, SonyApiError, SonyAudioDevice

VOLUME_RESPONSE = {"result": [[{"minVolume": 0, "maxVolume": 100, "volume": 7, "mute": "off"}]]}
TERMINAL_RESPONSE = {"result": [[{"uri": "extInput:tv", "title": "TV"}]]}


class MainOutputCompatibilityTests(unittest.IsolatedAsyncioTestCase):
    async def test_retries_with_explicit_main_zone_and_caches_it_per_method(self) -> None:
        device = SonyAudioDevice("192.0.2.10")
        device._call = AsyncMock(
            side_effect=[
                SonyApiError(3, "Illegal Argument", "getVolumeInformation"),
                VOLUME_RESPONSE,
                VOLUME_RESPONSE,
            ]
        )

        volume = await device.get_volume_info()
        await device.get_volume_info()

        self.assertEqual(volume[0]["volume"], 7)
        self.assertEqual(device._main_outputs[("audio", "getVolumeInformation")], MAIN_ZONE_OUTPUT)
        self.assertEqual(
            device._call.call_args_list,
            [
                call("audio", "getVolumeInformation", [{}], "1.1"),
                call(
                    "audio",
                    "getVolumeInformation",
                    [{"output": MAIN_ZONE_OUTPUT}],
                    "1.1",
                ),
                call(
                    "audio",
                    "getVolumeInformation",
                    [{"output": MAIN_ZONE_OUTPUT}],
                    "1.1",
                ),
            ],
        )

    async def test_preserves_legacy_blank_output_when_supported(self) -> None:
        device = SonyAudioDevice("192.0.2.11")
        device._call = AsyncMock(side_effect=[VOLUME_RESPONSE, VOLUME_RESPONSE])

        await device.get_volume_info()
        await device.get_volume_info()

        self.assertEqual(device._main_outputs[("audio", "getVolumeInformation")], "")
        self.assertEqual(
            device._call.call_args_list,
            [
                call("audio", "getVolumeInformation", [{}], "1.1"),
                call(
                    "audio",
                    "getVolumeInformation",
                    [{}],
                    "1.1",
                ),
            ],
        )

    async def test_does_not_retry_unrelated_api_errors(self) -> None:
        device = SonyAudioDevice("192.0.2.12")
        device._call = AsyncMock(side_effect=SonyApiError(15, "Unsupported operation", "getVolumeInformation"))

        with self.assertRaises(SonyApiError):
            await device.get_volume_info()

        device._call.assert_awaited_once_with("audio", "getVolumeInformation", [{}], "1.1")


class TerminalStatusCompatibilityTests(unittest.IsolatedAsyncioTestCase):
    async def test_falls_back_to_v1_with_empty_params(self) -> None:
        device = SonyAudioDevice("192.0.2.13")
        device._call = AsyncMock(
            side_effect=[
                SonyApiError(14, "Unsupported Version", "getCurrentExternalTerminalsStatus"),
                TERMINAL_RESPONSE,
            ]
        )

        terminals = await device.get_external_terminals_status()

        self.assertEqual(terminals[0]["uri"], "extInput:tv")
        self.assertEqual(
            device._call.call_args_list,
            [
                call(
                    "avContent",
                    "getCurrentExternalTerminalsStatus",
                    [{"output": ""}],
                    "1.2",
                ),
                call(
                    "avContent",
                    "getCurrentExternalTerminalsStatus",
                    [],
                    "1.0",
                ),
            ],
        )


if __name__ == "__main__":
    unittest.main()
