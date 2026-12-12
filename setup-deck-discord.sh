#!/usr/bin/env bash
set -euo pipefail

SERVICE_NAME="steam-presence-discord.service"
SERVICE_DIR="$HOME/.config/systemd/user"
SERVICE_FILE="$SERVICE_DIR/$SERVICE_NAME"
TMPFILES_DIR="$HOME/.config/user-tmpfiles.d"
TMPFILES_CONF="$TMPFILES_DIR/steam-presence-vesktop-rpc.conf"
WRAPPER_DIR="$HOME/.local/bin"
WRAPPER_FILE="$WRAPPER_DIR/steam-presence-discord-launch"

usage() {
  cat <<EOF
Usage: ./setup-deck-discord.sh [OPTIONS]

Sets up Vesktop or Discord as a background systemd --user service so Discord
Rich Presence works in SteamOS Gaming Mode (Gamescope) and on Linux desktops.

Options:
  --vesktop     Use Vesktop (Flatpak or native) without prompting
  --discord     Use Discord (Flatpak or native) without prompting
  --uninstall   Stop, disable, and remove $SERVICE_NAME (and tmpfiles bridge)
  -h, --help    Show this help message
EOF
}

if [ "$(id -u)" -eq 0 ]; then
  echo "Error: Do not run this script as root. Run it as your regular user."
  exit 1
fi

if [[ "$OSTYPE" != "linux-gnu"* && "$OSTYPE" != "linux" ]]; then
  echo "Error: This script is for Linux / SteamOS only."
  exit 1
fi

PREFERRED=""
UNINSTALL=false

while [ $# -gt 0 ]; do
  case "$1" in
    --vesktop) PREFERRED="vesktop" ;;
    --discord) PREFERRED="discord" ;;
    --uninstall) UNINSTALL=true ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1"
      usage
      exit 1
      ;;
  esac
  shift
done

if [ "$UNINSTALL" = true ]; then
  echo "Stopping and removing $SERVICE_NAME..."
  systemctl --user stop "$SERVICE_NAME" 2>/dev/null || true
  systemctl --user disable "$SERVICE_NAME" 2>/dev/null || true
  rm -f "$SERVICE_FILE" "$WRAPPER_FILE"

  if [ -f "$TMPFILES_CONF" ]; then
    echo "Removing Flatpak Vesktop IPC tmpfiles bridge..."
    rm -f "$TMPFILES_CONF"
    IPC_PATH="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/discord-ipc-0"
    if [ -L "$IPC_PATH" ]; then
      rm -f "$IPC_PATH"
    fi
  fi

  systemctl --user daemon-reload
  systemctl --user reset-failed "$SERVICE_NAME" 2>/dev/null || true
  echo "Removed $SERVICE_NAME."
  exit 0
fi

# Detect installed Vesktop and Discord clients (Flatpak first, then native PATH)
VESKTOP_CMD=""
VESKTOP_LABEL=""
VESKTOP_IS_FLATPAK=false
DISCORD_CMD=""
DISCORD_LABEL=""

HAS_FLATPAK=false
if command -v flatpak >/dev/null 2>&1; then
  HAS_FLATPAK=true
fi

if [ "$HAS_FLATPAK" = true ] && flatpak info dev.vencord.Vesktop >/dev/null 2>&1; then
  VESKTOP_CMD="$(command -v flatpak) run dev.vencord.Vesktop --start-minimized"
  VESKTOP_LABEL="Vesktop (Flatpak)"
  VESKTOP_IS_FLATPAK=true
elif command -v vesktop >/dev/null 2>&1; then
  VESKTOP_CMD="$(command -v vesktop) --start-minimized"
  VESKTOP_LABEL="Vesktop (native)"
fi

if [ "$HAS_FLATPAK" = true ] && flatpak info com.discordapp.Discord >/dev/null 2>&1; then
  DISCORD_CMD="$(command -v flatpak) run com.discordapp.Discord --start-minimized"
  DISCORD_LABEL="Discord (Flatpak)"
elif command -v discord >/dev/null 2>&1; then
  DISCORD_CMD="$(command -v discord) --start-minimized"
  DISCORD_LABEL="Discord (native)"
fi

if [ -z "$VESKTOP_CMD" ] && [ -z "$DISCORD_CMD" ]; then
  echo "Error: Neither Vesktop nor Discord was found on this system."
  echo "Install Vesktop (recommended for Steam Deck) or Discord from Discover,"
  echo "open it once in Desktop Mode to log in, then re-run this script."
  exit 1
fi

SELECTED_CMD=""
SELECTED_LABEL=""
SELECTED_KIND=""
SELECTED_IS_FLATPAK_VESKTOP=false

if [ "$PREFERRED" = "vesktop" ]; then
  if [ -z "$VESKTOP_CMD" ]; then
    echo "Error: --vesktop was requested, but Vesktop is not installed."
    exit 1
  fi
  SELECTED_CMD="$VESKTOP_CMD"
  SELECTED_LABEL="$VESKTOP_LABEL"
  SELECTED_KIND="vesktop"
  SELECTED_IS_FLATPAK_VESKTOP="$VESKTOP_IS_FLATPAK"
elif [ "$PREFERRED" = "discord" ]; then
  if [ -z "$DISCORD_CMD" ]; then
    echo "Error: --discord was requested, but Discord is not installed."
    exit 1
  fi
  SELECTED_CMD="$DISCORD_CMD"
  SELECTED_LABEL="$DISCORD_LABEL"
  SELECTED_KIND="discord"
