#!/usr/bin/env python3
"""Interactive setup wizard to generate or update config.json for steam-presence.

Uses only the Python standard library so it can run before venv/pip setup.
"""

import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from os.path import abspath, dirname, exists, expanduser

BASE_DIR = dirname(abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

STEAM_API_KEY_URL = "https://steamcommunity.com/dev/apikey"
STEAM_PRIVACY_URL = "https://steamcommunity.com/my/edit/settings"
SGDB_API_KEY_URL = "https://www.steamgriddb.com/profile/preferences/api"

LEGACY_DEFAULT_ICON_URL = "https://raw.githubusercontent.com/JustTemmie/steam-presence/main/readmeimages/defaulticon.png"
FORK_DEFAULT_ICON_URL = "https://raw.githubusercontent.com/itachi1621/steam-presence/main/readmeimages/defaulticon.png"

CONFIG_TEMPLATE = {
    "STEAM_API_KEY": "STEAM_API_KEY",
    "USER_IDS": "USER_ID",
    "DISCORD_APPLICATION_ID": "869994714093465680",
    "FETCH_STEAM_RICH_PRESENCE": True,
    "FETCH_STEAM_REVIEWS": False,
    "ADD_STEAM_STORE_BUTTON": False,
    "STEAM_STORE_REGION": "us",
    "WEB_SCRAPE": False,
    "COVER_ART": {
        "STEAM_GRID_DB": {
            "ENABLED": False,
            "STEAM_GRID_API_KEY": "STEAM_GRID_API_KEY",
        },
        "USE_STEAM_STORE_FALLBACK": True,
    },
    "LOCAL_GAMES": {
        "ENABLED": False,
        "LOCAL_DISCORD_APPLICATION_ID": "1062648118375616594",
        "GAMES": [],
    },
    "EMULATORS": {
        "ENABLED": True,
        "RETROARCH_UDP_ENABLED": True,
        "RETROARCH_HOST": "127.0.0.1",
        "RETROARCH_PORT": 55355,
        "DETECT_STANDALONE_ROMS": True,
    },
    "LAUNCHERS": {
        "ENABLED": True,
        "HEROIC": True,
        "LUTRIS": True,
    },
    "POLLING": {
        "ACTIVE_INTERVAL": 15,
        "IDLE_INTERVAL": 45,
    },
    "RELAY": {
        "MODE": "off",
        "HOST": "0.0.0.0",
        "PORT": 58420,
        "REMOTE_URL": "",
        "TOKEN": "",
    },
    "GAME_OVERWRITE": {
        "ENABLED": False,
        "NAME": "Breath of the wild, now on steam!",
        "SECONDS_SINCE_START": 0,
    },
    "CUSTOM_ICON": {
        "ENABLED": False,
        "URL": FORK_DEFAULT_ICON_URL,
        "TEXT": "Steam Presence on Discord",
    },
    "BLACKLIST": [],
    "WHITELIST": [],
}


def get_loginusers_paths():
    """Return candidate paths for Steam's local loginusers.vdf across OSes."""
    home = expanduser("~")
    if sys.platform == "darwin":
        return [
            os.path.join(home, "Library", "Application Support", "Steam", "config", "loginusers.vdf"),
        ]
    if sys.platform == "win32":
        program_files_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        return [
            os.path.join(program_files_x86, "Steam", "config", "loginusers.vdf"),
            os.path.join(program_files, "Steam", "config", "loginusers.vdf"),
        ]
    # Linux / SteamOS (native + Flatpak Steam)
    return [
        os.path.join(home, ".local", "share", "Steam", "config", "loginusers.vdf"),
        os.path.join(home, ".steam", "steam", "config", "loginusers.vdf"),
        os.path.join(home, ".var", "app", "com.valvesoftware.Steam", ".local", "share", "Steam", "config", "loginusers.vdf"),
    ]


def parse_loginusers_vdf(content: str):
    """Parse Steam's loginusers.vdf into a list of dicts sorted with MostRecent first."""
    accounts = []
    # Match each 17-digit SteamID64 block: "7656119..." { ... }
    block_pattern = re.compile(r'"(7656\d{13})"\s*\{([^}]*)\}', re.DOTALL)
    kv_pattern = re.compile(r'"([^"]+)"\s+"([^"]*)"')

    for match in block_pattern.finditer(content):
        steam_id = match.group(1)
        body = match.group(2)
        fields = {k.lower(): v for k, v in kv_pattern.findall(body)}
        accounts.append({
            "steam_id": steam_id,
            "persona_name": fields.get("personaname") or fields.get("accountname") or "Unknown",
            "account_name": fields.get("accountname", ""),
            "most_recent": fields.get("mostrecent") == "1",
        })

    accounts.sort(key=lambda a: (not a["most_recent"], a["persona_name"].lower()))
    return accounts


def find_local_steam_accounts():
    """Find locally logged-in Steam accounts from loginusers.vdf if present."""
    seen = set()
    found = []
    for path in get_loginusers_paths():
        if not exists(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                accounts = parse_loginusers_vdf(f.read())
        except OSError:
            continue
        for acct in accounts:
            if acct["steam_id"] not in seen:
                seen.add(acct["steam_id"])
                found.append(acct)
    return found


def extract_steam_id_or_vanity(raw: str):
    """Parse user input into ('steamid', id) or ('vanity', name). Returns (None, None) if empty."""
    value = raw.strip().rstrip("/")
    if not value:
        return None, None

    # Direct 17-digit SteamID64 or any URL containing one (Steam profile, SteamDB, etc.)
    m = re.search(r"\b(7656\d{13})\b", value)
    if m:
        return "steamid", m.group(1)

    # Full vanity URL: https://steamcommunity.com/id/myname
    m = re.search(r"steamcommunity\.com/id/([^/?#]+)", value, re.IGNORECASE)
    if m:
        return "vanity", urllib.parse.unquote(m.group(1))

    # Plain vanity username
    return "vanity", value


def clean_api_key(raw: str) -> str:
    """Strip common copy-paste artifacts like 'Key: ...', quotes, or whitespace."""
    key = raw.strip()
    key = re.sub(r"^key\s*:\s*", "", key, flags=re.IGNORECASE).strip()
    return key.strip("\"'` ")


def has_gui_display() -> bool:
    """Return True if a graphical browser can likely be opened (False over headless SSH)."""
    if sys.platform in ("darwin", "win32"):
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def _http_get_json(url: str, timeout: int = 10):
    req = urllib.request.Request(url, headers={"User-Agent": "steam-presence-setup/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, None
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return 0, None


def resolve_vanity_url(api_key: str, vanity_name: str):
    """Resolve a Steam vanity username to a SteamID64 via Steam's Web API."""
    encoded_vanity = urllib.parse.quote(vanity_name)
    encoded_key = urllib.parse.quote(api_key)
    url = f"https://api.steampowered.com/ISteamUser/ResolveVanityURL/v1/?key={encoded_key}&vanityurl={encoded_vanity}"
    status, data = _http_get_json(url)
    if status == 403:
        return None, "invalid_key"
    if status != 200 or not isinstance(data, dict):
        return None, "network_error"
    resp = data.get("response", {})
    if resp.get("success") == 1 and resp.get("steamid"):
        return str(resp["steamid"]), "ok"
    return None, "not_found"


def validate_steam_credentials(api_key: str, steam_ids: list):
    """Validate Steam API key and user IDs via GetPlayerSummaries.

    Returns (status_str, players_list) where status_str is one of:
    'ok', 'invalid_key', 'network_error', 'no_players'.
    """
    encoded_key = urllib.parse.quote(api_key)
    joined_ids = ",".join(steam_ids)
    url = f"https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/?key={encoded_key}&steamids={joined_ids}"
    status, data = _http_get_json(url)
    if status == 403:
        return "invalid_key", []
    if status != 200 or not isinstance(data, dict):
        return "network_error", []
    players = data.get("response", {}).get("players", [])
    if not players:
        return "no_players", []
    return "ok", players


def ask_yes_no(prompt: str, default: bool = True) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    while True:
        ans = input(f"{prompt} {suffix}: ").strip().lower()
        if not ans:
            return default
        if ans in ("y", "yes"):
            return True
        if ans in ("n", "no"):
            return False
        print("  Please enter y or n.")


def try_open_browser(url: str):
    if not has_gui_display():
        print(f"  Open this URL in your browser: {url}")
        return
    try:
        opened = webbrowser.open(url)
        if not opened:
            print(f"  Open this URL in your browser: {url}")
    except Exception:
        print(f"  Open this URL in your browser: {url}")


def _deep_merge(base: dict, patch: dict) -> dict:
    merged = dict(base)
    for k, v in patch.items():
        if k in merged and isinstance(merged[k], dict) and isinstance(v, dict):
            merged[k] = _deep_merge(merged[k], v)
        else:
            merged[k] = v
    return merged


def _find_missing_keys(template: dict, existing: dict, prefix: str = "") -> list:
    missing = []
    for k, v in template.items():
        full_key = f"{prefix}.{k}" if prefix else k
        if k not in existing:
            missing.append(full_key)
        elif isinstance(v, dict) and isinstance(existing[k], dict):
            missing.extend(_find_missing_keys(v, existing[k], full_key))
    return missing


def write_config(updates: dict, config_path: str = CONFIG_PATH):
    """Merge updates into existing config.json (preserving other keys) and save."""
    existing = {}
    if exists(config_path):
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                existing = loaded
        except (OSError, json.JSONDecodeError):
            existing = {}

    final_cfg = _deep_merge(existing, updates)
    tmp_path = f"{config_path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(final_cfg, f, indent=4)
        f.write("\n")
    os.replace(tmp_path, config_path)
    return final_cfg


def migrate_config(config_path: str = CONFIG_PATH):
    """Non-destructively add any missing keys from the latest config template.

    Returns (changed: bool, added_keys: list). Preserves all existing user values.
    """
    if not exists(config_path):
        return False, []

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            existing = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Warning: could not parse {config_path} for migration ({e}); leaving it untouched.")
        return False, []

    if not isinstance(existing, dict):
        print(f"Warning: {config_path} is not a JSON object; leaving it untouched.")
        return False, []

    added_keys = _find_missing_keys(CONFIG_TEMPLATE, existing)
    merged = _deep_merge(CONFIG_TEMPLATE, existing)

    # Update untouched legacy upstream default icon URL to the fork URL
    updated_legacy_icon = False
    if merged.get("CUSTOM_ICON", {}).get("URL") == LEGACY_DEFAULT_ICON_URL:
        merged["CUSTOM_ICON"]["URL"] = FORK_DEFAULT_ICON_URL
        updated_legacy_icon = True

    if not added_keys and not updated_legacy_icon:
        return False, []

    # Save a backup before rewriting
    backup_path = f"{config_path}.bak"
    try:
        with open(config_path, "r", encoding="utf-8") as src, open(backup_path, "w", encoding="utf-8") as dst:
            dst.write(src.read())
    except OSError:
        pass

    tmp_path = f"{config_path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=4)
        f.write("\n")
    os.replace(tmp_path, config_path)

    changes = list(added_keys)
    if updated_legacy_icon:
        changes.append("CUSTOM_ICON.URL (updated legacy default)")
    return True, changes


def prompt_steam_api_key(existing_key: str = "") -> str:
    print("\n--- Step 1: Steam Web API Key ---")
    print("Steam requires a free Web API key (needs a non-limited Steam account).")
    print("On the Steam page, enter anything for Domain Name (e.g. localhost).")

    if existing_key and existing_key != "STEAM_API_KEY":
        masked = existing_key[:4] + "..." + existing_key[-4:] if len(existing_key) >= 8 else "***"
        if ask_yes_no(f"Keep your existing STEAM_API_KEY ({masked})?", default=True):
            return existing_key

    if has_gui_display():
        if ask_yes_no(f"Open {STEAM_API_KEY_URL} in your browser?", default=True):
            try_open_browser(STEAM_API_KEY_URL)
        else:
            print(f"  URL: {STEAM_API_KEY_URL}")
    else:
        print(f"  Open this URL in your browser: {STEAM_API_KEY_URL}")

    while True:
        key = clean_api_key(input("Paste your Steam Web API key: "))
        if key.startswith(("http://", "https://")):
            print("  That looks like a URL, not the API key. Copy the 32-character Key shown on that page.")
            continue
        if len(key) >= 16 and " " not in key:
            return key
        print("  That does not look like a valid Steam API key (usually 32 hex characters). Try again.")


def prompt_steam_user_ids(api_key: str) -> list:
    print("\n--- Step 2: Steam Account (User ID) ---")
    local_accounts = find_local_steam_accounts()

    if local_accounts:
        print("Detected local Steam account(s):")
        for idx, acct in enumerate(local_accounts, 1):
            recent = " (most recent)" if acct["most_recent"] else ""
            print(f"  {idx}) {acct['persona_name']} [{acct['steam_id']}]{recent}")
        print(f"  {len(local_accounts) + 1}) Enter a different Steam profile URL, username, or SteamID64")

        while True:
            raw_choice = input(f"Select account [1-{len(local_accounts) + 1}] (default 1): ").strip()
            if not raw_choice:
                return [local_accounts[0]["steam_id"]]
            if raw_choice.isdigit():
                num = int(raw_choice)
                if 1 <= num <= len(local_accounts):
                    return [local_accounts[num - 1]["steam_id"]]
                if num == len(local_accounts) + 1:
                    break
            print("  Invalid selection, please try again.")

    print("Enter your Steam profile URL, custom username, or 17-digit SteamID64.")
    print("  Examples: https://steamcommunity.com/id/yourname  OR  76561198845672697")
    print("  (You can separate multiple accounts with commas.)")

    while True:
        raw_input = input("Steam account(s): ").strip()
        if not raw_input:
            print("  Please enter at least one Steam account.")
            continue

        resolved_ids = []
        ok = True
        for part in raw_input.split(","):
            kind, value = extract_steam_id_or_vanity(part)
            if not kind:
                continue
            if kind == "steamid":
                resolved_ids.append(value)
            else:
                print(f"  Resolving Steam username '{value}'...")
                steam_id, status = resolve_vanity_url(api_key, value)
                if status == "ok":
                    print(f"  Resolved '{value}' -> {steam_id}")
                    resolved_ids.append(steam_id)
                elif status == "invalid_key":
                    print("  Error: Steam rejected your API key (403). We'll re-check your key next.")
                    return []
                elif status == "not_found":
                    print(f"  Could not find a Steam account for '{value}'. Try pasting your full profile URL or SteamID64.")
                    ok = False
                    break
                else:
                    print("  Network error while contacting Steam. Check your connection or paste your 17-digit SteamID64.")
                    ok = False
                    break

        if ok and resolved_ids:
            return resolved_ids


def run_wizard():
    print("==========================================================")
    print("  Steam Presence Setup Wizard")
    print("==========================================================")

    existing_cfg = {}
    if exists(CONFIG_PATH):
        print(f"Found existing config at {CONFIG_PATH} (existing extra settings will be preserved).")
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                existing_cfg = json.load(f)
        except (OSError, json.JSONDecodeError):
            existing_cfg = {}

    # Loop until Steam API key + User IDs validate (or user chooses to skip on network issue)
    while True:
        api_key = prompt_steam_api_key(existing_cfg.get("STEAM_API_KEY", ""))
        steam_ids = prompt_steam_user_ids(api_key)
        if not steam_ids:
            existing_cfg.pop("STEAM_API_KEY", None)
            continue

        print("\nValidating Steam API key and profile(s)...")
        status, players = validate_steam_credentials(api_key, steam_ids)
        if status == "ok":
            for p in players:
                name = p.get("personaname", "Unknown")
                sid = p.get("steamid", "")
                vis = p.get("communityvisibilitystate", 0)
                print(f"  Verified: {name} ({sid})")
                if vis != 3:
                    print("  WARNING: This Steam profile is not Public.")
                    print(f"           Set 'Game Details' to Public at: {STEAM_PRIVACY_URL}")
            break
        elif status == "invalid_key":
            print("  ERROR: Steam returned 403 Forbidden - your STEAM_API_KEY is invalid.")
            existing_cfg.pop("STEAM_API_KEY", None)
            if not ask_yes_no("Try entering the API key again?", default=True):
                sys.exit(1)
        elif status == "no_players":
            print("  ERROR: Steam returned no matching profiles for the User ID(s) entered.")
            if not ask_yes_no("Try again?", default=True):
                sys.exit(1)
        else:
            print("  WARNING: Could not reach Steam to validate right now (network error).")
            if ask_yes_no("Save these credentials anyway?", default=True):
                break

    # Optional features
    print("\n--- Step 3: Optional Features (press Enter for defaults) ---")
    fetch_reviews = ask_yes_no("Show Steam review scores in Discord?", default=False)
    add_store_btn = ask_yes_no("Add a clickable Steam Store price button?", default=False)
    store_region = existing_cfg.get("STEAM_STORE_REGION", "us")
    if add_store_btn:
        reg = input(f"Steam Store 2-letter region code (e.g. us, gb, ca, eu) [default: {store_region}]: ").strip().lower()
        if reg:
            store_region = reg

    emu_enabled = ask_yes_no("Enable RetroArch & EmuDeck emulator detection?", default=True)

    sgdb_enabled = False
    sgdb_key = existing_cfg.get("COVER_ART", {}).get("STEAM_GRID_DB", {}).get("STEAM_GRID_API_KEY", "STEAM_GRID_API_KEY")
    if ask_yes_no("Configure SteamGridDB for extra/custom cover art? (Optional; console boxart is automatic)", default=False):
        if has_gui_display():
            if ask_yes_no(f"Open {SGDB_API_KEY_URL} in your browser?", default=True):
                try_open_browser(SGDB_API_KEY_URL)
        else:
            print(f"  Open this URL in your browser: {SGDB_API_KEY_URL}")
        entered_sgdb = clean_api_key(input("Paste your SteamGridDB API key (or leave blank to skip): "))
        if entered_sgdb:
            sgdb_enabled = True
            sgdb_key = entered_sgdb

    user_ids_value = steam_ids[0] if len(steam_ids) == 1 else steam_ids

    updates = {
        "STEAM_API_KEY": api_key,
        "USER_IDS": user_ids_value,
        "FETCH_STEAM_REVIEWS": fetch_reviews,
        "ADD_STEAM_STORE_BUTTON": add_store_btn,
        "STEAM_STORE_REGION": store_region,
        "COVER_ART": {
            "STEAM_GRID_DB": {
                "ENABLED": sgdb_enabled,
                "STEAM_GRID_API_KEY": sgdb_key,
            },
            "USE_STEAM_STORE_FALLBACK": True,
        },
        "EMULATORS": {
            "ENABLED": emu_enabled,
            "RETROARCH_UDP_ENABLED": True,
            "RETROARCH_HOST": "127.0.0.1",
            "RETROARCH_PORT": 55355,
            "DETECT_STANDALONE_ROMS": True,
        },
    }

    write_config(updates, CONFIG_PATH)
    print("\n==========================================================")
    print(f"Saved configuration to {CONFIG_PATH}!")
    print("Next steps:")
    print("  - Run directly:     python3 main.py")
    print("  - Auto-start setup: ./installer.sh")
    print("==========================================================")


if __name__ == "__main__":
    try:
        if "--migrate" in sys.argv[1:]:
            changed, changes = migrate_config(CONFIG_PATH)
            if changed:
                print(f"Updated {CONFIG_PATH} with latest template options: {', '.join(changes)}")
                print(f"A backup of your previous config was saved to {CONFIG_PATH}.bak")
            else:
                print(f"{CONFIG_PATH} already matches the latest config template.")
        else:
            run_wizard()
    except KeyboardInterrupt:
        print("\nSetup cancelled.")
        sys.exit(1)
