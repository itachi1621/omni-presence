#!/usr/bin/env bash
set -euo pipefail

# Prevent running as root
if [ "$(id -u)" -eq 0 ]; then
  echo "Error: Do not run this script as root. Run it as your regular user."
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "This will stop and remove the omni-presence background service and delete:"
echo "  $SCRIPT_DIR/venv"
echo "(Your config.json and data/ folder will be kept.)"
read -r -p "Press Enter to continue or Ctrl+C to cancel..."
echo ""

if [[ "$OSTYPE" == "linux-gnu"* || "$OSTYPE" == "linux" ]]; then
  echo "Stopping and removing systemd user service..."
  for svc in "omni-presence.service" "steam-presence.service"; do
    SERVICE_FILE="$HOME/.config/systemd/user/$svc"
    systemctl --user stop "$svc" 2>/dev/null || true
    systemctl --user disable "$svc" 2>/dev/null || true
    rm -f "$SERVICE_FILE"
    systemctl --user reset-failed "$svc" 2>/dev/null || true
  done
  systemctl --user daemon-reload

elif [[ "$OSTYPE" == "darwin"* ]]; then
  echo "Stopping and removing macOS LaunchAgent..."
  PLIST_DIR="$HOME/Library/LaunchAgents"

  # Remove current and legacy plists if present
  for label in "com.github.itachi1621.omni-presence.plist" "com.github.itachi1621.steam-presence.plist" "com.github.justtemmie.steam-presence.plist"; do
    PLIST="$PLIST_DIR/$label"
    if [ -f "$PLIST" ]; then
      launchctl unload "$PLIST" 2>/dev/null || true
      rm -f "$PLIST"
    fi
  done

  # Clean up wrapper scripts and macOS log files if present
  rm -f "$SCRIPT_DIR/omni-presence" "$SCRIPT_DIR/steam-presence"
  rm -f "$SCRIPT_DIR/omni-presence.log" "$SCRIPT_DIR/omni-presence-error.log"
  rm -f "$SCRIPT_DIR/steam-presence.log" "$SCRIPT_DIR/steam-presence-error.log"

else
  echo "Unsupported OS ($OSTYPE). This script supports Linux and macOS only."
  exit 1
fi

if [ -d "$SCRIPT_DIR/venv" ]; then
  echo "Removing virtual environment..."
  rm -rf "$SCRIPT_DIR/venv"
fi

echo "Uninstallation completed. Delete $SCRIPT_DIR manually if you also want to remove config.json and data/."