elif [ -n "$VESKTOP_CMD" ] && [ -n "$DISCORD_CMD" ]; then
  echo "Both clients are installed. Choose which one to run in the background:"
  echo "  1) $VESKTOP_LABEL (Recommended - lighter on Steam Deck)"
  echo "  2) $DISCORD_LABEL"
  read -r -p "Select [1/2] (default 1): " choice
  case "${choice:-1}" in
    2)
      SELECTED_CMD="$DISCORD_CMD"
      SELECTED_LABEL="$DISCORD_LABEL"
      SELECTED_KIND="discord"
      ;;
    *)
      SELECTED_CMD="$VESKTOP_CMD"
      SELECTED_LABEL="$VESKTOP_LABEL"
      SELECTED_KIND="vesktop"
      SELECTED_IS_FLATPAK_VESKTOP="$VESKTOP_IS_FLATPAK"
      ;;
  esac
elif [ -n "$VESKTOP_CMD" ]; then
  SELECTED_CMD="$VESKTOP_CMD"
  SELECTED_LABEL="$VESKTOP_LABEL"
  SELECTED_KIND="vesktop"
  SELECTED_IS_FLATPAK_VESKTOP="$VESKTOP_IS_FLATPAK"
else
  SELECTED_CMD="$DISCORD_CMD"
  SELECTED_LABEL="$DISCORD_LABEL"
  SELECTED_KIND="discord"
fi

echo "Selected client: $SELECTED_LABEL"

# Work around RetroArch Flatpak's xdg-run/discord-ipc-0:create bug so RetroArch
# does not fail to launch once Discord/Vesktop creates the IPC socket.
if [ "$HAS_FLATPAK" = true ] && flatpak info org.libretro.RetroArch >/dev/null 2>&1; then
  echo "Detected RetroArch Flatpak; applying discord-ipc-0 override..."
  flatpak override --user --nofilesystem=xdg-run/discord-ipc-0 org.libretro.RetroArch || true
fi

# Clean up any stale empty directory left at discord-ipc-0 by RetroArch Flatpak
IPC_PATH="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/discord-ipc-0"
if [ -d "$IPC_PATH" ] && [ ! -S "$IPC_PATH" ]; then
  echo "Removing stale empty directory at $IPC_PATH..."
  rmdir "$IPC_PATH" 2>/dev/null || true
fi

# Bridge Flatpak Vesktop's sandboxed IPC socket to $XDG_RUNTIME_DIR/discord-ipc-0
# because pypresence checks $XDG_RUNTIME_DIR/discord-ipc-0 and app/com.discordapp.Discord,
# but not app/dev.vencord.Vesktop.
if [ "$SELECTED_IS_FLATPAK_VESKTOP" = true ]; then
  echo "Configuring Flatpak Vesktop discord-ipc-0 symlink via user-tmpfiles.d..."
  mkdir -p "$TMPFILES_DIR"
  echo 'L %t/discord-ipc-0 - - - - .flatpak/dev.vencord.Vesktop/xdg-run/discord-ipc-0' > "$TMPFILES_CONF"
  if command -v systemd-tmpfiles >/dev/null 2>&1; then
    systemd-tmpfiles --user --create "$TMPFILES_CONF" 2>/dev/null || true
  fi
  systemctl --user enable --now systemd-tmpfiles-setup.service 2>/dev/null || true
fi

# Small launcher wrapper so DISPLAY / WAYLAND_DISPLAY are detected reliably
# in SteamOS Gaming Mode (where systemd --user may start before Gamescope exports DISPLAY).
mkdir -p "$WRAPPER_DIR"
cat > "$WRAPPER_FILE" <<EOF
#!/usr/bin/env bash
set -euo pipefail

RUNTIME_DIR="\${XDG_RUNTIME_DIR:-/run/user/\$(id -u)}"

# Wait up to 30s for a graphical display (Gamescope XWayland or Wayland) to appear
if [ -z "\${DISPLAY:-}" ] && [ -z "\${WAYLAND_DISPLAY:-}" ]; then
  for _ in \$(seq 1 30); do
    if [ -S /tmp/.X11-unix/X0 ]; then
      export DISPLAY=":0"
      break
    fi
    for sock in /tmp/.X11-unix/X*; do
      if [ -S "\$sock" ]; then
        export DISPLAY=":\${sock##*/X}"
        break 2
      fi
    done
    for wsock in "\$RUNTIME_DIR"/wayland-*; do
      if [ -S "\$wsock" ]; then
        export WAYLAND_DISPLAY="\$(basename "\$wsock")"
        break 2
      fi
    done
    sleep 1
  done
fi

exec $SELECTED_CMD
EOF
chmod +x "$WRAPPER_FILE"

mkdir -p "$SERVICE_DIR"

cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=Background $SELECTED_LABEL client for steam-presence
Documentation=https://github.com/itachi1621/steam-presence
After=graphical-session.target network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=$WRAPPER_FILE
Nice=10
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now "$SERVICE_NAME"

echo ""
echo "Installed and started $SERVICE_NAME ($SELECTED_LABEL)."
echo ""
echo "Important reminders:"
echo "  1. Make sure you have opened $SELECTED_LABEL once in Desktop Mode and logged in."
if [ "$SELECTED_KIND" = "vesktop" ]; then
  echo "  2. In Vesktop settings, make sure Discord Rich Presence (arRPC) is enabled."
fi
echo ""
echo "Useful commands:"
echo "  Status:    systemctl --user status $SERVICE_NAME"
echo "  Logs:      journalctl --user -u $SERVICE_NAME -n 25 -f"
echo "  Uninstall: ./setup-deck-discord.sh --uninstall"
