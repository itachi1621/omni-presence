#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "==> Checking shell script syntax..."
for script in installer.sh uninstall.sh setup-deck-discord.sh setupwizard.sh; do
  bash -n "$REPO_ROOT/$script"
  echo "  OK: $script"
done

TMP_TEST="$(mktemp -d)"
trap 'rm -rf "$TMP_TEST"' EXIT

# --- Test 1: Flatpak Vesktop + RetroArch Flatpak override + stale empty dir + uninstall ---
echo "==> Testing setup-deck-discord.sh (Flatpak Vesktop + RetroArch)..."
T1="$TMP_TEST/flatpak"
mkdir -p "$T1/bin" "$T1/home" "$T1/run/discord-ipc-0"

for cmd in bash sh id stat basename dirname cat mkdir rm rmdir chmod printf seq sleep touch; do
  ln -s "$(command -v "$cmd")" "$T1/bin/$cmd"
done

cat > "$T1/bin/flatpak" <<'EOF'
#!/usr/bin/env bash
if [ "$1" = "info" ]; then
  case "$2" in
    dev.vencord.Vesktop|org.libretro.RetroArch) exit 0 ;;
    *) exit 1 ;;
  esac
fi
exit 0
EOF
cat > "$T1/bin/systemctl" <<'EOF'
#!/usr/bin/env bash
exit 0
EOF
cat > "$T1/bin/systemd-tmpfiles" <<'EOF'
#!/usr/bin/env bash
exit 0
EOF
chmod +x "$T1/bin/flatpak" "$T1/bin/systemctl" "$T1/bin/systemd-tmpfiles"

HOME="$T1/home" XDG_RUNTIME_DIR="$T1/run" PATH="$T1/bin" \
  "$REPO_ROOT/setup-deck-discord.sh" --vesktop >/dev/null

test ! -d "$T1/run/discord-ipc-0"
grep -q "dev.vencord.Vesktop/xdg-run/discord-ipc-0" "$T1/home/.config/user-tmpfiles.d/steam-presence-vesktop-rpc.conf"
bash -n "$T1/home/.local/bin/steam-presence-discord-launch"
grep -q "ExecStart=$T1/home/.local/bin/steam-presence-discord-launch" "$T1/home/.config/systemd/user/steam-presence-discord.service"

HOME="$T1/home" XDG_RUNTIME_DIR="$T1/run" PATH="$T1/bin" \
  "$REPO_ROOT/setup-deck-discord.sh" --uninstall >/dev/null

test ! -f "$T1/home/.config/systemd/user/steam-presence-discord.service"
test ! -f "$T1/home/.local/bin/steam-presence-discord-launch"
test ! -f "$T1/home/.config/user-tmpfiles.d/steam-presence-vesktop-rpc.conf"
echo "  OK: Flatpak Vesktop + RetroArch + uninstall"

# --- Test 2: Vesktop AppImage detection + dynamic auto-update swap + uninstall ---
echo "==> Testing setup-deck-discord.sh (Vesktop AppImage dynamic resolution)..."
T2="$TMP_TEST/appimage"
mkdir -p "$T2/bin" "$T2/home/Downloads" "$T2/home/Applications" "$T2/run"

for cmd in bash sh id stat basename dirname cat mkdir rm rmdir chmod printf seq sleep touch; do
  ln -s "$(command -v "$cmd")" "$T2/bin/$cmd"
done

cat > "$T2/bin/flatpak" <<'EOF'
#!/usr/bin/env bash
if [ "$1" = "info" ] && [ "$2" = "org.libretro.RetroArch" ]; then exit 0; fi
if [ "$1" = "info" ]; then exit 1; fi
exit 0
EOF
cat > "$T2/bin/systemctl" <<'EOF'
#!/usr/bin/env bash
exit 0
EOF
chmod +x "$T2/bin/flatpak" "$T2/bin/systemctl"

cat > "$T2/home/Downloads/Vesktop-1.5.5.AppImage" <<'EOF'
#!/usr/bin/env bash
echo "V155:$*"
EOF
touch -d "2026-01-01" "$T2/home/Downloads/Vesktop-1.5.5.AppImage"

HOME="$T2/home" XDG_RUNTIME_DIR="$T2/run" PATH="$T2/bin" \
  "$REPO_ROOT/setup-deck-discord.sh" --vesktop >/dev/null

test ! -f "$T2/home/.config/user-tmpfiles.d/steam-presence-vesktop-rpc.conf"
OUT1="$(HOME="$T2/home" DISPLAY=":0" PATH="$T2/bin" "$T2/home/.local/bin/steam-presence-discord-launch")"
test "$OUT1" = "V155:--start-minimized"

cat > "$T2/home/Applications/Vesktop-1.5.6.AppImage" <<'EOF'
#!/usr/bin/env bash
echo "V156:$*"
EOF
touch -d "2026-06-01" "$T2/home/Applications/Vesktop-1.5.6.AppImage"

OUT2="$(HOME="$T2/home" DISPLAY=":0" PATH="$T2/bin" "$T2/home/.local/bin/steam-presence-discord-launch")"
test "$OUT2" = "V156:--start-minimized"
test -x "$T2/home/Applications/Vesktop-1.5.6.AppImage"

HOME="$T2/home" XDG_RUNTIME_DIR="$T2/run" PATH="$T2/bin" \
  "$REPO_ROOT/setup-deck-discord.sh" --uninstall >/dev/null

test ! -f "$T2/home/.local/bin/steam-presence-discord-launch"
test ! -f "$T2/home/.config/systemd/user/steam-presence-discord.service"
echo "  OK: Vesktop AppImage dynamic resolution + uninstall"

echo "All shell script tests passed!"
