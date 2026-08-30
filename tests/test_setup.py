"""Regression tests for driver setup state classification."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from driver import is_device_confirmation


class DeviceConfirmationTests(unittest.TestCase):
    def test_manual_ip_confirmation_does_not_require_discovery_field(self) -> None:
        self.assertTrue(
            is_device_confirmation(
                {
                    "device_ip": "192.0.2.20",
                    "device_name": "Living Room Sony",
                }
            )
        )

    def test_discovery_selection_is_not_confirmation(self) -> None:
        self.assertFalse(is_device_confirmation({"discovered_device": "192.0.2.20"}))


if __name__ == "__main__":
    unittest.main()
