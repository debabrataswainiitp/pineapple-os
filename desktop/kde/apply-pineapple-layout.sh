#!/usr/bin/env bash
# Applies the modern macOS-inspired Pineapple OS KDE Plasma + Plank Dock layout.
set -euo pipefail

NO_DBUS=0
if [[ "${1:-}" == "--no-dbus" ]]; then
    NO_DBUS=1
fi

mkdir -p "$HOME/.config" "$HOME/.config/autostart" "$HOME/.local/share/applications" "$HOME/.config/plank/dock1/launchers"

if command -v kwriteconfig6 >/dev/null 2>&1; then
    KW="kwriteconfig6"
elif command -v kwriteconfig5 >/dev/null 2>&1; then
    KW="kwriteconfig5"
else
    KW=""
fi

# Detect installed themes (WhiteSur preferred, Breeze Dark guaranteed fallback)
PLASMA_THEME="breeze-dark"
if [[ -d "/usr/share/plasma/desktoptheme/WhiteSur-dark" ]]; then
    PLASMA_THEME="WhiteSur-dark"
fi

ICON_THEME="breeze-dark"
for candidate in WhiteSur-green-dark WhiteSur-dark WhiteSur-green; do
    if [[ -d "/usr/share/icons/$candidate" ]]; then
        ICON_THEME="$candidate"
        break
    fi
done

if [[ -n "$KW" ]]; then
    # Dark macOS Plasma Shell theme (prevents solid light-grey 1800s taskbar!)
    $KW --file plasmarc --group Theme --key name "$PLASMA_THEME"

    # Left-aligned traffic-light window buttons (Close, Minimize, Maximize)
    $KW --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft "XIA"
    $KW --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight ""
    $KW --file kwinrc --group org.kde.kdecoration2 --key BorderSize "Tiny"
    if [[ -d "/usr/share/aurorae/themes/WhiteSur-dark" ]]; then
        $KW --file kwinrc --group org.kde.kdecoration2 --key library "org.kde.kwin.aurorae"
        $KW --file kwinrc --group org.kde.kdecoration2 --key theme "__aurorae__svg__WhiteSur-dark"
    fi

    # Compositor & macOS-like effects (Blur + Magic Lamp minimize)
    $KW --file kwinrc --group Plugins --key blurEnabled "true"
    $KW --file kwinrc --group Plugins --key magiclampEnabled "true"
    $KW --file kwinrc --group Plugins --key contrastEnabled "true"

    # Mac-style Spotlight shortcut (Alt+Space)
    $KW --file kglobalshortcutsrc --group "org.kde.krunner.desktop" --key "_launch" "Alt+Space,Alt+Space,KRunner"

    # Icons, Cursor, Dark Color Scheme & NVIDIA Green accent (#76B900)
    $KW --file kdeglobals --group Icons --key Theme "$ICON_THEME"
    if [[ -d "/usr/share/icons/WhiteSur-cursors" ]]; then
        $KW --file kcminputrc --group Mouse --key cursorTheme "WhiteSur-cursors"
    fi
    $KW --file kdeglobals --group General --key AccentColor "118,185,0"
    $KW --file kdeglobals --group General --key ColorScheme "BreezeDark"
fi

# Configure Plank Floating macOS Dock (real centered pill with zoom & rounded glass)
DCONF_PLANK_DIR="$HOME/.config/plank/dock1"
LAUNCHERS_DIR="$DCONF_PLANK_DIR/launchers"
rm -f "$LAUNCHERS_DIR/"*.dockitem

add_dock_item() {
    local order="$1"
    shift
    local file_path=""
    local chosen_id=""
    for desktop_id in "$@"; do
        for dir in "/usr/share/applications" "$HOME/.local/share/applications"; do
            if [[ -f "$dir/$desktop_id" ]]; then
                file_path="$dir/$desktop_id"
                chosen_id="$desktop_id"
                break 2
            fi
        done
    done
    if [[ -n "$file_path" ]]; then
        cat > "$LAUNCHERS_DIR/${order}-${chosen_id%.desktop}.dockitem" <<EOF
[PlankDockItemPreferences]
Launcher=file://$file_path
EOF
    fi
}

