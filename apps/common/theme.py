"""Shared branding, paths, and developer credits for Pineapple OS apps."""
from __future__ import annotations

import json
from pathlib import Path

OS_NAME = "Pineapple OS"
OS_DISPLAY_LOWER = "pineapple os"
OS_VERSION = "1.0"
OS_CODENAME = "Patna"

NVIDIA_GREEN = "#76B900"
NVIDIA_GREEN_BRIGHT = "#A6F022"
NVIDIA_GREEN_DARK = "#4A7A00"
BG_DARK = "#0B0F0B"
CARD_BG = "rgba(22, 28, 22, 0.84)"
BORDER_SUBTLE = "rgba(118, 185, 0, 0.28)"

DEVELOPER_NAME = "Debabrata Swain"
DEVELOPER_ROLE = "Sole Developer & Creator"
DEVELOPER_ORG = "IIT Patna (Student Developer, India)"
GITHUB_URL = "https://github.com/debabrataswainiitp/pineapple-os"


def find_asset(relative_path: str) -> Path:
    """Resolve an asset whether running from repo checkout or /usr/share/pineapple-os."""
    installed = Path("/usr/share/pineapple-os") / relative_path
    if installed.exists():
        return installed
    repo_root = Path(__file__).resolve().parents[2]
    local_assets = repo_root / "assets" / relative_path
    if local_assets.exists():
        return local_assets
    return repo_root / relative_path


def load_credits() -> dict:
    """Load credits metadata from installed system path or repo system/credits.json."""
    for candidate in (
        Path("/etc/pineapple-os/credits.json"),
        Path(__file__).resolve().parents[2] / "system" / "credits.json",
    ):
        if candidate.exists():
            try:
                return json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                pass
    return {
        "os_name": OS_NAME,
        "version": OS_VERSION,
        "codename": OS_CODENAME,
        "developer": {
            "name": DEVELOPER_NAME,
            "role": DEVELOPER_ROLE,
            "institution": DEVELOPER_ORG,
            "github": GITHUB_URL,
        },
    }
