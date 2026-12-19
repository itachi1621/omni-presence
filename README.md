<div align="center">

![Omni Presence Banner](readmeimages/banner.png)

# Omni Presence

**All-in-one Discord Rich Presence for Steam, Steam Deck, RetroArch, EmuDeck, Heroic, Lutris, and local apps.**

*Originally evolved from [JustTemmie/steam-presence](https://github.com/JustTemmie/steam-presence)*

<p>
  <a href="https://omni.zerosystems.org">
    <img src="https://img.shields.io/badge/Website-omni.zerosystems.org-5865F2?style=for-the-badge&logo=cloudflarepages&logoColor=white" alt="Website" />
  </a>
  <a href="https://github.com/itachi1621/omni-presence/actions/workflows/ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/itachi1621/omni-presence/ci.yml?style=for-the-badge&logo=githubactions&logoColor=white&label=CI" alt="CI Status" />
  </a>
  <a href="https://github.com/itachi1621/omni-presence/releases/latest">
    <img src="https://img.shields.io/github/v/release/itachi1621/omni-presence?style=for-the-badge&logo=github" alt="Latest Release" />
  </a>
  <a href="https://github.com/itachi1621/omni-presence/commits/main">
    <img src="https://img.shields.io/github/last-commit/itachi1621/omni-presence?style=for-the-badge&logo=github" alt="Last Commit" />
  </a>
  <a href="https://github.com/itachi1621/omni-presence/stargazers">
    <img src="https://img.shields.io/github/stars/itachi1621/omni-presence?style=for-the-badge&logo=github" alt="GitHub Stars" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/github/license/itachi1621/omni-presence?style=for-the-badge" alt="License" />
  </a>
  <img src="https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20macOS%20%7C%20Windows-5865F2?style=for-the-badge" alt="Platforms" />
</p>

<p>
  <a href="#-highlights">Highlights</a> •
  <a href="#-showcase">Showcase</a> •
  <a href="#-how-it-works">How It Works</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-configuration">Configuration</a> •
  <a href="#-run-on-startup--docker">Auto-Start & Docker</a> •
  <a href="#-credits--license">Credits</a>
</p>

<br />

![Retro to Modern Discord Rich Presence Progression](readmeimages/progression.gif)

*From RetroArch handhelds and EmuDeck classics to modern Steam titles, automatically synced to Discord.*

</div>

---

## ✨ Highlights

Omni Presence expands on [JustTemmie/steam-presence](https://github.com/JustTemmie/steam-presence) with multi-launcher and emulator detection, automatic console boxart, Steam Deck Gaming Mode tooling, and Discord API v10 reliability:

| Improvement | Details |
| :--- | :--- |
| 🕹️ **RetroArch, EmuDeck, Heroic & Lutris** | Detects RetroArch ROMs (UDP `Playing`/`Paused`), standalone EmuDeck emulators (lightweight two-pass process scan), and Epic/GOG/Amazon/Lutris games via Heroic & Lutris. |
| 🩺 **Self-Diagnostics (`--doctor`) & LAN Relay** | Run `python3 main.py --doctor` for a full health check, or use LAN Relay mode (`--relay-server`) to run headless on a Steam Deck and push presence through a desktop Discord client. |
| ⚡ **Adaptive Polling & Windows Auto-Start** | Polls every 15s while playing and 45s when idle (`POLLING`), plus silent Windows auto-startup (`install.bat` / `uninstall.bat`) and multi-arch GHCR Docker images. |
| 🎨 **Automatic Console Boxart (Libretro Thumbnails)** | Fetches official boxart for emulated games across 26 console libraries with **no API key required**, caching results in `data/icons.txt`. |
| 🏷️ **Real Game Titles & Clickable Steam Links** | Uses `pypresence >= 4.6.0` (`name`, `status_display_type`, `large_url`, `details_url`) so unlisted or emulated games display their **actual title** and Steam games have clickable artwork linking to the store page. |
| ⚡ **Discord API v10 & Persisted 12-Hour Cache** | Migrated to Discord's `v10` endpoints and persists Discord's detectable games catalog to `data/discord_cache.json` for 12 hours, matching by **Steam App ID (`third_party_skus`)** first and normalized titles/aliases second. |
| 🔒 **Single Persistent HTTP/TLS Session & RPC Auto-Reconnect** | Reuses a pooled `requests.Session` with automatic retries/backoff and automatically reconnects to Discord IPC if Discord restarts or the system wakes from sleep. |
| 📂 **Smarter File Reading** | Tracks modification timestamps (`mtime`) so `config.json` and `data/customGameIDs.json` are only re-read from disk when they actually change. |
| 🌍 **Localized Steam Store Pricing** | Supports `STEAM_STORE_REGION` (e.g. `us`, `gb`, `eu`, `ca`, `jp`) for the Steam store button, showing live discounts while ignoring `0%` discounts. |
| 🧙 **Interactive Setup Wizard (`setupwizard.py`)** | Auto-detects your local Steam account (`loginusers.vdf`), resolves Steam profile URLs/vanity names, opens the API key page, validates your key & profile visibility live, and writes `config.json` automatically. |
| 🐳 **Docker & Service Recovery** | Includes `Dockerfile` + `docker-compose.yml` for Linux hosts, plus `Restart=on-failure` (`RestartSec=10`) in `omni-presence.service` and `installer.sh`. |

---

## 🎯 Features

- 🎮 **Steam -> Discord Rich Presence**: Automatically syncs your active Steam game, elapsed playtime, and cover art to Discord.
- 🕹️ **RetroArch & EmuDeck Emulators**: Live RetroArch UDP tracking and standalone EmuDeck ROM detection, complete with automatic console boxart via Libretro Thumbnails.
- 💬 **Steam Enhanced Rich Presence**: Pulls in-game status details from Steam (e.g., *"Battling out of Elysium"* in Hades or *"Browsing Menus"* in BTD6).
- 🖼️ **High-Res Cover Art**: Supports [SteamGridDB](https://www.steamgriddb.com/) icons, Libretro Thumbnails boxart, Discord app icons, and Steam Store fallback artwork, all cached locally in `data/icons.txt`.
- 💻 **Local Applications & Games**: Detects locally running programs/games (like Minecraft or browsers) via process scanning.
- 🛒 **Store Button & Reviews**: Optionally displays Steam review scores and a clickable Steam Store button with localized pricing.
- 🎛️ **Live Config Reloading & Filtering**: Edit `config.json` on the fly without restarting, plus full `BLACKLIST`, `WHITELIST`, custom icons, custom Discord App IDs, and game overwrite support.
- 👥 **Multi-Account Support**: Monitor one or multiple Steam accounts in priority order.

---

## 📸 Showcase

<div align="center">

![Steam Presence Showcase](readmeimages/showcase.gif)

</div>

<details>
<summary>View individual static screenshots</summary>

| Steam Game Detection | RetroArch & Emulators |
| :---: | :---: |
| ![Playing BTD6 with Steam Presence](readmeimages/example1.png) | ![Playing GBA on RetroArch with Steam Presence](readmeimages/example4.png) |
| Playing *Bloons TD 6* with matched Discord game & cover art. | Live RetroArch detection with automatic console boxart from Libretro Thumbnails. |

| Store Art Fallback | Local App Detection |
| :---: | :---: |
| ![Playing Snake vs Snake with Steam Presence](readmeimages/example2.png) | ![Playing a local app](readmeimages/example3.png) |
| Niche titles fall back to Steam store art (and override the fallback title with `pypresence 4.6+`). | Tracking a locally running application outside of Steam. |

<div align="center">

![Steam Enhanced Rich Presence Example](https://user-images.githubusercontent.com/47639983/237048939-d08c1b01-f85a-40d5-928e-df3e88116063.png)

*Steam Enhanced Rich Presence in action (e.g. "Browsing Menus").*

</div>

</details>

---

## 🤔 How It Works

Discord's built-in game detection often struggles on **Linux** (games running through Proton/Wine frequently appear as generic wrappers like `pr-wrap`), and keeping Discord running constantly on a **Steam Deck** drains battery life.

**Steam Presence** solves this by querying the Steam Web API and pushing your status to a local Discord client, either on your gaming PC/Deck or on another always-on machine (desktop, Mac, or home server) where Discord is open.

```mermaid
flowchart LR
    A["🎮 Steam Deck / Gaming PC<br/>(Launches Game)"] --> B["☁️ Steam Web API"]
    B -->|"Adaptive poll"| C["🐍 omni-presence<br/>(PC / Mac / Server / Deck)"]
    C -->|"Local Discord RPC"| D["💬 Discord Client"]
    D --> E["👀 Friends see your<br/>Rich Presence"]
```

> [!NOTE]
> Discord RPC requires a running Discord desktop client on the **same machine** where `omni-presence` runs (unless using [LAN Relay](#adaptive-polling--lan-relay)). If you run `omni-presence` directly on a Steam Deck, Discord or Vesktop must remain open in the background; alternatively, use LAN Relay or run both `omni-presence` and Discord on another computer while gaming on your Deck.

---

## 📋 Requirements

- **Python 3.8+** and `pip`
- A **non-limited (verified) Steam account** (Steam requires at least $5 USD spent to generate a Web API key)
- Your Steam profile's **Game Details** set to **Public** and your Steam status set to **Online**
- **Discord desktop client** running on the host machine

---

## 🚀 Quick Start

### 1. Clone the repository

```sh
git clone https://github.com/itachi1621/omni-presence.git
cd omni-presence
```

### 2. Install dependencies

```sh
python3 -m pip install -r requirements.txt
```

> [!TIP]
> Using a virtual environment (or running `./installer.sh` on Linux/macOS) is recommended to keep dependencies isolated and ensure `pypresence == 4.6` is installed.

### 3. Create `config.json`

Run the interactive setup wizard (auto-detects your local Steam account, opens the Steam API key page, validates your credentials, and generates `config.json`):

```sh
# Linux / Steam Deck / macOS
./setupwizard.sh

# Windows (or double-click setupwizard.bat)
setupwizard.bat
```

*(You can also run `python3 setupwizard.py` directly on any platform.)*

<details>
<summary>Or create a minimal <code>config.json</code> manually</summary>

Copy `exampleconfig.json` or create `config.json` next to `main.py`:

```json
{
    "STEAM_API_KEY": "YOUR_STEAM_WEB_API_KEY",
    "USER_IDS": "YOUR_STEAMID64"
}
```

- Get your `STEAM_API_KEY` -> [Steam Web API Key](#steam-web-api-key)
- Find your `USER_IDS` -> [Steam User IDs](#steam-user-ids)

</details>

### 4. Run it

```sh
python3 main.py
```

When everything is configured properly, you will see `everything is ready!` in the console.

> [!TIP]
> Want it to start automatically on boot or run in a container? Jump to [Run on Startup & Docker](#-run-on-startup--docker) for Docker Compose, the Linux/macOS installer, `systemd` service, `cron`, or NixOS flake instructions.

---

## ⚙️ Configuration

`omni-presence` watches `config.json` for changes and reloads automatically with no restart required. You only need to include keys you want to change from the defaults.

<details>
<summary><strong>View full <code>config.json</code> with all defaults</strong></summary>

```json
{
    "STEAM_API_KEY": "STEAM_API_KEY",
    "USER_IDS": "USER_ID",

    "DISCORD_APPLICATION_ID": "869994714093465680",

    "FETCH_STEAM_RICH_PRESENCE": true,
    "FETCH_STEAM_REVIEWS": false,
    "ADD_STEAM_STORE_BUTTON": false,
    "STEAM_STORE_REGION": "us",

    "WEB_SCRAPE": false,

    "COVER_ART": {
        "STEAM_GRID_DB": {
            "ENABLED": false,
            "STEAM_GRID_API_KEY": "STEAM_GRID_API_KEY"
        },
        "USE_STEAM_STORE_FALLBACK": true
    },

    "LOCAL_GAMES": {
        "ENABLED": false,
        "LOCAL_DISCORD_APPLICATION_ID": "1062648118375616594",
        "GAMES": [
            "processName1",
            "processName2"
        ]
    },

    "EMULATORS": {
        "ENABLED": true,
        "RETROARCH_UDP_ENABLED": true,
        "RETROARCH_HOST": "127.0.0.1",
        "RETROARCH_PORT": 55355,
        "DETECT_STANDALONE_ROMS": true
    },

    "LAUNCHERS": {
        "ENABLED": true,
        "HEROIC": true,
        "LUTRIS": true
    },

    "POLLING": {
        "ACTIVE_INTERVAL": 15,
        "IDLE_INTERVAL": 45
    },

    "RELAY": {
        "MODE": "off",
        "HOST": "0.0.0.0",
        "PORT": 58420,
        "REMOTE_URL": "",
        "TOKEN": ""
    },

    "GAME_OVERWRITE": {
        "ENABLED": false,
        "NAME": "Breath of the Wild, now on Steam!",
        "SECONDS_SINCE_START": 0
    },

    "CUSTOM_ICON": {
        "ENABLED": false,
        "URL": "https://raw.githubusercontent.com/itachi1621/omni-presence/main/readmeimages/defaulticon.png",
        "TEXT": "Steam Presence on Discord"
    },

    "BLACKLIST": [
        "game1",
        "game2"
    ],

    "WHITELIST": []
}
```

</details>

### Quick Options Overview

| Category | Option | Default | Description |
| :--- | :--- | :--- | :--- |
| **Required** | [`STEAM_API_KEY`](#steam-web-api-key) | *Required* | Your Steam Web API key. |
| **Required** | [`USER_IDS`](#steam-user-ids) | *Required* | Single SteamID64, comma-separated string, or JSON array of IDs. |
| **Steam & Art** | [`FETCH_STEAM_RICH_PRESENCE`](#steam-rich-presence-reviews--store-button) | `true` | Fetch Steam's in-game enhanced rich presence text. |
| **Steam & Art** | [`FETCH_STEAM_REVIEWS`](#steam-rich-presence-reviews--store-button) | `false` | Display the game's Steam review rating & percentage. |
| **Steam & Art** | [`ADD_STEAM_STORE_BUTTON`](#steam-rich-presence-reviews--store-button) / [`STEAM_STORE_REGION`](#steam-rich-presence-reviews--store-button) | `false` / `"us"` | Add a clickable Steam Store button with localized price & discount. |
| **Steam & Art** | [`COVER_ART`](#cover-art) | SGDB `false`, Store `true` | Configure SteamGridDB artwork and Steam Store header fallback (Libretro boxart is automatic for emulators). |
| **Steam & Art** | [`CUSTOM_ICON`](#custom-icon) | `false` | Show a small custom badge icon in the bottom-right corner. |
| **Emulators & Local** | [`EMULATORS`](#retroarch--emudeck) | `true` | Detect RetroArch (UDP) and standalone EmuDeck emulators with automatic console boxart. |
| **Emulators & Local** | [`LAUNCHERS`](#heroic-games-launcher--lutris) | `true` | Auto-detect Epic, GOG, Amazon, and Lutris games on Linux / Steam Deck. |
| **Emulators & Local** | [`LOCAL_GAMES`](#local-games) | `false` | Track local non-Steam processes (e.g. Minecraft, browsers). |
| **Emulators & Local** | [`WEB_SCRAPE`](#non-steam-games-web-scraping) | `false` | Detect non-Steam games launched via Steam using `cookies.txt`. |
| **Performance & Relay** | [`POLLING`](#adaptive-polling--lan-relay) | `15s` / `45s` | Poll faster while playing (`ACTIVE_INTERVAL`) and slower when idle (`IDLE_INTERVAL`). |
| **Performance & Relay** | [`RELAY`](#adaptive-polling--lan-relay) | `"off"` | Forward Steam Deck emulator/launcher detections over LAN to a desktop running Discord. |
| **Filtering & Overrides** | [`BLACKLIST` / `WHITELIST`](#blacklist--whitelist) | `[]` | Hide specific games or allow only specific games. |
| **Filtering & Overrides** | [`GAME_OVERWRITE`](#game-overwrite) | `false` | Manually force a custom game title & elapsed time. |
| **Filtering & Overrides** | [`DISCORD_APPLICATION_ID`](#discord-application-id--custom-game-ids) | `"869994714093465680"` | Fallback Discord App ID (plus manual overrides in `data/customGameIDs.json`). |

---

### 1. Required Settings

#### Steam Web API Key

1. Log in and register a key at [steamcommunity.com/dev/apikey](https://steamcommunity.com/dev/apikey).
2. The **Domain Name** field does not matter: anything like `127.0.0.1` or `github.com` works fine.
3. Paste the generated key into `STEAM_API_KEY`.

#### Steam User IDs

`USER_IDS` expects your **17-digit SteamID64** (not your vanity URL or display name).

The quickest way to look it up manually is via [SteamDB Calculator](https://steamdb.info/calculator/): paste your profile URL and copy the **SteamID** row (or just run `./setupwizard.sh` to auto-detect it):

![Finding your SteamID64 with SteamDB](readmeimages/steamDB.png)

> [!TIP]
> You can track **multiple Steam accounts** using either a comma-separated string (`"id1,id2"`) or a JSON array (`["id1", "id2"]`). Accounts are checked in order.

---

### 2. Steam Display & Artwork

#### Steam Rich Presence, Reviews & Store Button

- **`FETCH_STEAM_RICH_PRESENCE`** (default `true`): Pulls Steam's enhanced rich presence text (e.g. current level, menu, or match status) from your Steam miniprofile for games that support it.
- **`FETCH_STEAM_REVIEWS`** (default `false`): Displays the game's Steam review summary (e.g. `Overwhelmingly Positive - 97.45%`).
- **`ADD_STEAM_STORE_BUTTON`** (default `false`): Adds a button linking to the game's Steam Store page with its live price (or `Free`) and active discount percentage.
- **`STEAM_STORE_REGION`** (default `"us"`): Any 2-letter Steam store country code (e.g. `"gb"`, `"ca"`, `"de"`, `"jp"`, `"au"`) to localize currency and pricing.

#### Cover Art

Cover art is resolved in this order:
1. Local cache (`data/icons.txt`)
2. **SteamGridDB** (if enabled)
3. **Libretro Thumbnails** (automatic for emulated games across 26 console libraries, no API key needed)
4. **Discord** official game icon (when a Discord App ID was matched)
5. **Steam Store** header image fallback (if `USE_STEAM_STORE_FALLBACK` is `true`)

- **SteamGridDB (optional):** Generate an API key at [steamgriddb.com/profile/preferences/api](https://www.steamgriddb.com/profile/preferences/api), set `COVER_ART.STEAM_GRID_DB.ENABLED` to `true`, and paste your key into `STEAM_GRID_API_KEY`.
- **Customizing cached icons (`data/icons.txt`):** Any fetched SteamGridDB or Libretro icon is saved to `data/icons.txt`. Override any game manually using `game name=image_url||optional hover text`:
  ```text
  hades=https://cdn2.steamgriddb.com/file/sgdb-cdn/icon/fe50ae64d08d4f8245aaabc55d1baf79/32/80x80.png||Art by DIGGRID on SteamGrid DB
  deep rock galactic=https://cdn2.steamgriddb.com/file/sgdb-cdn/icon/fb508ef074ee78a0e58c68be06d8a2eb/32/256x256.png||Art by darklinkpower on SteamGrid DB
  ```

#### Custom Icon

Adds a small badge image to the bottom-right corner of the Rich Presence cover art:

```json
"CUSTOM_ICON": {
    "ENABLED": true,
    "URL": "https://raw.githubusercontent.com/itachi1621/omni-presence/main/readmeimages/defaulticon.png",
    "TEXT": "Steam Presence on Discord"
}
```

---

### 3. Emulators & Local Apps

#### RetroArch & EmuDeck

Emulator detection is **enabled by default** (`"EMULATORS": { "ENABLED": true }`) and runs whenever no Steam game is active (or when Steam reports RetroArch / ES-DE).

- **RetroArch (UDP detection - optional for ES-DE/SRM):** ROMs launched from ES-DE or Steam ROM Manager are already detected via `cmdline`. Enabling RetroArch's Network Command Interface is optional and adds live `Playing` / `Paused` status plus detection when opening or switching ROMs inside RetroArch's menu:
  1. In RetroArch, go to **Settings -> Network -> Network Commands** and toggle it **ON** (or set `network_cmd_enable = "true"` in `retroarch.cfg`).
  2. Save your configuration (**Main Menu -> Configuration File -> Save Current Configuration**) and restart RetroArch.
  3. Optional test while RetroArch is running:
     ```sh
     echo -n "GET_STATUS" | nc -u -w1 127.0.0.1 55355
     ```
- **RetroArch Flatpak fix (EmuDeck / Linux):** The `org.libretro.RetroArch` Flatpak manifest includes `xdg-run/discord-ipc-0:create`, which causes RetroArch to fail to launch (`bwrap: Destination is not a file /run/user/1000/discord-ipc-0`) once Discord/Vesktop is running (or blocks Discord if RetroArch runs first and creates an empty directory there). Running `./installer.sh` applies this fix automatically; if you installed manually, run once:
  ```sh
  flatpak override --user --nofilesystem=xdg-run/discord-ipc-0 org.libretro.RetroArch
  rmdir "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/discord-ipc-0" 2>/dev/null || true
  ```
- **Standalone EmuDeck emulators:** Games launched via **ES-DE** or **Steam ROM Manager** are detected automatically for `PCSX2`, `Dolphin` (GameCube/Wii), `PrimeHack`, `DuckStation`, `PPSSPP`, `RPCS3` (disc dumps, installed PKG Title IDs, and GUI launches via `PARAM.SFO`), `Cemu`, `Azahar`, `Citra`, `Lime3DS`, `Ryujinx`, `Ryubing`, `Eden`, `Citron`, `Suyu`, `Yuzu`, `melonDS`, `mGBA`, `RMG`, `xemu`, `Xenia`, `Flycast`, `Vita3K`, `shadPS4`, and `ScummVM`.
- **Artwork & caveats:**
  - Console boxart is fetched automatically from `libretro-thumbnails` (no API key needed) and cached in `data/icons.txt`. For Switch games or custom artwork, enable SteamGridDB under [Cover Art](#cover-art).
  - Process scanning (`DETECT_STANDALONE_ROMS`) requires `omni-presence` to run on the same device as the emulators.
  - Opening most standalone emulators' GUIs directly to pick a game (aside from RPCS3 and RetroArch UDP), or launching Vita3K games by Title ID without a ROM path, cannot be detected via `cmdline`.

#### Heroic Games Launcher & Lutris

Enabled by default (`"LAUNCHERS": { "ENABLED": true, "HEROIC": true, "LUTRIS": true }`) on Linux and Steam Deck:

- **Heroic Games Launcher** (native & Flatpak): Reads installed Epic, GOG, Amazon, and sideloaded games from Heroic's config and detects them automatically while running.
- **Lutris** (native & Flatpak): Reads installed games from Lutris's `pga.db` (read-only) and matches running Wine/Proton/native game processes.

#### Adaptive Polling & LAN Relay

- **Adaptive Polling (`POLLING`):** Polls every `15` seconds while actively playing (`ACTIVE_INTERVAL`) for snappy game switches and Steam Rich Presence updates, and backs off to `45` seconds when idle (`IDLE_INTERVAL`) to save battery on Steam Deck.
- **LAN Relay (`RELAY`) for Steam Deck battery savers:** Don't want Discord or Vesktop running on your Steam Deck at all?
  1. On your **Steam Deck**, run `python3 main.py --relay-server` (or set `"RELAY": { "MODE": "server", "TOKEN": "optional-secret" }`). No Discord client is needed on the Deck.
  2. On your **desktop PC / Mac / server** (where Discord IS running), set `"RELAY": { "MODE": "client", "REMOTE_URL": "http://<DECK_IP>:58420", "TOKEN": "optional-secret" }`.
  3. Whenever you play a RetroArch, EmuDeck, Heroic, or Lutris game on your Deck, your desktop automatically displays it on Discord (with Libretro boxart!).

#### Diagnostics (`--doctor`)

Run a quick health check anytime (secrets are never printed):

```sh
python3 main.py --doctor
```

Checks Python & `pypresence` capabilities, `config.json`, Steam Web API & profile visibility, Discord IPC socket reachability, RetroArch UDP & Flatpak override status, and LAN relay connectivity.

#### Local Games

Scan for locally running games or applications outside of Steam by setting `LOCAL_GAMES.ENABLED` to `true`:

- **`LOCAL_DISCORD_APPLICATION_ID`**: Fallback Discord App ID for local apps (default `"1062648118375616594"`, or create your own at the [Discord Developer Portal](https://discord.com/developers/applications/)).
- **`GAMES`**: Case-insensitive process names to watch for (`["minesweeper", "firefox-bin"]` on Linux/macOS, `["osu!.exe", "firefox.exe"]` on Windows). Run `python3 runningApps.py` to list currently running process names.
- **Display names (`data/games.txt`):** Map raw process names to clean display names:
  ```text
  firefox-bin=Firefox Web Browser
  steam=Steam Store
  ```

#### Non-Steam Games (Web Scraping)

> [!WARNING]
> Steam's Web API does not expose non-Steam games. Enabling `WEB_SCRAPE` works around this by scraping your Steam profile page using exported session cookies, which typically expire after **~1 week** and must be refreshed periodically.

1. Install the [cookies.txt Firefox add-on](https://addons.mozilla.org/en-US/firefox/addon/cookies-txt/).
2. Visit your Steam profile while logged in, export the cookies as `cookies.txt`, and place it in the same directory as `main.py`.
3. Set `"WEB_SCRAPE": true` in `config.json`.

> [!NOTE]
> If you monitor multiple Steam accounts, web scraping can detect non-Steam games for any listed user who is friends with the cookie's account.

---

### 4. Filtering & Overrides

#### Blacklist & Whitelist

Both lists are **case-insensitive** and match the full game name:

- **`BLACKLIST`**: Games listed here will never trigger Discord Rich Presence.
- **`WHITELIST`**: When non-empty, **only** games listed here will trigger Discord Rich Presence. Leave as `[]` to allow all games.

```json
"BLACKLIST": [
    "Hades",
    "Deep Rock Galactic"
],
"WHITELIST": []
```

#### Game Overwrite

Force a specific game name to appear on your Discord profile even when nothing is running:

```json
"GAME_OVERWRITE": {
    "ENABLED": true,
    "NAME": "Hollow Knight: Silksong",
    "SECONDS_SINCE_START": 0
}
```

- `SECONDS_SINCE_START`: Offset elapsed time in seconds (e.g. `7200` to show 2 hours played; capped at 24 hours by Discord).

#### Discord Application ID & Custom Game IDs

- **`DISCORD_APPLICATION_ID`**: Fallback Discord app when a game isn't in Discord's catalog (default `"869994714093465680"`). With `pypresence >= 4.6.0`, Omni Presence automatically overrides the displayed name with the actual game title, though you can still create your own fallback app at the [Discord Developer Portal](https://discord.com/developers/applications/).
- **`data/customGameIDs.json`**: Manually map any Steam or local game to a specific Discord Application ID (checked before Discord's catalog and automatically reloaded on save):

```json
{
    "Firefox": 1065236154477203456,
    "Godot Engine": 1065241036932268073,
    "Beaver Clicker": 1065249144853254245
}
```

<details>
<summary>Where to find the Application ID in Discord's Developer Portal</summary>

![Discord Developer Portal Application ID](https://user-images.githubusercontent.com/47639983/213175355-a082bfc3-3083-4e76-9747-d2cda4f18790.png)

</details>

---

### 5. Data & Cache Files (`data/`)

On first run, `omni-presence` manages runtime caches and custom mappings inside `data/`:

| File | Purpose |
| :--- | :--- |
| `data/icons.txt` | Cached SteamGridDB & Libretro boxart URLs (editable for manual icon overrides). |
| `data/games.txt` | Process name -> display name mappings for `LOCAL_GAMES`. |
| `data/customGameIDs.json` | Manual game name -> Discord Application ID overrides (auto-reloaded on save). |
| `data/discord_cache.json` | 12-hour local cache of Discord's detectable games list & Steam SKU links. |
| `data/meta.json` | Internal folder structure version metadata. |

---

## 🔄 Run on Startup & Docker

### Docker (Linux)

A `Dockerfile` and `docker-compose.yml` are included, and multi-arch images (`linux/amd64`, `linux/arm64`) are published automatically to `ghcr.io/itachi1621/omni-presence:latest` on each release tag.

1. Create your `config.json` in the repository directory (`./setupwizard.sh`).
2. Start the container using your host user's `UID` and `GID` (so it has permission to access Discord's IPC socket and write to `./data`):
   ```sh
   UID=$(id -u) GID=$(id -g) docker compose up -d --build
   ```
   *(Or replace `build: .` with `image: ghcr.io/itachi1621/omni-presence:latest` to pull the prebuilt image without building locally.)*
3. Check logs:
   ```sh
   docker compose logs -f
   ```
4. Stop and remove the container:
   ```sh
   docker compose down
   ```

> [!NOTE]
> `docker-compose.yml` uses `network_mode: host` (so RetroArch's UDP port `127.0.0.1:55355` is reachable) and `pid: host` (so `LOCAL_GAMES`, Heroic/Lutris, and standalone EmuDeck emulators can be detected). If you only track Steam games, you can remove `pid: host` from `docker-compose.yml`. If you enable `WEB_SCRAPE`, uncomment the `./cookies.txt` volume mount in `docker-compose.yml`.

### Automatic Installer (Windows)

Double-click **`install.bat`** (or run it from Command Prompt). It will:
1. Run `setupwizard.py` if `config.json` is missing (or migrate an existing `config.json` safely).
2. Create a Python virtual environment and install `requirements.txt`.
3. Add a silent `pythonw.exe` shortcut (`OmniPresence.lnk`) to your Windows Startup folder (no console window, no admin rights required) and start it immediately. Logs are saved to `data/omni-presence.log`.

To stop and remove it later, double-click **`uninstall.bat`**.

### Automatic Installer (Linux & macOS)

Make sure `config.json` exists in the repo folder, then run:

```sh
./installer.sh
```

This creates a Python virtual environment, installs dependencies from `requirements.txt`, applies the RetroArch Flatpak `discord-ipc-0` override if `org.libretro.RetroArch` is installed, and configures auto-start (`systemd --user` on Linux or `launchd` on macOS).

To remove the background service and virtual environment later:

```sh
./uninstall.sh
```

### Steam Deck / Gaming Mode

- **A logged-in Discord client must be running in Gaming Mode:** SteamOS Gaming Mode (Gamescope) ignores `~/.config/autostart`, so Discord or Vesktop will not start automatically in the background. Without a running Discord client on the Deck, `omni-presence` will detect EmuDeck ROMs locally but fail with `Connection refused` on `discord-ipc-0`.
  - **Automatic setup (recommended):** Log in to **Vesktop** (recommended, lighter on battery/RAM) or **Discord** once in Desktop Mode, then run:
    ```sh
    ./setup-deck-discord.sh
    ```
    This auto-detects Vesktop or Discord (Flatpak, native, or Vesktop AppImages in `~/Applications` / `~/Downloads` resolved dynamically across updates), sets up `omni-presence-discord.service` to run minimized in the background on boot (with display detection for Gamescope and the `user-tmpfiles.d` IPC socket bridge for Flatpak Vesktop), and applies the RetroArch Flatpak fix automatically. You can also pass `--vesktop`, `--discord`, or `--uninstall` to remove it later.
  - **Manual alternative:** Add Discord or Vesktop as a non-Steam app in Steam and launch it before starting a game in Gaming Mode.
- **RetroArch Flatpak conflict:** EmuDeck installs RetroArch via Flatpak (`org.libretro.RetroArch`), which breaks when Discord's IPC socket exists unless overridden. Both `./installer.sh` and `./setup-deck-discord.sh` fix this automatically, or you can apply it manually with:
  ```sh
  flatpak override --user --nofilesystem=xdg-run/discord-ipc-0 org.libretro.RetroArch
  rmdir "${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/discord-ipc-0" 2>/dev/null || true
  ```
- **RetroArch `network_cmd_enable` is optional:** If you launch games via ES-DE or Steam ROM Manager, `cmdline` detection works without changing `retroarch.cfg`. Turn on `network_cmd_enable = "true"` only if you also want live `Playing` / `Paused` status or in-menu ROM switching.

### Manual `systemd` Service (Linux / Steam Deck)

See the step-by-step instructions inside [`omni-presence.service`](omni-presence.service). It includes automatic crash recovery (`Restart=on-failure`, `RestartSec=10`) and works in Steam Deck Gaming Mode as long as Discord is running in the background.

### Linux Without `systemd` (`cron` + `screen`)

1. Create a `startup.sh` script (update `/home/USER/omni-presence` to match your path):
   ```sh
   #!/bin/bash
   screen -dmS omniPresence bash -c 'python3 /home/USER/omni-presence/main.py'
   ```
2. Make it executable:
   ```sh
   chmod +x startup.sh
   ```
3. Add it to your crontab (`crontab -e`):
   ```cron
   @reboot /home/USER/startup.sh
   ```

### Nix / NixOS

If you use Nix flakes, this repository provides a package and a NixOS user service module.

1. Add the flake input:
   ```nix
   {
     inputs = {
       omni-presence = {
         url = "github:itachi1621/omni-presence";
         inputs.nixpkgs.follows = "nixpkgs";
       };
     };
   }
   ```

2. Enable the NixOS module:
   ```nix
   {
     imports = [ inputs.omni-presence.nixosModules.omni-presence ];

     programs.steam = {
       presence = {
         enable = true;
         # Either set the key directly (not recommended) or via file/secret
         # steamApiKey = "YOUR_STEAM_WEB_API_KEY";
         steamApiKeyFile = "/run/secrets/steam_api_key"; # e.g. from agenix/sops
         userIds = [ "YOUR_STEAMID64" ];
       };
     };
   }
   ```

All available NixOS options are documented in [`nix/nixos-modules/omni-presence.nix`](nix/nixos-modules/omni-presence.nix).

---

## 🤝 Credits & License

- **Original Project**: Originally forked from [JustTemmie/steam-presence](https://github.com/JustTemmie/steam-presence) and its [contributors](https://github.com/JustTemmie/steam-presence/graphs/contributors).
- **Omni Presence**: Developed and maintained by [itachi1621](https://github.com/itachi1621/omni-presence).
- **Issues & Contributions**: Found a bug or have a suggestion? Feel free to [open an issue](https://github.com/itachi1621/omni-presence/issues) or submit a pull request! See [CHANGELOG.md](CHANGELOG.md) for full release history.
- **License**: Released under the [MIT License](LICENSE).
