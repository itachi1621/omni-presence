#!/usr/bin/env bash
set -euo pipefail

# Prevent running as root
if [ "$(id -u)" -eq 0 ]; then
  echo "Error: Do not run this script as root. Run it as your regular user."
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -f "$SCRIPT_DIR/main.py" ]; then
  echo "Error: main.py not found in $SCRIPT_DIR"
  exit 1
fi

if [ ! -f "$SCRIPT_DIR/config.json" ]; then
  if [ -t 0 ] && [ -f "$SCRIPT_DIR/setupwizard.py" ]; then
    echo "config.json not found. Launching setupwizard.py..."
    python3 "$SCRIPT_DIR/setupwizard.py"
  fi
elif [ -f "$SCRIPT_DIR/setupwizard.py" ]; then
  echo "Checking config.json for any new template options..."
  python3 "$SCRIPT_DIR/setupwizard.py" --migrate
fi

if [ ! -f "$SCRIPT_DIR/config.json" ]; then
  echo "Error: config.json not found in $SCRIPT_DIR"
  echo "Run 'python3 setupwizard.py' (or copy exampleconfig.json to config.json), then re-run this script."
  exit 1
fi

# Ensure data directory and expected files exist
mkdir -p "$SCRIPT_DIR/data"
for file in games.txt icons.txt customGameIDs.json meta.json; do
  if [ ! -e "$SCRIPT_DIR/data/$file" ]; then
    echo "Creating data/$file"
    case "$file" in
      customGameIDs.json) echo "{}" > "$SCRIPT_DIR/data/$file" ;;
      meta.json) echo '{"structure-version": "1"}' > "$SCRIPT_DIR/data/$file" ;;
      *) touch "$SCRIPT_DIR/data/$file" ;;
    esac
  fi
done

echo "Setting up virtual environment in $SCRIPT_DIR/venv..."
if [ ! -d "$SCRIPT_DIR/venv" ]; then
  python3 -m venv "$SCRIPT_DIR/venv"
fi

"$SCRIPT_DIR/venv/bin/python" -m pip install --upgrade pip wheel
if [ -f "$SCRIPT_DIR/requirements.txt" ]; then
  "$SCRIPT_DIR/venv/bin/python" -m pip install -r "$SCRIPT_DIR/requirements.txt"
fi
"$SCRIPT_DIR/venv/bin/python" -m pip install --upgrade "pypresence>=4.6.0"

if [[ "$OSTYPE" == "linux-gnu"* || "$OSTYPE" == "linux" ]]; then
  # Work around RetroArch Flatpak's xdg-run/discord-ipc-0:create bug, which fails
  # to launch once Discord/Vesktop creates the real IPC socket (or blocks Discord
  # by creating an empty directory at discord-ipc-0 first).
  if command -v flatpak >/dev/null 2>&1 && flatpak info org.libretro.RetroArch >/dev/null 2>&1; then
    echo "Detected RetroArch Flatpak; applying discord-ipc-0 override..."
    flatpak override --user --nofilesystem=xdg-run/discord-ipc-0 org.libretro.RetroArch || true
    IPC_PATH="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/discord-ipc-0"
    if [ -d "$IPC_PATH" ] && [ ! -S "$IPC_PATH" ]; then
      echo "Removing stale empty directory at $IPC_PATH..."
      rmdir "$IPC_PATH" 2>/dev/null || true
    fi
  fi

  echo "Configuring systemd user service for Linux..."
  SERVICE_DIR="$HOME/.config/systemd/user"
  SERVICE_FILE="$SERVICE_DIR/omni-presence.service"
  mkdir -p "$SERVICE_DIR"

  # Cleanly disable legacy steam-presence.service if upgrading from the old fork
  if [ -f "$SERVICE_DIR/steam-presence.service" ]; then
    echo "Stopping legacy steam-presence.service..."
    systemctl --user stop steam-presence.service 2>/dev/null || true
    systemctl --user disable steam-presence.service 2>/dev/null || true
    rm -f "$SERVICE_DIR/steam-presence.service"
  fi

  cat > "$SERVICE_FILE" <<EOF
[Unit]
Description=Omni Presence - Discord rich presence for Steam, Emulators, and Launchers
Documentation=https://github.com/itachi1621/omni-presence
After=graphical-session.target

[Service]
Type=simple
WorkingDirectory=${SCRIPT_DIR}
ExecStart=${SCRIPT_DIR}/venv/bin/python -u ${SCRIPT_DIR}/main.py
Nice=19
NoNewPrivileges=true
SuccessExitStatus=130 143
Restart=on-failure
RestartSec=10

[Install]
WantedBy=default.target
EOF

  systemctl --user daemon-reload
  systemctl --user enable --now omni-presence.service
  systemctl --user restart omni-presence.service

  echo "Service installed and started. Check logs with:"
  echo "  journalctl --user -u omni-presence.service -n 25 -f"

  if [ -f /etc/os-release ] && grep -qi "steamos" /etc/os-release && [ ! -f "$SERVICE_DIR/omni-presence-discord.service" ]; then
    echo ""
    echo "SteamOS detected! To run Vesktop or Discord automatically in Gaming Mode, run:"
    echo "  ./setup-deck-discord.sh"
  fi

elif [[ "$OSTYPE" == "darwin"* ]]; then
  echo "Configuring launchd agent for macOS..."
  PLIST_DIR="$HOME/Library/LaunchAgents"
  PLIST="$PLIST_DIR/com.github.itachi1621.omni-presence.plist"
  mkdir -p "$PLIST_DIR"

  cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.github.itachi1621.omni-presence</string>
    <key>WorkingDirectory</key>
    <string>${SCRIPT_DIR}</string>
    <key>ProgramArguments</key>
    <array>
        <string>${SCRIPT_DIR}/venv/bin/python</string>
        <string>-u</string>
        <string>${SCRIPT_DIR}/main.py</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <dict>
        <key>SuccessfulExit</key>
        <false/>
    </dict>
    <key>StandardOutPath</key>
    <string>${SCRIPT_DIR}/omni-presence.log</string>
    <key>StandardErrorPath</key>
    <string>${SCRIPT_DIR}/omni-presence-error.log</string>
</dict>
</plist>
EOF

  launchctl unload "$PLIST" 2>/dev/null || true
  launchctl load "$PLIST"
  echo "LaunchAgent installed and started."

else
  echo "Unsupported OS ($OSTYPE). This installer supports Linux and macOS."
  exit 1
fi

echo "Done."
