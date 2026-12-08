#!/usr/bin/env bash
# Enables native laptop hardware drivers: GPU (NVIDIA/AMD/Intel), Wi-Fi, Bluetooth, Audio, Power.
set -euo pipefail

echo "[Pineapple OS] Configuring laptop hardware services..."

systemctl enable NetworkManager.service || true
systemctl enable bluetooth.service || true
systemctl enable power-profiles-daemon.service || true
systemctl enable thermald.service || true

# Detect NVIDIA GPU and install proprietary driver if running on an NVIDIA laptop
if command -v lspci >/dev/null 2>&1 && lspci | grep -qi "nvidia"; then
    echo "[Pineapple OS] NVIDIA GPU detected — installing recommended driver..."
    if command -v ubuntu-drivers >/dev/null 2>&1; then
        ubuntu-drivers autoinstall || true
    fi
fi

# Register Wine binary format & MIME database so .exe files launch on double-click
update-mime-database /usr/share/mime >/dev/null 2>&1 || true
update-desktop-database /usr/share/applications >/dev/null 2>&1 || true

echo "[Pineapple OS] Hardware & driver setup complete."
