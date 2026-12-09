"""System account creation and first-boot configuration backend for Pineapple OS."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

USERNAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
RESERVED_USERNAMES = {
    "root", "daemon", "bin", "sys", "sync", "games", "man", "lp", "mail",
    "news", "uucp", "proxy", "www-data", "backup", "list", "irc", "gnats",
    "nobody", "systemd-network", "systemd-resolve", "messagebus", "sddm",
    "pineapple-oobe",
}


@dataclass
class UserSetupRequest:
    full_name: str
    username: str
    password: str | None
    skip_password: bool = False
    auto_login: bool = True


def sanitize_username(full_name: str) -> str:
    """Derive a valid POSIX lowercase username from a full name."""
    cleaned = re.sub(r"[^a-z0-9_-]+", "", full_name.strip().lower().replace(" ", ""))
    if not cleaned or not cleaned[0].isalpha():
        cleaned = f"user{cleaned}" if cleaned else "pineapple"
    return cleaned[:24]


def validate_request(req: UserSetupRequest) -> tuple[bool, str]:
    """Validate user input before touching system accounts."""
    if not req.full_name.strip():
        return False, "Please enter your name."
    if not USERNAME_RE.match(req.username):
        return False, (
            "Username must start with a lowercase letter and contain only "
            "lowercase letters, digits, '-' or '_' (max 32 chars)."
        )
    if req.username in RESERVED_USERNAMES:
        return False, f"Username '{req.username}' is reserved by the system."
    if not req.skip_password:
        if not req.password or len(req.password) < 4:
            return False, "Password must be at least 4 characters, or choose Skip Password."
    return True, ""


def _run(cmd: list[str], dry_run: bool, input_text: str | None = None) -> None:
    if dry_run:
        return
    subprocess.run(cmd, input=input_text, text=True, check=True)


def provision_user_and_finish_oobe(req: UserSetupRequest, dry_run: bool = False) -> tuple[bool, str]:
    """Create/update the Linux user, configure optional passwordless login, and apply macOS layout."""
    ok, msg = validate_request(req)
    if not ok:
        return False, msg

    if not dry_run and os.name == "nt":
        return False, "System provisioning only runs on Linux; use dry_run=True on Windows."

    try:
        # 1. Create or update user with home dir and bash shell
        user_exists = False
        if not dry_run:
            res = subprocess.run(["id", req.username], capture_output=True)
            user_exists = res.returncode == 0

        if not user_exists:
            _run(
                ["useradd", "-m", "-s", "/bin/bash", "-c", req.full_name.strip(), req.username],
                dry_run=dry_run,
            )
        else:
            _run(["usermod", "-c", req.full_name.strip(), req.username], dry_run=dry_run)

        # 2. Grant desktop hardware & admin groups (sudo, audio, video, bluetooth, netdev, plugdev)
        _run(
            ["usermod", "-aG", "sudo,adm,audio,video,plugdev,netdev,bluetooth", req.username],
            dry_run=dry_run,
        )

        # 3. Password vs Skip Password (passwordless login)
        if req.skip_password:
            _run(["passwd", "-d", req.username], dry_run=dry_run)
            _run(["groupadd", "-f", "nopasswdlogin"], dry_run=dry_run)
            _run(["usermod", "-aG", "nopasswdlogin", req.username], dry_run=dry_run)
            if not dry_run:
                sudoers_file = Path(f"/etc/sudoers.d/90-pineapple-{req.username}")
                sudoers_file.write_text(f"{req.username} ALL=(ALL) NOPASSWD: ALL\n", encoding="utf-8")
                os.chmod(sudoers_file, 0o440)
        else:
            _run(["chpasswd"], dry_run=dry_run, input_text=f"{req.username}:{req.password}\n")

        # 4. Prepare user's home directory, macOS KDE + Plank configs, and ownership
        if not dry_run:
            home_dir = Path(f"/home/{req.username}")
            (home_dir / ".config").mkdir(parents=True, exist_ok=True)
            (home_dir / ".local" / "share").mkdir(parents=True, exist_ok=True)
            (home_dir / "Desktop").mkdir(parents=True, exist_ok=True)
            layout_script = Path("/usr/share/pineapple-os/desktop/kde/apply-pineapple-layout.sh")
            if layout_script.exists():
                _run(
                    ["su", "-", req.username, "-c", f"{layout_script} --no-dbus"],
                    dry_run=dry_run,
                )
            _run(["chown", "-R", f"{req.username}:{req.username}", str(home_dir)], dry_run=dry_run)
            os.chmod(home_dir, 0o755)

        # 5. Configure SDDM autologin or standard macOS-style greeter
        sddm_conf = Path("/etc/sddm.conf.d/pineapple-autologin.conf")
        if not dry_run:
            sddm_conf.parent.mkdir(parents=True, exist_ok=True)
            if req.auto_login or req.skip_password:
                sddm_conf.write_text(
                    "[Autologin]\n"
                    f"User={req.username}\n"
                    "Session=plasma\n"
                    "Relogin=false\n",
                    encoding="utf-8",
                )
            elif sddm_conf.exists():
                sddm_conf.unlink()

        # 6. Mark OOBE complete and switch SDDM session to the new user
        if not dry_run:
            state_dir = Path("/etc/pineapple-os")
            state_dir.mkdir(parents=True, exist_ok=True)
            (state_dir / "setup-complete").write_text(f"user={req.username}\n", encoding="utf-8")

            if shutil.which("systemctl"):
                subprocess.Popen(
                    ["bash", "-c", "sleep 2 && systemctl restart sddm"],
                    start_new_session=True,
                )

        return True, f"Account '{req.username}' created successfully."
    except subprocess.CalledProcessError as exc:
        return False, f"System setup failed: {exc}"
    except OSError as exc:
        return False, f"OS error during setup: {exc}"
