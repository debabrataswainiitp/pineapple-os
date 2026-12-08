# Pineapple OS 🍍

A macOS-inspired desktop operating system built on **Ubuntu 24.04 LTS (Noble)** + **KDE Plasma** + **Wine / DXVK**, featuring an **NVIDIA-green Pineapple logo**, an animated **"hello" → "pineapple os"** first-boot setup experience, native laptop hardware support (GPU, Wi-Fi, Bluetooth, audio, power), and seamless double-click **Windows `.exe` / `.msi`** execution.

---

## Credits
* **Sole Developer & Creator:** **Debabrata Swain**
* **Affiliation:** Student Developer, **Indian Institute of Technology Patna (IIT Patna)**, India
* **Repository:** https://github.com/debabrataswainiitp/pineapple-os

---

## Key Features
1. **macOS-Inspired Desktop Experience:**
   * Top Global Menu Bar with an **NVIDIA-green (`#76B900`) Pineapple menu** (*About Pineapple OS*, System Settings, Sleep/Restart/Shut Down), active app global menu, Wi-Fi/Bluetooth/Battery/Audio tray, and clock.
   * Centered floating bottom Dock, left-aligned traffic-light window controls, frosted blur, Magic Lamp minimize effect, and `Alt+Space` Spotlight launcher.
2. **Animated First-Boot Experience (`apps/oobe/pineapple_oobe.py`):**
   * Plays a macOS-style **"hello"** animation → transitions smoothly to **"pineapple os"** in lowercase with the NVIDIA-green Pineapple logo.
   * Lets you create your user account and either **set a password** or **skip password** (passwordless login).
3. **Native Laptop Hardware Support:**
   * Modern HWE Linux kernel (`linux-generic-hwe-24.04`), `linux-firmware`, NetworkManager Wi-Fi, BlueZ Bluetooth, PipeWire audio, power profiles, Mesa Vulkan, and NVIDIA GPU auto-detection (`ubuntu-drivers`).
4. **App Installation: Linux vs. Windows (`.exe`) Downloads:**
   * **Prefer Linux downloads (`.deb`, `.AppImage`, or Flatpak from Discover)** whenever available — they run natively at full speed.
   * **Use Windows `.exe` / `.msi` downloads** whenever a Windows-only app or game has no Linux build — double-clicking opens **Pineapple Windows App Runner** (`Wine + DXVK + Winetricks`). *(Note: apps requiring Windows kernel-level anti-cheat or Windows-only kernel drivers are not supported by Wine.)*
5. **Bootable USB ISO Bundle (`iso-builder/build-iso.sh`):**
   * Produces a hybrid UEFI + Legacy BIOS `.iso` (`pineapple-os-1.0-amd64.iso`) ready to flash onto a USB drive with **Rufus**, **balenaEtcher**, or **Ventoy**.

---

## Project Structure
* `assets/` — NVIDIA-green Pineapple SVG/PNG logos, 2K light/dark wallpapers, and `generate_assets.py`.
* `apps/oobe/` — Animated first-boot setup wizard (`hello` → `pineapple os` → user/passwordless setup).
* `apps/about/` — macOS-style *About Pineapple OS* dialog with hardware summary and credits.
* `apps/exe-runner/` — Double-click `.exe`/`.msi` Wine + DXVK launcher.
* `desktop/` — KDE Plasma macOS layout script, Plymouth boot splash, SDDM config, and Calamares USB installer branding.
* `system/` — `/etc/os-release`, `credits.json`, first-boot trigger, and hardware setup script.
* `iso-builder/` — Ubuntu 24.04 `live-build` configuration, package manifest, and chroot hooks.

---

## Building the Bootable USB ISO

### Option 1: GitHub Actions (Cloud Build — Recommended from Windows)
1. Push to `main` (or trigger **Build Pineapple OS ISO** manually in the **Actions** tab on GitHub).
2. Download the `pineapple-os-1.0-amd64-iso` artifact.
3. Flash `pineapple-os-1.0-amd64.iso` onto a USB stick using **Rufus** or **balenaEtcher**.

### Option 2: Locally on Ubuntu 24.04 / WSL2
```bash
sudo ./iso-builder/build-iso.sh
```
The output ISO will be created at `dist/pineapple-os-1.0-amd64.iso`.

---

## Previewing Apps Locally (Windows or Linux)
```bash
python -m venv .venv
# Windows: .venv\Scripts\pip install -r requirements.txt
# Linux:   .venv/bin/pip install -r requirements.txt

python apps/oobe/pineapple_oobe.py --dry-run --windowed
python apps/about/pineapple_about.py
python apps/exe-runner/pineapple_exe_runner.py
```
