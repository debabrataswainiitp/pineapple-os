#!/usr/bin/env bash
# Applies the macOS-inspired Pineapple OS KDE Plasma layout for the current user.
set -euo pipefail

WALLPAPER="/usr/share/pineapple-os/wallpapers/pineapple-dark.png"
LOGO_ICON="/usr/share/pineapple-os/branding/pineapple-logo-64.png"

mkdir -p "$HOME/.config" "$HOME/.local/share/applications"

# 1. Configure macOS-style left traffic-light buttons, blur, and Magic Lamp minimize
if command -v kwriteconfig6 >/dev/null 2>&1; then
    KW="kwriteconfig6"
elif command -v kwriteconfig5 >/dev/null 2>&1; then
    KW="kwriteconfig5"
else
    KW=""
fi

if [[ -n "$KW" ]]; then
    # Left-aligned Close / Minimize / Maximize (macOS traffic-light order: XIA)
    $KW --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft "XIA"
    $KW --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight ""
    $KW --file kwinrc --group org.kde.kdecoration2 --key BorderSize "Tiny"

    # Compositor & macOS-like effects (Blur + Magic Lamp minimize)
    $KW --file kwinrc --group Plugins --key blurEnabled "true"
    $KW --file kwinrc --group Plugins --key magiclampEnabled "true"
    $KW --file kwinrc --group Plugins --key contrastEnabled "true"

    # Global menu & Mac-style Spotlight shortcut (Alt+Space / Meta+Space)
    $KW --file kglobalshortcutsrc --group "org.kde.krunner.desktop" --key "_launch" "Alt+Space,Alt+Space,KRunner"

    # Theme, icons, cursor (WhiteSur if installed, Breeze Dark fallback)
    if [[ -d "/usr/share/icons/WhiteSur-dark" || -d "$HOME/.local/share/icons/WhiteSur-dark" ]]; then
        $KW --file kdeglobals --group Icons --key Theme "WhiteSur-dark"
    fi
    if [[ -d "/usr/share/icons/WhiteSur-cursors" || -d "$HOME/.local/share/icons/WhiteSur-cursors" ]]; then
        $KW --file kcminputrc --group Mouse --key cursorTheme "WhiteSur-cursors"
    fi

    # Accent color: NVIDIA Green (#76B900)
    $KW --file kdeglobals --group General --key AccentColor "118,185,0"
    $KW --file kdeglobals --group General --key ColorScheme "BreezeDark"
fi

# 2. Plasma panel scripting: Top Global Menu Bar + Bottom Floating Dock
cat > "$HOME/.config/pineapple-plasma-layout.js" <<'EOF'
// Remove default panels so Pineapple OS creates a clean macOS top bar + bottom dock
var existing = panels();
for (var i = 0; i < existing.length; i++) {
    existing[i].remove();
}

// --- Top macOS-style Global Menu Bar ---
var topBar = new Panel("org.kde.panel");
topBar.location = "top";
topBar.height = 30;
topBar.floating = false;
topBar.hiding = "none";

var menuBtn = topBar.addWidget("org.kde.plasma.kickoff");
menuBtn.currentConfigGroup = ["General"];
menuBtn.writeConfig("icon", "/usr/share/pineapple-os/branding/pineapple-logo-64.png");
menuBtn.writeConfig("menuLabel", "");
menuBtn.writeConfig("alphaSort", true);

topBar.addWidget("org.kde.plasma.appmenu");
topBar.addWidget("org.kde.plasma.panelspacer");

var tray = topBar.addWidget("org.kde.plasma.systemtray");
var clock = topBar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateFormat", "custom");
clock.writeConfig("customDateFormat", "ddd d MMM");

// --- Bottom macOS-style Floating Dock ---
var dock = new Panel("org.kde.panel");
dock.location = "bottom";
dock.height = 58;
dock.floating = true;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.hiding = "dodgewindows";

var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "applications:firefox.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:pineapple-exe-runner.desktop",
    "applications:pineapple-about.desktop",
    "applications:systemsettings.desktop"
]);
tasks.writeConfig("indicateAudioStreams", true);

// Apply Pineapple OS Dark Wallpaper across all desktops
var allDesktops = desktops();
for (var d = 0; d < allDesktops.length; d++) {
    var desk = allDesktops[d];
    desk.wallpaperPlugin = "org.kde.image";
    desk.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desk.writeConfig("Image", "file:///usr/share/pineapple-os/wallpapers/pineapple-dark.png");
}
EOF

# Wait briefly for plasmashell DBus interface if called right at login
QDBUS_CMD=""
if command -v qdbus6 >/dev/null 2>&1; then
    QDBUS_CMD="qdbus6"
elif command -v qdbus >/dev/null 2>&1; then
    QDBUS_CMD="qdbus"
fi

if [[ -n "$QDBUS_CMD" ]]; then
    for _ in $(seq 1 15); do
        if "$QDBUS_CMD" org.kde.plasmashell /PlasmaShell >/dev/null 2>&1; then
            "$QDBUS_CMD" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript \
                "$(cat "$HOME/.config/pineapple-plasma-layout.js")" >/dev/null 2>&1 || true
            break
        fi
        sleep 1
    done
fi

echo "Pineapple OS macOS KDE layout applied."