add_dock_item "01" "org.kde.dolphin.desktop"
add_dock_item "02" "firefox.desktop"
add_dock_item "03" "org.kde.konsole.desktop"
add_dock_item "04" "org.kde.discover.desktop"
add_dock_item "05" "pineapple-exe-runner.desktop"
add_dock_item "06" "org.kde.kate.desktop"
add_dock_item "07" "org.kde.gwenview.desktop"
add_dock_item "08" "org.kde.kcalc.desktop"
add_dock_item "09" "systemsettings.desktop" "kdesystemsettings.desktop"
add_dock_item "10" "pineapple-about.desktop"

# Autostart Plank Dock cleanly via /usr/local/bin/pineapple-start-dock
cat > "$HOME/.config/autostart/plank.desktop" <<'EOF'
[Desktop Entry]
Name=Pineapple Dock
Exec=/usr/local/bin/pineapple-start-dock
Type=Application
X-KDE-autostart-after=panel
OnlyShowIn=KDE;Plasma;
EOF

# Plasma panel scripting: Sleek 26px Top macOS Global Menu Bar + Wallpaper (Plank handles bottom dock!)
cat > "$HOME/.config/pineapple-plasma-layout.js" <<'EOF'
var allDesktops = desktops();
for (var d = 0; d < allDesktops.length; d++) {
    var desk = allDesktops[d];
    desk.wallpaperPlugin = "org.kde.image";
    desk.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desk.writeConfig("Image", "file:///usr/share/pineapple-os/wallpapers/pineapple-dark.png");
}

var existing = panels();
for (var i = 0; i < existing.length; i++) {
    existing[i].remove();
}

// --- Sleek macOS Top Global Menu Bar ---
var topBar = new Panel("org.kde.panel");
topBar.location = "top";
topBar.height = 28;
try { topBar.floating = false; } catch (e) {}
topBar.hiding = "none";

var menuBtn = topBar.addWidget("org.kde.plasma.kickoff");
menuBtn.currentConfigGroup = ["General"];
menuBtn.writeConfig("icon", "/usr/share/pineapple-os/branding/pineapple-logo-64.png");
menuBtn.writeConfig("menuLabel", "Pineapple");
menuBtn.writeConfig("alphaSort", true);

topBar.addWidget("org.kde.plasma.appmenu");
topBar.addWidget("org.kde.plasma.panelspacer");
topBar.addWidget("org.kde.plasma.systemtray");

var clock = topBar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateFormat", "custom");
clock.writeConfig("customDateFormat", "ddd d MMM");
EOF

if [[ "$NO_DBUS" -eq 1 ]]; then
    echo "Pineapple OS macOS KDE + Plank skeleton config written."
    exit 0
fi

SCRIPT_BODY="$(cat "$HOME/.config/pineapple-plasma-layout.js")"

QDBUS_CMD=""
if command -v qdbus6 >/dev/null 2>&1; then
    QDBUS_CMD="qdbus6"
elif command -v qdbus >/dev/null 2>&1; then
    QDBUS_CMD="qdbus"
fi

for _ in $(seq 1 20); do
    if [[ -n "$QDBUS_CMD" ]] && "$QDBUS_CMD" org.kde.plasmashell /PlasmaShell >/dev/null 2>&1; then
        "$QDBUS_CMD" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$SCRIPT_BODY" >/dev/null 2>&1 || true
        break
    elif command -v gdbus >/dev/null 2>&1 && gdbus introspect --session --dest org.kde.plasmashell --object-path /PlasmaShell >/dev/null 2>&1; then
        gdbus call --session --dest org.kde.plasmashell --object-path /PlasmaShell \
            --method org.kde.PlasmaShell.evaluateScript "$SCRIPT_BODY" >/dev/null 2>&1 || true
        break
    fi
    sleep 1
done

# Launch Plank immediately if running inside live X11 session
if [[ -n "${DISPLAY:-}" ]] && [[ -x /usr/local/bin/pineapple-start-dock ]] && ! pgrep -x plank >/dev/null 2>&1; then
    nohup /usr/local/bin/pineapple-start-dock >/dev/null 2>&1 &
fi

echo "Pineapple OS macOS KDE + Plank layout applied."
