#!/usr/bin/env bash
# Builds a bootable UEFI + BIOS hybrid USB ISO for Pineapple OS 1.0
# using debootstrap + casper + squashfs + grub-mkrescue on Ubuntu 24.04 LTS.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Error: Please run as root (e.g. sudo ./iso-builder/build-iso.sh)"
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
WORK_DIR="$REPO_ROOT/iso-build-work"
CHROOT_DIR="$WORK_DIR/chroot"
ISO_DIR="$WORK_DIR/iso"
DIST_DIR="$REPO_ROOT/dist"
ISO_NAME="pineapple-os-1.0-amd64.iso"

echo "============================================================"
echo "  Building Pineapple OS 1.0"
echo "  Created by Debabrata Swain"
echo "============================================================"

cleanup() {
    set +e
    for mnt in "$CHROOT_DIR/dev/pts" "$CHROOT_DIR/dev" "$CHROOT_DIR/proc" "$CHROOT_DIR/sys" "$CHROOT_DIR/run"; do
        if mountpoint -q "$mnt" 2>/dev/null; then
            umount -lf "$mnt" || true
        fi
    done
}
trap cleanup EXIT

apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    debootstrap squashfs-tools xorriso grub-pc-bin grub-efi-amd64-bin grub2-common mtools dosfstools

rm -rf "$WORK_DIR"
mkdir -p "$CHROOT_DIR" "$ISO_DIR/casper" "$ISO_DIR/boot/grub/fonts" "$ISO_DIR/.disk" "$DIST_DIR"

MIRROR="http://archive.ubuntu.com/ubuntu/"
if curl -fsI --max-time 3 "http://azure.archive.ubuntu.com/ubuntu/" >/dev/null 2>&1; then
    MIRROR="http://azure.archive.ubuntu.com/ubuntu/"
fi

echo "[1/6] Bootstrapping Ubuntu 24.04 (noble) base rootfs from $MIRROR..."
debootstrap --arch=amd64 --variant=minbase noble "$CHROOT_DIR" "$MIRROR"

# Configure apt sources inside chroot
cat > "$CHROOT_DIR/etc/apt/sources.list" <<EOF
deb $MIRROR noble main restricted universe multiverse
deb $MIRROR noble-updates main restricted universe multiverse
deb http://security.ubuntu.com/ubuntu/ noble-security main restricted universe multiverse
EOF

# Stage Pineapple OS files inside chroot /usr/share/pineapple-os
DEST="$CHROOT_DIR/usr/share/pineapple-os"
mkdir -p "$DEST"
cp -r "$REPO_ROOT/apps" "$DEST/apps"
cp -r "$REPO_ROOT/assets/branding" "$DEST/branding"
cp -r "$REPO_ROOT/assets/wallpapers" "$DEST/wallpapers"
cp -r "$REPO_ROOT/desktop" "$DEST/desktop"
cp -r "$REPO_ROOT/system" "$DEST/system"
cp "$SCRIPT_DIR/package-lists/pineapple.list.chroot" "$CHROOT_DIR/tmp/pineapple.list"
mkdir -p "$CHROOT_DIR/tmp/pineapple-hooks"
cp "$SCRIPT_DIR/hooks/"*.chroot "$CHROOT_DIR/tmp/pineapple-hooks/"
chmod +x "$CHROOT_DIR/tmp/pineapple-hooks/"*.chroot

# Bind virtual filesystems for chroot package installation
mount --bind /dev "$CHROOT_DIR/dev"
mount --bind /dev/pts "$CHROOT_DIR/dev/pts"
mount -t proc proc "$CHROOT_DIR/proc"
mount -t sysfs sysfs "$CHROOT_DIR/sys"
mount --bind /run "$CHROOT_DIR/run" || true
cp /etc/resolv.conf "$CHROOT_DIR/etc/resolv.conf" || true

echo "[2/6] Installing kernel (+ modules-extra), drivers, macOS KDE Plasma, Wine, and Pineapple OS tools..."
chroot "$CHROOT_DIR" /bin/bash -euo pipefail -c '
export DEBIAN_FRONTEND=noninteractive
export LC_ALL=C.UTF-8
dpkg --add-architecture i386
apt-get update -qq

# Install kernel, firmware, and casper WITH recommends so linux-modules-extra (DRM, Wi-Fi, BT, VM drivers) is included
apt-get install -y -o Acquire::Retries=5 -o Acquire::http::Timeout=25 linux-generic linux-firmware casper zstd

