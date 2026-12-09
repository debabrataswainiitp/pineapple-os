"""Validate all required Pineapple OS files, desktop entries, and shell scripts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "README.md",
    "LICENSE",
    "requirements.txt",
    "assets/branding/pineapple-logo.svg",
    "assets/branding/pineapple-logo-mono.svg",
    "assets/branding/pineapple-logo-256.png",
    "assets/branding/pineapple-exe-icon.png",
    "assets/wallpapers/pineapple-dark.png",
    "assets/wallpapers/pineapple-light.png",
    "apps/common/theme.py",
    "apps/oobe/pineapple_oobe.py",
    "apps/oobe/system_setup.py",
    "apps/about/pineapple_about.py",
    "apps/exe-runner/pineapple_exe_runner.py",
    "desktop/kde/apply-pineapple-layout.sh",
    "desktop/kde/desktop-entries/pineapple-about.desktop",
    "desktop/kde/desktop-entries/pineapple-exe-runner.desktop",
    "desktop/kde/desktop-entries/pineapple-oobe.desktop",
    "desktop/plank/Pineapple-macOS/dock.theme",
    "desktop/plymouth/pineapple.plymouth",
    "desktop/plymouth/pineapple.script",
    "desktop/sddm/pineapple-sddm.conf",
    "desktop/calamares/branding.desc",
    "desktop/calamares/settings.conf",
    "system/os-release",
    "system/credits.json",
    "system/pineapple-firstboot-check",
    "system/pineapple-prepare-boot",
    "system/pineapple-start-dock",
    "system/hardware-drivers-setup.sh",
    "iso-builder/build-iso.sh",
    "iso-builder/package-lists/pineapple.list.chroot",
    "iso-builder/hooks/01-branding.chroot",
    "iso-builder/hooks/02-desktop-macos.chroot",
    "iso-builder/hooks/03-wine-exe.chroot",
    "iso-builder/hooks/04-oobe-setup.chroot",
]


def main() -> int:
    missing = [f for f in REQUIRED_FILES if not (ROOT / f).exists()]
    if missing:
        print("Missing required files:", missing)
        return 1

    credits_data = json.loads((ROOT / "system" / "credits.json").read_text(encoding="utf-8"))
    assert credits_data["developer"]["name"] == "Debabrata Swain"

    # Ensure shell scripts use LF or valid bash shebang
    for sh_rel in [
        "desktop/kde/apply-pineapple-layout.sh",
        "system/pineapple-firstboot-check",
        "system/pineapple-prepare-boot",
        "system/pineapple-start-dock",
        "system/hardware-drivers-setup.sh",
        "iso-builder/build-iso.sh",
        "iso-builder/hooks/01-branding.chroot",
        "iso-builder/hooks/02-desktop-macos.chroot",
        "iso-builder/hooks/03-wine-exe.chroot",
        "iso-builder/hooks/04-oobe-setup.chroot",
    ]:
        text = (ROOT / sh_rel).read_text(encoding="utf-8")
        if not text.startswith("#!/usr/bin/env bash"):
            print(f"Invalid shebang in {sh_rel}")
            return 1

    print(f"Validated {len(REQUIRED_FILES)} Pineapple OS project files successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
