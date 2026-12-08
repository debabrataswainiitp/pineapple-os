#!/usr/bin/env bash
# Builds a bootable UEFI + BIOS hybrid USB ISO for Pineapple OS 1.0 (Patna).
# Run on Ubuntu 24.04 LTS (or GitHub Actions ubuntu-24.04): sudo ./iso-builder/build-iso.sh
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Error: Please run as root (e.g. sudo ./iso-builder/build-iso.sh)"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
WORK_DIR="$REPO_ROOT/iso-build-work"
DIST_DIR="$REPO_ROOT/dist"
ISO_NAME="pineapple-os-1.0-amd64.iso"

echo "============================================================"
echo "  Building Pineapple OS 1.0 (Patna)"
echo "  Created by Debabrata Swain — IIT Patna"
echo "============================================================"

# Ensure required build tools are present
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    live-build debootstrap squashfs-tools xorriso grub-pc-bin grub-efi-amd64-bin mtools dosfstools

rm -rf "$WORK_DIR"
mkdir -p "$WORK_DIR" "$DIST_DIR"
cd "$WORK_DIR"

lb config \
    --mode ubuntu \
    --distribution noble \
    --architectures amd64 \
    --archive-areas "main restricted universe multiverse" \
    --binary-images iso-hybrid \
    --bootloaders "grub-efi,grub-pc" \
    --debian-installer none \
    --iso-application "Pineapple OS 1.0" \
    --iso-preparer "Debabrata Swain (IIT Patna)" \
    --iso-publisher "Pineapple OS Project" \
    --iso-volume "PINEAPPLE_OS_1_0" \
    --linux-flavours generic \
    --apt-recommends true \
    --memtest none \
    --win32-loader false

# Copy package list and chroot hooks
mkdir -p config/package-lists config/hooks/live
cp "$SCRIPT_DIR/package-lists/pineapple.list.chroot" config/package-lists/
cp "$SCRIPT_DIR/hooks/"*.chroot config/hooks/live/
chmod +x config/hooks/live/*.chroot

# Stage all Pineapple OS files inside chroot /usr/share/pineapple-os
DEST="config/includes.chroot/usr/share/pineapple-os"
mkdir -p "$DEST"
cp -r "$REPO_ROOT/apps" "$DEST/apps"
cp -r "$REPO_ROOT/assets/branding" "$DEST/branding"
cp -r "$REPO_ROOT/assets/wallpapers" "$DEST/wallpapers"
cp -r "$REPO_ROOT/desktop" "$DEST/desktop"
cp -r "$REPO_ROOT/system" "$DEST/system"

# Build the ISO
lb build

BUILT_ISO="$(find "$WORK_DIR" -maxdepth 1 -name '*.iso' | head -n 1)"
if [[ -z "$BUILT_ISO" ]]; then
    echo "Error: ISO build completed but no .iso output was found."
    exit 1
fi

mv "$BUILT_ISO" "$DIST_DIR/$ISO_NAME"
sha256sum "$DIST_DIR/$ISO_NAME" > "$DIST_DIR/$ISO_NAME.sha256"

echo "============================================================"
echo "  SUCCESS! Bootable ISO ready at:"
echo "  $DIST_DIR/$ISO_NAME"
echo "============================================================"