# Install desktop, Wine, and Pineapple OS apps
PACKAGES=$(grep -vE "^\s*(#|$)" /tmp/pineapple.list | tr "\n" " ")
apt-get install -y -o Acquire::Retries=5 -o Acquire::http::Timeout=25 --no-install-recommends $PACKAGES
locale-gen en_US.UTF-8 || true
echo "pineapple-os" > /etc/hostname
'

echo "[3/6] Running Pineapple OS customization hooks..."
chroot "$CHROOT_DIR" /bin/bash -euo pipefail -c '
export DEBIAN_FRONTEND=noninteractive
for hook in /tmp/pineapple-hooks/*.chroot; do
    bash "$hook"
done
cat > /etc/casper.conf <<CASPEREOF
export USERNAME="pineapple"
export USERFULLNAME="Pineapple Live User"
export HOST="pineapple-os"
export BUILD_SYSTEM="Ubuntu"
export FLAVOUR="Pineapple OS"
CASPEREOF
update-initramfs -u -k all
rm -rf /tmp/pineapple.list /tmp/pineapple-hooks /var/lib/apt/lists/* /usr/share/doc/* /usr/share/man/* /usr/share/info/*
apt-get clean
'

echo "[4/6] Exporting kernel, initrd, and manifest for casper..."
VMLINUZ="$(find "$CHROOT_DIR/boot" -maxdepth 1 -name 'vmlinuz-*' | sort -V | tail -n 1)"
INITRD="$(find "$CHROOT_DIR/boot" -maxdepth 1 -name 'initrd.img-*' | sort -V | tail -n 1)"
if [[ -z "$VMLINUZ" || -z "$INITRD" ]]; then
    echo "Error: Missing kernel vmlinuz or initrd in chroot/boot"
    exit 1
fi
cp "$VMLINUZ" "$ISO_DIR/casper/vmlinuz"
cp "$INITRD" "$ISO_DIR/casper/initrd"

chroot "$CHROOT_DIR" dpkg-query -W --showformat='${Package} ${Version}\n' > "$ISO_DIR/casper/filesystem.manifest"
printf $(du -sx --block-size=1 "$CHROOT_DIR" | cut -f1) > "$ISO_DIR/casper/filesystem.size"

# Disk metadata expected by casper & Calamares
printf 'Pineapple OS 1.0 - Release amd64 (%s)\n' "$(date -u +%Y%m%d)" > "$ISO_DIR/.disk/info"
touch "$ISO_DIR/.disk/base_installable"
echo "full_cd/single" > "$ISO_DIR/.disk/cd_type"

# Copy GRUB unicode font so gfxterm renders cleanly on both BIOS and UEFI
if [[ -f /usr/share/grub/unicode.pf2 ]]; then
    cp /usr/share/grub/unicode.pf2 "$ISO_DIR/boot/grub/fonts/unicode.pf2"
fi

cleanup

echo "[5/6] Compressing SquashFS root filesystem (xz 1M blocks to stay under 2 GiB release limit)..."
mksquashfs "$CHROOT_DIR" "$ISO_DIR/casper/filesystem.squashfs" -comp xz -b 1M -e boot
rm -rf "$CHROOT_DIR"

echo "[6/6] Generating UEFI + BIOS hybrid GRUB ISO..."
cat > "$ISO_DIR/boot/grub/grub.cfg" <<'EOF'
set timeout=8
set default=0

serial --unit=0 --speed=115200
terminal_input console serial
terminal_output console serial

menuentry "Pineapple OS 1.0 (Try Live / Install)" {
    echo "Loading Pineapple OS 1.0..."
    linux /casper/vmlinuz boot=casper quiet splash ---
    initrd /casper/initrd
}

menuentry "Pineapple OS 1.0 (Safe Graphics / VM Mode)" {
    echo "Loading Pineapple OS 1.0 (Safe Graphics)..."
    linux /casper/vmlinuz boot=casper nomodeset earlyprintk=ttyS0,115200 console=tty0 console=ttyS0,115200 ---
    initrd /casper/initrd
}
EOF

# Generate md5sum.txt so casper-md5check.service passes cleanly
(cd "$ISO_DIR" && find . -type f ! -name 'md5sum.txt' -print0 | xargs -0 md5sum > md5sum.txt)

grub-mkrescue -o "$DIST_DIR/$ISO_NAME" "$ISO_DIR" \
    -- -volid "PINEAPPLE_OS_1_0"

sha256sum "$DIST_DIR/$ISO_NAME" > "$DIST_DIR/$ISO_NAME.sha256"

echo "============================================================"
echo "  SUCCESS! Bootable ISO ready at:"
echo "  $DIST_DIR/$ISO_NAME"
echo "============================================================"
