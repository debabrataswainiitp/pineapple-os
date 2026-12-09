"""Unit & headless PyQt6 GUI smoke tests for Pineapple OS apps."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps"))

from PyQt6.QtWidgets import QApplication  # noqa: E402

from about.pineapple_about import AboutPineappleWindow, detect_hardware_summary  # noqa: E402
from common.theme import DEVELOPER_NAME, OS_DISPLAY_LOWER, find_asset, load_credits  # noqa: E402
from exe_runner_compat import load_exe_runner_module  # noqa: E402
from oobe.pineapple_oobe import PineappleOOBEWindow  # noqa: E402
from oobe.system_setup import (  # noqa: E402
    UserSetupRequest,
    provision_user_and_finish_oobe,
    sanitize_username,
    validate_request,
)


class TestPineappleOS(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_credits_and_assets(self) -> None:
        credits_data = load_credits()
        self.assertEqual(credits_data["developer"]["name"], DEVELOPER_NAME)
        self.assertEqual(OS_DISPLAY_LOWER, "pineapple os")
        self.assertTrue(find_asset("branding/pineapple-logo-256.png").exists())
        self.assertTrue(find_asset("branding/pineapple-exe-icon.png").exists())
        self.assertTrue(find_asset("wallpapers/pineapple-dark.png").exists())

    def test_username_sanitization_and_validation(self) -> None:
        self.assertEqual(sanitize_username("Debabrata Swain"), "debabrataswain")
        self.assertEqual(sanitize_username("123Test"), "user123test")

        ok, _ = validate_request(
            UserSetupRequest("Debabrata", "debabrata", password=None, skip_password=True)
        )
        self.assertTrue(ok)

        ok, _ = validate_request(
            UserSetupRequest("Debabrata", "debabrata", password="12", skip_password=False)
        )
        self.assertFalse(ok)

        ok, _ = validate_request(
            UserSetupRequest("Root", "root", password=None, skip_password=True)
        )
        self.assertFalse(ok)

    def test_oobe_dry_run_and_gui(self) -> None:
        ok, msg = provision_user_and_finish_oobe(
            UserSetupRequest("Debabrata Swain", "debabrata", None, skip_password=True),
            dry_run=True,
        )
        self.assertTrue(ok, msg)

        win = PineappleOOBEWindow(dry_run=True, skip_intro=True)
        win.hello_canvas.reveal = 0.65
        self.assertAlmostEqual(win.hello_canvas.reveal, 0.65)
        win.full_name_input.setText("Debabrata Swain")
        self.assertEqual(win.username_input.text(), "debabrataswain")
        win.skip_pw_checkbox.setChecked(True)
        self.assertFalse(win.password_input.isEnabled())
        win.close()

    def test_about_window(self) -> None:
        summary = detect_hardware_summary()
        self.assertIn("System", summary)
        win = AboutPineappleWindow()
        self.assertIn("Pineapple OS", win.windowTitle())
        win.close()

    def test_exe_runner_window(self) -> None:
        mod = load_exe_runner_module()
        self.assertEqual(mod.build_wine_command(Path("app.exe")), ["wine", "app.exe"])
        self.assertEqual(mod.build_wine_command(Path("setup.msi")), ["wine", "msiexec", "/i", "setup.msi"])
        win = mod.PineappleExeRunnerWindow()
        self.assertIn("Windows App Runner", win.windowTitle())
        win.close()


if __name__ == "__main__":
    unittest.main()
