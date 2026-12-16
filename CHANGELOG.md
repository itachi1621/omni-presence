# Changelog

All notable changes to **Omni Presence** (`itachi1621/omni-presence`, evolved from `JustTemmie/steam-presence`) are documented here.

## [v1.1.1] - 2026-12-16
- **Improved RetroArch `cmdline` & Libretro boxart matching**:
  - Resolves console system & boxart from ROM file extensions (`.gba`, `.sfc`, `.nds`, `.n64`, etc.), RetroArch `-L <core>_libretro.so` core arguments, and spaced/deeply nested folder names (e.g. `Game Boy Advance`), showing `Playing on RetroArch (GBA)` even without UDP enabled.
  - Normalized No-Intro inverted articles (`"Legend of Zelda, The - ..."` vs `"The Legend of Zelda - ..."`) in Libretro boxart index matching so human-named ROMs match No-Intro boxart reliably across all 26 console libraries.

## [v1.1.0] - 2026-12-15
- **Full RPCS3 (PS3) support (`PARAM.SFO`, Title IDs & GUI launches)**: Added a pure-Python `PARAM.SFO` parser to resolve official PS3 game titles for installed PSN/PKG Title-ID CLI launches (`rpcs3 --no-gui NPUB30932`), `EBOOT.BIN` paths, and direct RPCS3 GUI launches (via `proc.open_files()`), with automatic `Sony_-_PlayStation_3` Libretro boxart.

## [v1.0.0] - 2026-12-15 (Omni Presence Standalone Launch)
- Rebranded from the `itachi1621/steam-presence` fork into standalone **`itachi1621/omni-presence`** with updated **OMNI PRESENCE** banner, Docker/GHCR image (`ghcr.io/itachi1621/omni-presence`), update checker, and full MIT attribution to `JustTemmie/steam-presence`.
- Includes everything from `v2.2.0` below!

## [v2.2.0] - 2026-12-14 (as `steam-presence` fork)

### Added
- **Self-diagnostic mode (`python3 main.py --doctor`)**: Pass/warn/fail health check covering Python, `pypresence`, `config.json`, Steam Web API & profile visibility, Discord IPC socket, RetroArch UDP & Flatpak override, and LAN Relay.
- **Heroic Games Launcher & Lutris detection (`LAUNCHERS`)**: Automatically detects Epic, GOG, Amazon, sideloaded Heroic games, and Lutris games (native + Flatpak) on Linux and Steam Deck.
- **Windows auto-startup (`install.bat` / `uninstall.bat`)**: Silent background startup via `pythonw.exe` and Windows Startup folder, plus UTF-8 file I/O and `data/steam-presence.log` logging when stdout is absent.
- **LAN Relay mode (`RELAY` / `--relay-server`)**: Headless watcher mode for Steam Deck (no Discord/Vesktop needed on the Deck) that forwards active RetroArch/EmuDeck/Heroic/Lutris games over LAN to a desktop running Discord.
- **Adaptive polling (`POLLING`)**: Polls faster while playing (`ACTIVE_INTERVAL: 15s`) and slows down while idle (`IDLE_INTERVAL: 45s`) to save battery and API calls.
- **Multi-arch GHCR Docker publish workflow**: Publishes `linux/amd64` and `linux/arm64` images to `ghcr.io/itachi1621/steam-presence` on `v*` release tags.
- **GitHub Issue Templates & `CHANGELOG.md`**.

### Improved
- **Lighter EmuDeck process scanning**: Checks `proc.name()` first and only reads `/proc/<pid>/cmdline` for matching emulators, AppImages, and known wrappers (~95% fewer `/proc` reads).

---

## [v2.1.2] - 2026-12-14
- Added automatic, non-destructive legacy `config.json` migration (`setupwizard.py --migrate` triggered by `installer.sh`), saving a `config.json.bak` backup.
- Added revamped README banner, retro-to-modern progression GIF, and swappable showcase carousel GIF (`readmeimages/build_showcase.py`).

## [v2.1.1] - 2026-12-14
- Added `setupwizard.sh` (Linux / Steam Deck / macOS) and `setupwizard.bat` (Windows) launchers.

## [v2.1.0] - 2026-12-14
- Added stdlib-only interactive `setupwizard.py` with local Steam `loginusers.vdf` auto-detection, vanity URL resolution, headless SSH browser handling, live credential validation, and SteamOS hints in `installer.sh`.

## [v2.0.3] - 2026-12-12
- Added case-insensitive & region-tolerant Libretro `Named_Boxarts` tree index fallback (fixes mismatches like `Team ProtoMan` vs `Team Protoman`).
- Added Python unit test suite, shell script tests, and GitHub Actions CI.

## [v2.0.2] - 2026-12-12
- Added Vesktop AppImage auto-detection and dynamic newest-version resolution in `setup-deck-discord.sh`.

## [v2.0.1] - 2026-12-12
- Added `setup-deck-discord.sh` for SteamOS Gaming Mode background Vesktop/Discord with Gamescope display wait and Flatpak Vesktop `user-tmpfiles.d` IPC socket bridge.
- Added automatic `org.libretro.RetroArch` Flatpak `discord-ipc-0` override in `installer.sh` and `setup-deck-discord.sh`.

## [v2.0.0] - 2026-12-12
- Added RetroArch UDP detection, standalone EmuDeck ROM detection, and automatic Libretro Thumbnails console boxart (26 systems).
- Added Discord API v10 persisted 12-hour cache, `pypresence >= 4.6.0` title overrides & clickable Steam URLs, RPC auto-reconnect, single pooled TLS session, `mtime` config reloading, and Docker support.
