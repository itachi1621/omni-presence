# creating rich presences for discord
from time import sleep, time

# for errors
from datetime import datetime

# for loading the config file
import json
from os.path import exists, dirname, abspath, getmtime, basename, splitext, expanduser
from urllib.parse import quote

# for system checks, CLI flags, Lutris SQLite, LAN relay, regex ROM cleanup, and RetroArch UDP
import argparse
import sys
import os
import re
import socket
import sqlite3
import struct
import subprocess
import inspect
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = dirname(abspath(__file__))

# Guard against pythonw.exe on Windows where sys.stdout / sys.stderr can be None
if sys.stdout is None or sys.stderr is None:
    os.makedirs(f"{BASE_DIR}/data", exist_ok=True)
    _log_handle = open(f"{BASE_DIR}/data/omni-presence.log", "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = _log_handle
    if sys.stderr is None:
        sys.stderr = _log_handle

DISCORD_CACHE_FILE = f"{BASE_DIR}/data/discord_cache.json"
DISCORD_CACHE_TTL = 12 * 60 * 60       # 12 hours in seconds
DISCORD_CACHE_RETRY_DELAY = 10 * 60    # retry failed refresh after 10 minutes
IGNORED_CHARS = "®©™℠"

EMULATOR_WRAPPER_NAMES = {
    "flatpak", "flatpak-spawn", "bwrap", "apprun", "apprun.wrapped",
    "bash", "sh", "zsh", "dash", "env", "gamemoderun", "mangohud",
    "pressure-vessel", "reaper", "steam-launch-wr", "python", "python3",
}

EMULATOR_LAUNCHER_TITLES = {
    "retroarch",
    "es-de",
    "emulationstation-de",
    "emulationstation desktop edition",
}

ROM_EXTENSIONS = {
    ".iso", ".chd", ".rvz", ".gcz", ".wbfs", ".cso", ".pbp", ".bin", ".cue",
    ".gcm", ".nsp", ".xci", ".nca", ".3ds", ".cia", ".cci", ".nds", ".gba",
    ".gbc", ".gb", ".nes", ".sfc", ".smc", ".z64", ".n64", ".v64", ".md",
    ".gen", ".sms", ".gg", ".pce", ".wua", ".wud", ".wux", ".rpx", ".zip",
    ".7z", ".m3u", ".elf", ".sfo", ".cdi", ".gdi", ".dol", ".xex",
}

GENERIC_ROM_DIRS = {
    "usrdir", "ps3_game", "sce_sys", "content", "code", "roms", "games",
    "ps3", "vita", "wiiu", "switch", "emulation",
}

PS3_TITLE_ID_RE = re.compile(r"\b([BCN][CLMP][AEHJKU][BCDMSX]\d{5})\b", re.IGNORECASE)

EMULATOR_DISPLAY_NAMES = {
    "retroarch": "RetroArch",
    "pcsx2": "PCSX2",
    "pcsx2-qt": "PCSX2",
    "dolphin-emu": "Dolphin",
    "dolphin-emu-nogui": "Dolphin",
    "primehack": "PrimeHack",
    "duckstation": "DuckStation",
    "duckstation-qt": "DuckStation",
    "ppsspp": "PPSSPP",
    "ppssppsdl": "PPSSPP",
    "ppssppqt": "PPSSPP",
    "rpcs3": "RPCS3",
    "cemu": "Cemu",
    "azahar": "Azahar",
    "azahar-qt": "Azahar",
    "citra": "Citra",
    "citra-qt": "Citra",
    "lime3ds": "Lime3DS",
    "ryujinx": "Ryujinx",
    "ryubing": "Ryubing",
    "eden": "Eden",
    "citron": "Citron",
    "suyu": "Suyu",
    "yuzu": "Yuzu",
    "melonds": "melonDS",
    "mgba": "mGBA",
    "mgba-qt": "mGBA",
    "rmg": "RMG",
    "xemu": "xemu",
    "xenia": "Xenia",
    "xenia_canary": "Xenia Canary",
    "flycast": "Flycast",
    "vita3k": "Vita3K",
    "shadps4": "shadPS4",
    "scummvm": "ScummVM",
}

LIBRETRO_SYSTEM_REPOS = {
    # RetroArch system IDs & EmuDeck ROM folder names -> libretro-thumbnails GitHub repo
    "nes": "Nintendo_-_Nintendo_Entertainment_System",
    "nintendo_nes": "Nintendo_-_Nintendo_Entertainment_System",
    "famicom": "Nintendo_-_Nintendo_Entertainment_System",
    "snes": "Nintendo_-_Super_Nintendo_Entertainment_System",
    "nintendo_snes": "Nintendo_-_Super_Nintendo_Entertainment_System",
    "super_nes": "Nintendo_-_Super_Nintendo_Entertainment_System",
    "sfc": "Nintendo_-_Super_Nintendo_Entertainment_System",
    "n64": "Nintendo_-_Nintendo_64",
    "nintendo_64": "Nintendo_-_Nintendo_64",
    "nintendo_n64": "Nintendo_-_Nintendo_64",
    "rmg": "Nintendo_-_Nintendo_64",
    "gc": "Nintendo_-_GameCube",
    "gamecube": "Nintendo_-_GameCube",
    "nintendo_gamecube": "Nintendo_-_GameCube",
    "wii": "Nintendo_-_Wii",
    "nintendo_wii": "Nintendo_-_Wii",
    "wiiu": "Nintendo_-_Wii_U",
    "nintendo_wii_u": "Nintendo_-_Wii_U",
    "cemu": "Nintendo_-_Wii_U",
    "gb": "Nintendo_-_Game_Boy",
    "game_boy": "Nintendo_-_Game_Boy",
    "nintendo_game_boy": "Nintendo_-_Game_Boy",
    "gbc": "Nintendo_-_Game_Boy_Color",
    "game_boy_color": "Nintendo_-_Game_Boy_Color",
    "nintendo_game_boy_color": "Nintendo_-_Game_Boy_Color",
    "gba": "Nintendo_-_Game_Boy_Advance",
    "game_boy_advance": "Nintendo_-_Game_Boy_Advance",
    "nintendo_game_boy_advance": "Nintendo_-_Game_Boy_Advance",
    "mgba": "Nintendo_-_Game_Boy_Advance",
    "mgba-qt": "Nintendo_-_Game_Boy_Advance",
    "nds": "Nintendo_-_Nintendo_DS",
    "nintendo_ds": "Nintendo_-_Nintendo_DS",
    "melonds": "Nintendo_-_Nintendo_DS",
    "3ds": "Nintendo_-_Nintendo_3DS",
    "n3ds": "Nintendo_-_Nintendo_3DS",
    "nintendo_3ds": "Nintendo_-_Nintendo_3DS",
    "azahar": "Nintendo_-_Nintendo_3DS",
    "azahar-qt": "Nintendo_-_Nintendo_3DS",
    "citra": "Nintendo_-_Nintendo_3DS",
    "citra-qt": "Nintendo_-_Nintendo_3DS",
    "lime3ds": "Nintendo_-_Nintendo_3DS",
    "psx": "Sony_-_PlayStation",
    "ps1": "Sony_-_PlayStation",
    "playstation": "Sony_-_PlayStation",
    "sony_playstation": "Sony_-_PlayStation",
    "duckstation": "Sony_-_PlayStation",
    "duckstation-qt": "Sony_-_PlayStation",
    "ps2": "Sony_-_PlayStation_2",
    "playstation_2": "Sony_-_PlayStation_2",
    "sony_playstation_2": "Sony_-_PlayStation_2",
    "pcsx2": "Sony_-_PlayStation_2",
    "pcsx2-qt": "Sony_-_PlayStation_2",
    "ps3": "Sony_-_PlayStation_3",
    "playstation_3": "Sony_-_PlayStation_3",
    "sony_playstation_3": "Sony_-_PlayStation_3",
    "rpcs3": "Sony_-_PlayStation_3",
    "psp": "Sony_-_PlayStation_Portable",
    "playstation_portable": "Sony_-_PlayStation_Portable",
    "sony_playstation_portable": "Sony_-_PlayStation_Portable",
    "ppsspp": "Sony_-_PlayStation_Portable",
    "ppssppsdl": "Sony_-_PlayStation_Portable",
    "ppssppqt": "Sony_-_PlayStation_Portable",
    "vita": "Sony_-_PlayStation_Vita",
    "psvita": "Sony_-_PlayStation_Vita",
    "playstation_vita": "Sony_-_PlayStation_Vita",
    "sony_playstation_vita": "Sony_-_PlayStation_Vita",
    "vita3k": "Sony_-_PlayStation_Vita",
    "sms": "Sega_-_Master_System_-_Mark_III",
    "mastersystem": "Sega_-_Master_System_-_Mark_III",
    "master_system": "Sega_-_Master_System_-_Mark_III",
    "sega_master_system": "Sega_-_Master_System_-_Mark_III",
    "genesis": "Sega_-_Mega_Drive_-_Genesis",
    "megadrive": "Sega_-_Mega_Drive_-_Genesis",
    "mega_drive": "Sega_-_Mega_Drive_-_Genesis",
    "sega_mega_drive": "Sega_-_Mega_Drive_-_Genesis",
    "sega_genesis": "Sega_-_Mega_Drive_-_Genesis",
    "gamegear": "Sega_-_Game_Gear",
    "game_gear": "Sega_-_Game_Gear",
    "sega_game_gear": "Sega_-_Game_Gear",
    "saturn": "Sega_-_Saturn",
    "sega_saturn": "Sega_-_Saturn",
    "dreamcast": "Sega_-_Dreamcast",
    "sega_dreamcast": "Sega_-_Dreamcast",
    "flycast": "Sega_-_Dreamcast",
    "xbox": "Microsoft_-_Xbox",
    "microsoft_xbox": "Microsoft_-_Xbox",
    "xemu": "Microsoft_-_Xbox",
    "xbox360": "Microsoft_-_Xbox_360",
    "microsoft_xbox_360": "Microsoft_-_Xbox_360",
    "xenia": "Microsoft_-_Xbox_360",
    "xenia_canary": "Microsoft_-_Xbox_360",
    "pcengine": "NEC_-_PC_Engine_-_TurboGrafx_16",
    "tg16": "NEC_-_PC_Engine_-_TurboGrafx_16",
    "pc_engine": "NEC_-_PC_Engine_-_TurboGrafx_16",
    "fbneo": "FBNeo_-_Arcade_Games",
    "arcade": "FBNeo_-_Arcade_Games",
    "mame": "MAME",
}

SYSTEM_DISPLAY_LABELS = {
    "nes": "NES",
    "nintendo_nes": "NES",
    "snes": "SNES",
    "nintendo_snes": "SNES",
    "super_nes": "SNES",
    "n64": "N64",
    "nintendo_64": "N64",
    "nintendo_n64": "N64",
    "gamecube": "GameCube",
    "nintendo_gamecube": "GameCube",
    "wii": "Wii",
    "nintendo_wii": "Wii",
    "wii_u": "Wii U",
    "nintendo_wii_u": "Wii U",
    "game_boy": "GB",
    "nintendo_game_boy": "GB",
    "game_boy_color": "GBC",
    "nintendo_game_boy_color": "GBC",
    "game_boy_advance": "GBA",
    "nintendo_game_boy_advance": "GBA",
    "nintendo_ds": "DS",
    "nintendo_3ds": "3DS",
    "playstation": "PS1",
    "sony_playstation": "PS1",
    "playstation_2": "PS2",
    "sony_playstation_2": "PS2",
    "playstation_3": "PS3",
    "sony_playstation_3": "PS3",
    "playstation_portable": "PSP",
    "sony_playstation_portable": "PSP",
    "playstation_vita": "PS Vita",
    "sony_playstation_vita": "PS Vita",
    "master_system": "Master System",
    "sega_master_system": "Master System",
    "mega_drive": "Genesis",
    "sega_mega_drive": "Genesis",
    "sega_genesis": "Genesis",
    "game_gear": "Game Gear",
    "sega_game_gear": "Game Gear",
    "saturn": "Saturn",
    "sega_saturn": "Saturn",
    "dreamcast": "Dreamcast",
    "sega_dreamcast": "Dreamcast",
}

ROM_EXT_TO_LIBRETRO_REPO = {
    ".nes": "Nintendo_-_Nintendo_Entertainment_System",
    ".sfc": "Nintendo_-_Super_Nintendo_Entertainment_System",
    ".smc": "Nintendo_-_Super_Nintendo_Entertainment_System",
    ".z64": "Nintendo_-_Nintendo_64",
    ".n64": "Nintendo_-_Nintendo_64",
    ".v64": "Nintendo_-_Nintendo_64",
    ".gcm": "Nintendo_-_GameCube",
    ".dol": "Nintendo_-_GameCube",
    ".wbfs": "Nintendo_-_Wii",
    ".wua": "Nintendo_-_Wii_U",
    ".wud": "Nintendo_-_Wii_U",
    ".wux": "Nintendo_-_Wii_U",
    ".rpx": "Nintendo_-_Wii_U",
    ".gb": "Nintendo_-_Game_Boy",
    ".gbc": "Nintendo_-_Game_Boy_Color",
    ".gba": "Nintendo_-_Game_Boy_Advance",
    ".nds": "Nintendo_-_Nintendo_DS",
    ".3ds": "Nintendo_-_Nintendo_3DS",
    ".cia": "Nintendo_-_Nintendo_3DS",
    ".cci": "Nintendo_-_Nintendo_3DS",
    ".sms": "Sega_-_Master_System_-_Mark_III",
    ".md": "Sega_-_Mega_Drive_-_Genesis",
    ".gen": "Sega_-_Mega_Drive_-_Genesis",
    ".gg": "Sega_-_Game_Gear",
    ".pce": "NEC_-_PC_Engine_-_TurboGrafx_16",
}

RETROARCH_CORE_TO_REPO = {
    "mgba": "Nintendo_-_Game_Boy_Advance",
    "vba": "Nintendo_-_Game_Boy_Advance",
    "gpsp": "Nintendo_-_Game_Boy_Advance",
    "gambatte": "Nintendo_-_Game_Boy_Color",
    "sameboy": "Nintendo_-_Game_Boy_Color",
    "snes9x": "Nintendo_-_Super_Nintendo_Entertainment_System",
    "bsnes": "Nintendo_-_Super_Nintendo_Entertainment_System",
    "mesen-s": "Nintendo_-_Super_Nintendo_Entertainment_System",
    "fceumm": "Nintendo_-_Nintendo_Entertainment_System",
    "nestopia": "Nintendo_-_Nintendo_Entertainment_System",
    "mesen": "Nintendo_-_Nintendo_Entertainment_System",
    "mupen64plus": "Nintendo_-_Nintendo_64",
    "parallel_n64": "Nintendo_-_Nintendo_64",
    "melonds": "Nintendo_-_Nintendo_DS",
    "desmume": "Nintendo_-_Nintendo_DS",
    "citra": "Nintendo_-_Nintendo_3DS",
    "azahar": "Nintendo_-_Nintendo_3DS",
    "swanstation": "Sony_-_PlayStation",
    "beetle_psx": "Sony_-_PlayStation",
    "pcsx_rearmed": "Sony_-_PlayStation",
    "pcsx2": "Sony_-_PlayStation_2",
    "lrps2": "Sony_-_PlayStation_2",
    "ppsspp": "Sony_-_PlayStation_Portable",
    "genesis_plus_gx": "Sega_-_Mega_Drive_-_Genesis",
    "picodrive": "Sega_-_Mega_Drive_-_Genesis",
    "beetle_saturn": "Sega_-_Saturn",
    "kronos": "Sega_-_Saturn",
    "yabause": "Sega_-_Saturn",
    "flycast": "Sega_-_Dreamcast",
    "dolphin": "Nintendo_-_GameCube",
    "fbneo": "FBNeo_-_Arcade_Games",
    "mame": "MAME",
}

LIBRETRO_REPO_TO_LABEL = {
    "Nintendo_-_Nintendo_Entertainment_System": "NES",
    "Nintendo_-_Super_Nintendo_Entertainment_System": "SNES",
    "Nintendo_-_Nintendo_64": "N64",
    "Nintendo_-_GameCube": "GameCube",
    "Nintendo_-_Wii": "Wii",
    "Nintendo_-_Wii_U": "Wii U",
    "Nintendo_-_Game_Boy": "GB",
    "Nintendo_-_Game_Boy_Color": "GBC",
    "Nintendo_-_Game_Boy_Advance": "GBA",
    "Nintendo_-_Nintendo_DS": "DS",
    "Nintendo_-_Nintendo_3DS": "3DS",
    "Sony_-_PlayStation": "PS1",
    "Sony_-_PlayStation_2": "PS2",
    "Sony_-_PlayStation_3": "PS3",
    "Sony_-_PlayStation_Portable": "PSP",
    "Sony_-_PlayStation_Vita": "PS Vita",
    "Sega_-_Master_System_-_Mark_III": "Master System",
    "Sega_-_Mega_Drive_-_Genesis": "Genesis",
    "Sega_-_Game_Gear": "Game Gear",
    "Sega_-_Saturn": "Saturn",
    "Sega_-_Dreamcast": "Dreamcast",
    "Microsoft_-_Xbox": "Xbox",
    "Microsoft_-_Xbox_360": "Xbox 360",
    "NEC_-_PC_Engine_-_TurboGrafx_16": "PC Engine",
}

StatusDisplayType = None

try:
    # requesting data from steam's API
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry

    # creating rich presences for discord
    from pypresence import Presence
    try:
        from pypresence.types import StatusDisplayType
    except ImportError:
        StatusDisplayType = None

    # used to get the game's cover art
    from steamgrid import SteamGridDB

    # used as a backup when cover art
    from bs4 import BeautifulSoup

    # used to check applications that are open locally
    import psutil

    # used to load cookies for non-steam games
    import http.cookiejar as cookielib

except ImportError:
    answer = input("looks like either requests, pypresence, steamgrid, psutil, or beautifulSoup is not installed, do you want to install them? (y/n) ")
    if answer.lower() == "y":
        from os import system
        print("installing required packages...")
        system(f"python3 -m pip install -r \"{BASE_DIR}/requirements.txt\"")

        import requests
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        from pypresence import Presence
        try:
            from pypresence.types import StatusDisplayType
        except ImportError:
            StatusDisplayType = None
        from steamgrid import SteamGridDB
        from bs4 import BeautifulSoup
        import psutil
        import http.cookiejar as cookielib

        print("\npackages installed and imported successfully!")
    else:
        sys.exit(1)


# Detect pypresence 4.6+ capabilities
_rpc_update_params = inspect.signature(Presence.update).parameters
SUPPORTS_RPC_NAME = "name" in _rpc_update_params
SUPPORTS_STATUS_DISPLAY_TYPE = (
    "status_display_type" in _rpc_update_params and StatusDisplayType is not None
)
SUPPORTS_RPC_URLS = (
    "large_url" in _rpc_update_params and "details_url" in _rpc_update_params
)


# shorthand for logs and errors
def log(message):
    print(f"[{datetime.now().strftime('%b %d %Y - %H:%M:%S')}] {message}")


def error(message):
    print(f"    ERROR: [{datetime.now().strftime('%b %d %Y - %H:%M:%S')}] {message}")


# --- Persistent HTTP/TLS Session ---
def createHttpSession():
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"
    })
    retry_strategy = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=0.5,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=frozenset(["GET"]),
        respect_retry_after_header=True,
        raise_on_status=False
    )
    adapter = HTTPAdapter(
        max_retries=retry_strategy,
        pool_connections=10,
        pool_maxsize=10
    )
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


httpSession = createHttpSession()


def resetHttpSession():
    global httpSession
    try:
        httpSession.close()
    except Exception:
        pass
    httpSession = createHttpSession()


def makeWebRequest(URL, retries=0):
    try:
        # (connect/TLS timeout, read timeout)
        return httpSession.get(URL, timeout=(5, 15))
    except requests.exceptions.SSLError as e:
        error(f"TLS/SSL error while connecting to `{URL}`: {e}")
        resetHttpSession()
        if retries < 1:
            sleep(1)
            return makeWebRequest(URL, retries + 1)
        return "error"
    except requests.exceptions.ConnectionError as e:
        resetHttpSession()
        if retries < 2:
            sleep(1)
            return makeWebRequest(URL, retries + 1)
        error(f"connection error while fetching `{URL}` after retries: {e}")
        return "error"
    except requests.exceptions.Timeout:
        if retries < 1:
            sleep(1)
            return makeWebRequest(URL, retries + 1)
        error(f"request timed out while fetching `{URL}`")
        return "error"
    except requests.exceptions.RequestException as e:
        error(f"request exception while fetching `{URL}`: {e}")
        return "error"


def safeJson(response, context="response"):
    try:
        return response.json()
    except (ValueError, json.JSONDecodeError) as e:
        error(f"failed to parse JSON for {context}: {e}")
        return None


# --- Meta & Config Caching ---
configCache = None
configFilePath = None
configLastMtime = None

discordGamesCache = {}
discordSteamIdCache = {}
discordCacheTimestamp = 0.0

customGameIDsCache = {}
customGameIDsLastMtime = None

libretroRepoIndexCache = {}
heroicGamesCache = {}
heroicCacheMtimes = {}
lutrisGamesCache = []
lutrisCacheMtime = None


def deepMergeDict(defaults: dict, overrides: dict) -> dict:
    merged = dict(defaults)
    for key, value in overrides.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = deepMergeDict(merged[key], value)
        else:
            merged[key] = value
    return merged


def getMetaFile():
    if exists(f"{BASE_DIR}/data/meta.json"):
        with open(f"{BASE_DIR}/data/meta.json", "r", encoding="utf-8") as f:
            metaFile = json.load(f)

    elif exists(f"{BASE_DIR}/meta.json"):
        with open(f"{BASE_DIR}/meta.json", "r", encoding="utf-8") as f:
            metaFile = json.load(f)

    else:
        log("couldn't find the meta file, creating new one")
        with open(f"{BASE_DIR}/meta.json", "w", encoding="utf-8") as f:
            json.dump({"structure-version": "0"}, f)

        return getMetaFile()

    return metaFile


def writeToMetaFile(keys: list, value):
    metaFile = getMetaFile()
    target = metaFile

    for i in range(len(keys) - 1):
        target = target[keys[i]]

    target[keys[-1]] = value

    with open(f"{BASE_DIR}/data/meta.json", "w", encoding="utf-8") as f:
        json.dump(metaFile, f)


def getConfigFile(force=False):
    global configCache
    global configFilePath
    global configLastMtime

    defaultSettings = {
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
                "STEAM_GRID_API_KEY": "STEAM_GRID_API_KEY"
            },
            "USE_STEAM_STORE_FALLBACK": True
        },

        "LOCAL_GAMES": {
            "ENABLED": False,
            "LOCAL_DISCORD_APPLICATION_ID": "1062648118375616594",
            "GAMES": [
                "processName1",
                "processName2",
                "processName3"
            ]
        },

        "EMULATORS": {
            "ENABLED": True,
            "RETROARCH_UDP_ENABLED": True,
            "RETROARCH_HOST": "127.0.0.1",
            "RETROARCH_PORT": 55355,
            "DETECT_STANDALONE_ROMS": True,
            "PROCESSES": list(EMULATOR_DISPLAY_NAMES.keys())
        },

        "LAUNCHERS": {
            "ENABLED": True,
            "HEROIC": True,
            "LUTRIS": True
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
            "ENABLED": False,
            "NAME": "NAME",
            "SECONDS_SINCE_START": 0
        },

        "CUSTOM_ICON": {
            "ENABLED": False,
            "URL": "https://raw.githubusercontent.com/itachi1621/omni-presence/main/readmeimages/defaulticon.png",
            "TEXT": "Omni Presence on Discord"
        },

        "BLACKLIST": [
            "game1",
            "game2",
            "game3"
        ],

        "WHITELIST": []
    }

    if exists(f"{BASE_DIR}/config.json"):
        path = f"{BASE_DIR}/config.json"
    elif exists(f"{BASE_DIR}/exampleconfig.json"):
        path = f"{BASE_DIR}/exampleconfig.json"
    else:
        error("Config file not found. Run `python3 setupwizard.py` or create a config.json file.")
        sys.exit(1)

    try:
        currentMtime = getmtime(path)
    except OSError as e:
        if configCache is not None:
            error(f"could not stat config file, keeping previous settings: {e}")
            return configCache
        error(f"could not access config file: {e}")
        sys.exit(1)

    if not force and configCache is not None and path == configFilePath and currentMtime == configLastMtime:
        return configCache

    try:
        with open(path, "r", encoding="utf-8") as f:
            userSettings = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        if configCache is not None:
            error(f"failed to reload config file (possibly mid-save), keeping previous settings: {e}")
            return configCache
        error(f"failed to parse config file: {e}")
        sys.exit(1)

    wasLoaded = configCache is not None
    configCache = deepMergeDict(defaultSettings, userSettings)
    configFilePath = path
    configLastMtime = currentMtime

    if wasLoaded:
        log("config file changed on disk, reloaded settings")

    return configCache


def removeChars(inputString: str, ignoredChars: str) -> str:
    for ignoredChar in ignoredChars:
        inputString = inputString.replace(ignoredChar, "")
    return inputString


def clean_rpc_text(value):
    if not value:
        return None
    text = str(value).strip()
    if len(text) < 2:
        return None
    return text[:128]


def _pickFolderTitleFromPath(rom_path: str) -> str:
    """Walk parent directories to find a game title for EBOOT.BIN or unpacked .rpx launches."""
    current = dirname(rom_path.rstrip("/\\"))
    for _ in range(4):
        folder = basename(current)
        if not folder:
            break
        if folder.lower() not in GENERIC_ROM_DIRS:
            return folder
        parent = dirname(current)
        if parent == current:
            break
        current = parent
    return ""


def cleanRomTitle(raw_name: str) -> str:
    raw = raw_name.strip()
    name = basename(raw)
    stem, ext = splitext(name)
    ext_lower = ext.lower()

    # PS3/Vita EBOOT.BIN and unpacked Wii U code/*.rpx store the title in an ancestor folder
    if name.lower() == "eboot.bin" or (ext_lower == ".rpx" and basename(dirname(raw)).lower() == "code"):
        folder_name = _pickFolderTitleFromPath(raw)
        if folder_name:
            name = folder_name
        elif ext_lower in ROM_EXTENSIONS:
            name = stem
    elif ext_lower in ROM_EXTENSIONS:
        name = stem

    # Strip bracketed dump tags like [!], [b1], [SLUS-20312]
    cleaned = re.sub(r"\s*\[[^\]]*\]", "", name)
    # Strip trailing parenthetical region/revision/disc tags like (USA), (Rev 1), (Disc 1)
    cleaned = re.sub(r"(\s*\([^)]*\))+\s*$", "", cleaned)
    if "_" in cleaned and " " not in cleaned:
        cleaned = cleaned.replace("_", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Reformat No-Intro inverted articles like "Legend of Zelda, The - A Link to the Past"
    m = re.match(r"^(.+?),\s+(The|A|An)\s+-\s+(.+)$", cleaned)
    if m:
        cleaned = f"{m.group(2)} {m.group(1)}: {m.group(3)}"
    else:
        m = re.match(r"^(.+?),\s+(The|A|An)$", cleaned)
        if m:
            cleaned = f"{m.group(2)} {m.group(1)}"

    return cleaned or name.strip()


def resolveLibretroRepo(system_hint="", rom_path="", emu_key="", cmdline=None):
    """Map a RetroArch system ID, ROM folder, file extension, libretro core, or emulator binary to a libretro-thumbnails repo."""
    candidates = []
    if system_hint:
        norm = re.sub(r"[\s-]+", "_", system_hint.lower().strip())
        candidates.append(system_hint.lower().strip())
        candidates.append(norm)

    if rom_path:
        # Check up to 5 parent folder names (handles nested subfolders & spaced names like "Game Boy Advance")
        current = dirname(rom_path.rstrip("/\\"))
        for _ in range(5):
            folder = basename(current).lower()
            if not folder:
                break
            candidates.append(folder)
            candidates.append(re.sub(r"[\s-]+", "_", folder))
            parent = dirname(current)
            if parent == current:
                break
            current = parent

    for key in candidates:
        if key in LIBRETRO_SYSTEM_REPOS:
            return LIBRETRO_SYSTEM_REPOS[key]

    # Fallback 1: unmistakable console-specific ROM file extensions (e.g. .gba, .sfc, .nds, .n64)
    if rom_path:
        _, ext = splitext(rom_path.strip())
        ext_repo = ROM_EXT_TO_LIBRETRO_REPO.get(ext.lower())
        if ext_repo:
            return ext_repo

    # Fallback 2: RetroArch libretro core argument (e.g. -L .../mgba_libretro.so)
    if cmdline:
        for arg in cmdline:
            base = basename(str(arg)).lower()
            if "_libretro." in base:
                core_name = base.split("_libretro.", 1)[0]
                for prefix, repo in RETROARCH_CORE_TO_REPO.items():
                    if core_name == prefix or core_name.startswith(prefix):
                        return repo

    # Fallback 3: standalone emulator binary name (e.g. pcsx2 -> PS2, duckstation -> PS1)
    if emu_key:
        ek = emu_key.lower().strip()
        if ek in LIBRETRO_SYSTEM_REPOS:
            return LIBRETRO_SYSTEM_REPOS[ek]

    return None


def _normalizeLibretroKey(name: str) -> str:
    """Normalize a ROM/boxart name for case-insensitive, article-tolerant, and punctuation-tolerant matching."""
    stem = splitext(name)[0]
    stem = re.sub(r"\s*\[[^\]]*\]", "", stem)
    stem = re.sub(r"(\s*\([^)]*\))+\s*$", "", stem)
    # Normalize No-Intro inverted articles ("Legend of Zelda, The - ..." -> "The Legend of Zelda ...")
    stem = re.sub(r"^(.+?),\s+(The|A|An)\s*-\s*(.+)$", r"\2 \1 \3", stem, flags=re.IGNORECASE)
    stem = re.sub(r"^(.+?),\s+(The|A|An)$", r"\2 \1", stem, flags=re.IGNORECASE)
    return re.sub(r"[^a-z0-9]+", "", stem.lower())


def _getLibretroBoxartIndex(repo: str):
    """Fetch and cache the list of Named_Boxarts filenames for a libretro-thumbnails repo."""
    if repo in libretroRepoIndexCache:
        return libretroRepoIndexCache[repo]

    url = f"https://api.github.com/repos/libretro-thumbnails/{repo}/git/trees/master:Named_Boxarts"
    r = makeWebRequest(url)
    if r == "error" or r.status_code != 200:
        libretroRepoIndexCache[repo] = []
        return []

    data = safeJson(r, f"Libretro boxart index ({repo})")
    if not data or not isinstance(data.get("tree"), list):
        libretroRepoIndexCache[repo] = []
        return []

    files = [entry["path"] for entry in data["tree"] if isinstance(entry, dict) and entry.get("path", "").lower().endswith(".png")]
    libretroRepoIndexCache[repo] = files
    return files


def _findLibretroBoxartInIndex(repo: str, raw_stem: str):
    """Find a case-insensitive or region-tolerant boxart filename in a repo's Named_Boxarts index."""
    files = _getLibretroBoxartIndex(repo)
    if not files:
        return None

    sanitized_lower = re.sub(r'[&*/:`<>?\\|"]', "_", raw_stem).strip().lower() + ".png"

    # 1. Exact case-insensitive filename match (e.g. "Team ProtoMan (USA)" -> "Team Protoman (USA).png")
    for fn in files:
        if fn.lower() == sanitized_lower:
            return fn

    # 2. Region/punctuation-agnostic match (preferring USA/World/Europe non-Virtual-Console boxart)
    target_key = _normalizeLibretroKey(raw_stem)
    if not target_key:
        return None

    matches = [fn for fn in files if _normalizeLibretroKey(fn) == target_key]
    if not matches:
        return None

    def rank(fn: str):
        low = fn.lower()
        vc_penalty = 1 if "virtual console" in low else 0
        if "(usa)" in low:
            region_rank = 0
        elif "(world)" in low:
            region_rank = 1
        elif "(usa," in low:
            region_rank = 2
        elif "(europe)" in low:
            region_rank = 3
        else:
            region_rank = 4
        return (vc_penalty, region_rank, len(fn))

    matches.sort(key=rank)
    return matches[0]


def getImageFromLibretro():
    """Fetch official console boxart from the public libretro-thumbnails repo (no API key needed)."""
    global coverImage
    global coverImageText

    if not emuSystemRepo or not emuRawRomName:
        return

    log(f"searching Libretro Thumbnails ({emuSystemRepo}) for {gameName}")

    raw_stem = basename(emuRawRomName.strip())
    stem, ext = splitext(raw_stem)
    if ext.lower() in ROM_EXTENSIONS:
        raw_stem = stem

    # Libretro thumbnail naming rule replaces these special chars with "_"
    def sanitize(name):
        return re.sub(r'[&*/:`<>?\\|"]', "_", name).strip()

    candidates = [sanitize(raw_stem)]
    # If ROM filename has no region tag like "(USA)", try common No-Intro/Redump regions
    if not re.search(r"\([^)]+\)\s*$", raw_stem):
        for region in ("(USA)", "(World)", "(Europe)", "(Japan)", "(USA, Europe)"):
            candidates.append(sanitize(f"{raw_stem} {region}"))

    def save_hit(url, label):
        global coverImage, coverImageText
        coverImage = url
        coverImageText = gameName
        log(f"successfully retrieved boxart from Libretro Thumbnails ({label})")
        os.makedirs(f"{BASE_DIR}/data", exist_ok=True)
        with open(f"{BASE_DIR}/data/icons.txt", "a", encoding="utf-8") as icons:
            icons.write(f"{gameName.lower()}={coverImage}||{coverImageText}\n")

    # Fast path: direct HEAD request for exact No-Intro/Redump casing
    for candidate in candidates:
        if not candidate:
            continue
        url = f"https://raw.githubusercontent.com/libretro-thumbnails/{emuSystemRepo}/master/Named_Boxarts/{quote(candidate)}.png"
        try:
            r = httpSession.head(url, timeout=(5, 10), allow_redirects=True)
        except requests.exceptions.RequestException:
            return
        if r.status_code == 200:
            save_hit(url, "Named_Boxarts")
            return

    # Fallback: case-insensitive / region-tolerant lookup in the repo's Named_Boxarts tree
    matched_fn = _findLibretroBoxartInIndex(emuSystemRepo, raw_stem)
    if matched_fn:
        url = f"https://raw.githubusercontent.com/libretro-thumbnails/{emuSystemRepo}/master/Named_Boxarts/{quote(matched_fn)}"
        save_hit(url, "Named_Boxarts index")
        return

    # Final fallback: Named_Titles direct HEAD
    for candidate in candidates:
        if not candidate:
            continue
        url = f"https://raw.githubusercontent.com/libretro-thumbnails/{emuSystemRepo}/master/Named_Titles/{quote(candidate)}.png"
        try:
            r = httpSession.head(url, timeout=(5, 10), allow_redirects=True)
        except requests.exceptions.RequestException:
            return
        if r.status_code == 200:
            save_hit(url, "Named_Titles")
            return

    log(f"could not find boxart in Libretro Thumbnails ({emuSystemRepo})")


def matchEmulatorToken(token: str, watched: set):
    """Match an executable name, AppImage/script basename, or Flatpak app ID against watched emulators."""
    if not token or token.startswith("-"):
        return None

    base = basename(token.strip()).lower()
    if not base:
        return None

    if base in watched:
        return base

    stem = splitext(base)[0]
    if stem in watched:
        return stem

    # Handle Flatpak app IDs like org.DolphinEmu.dolphin-emu or net.pcsx2.PCSX2
    if "." in base:
        last_segment = base.rsplit(".", 1)[-1]
        if last_segment in watched:
            return last_segment

    # Handle versioned AppImage names like pcsx2-v2.0-linux-appimage-x64-Qt.AppImage
    if base.endswith(".appimage"):
        head = re.split(r"[-_.]v?\d", stem, maxsplit=1)[0]
        if head in watched:
            return head

    return None


def extractRomArg(cmdline: list):
    """Find a ROM file argument in a process command line (including --flag=path forms)."""
    for arg in reversed(cmdline[1:]):
        if not arg:
            continue
        candidate = arg
        if arg.startswith("-"):
            if "=" in arg:
                candidate = arg.split("=", 1)[1].strip()
            else:
                continue
        _, ext = splitext(candidate)
        if ext.lower() in ROM_EXTENSIONS:
            return candidate
    return None


# --- RPCS3 (PS3) PARAM.SFO, Title-ID & GUI Detection ---
def parseParamSfoTitle(sfo_path: str):
    """Parse the official UTF-8 game TITLE from a PS3/PSP/Vita PARAM.SFO binary file."""
    if not sfo_path or not exists(sfo_path):
        return None
    try:
        with open(sfo_path, "rb") as f:
            data = f.read(65536)
    except OSError:
        return None

    if len(data) < 20 or data[:4] != b"\x00PSF":
        return None

    key_table_start, data_table_start, entry_count = struct.unpack_from("<III", data, 8)
    for i in range(min(entry_count, 256)):
        entry_off = 20 + i * 16
        if entry_off + 16 > len(data):
            break
        key_off, _data_fmt, data_len, _data_max, data_off = struct.unpack_from("<HHIII", data, entry_off)
        k_start = key_table_start + key_off
        k_end = data.find(b"\x00", k_start)
        if k_end == -1:
            continue
        key = data[k_start:k_end].decode("ascii", errors="ignore")
        if key == "TITLE":
            v_start = data_table_start + data_off
            v_end = min(len(data), v_start + data_len)
            raw_title = data[v_start:v_end].rstrip(b"\x00").decode("utf-8", errors="ignore")
            cleaned = re.sub(r"[\r\n]+", " ", raw_title)
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            return cleaned or None
    return None


def _getRpcs3HddGameDirs():
    home = expanduser("~")
    if sys.platform == "darwin":
        return [os.path.join(home, "Library", "Application Support", "rpcs3", "dev_hdd0", "game")]
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA", "")
        return [os.path.join(appdata, "rpcs3", "dev_hdd0", "game")] if appdata else []
    return [
        os.path.join(home, ".config", "rpcs3", "dev_hdd0", "game"),
        os.path.join(home, ".var", "app", "net.rpcs3.RPCS3", "config", "rpcs3", "dev_hdd0", "game"),
        os.path.join(home, "Emulation", "storage", "rpcs3", "dev_hdd0", "game"),
    ]


def _findRpcs3ParamSfoForTitleId(title_id: str):
    tid = title_id.upper()
    for game_dir in _getRpcs3HddGameDirs():
        candidate = os.path.join(game_dir, tid, "PARAM.SFO")
        if exists(candidate):
            return candidate
    return None


def _findParamSfoNearPath(path: str):
    """Look for PARAM.SFO next to an EBOOT.BIN or its parent PS3_GAME/game directory."""
    cur = dirname(path.rstrip("/\\"))
    for _ in range(3):
        if not cur:
            break
        for name in ("PARAM.SFO", "param.sfo"):
            candidate = os.path.join(cur, name)
            if exists(candidate):
                return candidate
        parent = dirname(cur)
        if parent == cur:
            break
        cur = parent
    return None


def resolveRpcs3Title(cmdline: list, proc=None):
    """Resolve an active RPCS3 game title from EBOOT.BIN, Title ID CLI arg, or open files (GUI)."""
    # 1. Check for EBOOT.BIN / PS3_GAME path or Title ID in command-line arguments
    for arg in reversed(cmdline[1:]):
        if not arg or arg.startswith("-"):
            continue
        sfo = _findParamSfoNearPath(arg)
        if sfo:
            title = parseParamSfoTitle(sfo)
            if title:
                return title
        m = PS3_TITLE_ID_RE.search(arg)
        if m:
            sfo = _findRpcs3ParamSfoForTitleId(m.group(1))
            if sfo:
                title = parseParamSfoTitle(sfo)
                if title:
                    return title

    # 2. GUI launch fallback: inspect open files for an active EBOOT.BIN or dev_hdd0/game/<TITLE_ID>
    if proc is not None:
        try:
            open_files = proc.open_files() or []
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, OSError):
            open_files = []

        for of in open_files:
            fpath = getattr(of, "path", "") or ""
            if not fpath:
                continue
            low = fpath.lower()
            if "eboot.bin" in low or "ps3_game" in low or "dev_hdd0/game/" in low or "dev_hdd0\\game\\" in low:
                sfo = _findParamSfoNearPath(fpath)
                if sfo:
                    title = parseParamSfoTitle(sfo)
                    if title:
                        return title
                m = PS3_TITLE_ID_RE.search(fpath)
                if m:
                    sfo = _findRpcs3ParamSfoForTitleId(m.group(1))
                    if sfo:
                        title = parseParamSfoTitle(sfo)
                        if title:
                            return title

    return None


# --- Cover Art & Steam Data ---
def getImageFromSGDB(loops=0):
    global coverImage
    global coverImageText

    log("searching for an icon using the SGDB")
    try:
        results = sgdb.search_game(gameName)
    except Exception as e:
        error(f"SGDB search failed: {e}")
        return

    if not results:
        log("could not find anything on SGDB")
        return

    log(f"found the game {results[0]} on SGDB")
    gridAppID = results[0].id

    try:
        gridIcons = sgdb.get_icons_by_gameid(game_ids=[gridAppID])
    except Exception as e:
        error(f"SGDB icon fetch failed: {e}")
        return

    if gridIcons is not None:
        gridIconsDict = {}
        for i, gridIcon in enumerate(gridIcons):
            gridIconsDict[i] = [gridIcon.height, gridIcon._nsfw, gridIcon.url, gridIcon.mime, gridIcon.author.name, gridIcon.id]

        gridIconsDict = sorted(gridIconsDict.items(), key=lambda x: x[1], reverse=True)

        for i in range(len(gridIconsDict)):
            entry = gridIconsDict[i][1]
            if entry[1] is False and entry[3] == "image/png":
                coverImage = entry[2]
                coverImageText = f"Art by {entry[4]} on SteamGrid DB"
                log("successfully retrieved icon from SGDB")
                with open(f"{BASE_DIR}/data/icons.txt", "a", encoding="utf-8") as icons:
                    icons.write(f"{gameName.lower()}={coverImage}||{coverImageText}\n")
                return

        log("failed, trying to load from the website directly")
        for i in range(len(gridIconsDict)):
            entry = gridIconsDict[i][1]
            if entry[1] is False:
                URL = f"https://www.steamgriddb.com/icon/{entry[5]}"
                page = makeWebRequest(URL)
                if page == "error":
                    return

                if page.status_code != 200:
                    error(f"status code {page.status_code} received when trying to web scrape SGDB, ignoring")
                    return

                soup = BeautifulSoup(page.content, "html.parser")
                img = soup.find("meta", property="og:image")
                if not img or not img.get("content"):
                    continue

                coverImage = img["content"]
                coverImageText = f"Art by {entry[4]} on SteamGrid DB"
                log("successfully retrieved icon from SGDB")

                with open(f"{BASE_DIR}/data/icons.txt", "a", encoding="utf-8") as icons:
                    icons.write(f"{gameName.lower()}={coverImage}||{coverImageText}\n")
                return

        log("failed to fetch icon from SGDB")
    else:
        log(f"SGDB doesn't seem to have any entries for {gameName}")


def getGameSteamID():
    global gameSteamID

    if not gameName or isPlayingEmulator:
        gameSteamID = 0
        return 0

    if gameSteamID:
        log(f"steam app ID {gameSteamID} was already set for {gameName}")
        return gameSteamID

    r = makeWebRequest(f"https://api.steampowered.com/IStoreService/GetAppList/v1/?key={steamAPIKey}&format=json")
    if r == "error":
        return 0

    sleep(0.2)

    if r.status_code == 403:
        error("Forbidden, Access to the steam API has been denied, please verify your steam API key")
        sys.exit(1)

    if r.status_code != 200:
        error(f"error code {r.status_code} met when requesting list of games in order to obtain an icon for {gameName}, ignoring")
        return 0

    response = safeJson(r, "Steam GetAppList")
    if not response:
        return 0

    apps = response.get("response", {}).get("apps", [])

    for i in apps:
        if gameName.lower() == i["name"].lower():
            if gameSteamID == 0:
                log(f"steam app ID {i['appid']} found for {gameName}")
            gameSteamID = i["appid"]
            return gameSteamID

    # for handling game demos
    if " demo" in gameName.lower():
        tempGameName = gameName.lower().replace(" demo", "")
        for i in apps:
            if tempGameName == i["name"].lower():
                if gameSteamID == 0:
                    log(f"steam app ID {i['appid']} found for {gameName}")
                gameSteamID = i["appid"]
                return gameSteamID

    log(f"could not find the steam app ID for {gameName}")
    gameSteamID = 0
    return 0


def getImageFromStorepage():
    global coverImage
    global coverImageText

    if gameSteamID == 0:
        coverImage = None
        coverImageText = None
        return

    log("getting icon from the steam store")
    try:
        r = makeWebRequest(f"https://store.steampowered.com/api/appdetails?appids={gameSteamID}")
        if r == "error":
            return

        sleep(0.2)

        if r.status_code != 200:
            error(f"error code {r.status_code} met when requesting store details for {gameName}, ignoring")
            coverImage = None
            coverImageText = None
            return

        response = safeJson(r, f"Steam store details ({gameName})")
        if not response:
            coverImage = None
            coverImageText = None
            return

        app_data = response.get(str(gameSteamID), {})
        if not app_data.get("success") or "data" not in app_data:
            coverImage = None
            coverImageText = None
            return

        coverImage = app_data["data"].get("header_image")
        coverImageText = f"{gameName} on Steam" if coverImage else None

        if coverImage:
            log(f"successfully found steam's icon for {gameName}")

    except Exception as e:
        error(f"Exception {e} raised when trying to fetch {gameName}'s icon thru steam, ignoring")
        coverImage = None
        coverImageText = None


def getGameReviews(retries=0):
    global gameReviewScore
    global gameReviewString

    if retries > 3:
        return

    r = makeWebRequest(f"https://store.steampowered.com/appreviews/{gameSteamID}?json=1")
    if r == "error":
        return

    sleep(0.2)

    if r.status_code != 200:
        error(f"error code {r.status_code} met when requesting the review score for {gameName}, ignoring")
        return

    response = safeJson(r, f"Steam reviews ({gameName})")
    if not response:
        return

    if response.get("success") != 1:
        getGameReviews(retries + 1)
        return

    summary = response.get("query_summary", {})

    if summary.get("total_positive", 0) == 0 or summary.get("total_reviews", 0) == 0:
        return

    gameReviewScore = round((summary["total_positive"] / summary["total_reviews"]) * 100, 2)
    gameReviewString = summary.get("review_score_desc", "")


def getGameImage():
    global coverImage
    global coverImageText

    coverImage = None
    coverImageText = None

    log(f"fetching icon for {gameName}")

    if exists(f"{BASE_DIR}/data/icons.txt"):
        with open(f"{BASE_DIR}/data/icons.txt", "r", encoding="utf-8") as icons:
            for i in icons:
                game = i.strip().split("=", 1)
                if len(game) == 2 and gameName.lower() == game[0]:
                    coverData = game[1].split("||")
                    coverImage = coverData[0] or None
                    coverImageText = coverData[1] if len(coverData) >= 2 and coverData[1] else None
                    log(f"found icon for {gameName} in cache")
                    return

    log("no image found in cache")

    if gridEnabled and not coverImage:
        getImageFromSGDB()

    if isPlayingEmulator and not coverImage:
        getImageFromLibretro()

    if appID != defaultAppID and appID != defaultLocalAppID and not coverImage:
        getImageFromDiscord()

    if steamStoreCoverartBackup and not coverImage:
        getImageFromStorepage()


def getGamePrice():
    r = makeWebRequest(f"https://store.steampowered.com/api/appdetails?appids={gameSteamID}&cc={steamStoreRegion}")
    if r == "error":
        return None

    sleep(0.2)

    if r.status_code != 200:
        error(f"error code {r.status_code} met when requesting price for {gameName}, ignoring")
        return None

    response = safeJson(r, f"Steam price ({gameName})")
    if not response:
        return None

    app_data = response.get(str(gameSteamID), {})
    if not app_data.get("success") or "data" not in app_data:
        return None

    data = app_data["data"]
    if data.get("is_free"):
        return "Free"

    if "price_overview" not in data:
        log(f"No price data found for {gameSteamID}")
        return None

    priceFormatted = data["price_overview"]["final_formatted"]

    discount = data["price_overview"].get("discount_percent", 0)
    if discount > 0:
        priceFormatted = f"{priceFormatted} (-{discount}%)"

    return priceFormatted


# --- Presence Sources (Steam, Web Scrape, Emulators, Local) ---
def getWebScrapePresence():
    global isPlayingSteamGame
    global isPlayingLocalGame
    global isPlayingEmulator
    global gameName
    global gameSteamID

    cookiesPath = f"{BASE_DIR}/cookies.txt"
    if not exists(cookiesPath):
        print("cookies.txt not found, this is because `WEB_SCRAPE` is enabled in the config")
        return

    try:
        cj = cookielib.MozillaCookieJar(cookiesPath)
        cj.load()
    except Exception as e:
        error(f"failed to load cookies.txt: {e}")
        return

    for i in userID.split(","):
        URL = f"https://steamcommunity.com/profiles/{i}/"
        sleep(0.2)

        # Standalone POST so Steam cookies never leak into the shared httpSession
        try:
            page = requests.post(
                URL,
                cookies=cj,
                headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"},
                timeout=(5, 15)
            )
        except requests.exceptions.SSLError as e:
            error(f"TLS/SSL error while web scraping {URL}: {e}")
            return
        except requests.exceptions.RequestException as e:
            error(f"error caught while web scraping data from {URL}, ignoring\n    error: {e}")
            return

        if page.status_code == 403:
            error("Forbidden, Access to Steam has been denied, please verify that your cookies are up to date")
        elif page.status_code != 200:
            error(f"error code {page.status_code} met when trying to fetch game thru webscraping, ignoring")
        else:
            soup = BeautifulSoup(page.content, "html.parser")
            for element in soup.find_all("div", class_="profile_in_game_name"):
                result = element.text.strip()
                if result and "Last Online" not in result:
                    isPlayingSteamGame = False
                    isPlayingLocalGame = False
                    isPlayingEmulator = False
                    gameSteamID = 0
                    gameName = result
                    return


def getSteamPresence():
    global isPlayingSteamGame
    global isPlayingLocalGame
    global isPlayingEmulator
    global gameSteamID

    r = makeWebRequest(f"https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/?key={steamAPIKey}&format=json&steamids={userID}")
    sleep(0.2)

    if r == "error":
        return gameName

    if r.status_code == 403:
        error("Forbidden, Access to the steam API has been denied, please verify your steam API key")
        sys.exit(1)

    if r.status_code != 200:
        error(f"error code {r.status_code} met when trying to fetch game, ignoring")
        return gameName

    response = safeJson(r, "Steam GetPlayerSummaries")
    if not response:
        return gameName

    players = response.get("response", {}).get("players", [])

    if len(players) != userID.count(",") + 1:
        error("There seems to be an incorrect account ID given, please verify that your user ID(s) are correct")

    sorted_response = []
    for steam_id in userID.split(","):
        for player in players:
            if player["steamid"] == steam_id:
                sorted_response.append(player)
                break

    for player in sorted_response:
        if "gameextrainfo" in player:
            game_title = player["gameextrainfo"]
            if game_title != gameName:
                log(f"found game {game_title} played by {player['personaname']}")
            isPlayingSteamGame = True
            isPlayingLocalGame = False
            isPlayingEmulator = False
            gameSteamID = int(player["gameid"]) if "gameid" in player else 0
            return game_title

    isPlayingSteamGame = False
    gameSteamID = 0
    return ""


def getSteamRichPresence():
    global gameRichPresence

    for i in userID.split(","):
        URL = f"https://steamcommunity.com/miniprofile/{int(i) - 76561197960265728}"
        pageRequest = makeWebRequest(URL)
        if pageRequest == "error":
            return

        sleep(0.2)

        if pageRequest.status_code != 200:
            error(f"status code {pageRequest.status_code} returned whilst trying to fetch the enhanced rich presence info for steam user ID `{i}`, ignoring function")
            return

        soup = BeautifulSoup(pageRequest.content, "html.parser")

        miniGameName = soup.find("span", class_="miniprofile_game_name")
        if miniGameName is not None:
            mini_text = miniGameName.get_text(strip=True)
            if mini_text and gameName != mini_text:
                break

        rich_presence = soup.find("span", class_="rich_presence")
        if rich_presence is not None:
            gameRichPresence = rich_presence.get_text(strip=True)
        else:
            gameRichPresence = ""


def queryRetroArchUDP(host="127.0.0.1", port=55355):
    """Query RetroArch's Network Control Interface (UDP GET_STATUS)."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(0.4)
    try:
        sock.sendto(b"GET_STATUS\n", (host, int(port)))
        data, _ = sock.recvfrom(2048)
    except (socket.timeout, OSError):
        return None
    finally:
        sock.close()

    reply = data.decode("utf-8", errors="ignore").strip()
    if not reply.startswith("GET_STATUS"):
        return None

    payload = reply[len("GET_STATUS"):].strip()
    if not payload or payload.startswith("CONTENTLESS"):
        return None

    parts = payload.split(" ", 1)
    if len(parts) < 2:
        return None

    play_state = parts[0].upper()   # PLAYING or PAUSED
    content_info = parts[1].strip()
    if "," not in content_info:
        return None

    system_id, remainder = content_info.split(",", 1)
    raw_game = re.sub(r",crc32=[^,]*$", "", remainder).strip()
    if not raw_game:
        return None

    title = cleanRomTitle(raw_game)
    sys_key = system_id.strip().lower()
    if sys_key and sys_key != "none":
        sys_label = SYSTEM_DISPLAY_LABELS.get(sys_key, system_id.replace("_", " ").upper())
    else:
        sys_label = ""
    state_prefix = "Paused on RetroArch" if play_state == "PAUSED" else "Playing on RetroArch"
    emu_status = f"{state_prefix} ({sys_label})" if sys_label else state_prefix
    repo = resolveLibretroRepo(system_hint=sys_key)
    return title, emu_status, raw_game, repo


def getEmulatorPresence(emu_config, prev_game=""):
    """Detect loaded ROMs from RetroArch (UDP) or standalone EmuDeck emulators (cmdline)."""
    global gameName
    global gameRichPresence
    global startTime
    global isPlayingLocalGame
    global isPlayingSteamGame
    global isPlayingEmulator
    global gameSteamID
    global emuRawRomName
    global emuSystemRepo

    # 1. RetroArch UDP query (works even when switching ROMs without restarting RetroArch)
    if emu_config.get("RETROARCH_UDP_ENABLED", True):
        ra_result = queryRetroArchUDP(
            emu_config.get("RETROARCH_HOST", "127.0.0.1"),
            emu_config.get("RETROARCH_PORT", 55355)
        )
        if ra_result:
            rom_title, emu_status, raw_rom, repo = ra_result
            if prev_game != rom_title:
                log(f"detected RetroArch ROM: {rom_title} [{emu_status}]")
            gameName = rom_title
            gameRichPresence = emu_status
            emuRawRomName = raw_rom
            emuSystemRepo = repo
            isPlayingEmulator = True
            isPlayingLocalGame = False
            isPlayingSteamGame = False
            gameSteamID = 0
            return True

    # 2. Standalone EmuDeck emulators via lightweight two-pass process scan
    if not emu_config.get("DETECT_STANDALONE_ROMS", True):
        return False

    watched = {p.lower() for p in emu_config.get("PROCESSES", [])}
    if not watched:
        return False

    try:
        # Pass 1: cheap name-only iteration; only read /proc/<pid>/cmdline for
        # matching emulators, AppImages, or known launcher wrappers (~95% fewer reads)
        for proc in psutil.process_iter(["name"]):
            try:
                proc_name = proc.info.get("name") or ""
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

            proc_low = proc_name.lower()
            proc_stem = splitext(proc_low)[0]
            matched_emu = matchEmulatorToken(proc_name, watched)

            if not matched_emu:
                is_wrapper = (
                    proc_low in EMULATOR_WRAPPER_NAMES
                    or proc_stem in EMULATOR_WRAPPER_NAMES
                    or proc_low.endswith(".appimage")
                    or proc_low.endswith(".sh")
                )
                if not is_wrapper:
                    continue

            try:
                cmdline = proc.cmdline() or []
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

            if not matched_emu and len(cmdline) >= 2:
                for token in cmdline[:-1]:
                    matched_emu = matchEmulatorToken(token, watched)
                    if matched_emu:
                        break

            if not matched_emu:
                continue

            # RPCS3 special handling: supports installed PKG Title IDs, PARAM.SFO titles, and GUI launches
            if matched_emu == "rpcs3":
                rpcs3_title = resolveRpcs3Title(cmdline, proc)
                if rpcs3_title:
                    if prev_game != rpcs3_title:
                        log(f"detected RPCS3 game: {rpcs3_title}")
                    try:
                        proc_start = int(proc.create_time() or time())
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                        proc_start = int(time())
                    gameName = rpcs3_title
                    gameRichPresence = "Playing on RPCS3"
                    emuRawRomName = rpcs3_title
                    emuSystemRepo = "Sony_-_PlayStation_3"
                    startTime = proc_start
                    isPlayingEmulator = True
                    isPlayingLocalGame = True
                    isPlayingSteamGame = False
                    gameSteamID = 0
                    return True

            if len(cmdline) < 2:
                continue

            rom_arg = extractRomArg(cmdline)
            if rom_arg:
                rom_title = cleanRomTitle(rom_arg)
                emu_label = EMULATOR_DISPLAY_NAMES.get(matched_emu, matched_emu.upper())
                repo = resolveLibretroRepo(rom_path=rom_arg, emu_key=matched_emu, cmdline=cmdline)
                sys_label = LIBRETRO_REPO_TO_LABEL.get(repo, "") if matched_emu == "retroarch" and repo else ""
                if prev_game != rom_title:
                    log(f"detected {emu_label} ROM: {rom_title}")
                try:
                    proc_start = int(proc.create_time() or time())
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    proc_start = int(time())
                gameName = rom_title
                gameRichPresence = f"Playing on {emu_label} ({sys_label})" if sys_label else f"Playing on {emu_label}"
                emuRawRomName = rom_arg
                emuSystemRepo = repo
                startTime = proc_start
                isPlayingEmulator = True
                isPlayingLocalGame = True
                isPlayingSteamGame = False
                gameSteamID = 0
                return True
    except Exception as e:
        error(f"error scanning emulator processes: {e}")

    return False


# --- Heroic Games Launcher & Lutris Detection (Linux / Steam Deck) ---
def _getHeroicConfigRoots():
    home = expanduser("~")
    return [
        os.path.join(home, ".config", "heroic"),
        os.path.join(home, ".var", "app", "com.heroicgameslauncher.hgl", "config", "heroic"),
    ]


def _loadHeroicInstalledGames():
    """Load installed Epic/GOG/Amazon/Sideloaded games from Heroic (mtime-cached)."""
    global heroicGamesCache
    global heroicCacheMtimes

    files_to_check = []
    for root in _getHeroicConfigRoots():
        if not os.path.isdir(root):
            continue
        files_to_check.extend([
            (os.path.join(root, "legendaryConfig", "legendary", "installed.json"), "epic"),
            (os.path.join(root, "gog_store", "installed.json"), "gog"),
            (os.path.join(root, "store_cache", "gog_library.json"), "gog_meta"),
            (os.path.join(root, "nile_config", "nile", "installed.json"), "amazon"),
            (os.path.join(root, "store_cache", "nile_library.json"), "amazon_meta"),
            (os.path.join(root, "sideload_apps", "library.json"), "sideload"),
        ])

    current_mtimes = {}
    for path, _ in files_to_check:
        if exists(path):
            try:
                current_mtimes[path] = getmtime(path)
            except OSError:
                continue

    if current_mtimes == heroicCacheMtimes and heroicGamesCache:
        return heroicGamesCache

    title_by_app = {}
    # First collect metadata titles for GOG / Amazon where installed.json only has appName
    for path, kind in files_to_check:
        if kind not in ("gog_meta", "amazon_meta") or path not in current_mtimes:
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            games = data.get("games", []) if isinstance(data, dict) else []
            for g in games:
                if isinstance(g, dict) and g.get("app_name") and g.get("title"):
                    title_by_app[str(g["app_name"])] = str(g["title"])
        except (OSError, json.JSONDecodeError):
            continue

    install_map = {}
    for path, kind in files_to_check:
        if path not in current_mtimes or kind.endswith("_meta"):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            continue

        if kind == "epic" and isinstance(data, dict):
            for app_id, info in data.items():
                if not isinstance(info, dict):
                    continue
                ip = (info.get("install_path") or "").rstrip("/\\")
                title = info.get("title") or title_by_app.get(str(app_id))
                if ip and title:
                    install_map[ip.lower()] = (title, "Epic")
        elif kind == "gog" and isinstance(data, dict):
            for info in data.get("installed", []):
                if not isinstance(info, dict):
                    continue
                ip = (info.get("install_path") or "").rstrip("/\\")
                app_id = str(info.get("appName") or "")
                title = info.get("title") or title_by_app.get(app_id) or basename(ip)
                if ip and title:
                    install_map[ip.lower()] = (title, "GOG")
        elif kind == "amazon" and isinstance(data, list):
            for info in data:
                if not isinstance(info, dict):
                    continue
                ip = (info.get("path") or "").rstrip("/\\")
                app_id = str(info.get("id") or "")
                title = title_by_app.get(app_id) or basename(ip)
                if ip and title:
                    install_map[ip.lower()] = (title, "Amazon")
        elif kind == "sideload" and isinstance(data, dict):
            for info in data.get("games", []):
                if not isinstance(info, dict):
                    continue
                install_obj = info.get("install") if isinstance(info.get("install"), dict) else {}
                exe_path = (install_obj.get("executable") or "").rstrip("/\\")
                folder = dirname(exe_path) if exe_path else ""
                title = info.get("title")
                if folder and title:
                    install_map[folder.lower()] = (title, "Heroic")

    heroicGamesCache = install_map
    heroicCacheMtimes = current_mtimes
    return heroicGamesCache


def _getLutrisDbPaths():
    home = expanduser("~")
    return [
        os.path.join(home, ".local", "share", "lutris", "pga.db"),
        os.path.join(home, ".var", "app", "net.lutris.Lutris", "data", "lutris", "pga.db"),
    ]


def _loadLutrisInstalledGames():
    """Load installed games from Lutris's pga.db SQLite database (read-only, mtime-cached)."""
    global lutrisGamesCache
    global lutrisCacheMtime

    db_path = None
    for candidate in _getLutrisDbPaths():
        if exists(candidate):
            db_path = candidate
            break

    if not db_path:
        return []

    try:
        mtime = getmtime(db_path)
    except OSError:
        return lutrisGamesCache

    if mtime == lutrisCacheMtime and lutrisGamesCache:
        return lutrisGamesCache

    entries = []
    conn = None
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=1.0)
        cur = conn.execute(
            "SELECT name, slug, directory FROM games "
            "WHERE installed = 1 AND name IS NOT NULL AND name != ''"
        )
        for name, slug, directory in cur.fetchall():
            norm_dir = (directory or "").rstrip("/\\").lower()
            entries.append((str(name), (slug or "").lower(), norm_dir))
        lutrisGamesCache = entries
        lutrisCacheMtime = mtime
    except sqlite3.Error:
        pass
    finally:
        if conn is not None:
            try:
                conn.close()
            except sqlite3.Error:
                pass

    return lutrisGamesCache


def matchLauncherGameFromCmdline(cmdline_text_lower: str, heroic_map: dict, lutris_games: list):
    """Pure matching helper: check if a process command line belongs to a Heroic or Lutris game."""
    if not cmdline_text_lower:
        return None

    # Prefer longest install_path match so nested paths match accurately
    for install_path, (title, store) in sorted(heroic_map.items(), key=lambda kv: len(kv[0]), reverse=True):
        if install_path and install_path in cmdline_text_lower:
            status = f"Playing via Heroic ({store})" if store != "Heroic" else "Playing via Heroic"
            return title, status

    for name, slug, directory in lutris_games:
        if directory and len(directory) > 4 and directory in cmdline_text_lower:
            return name, "Playing via Lutris"
        if "lutris-wrapper" in cmdline_text_lower and slug and slug in cmdline_text_lower:
            return name, "Playing via Lutris"

    return None


def getLauncherPresence(launcher_config, prev_game=""):
    """Detect running games launched via Heroic Games Launcher or Lutris."""
    global gameName
    global gameRichPresence
    global startTime
    global isPlayingLocalGame
    global isPlayingSteamGame
    global isPlayingEmulator
    global gameSteamID
    global emuRawRomName
    global emuSystemRepo

    if not launcher_config.get("ENABLED", True):
        return False

    heroic_map = _loadHeroicInstalledGames() if launcher_config.get("HEROIC", True) else {}
    lutris_games = _loadLutrisInstalledGames() if launcher_config.get("LUTRIS", True) else []

    if not heroic_map and not lutris_games:
        return False

    try:
        for proc in psutil.process_iter(["cmdline", "create_time"]):
            try:
                cmdline = proc.info.get("cmdline") or []
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

            if not cmdline:
                continue

            joined = " ".join(cmdline).lower()
            matched = matchLauncherGameFromCmdline(joined, heroic_map, lutris_games)
            if matched:
                title, status = matched
                if prev_game != title:
                    log(f"detected launcher game: {title} [{status}]")
                gameName = title
                gameRichPresence = status
                startTime = int(proc.info.get("create_time") or time())
                isPlayingLocalGame = True
                isPlayingSteamGame = False
                isPlayingEmulator = False
                emuRawRomName = ""
                emuSystemRepo = None
                gameSteamID = 0
                return True
    except Exception as e:
        error(f"error scanning Heroic/Lutris processes: {e}")

    return False


# --- LAN Relay Mode (Steam Deck headless server -> Desktop Discord client) ---
def _detectLocalRelayPayload(config, prev_game=""):
    """Detect local Emulator / Heroic / Lutris / Local game for LAN relay server."""
    global gameName, gameRichPresence, startTime, isPlayingLocalGame
    global isPlayingSteamGame, isPlayingEmulator, gameSteamID, emuRawRomName, emuSystemRepo

    gameName = ""
    gameRichPresence = ""
    emuRawRomName = ""
    emuSystemRepo = None
    isPlayingEmulator = False
    isPlayingLocalGame = False
    isPlayingSteamGame = False
    gameSteamID = 0

    emu_cfg = config.get("EMULATORS", {})
    if emu_cfg.get("ENABLED", True):
        getEmulatorPresence(emu_cfg, prev_game)

    if not gameName:
        launcher_cfg = config.get("LAUNCHERS", {})
        if launcher_cfg.get("ENABLED", True):
            getLauncherPresence(launcher_cfg, prev_game)

    if not gameName and config.get("LOCAL_GAMES", {}).get("ENABLED", False):
        getLocalPresence()

    if not gameName:
        return {"active": False}

    return {
        "active": True,
        "game_name": gameName,
        "rich_presence": gameRichPresence,
        "start_time": int(startTime or time()),
        "is_emulator": bool(isPlayingEmulator),
        "emu_raw_rom": emuRawRomName,
        "emu_system_repo": emuSystemRepo,
    }


def runRelayServer():
    """Run a lightweight headless HTTP relay server (no Discord client needed on this device)."""
    config = getConfigFile(force=True)
    relay_cfg = config.get("RELAY", {})
    host = relay_cfg.get("HOST", "0.0.0.0")
    port = int(relay_cfg.get("PORT", 58420))
    expected_token = relay_cfg.get("TOKEN", "")
    last_reported = {"name": ""}

    class RelayHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in ("/status", "/"):
                self.send_response(404)
                self.end_headers()
                return

            if expected_token and self.headers.get("X-Relay-Token", "") != expected_token:
                self.send_response(403)
                self.end_headers()
                return

            cfg = getConfigFile()
            payload = _detectLocalRelayPayload(cfg, last_reported["name"])
            last_reported["name"] = payload.get("game_name", "") if payload.get("active") else ""
            body = json.dumps(payload).encode("utf-8")

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            # Keep relay logs quiet unless something changes
            return

    server = ThreadingHTTPServer((host, port), RelayHandler)
    log(f"LAN relay server listening on http://{host}:{port}/status (no Discord client required on this device)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("shutting down LAN relay server...")
    finally:
        server.server_close()


def getRelayPresence(relay_config, prev_game=""):
    """Fetch active emulator/launcher/local game from a remote LAN relay server (e.g. Steam Deck)."""
    global gameName, gameRichPresence, startTime, isPlayingLocalGame
    global isPlayingSteamGame, isPlayingEmulator, gameSteamID, emuRawRomName, emuSystemRepo

    remote_url = (relay_config.get("REMOTE_URL") or "").strip().rstrip("/")
    if not remote_url:
        return False

    url = remote_url if remote_url.endswith("/status") else f"{remote_url}/status"
    headers = {}
    token = relay_config.get("TOKEN", "")
    if token:
        headers["X-Relay-Token"] = token

    try:
        r = httpSession.get(url, headers=headers, timeout=(2, 4))
    except requests.exceptions.RequestException:
        return False

    if r.status_code != 200:
        return False

    data = safeJson(r, "LAN relay status")
    if not isinstance(data, dict) or not data.get("active") or not data.get("game_name"):
        return False

    title = str(data["game_name"])
    if prev_game != title:
        log(f"received LAN relay game: {title}")

    gameName = title
    gameRichPresence = str(data.get("rich_presence") or "")
    startTime = int(data.get("start_time") or time())
    isPlayingEmulator = bool(data.get("is_emulator", False))
    isPlayingLocalGame = True
    isPlayingSteamGame = False
    emuRawRomName = str(data.get("emu_raw_rom") or "")
    emuSystemRepo = data.get("emu_system_repo") or None
    gameSteamID = 0
    return True


# --- Self-Diagnostic Mode (`python3 main.py --doctor`) ---
def runDoctor():
    """Run a clean pass/warn/fail diagnostic check without printing secrets."""
    print("==========================================================")
    print("  Omni Presence Doctor")
    print("==========================================================")

    failures = 0

    def ok(msg):
        print(f"  [PASS] {msg}")

    def warn(msg):
        print(f"  [WARN] {msg}")

    def fail(msg):
        nonlocal failures
        failures += 1
        print(f"  [FAIL] {msg}")

    # 1. Python & pypresence
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    ok(f"Python {py_ver} ({sys.platform})")
    try:
        import pypresence as _pp
        pp_ver = getattr(_pp, "__version__", "unknown")
    except Exception:
        pp_ver = "unknown"
    if SUPPORTS_RPC_NAME and SUPPORTS_STATUS_DISPLAY_TYPE and SUPPORTS_RPC_URLS:
        ok(f"pypresence {pp_ver} (supports title override & clickable URLs)")
    else:
        warn(f"pypresence {pp_ver} is older than 4.6; run `pip install -U pypresence` for real fallback titles")

    # 2. Config file
    cfg_path = f"{BASE_DIR}/config.json"
    config = None
    if not exists(cfg_path):
        fail(f"config.json not found at {cfg_path} (run `python3 setupwizard.py`)")
    else:
        try:
            config = getConfigFile(force=True)
            api_key = config.get("STEAM_API_KEY", "")
            raw_ids = config.get("USER_IDS", "")
            if not api_key or api_key == "STEAM_API_KEY":
                fail("STEAM_API_KEY is missing or still set to placeholder")
            else:
                ok("config.json loaded and STEAM_API_KEY is set")
            if not raw_ids or raw_ids == "USER_ID":
                fail("USER_IDS is missing or still set to placeholder")
            else:
                uid_str = parseUserIDs(raw_ids)
                ok(f"USER_IDS configured ({uid_str.count(',') + 1} account(s))")
        except SystemExit:
            fail("config.json could not be parsed as valid JSON")

    # 3. Steam Web API reachability & profile visibility
    if config and config.get("STEAM_API_KEY") not in ("", "STEAM_API_KEY") and config.get("USER_IDS") not in ("", "USER_ID"):
        uid_str = parseUserIDs(config["USER_IDS"])
        r = makeWebRequest(
            f"https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/"
            f"?key={config['STEAM_API_KEY']}&format=json&steamids={uid_str}"
        )
        if r == "error":
            fail("Could not reach Steam Web API (network error)")
        elif r.status_code == 403:
            fail("Steam Web API returned 403 Forbidden (invalid STEAM_API_KEY)")
        elif r.status_code != 200:
            fail(f"Steam Web API returned HTTP {r.status_code}")
        else:
            data = safeJson(r, "doctor GetPlayerSummaries")
            players = (data or {}).get("response", {}).get("players", [])
            if not players:
                fail("Steam Web API returned no matching players for USER_IDS")
            else:
                for p in players:
                    name = p.get("personaname", "Unknown")
                    vis = p.get("communityvisibilitystate", 0)
                    if vis == 3:
                        ok(f"Steam profile '{name}' is reachable & Public")
                    else:
                        warn(f"Steam profile '{name}' is NOT Public (set Game Details to Public on Steam)")

    # 4. Discord IPC socket check
    if sys.platform.startswith("linux"):
        ipc_path = os.path.join(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"), "discord-ipc-0")
        if os.path.isdir(ipc_path) and not os.path.islink(ipc_path):
            fail(f"{ipc_path} is a stale directory (likely from RetroArch Flatpak); run `rmdir {ipc_path}`")

    try:
        from pypresence.utils import get_ipc_path
        found_ipc = get_ipc_path()
        if found_ipc:
            ok(f"Discord IPC socket found: {found_ipc}")
        else:
            warn("No running Discord/Vesktop IPC socket found (start Discord/Vesktop on this machine)")
    except Exception as e:
        warn(f"Could not inspect Discord IPC socket: {e}")

    # 5. RetroArch UDP & Flatpak override check
    emu_cfg = (config or {}).get("EMULATORS", {})
    if emu_cfg.get("ENABLED", True):
        ra_host = emu_cfg.get("RETROARCH_HOST", "127.0.0.1")
        ra_port = emu_cfg.get("RETROARCH_PORT", 55355)
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.35)
        try:
            sock.sendto(b"GET_STATUS\n", (ra_host, int(ra_port)))
            reply, _ = sock.recvfrom(512)
            ok(f"RetroArch UDP ({ra_host}:{ra_port}) responded: {reply.decode('utf-8', errors='ignore').strip()}")
        except (socket.timeout, OSError):
            warn(f"RetroArch UDP ({ra_host}:{ra_port}) not responding (normal if RetroArch is closed)")
        finally:
            sock.close()

        if sys.platform.startswith("linux"):
            try:
                has_ra = subprocess.run(
                    ["flatpak", "info", "org.libretro.RetroArch"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False
                ).returncode == 0
                if has_ra:
                    ov = subprocess.run(
                        ["flatpak", "override", "--user", "--show", "org.libretro.RetroArch"],
                        capture_output=True, text=True, check=False
                    )
                    if "!xdg-run/discord-ipc-0" in ov.stdout:
                        ok("RetroArch Flatpak discord-ipc-0 override is applied")
                    else:
                        warn("RetroArch Flatpak lacks discord-ipc-0 override; run `./installer.sh` or `flatpak override --user --nofilesystem=xdg-run/discord-ipc-0 org.libretro.RetroArch`")
            except FileNotFoundError:
                pass

    # 6. LAN Relay check (if configured in client mode)
    relay_cfg = (config or {}).get("RELAY", {})
    if relay_cfg.get("MODE") == "client":
        remote_url = (relay_cfg.get("REMOTE_URL") or "").strip().rstrip("/")
        if not remote_url:
            fail("RELAY.MODE is 'client' but RELAY.REMOTE_URL is empty")
        else:
            test_url = remote_url if remote_url.endswith("/status") else f"{remote_url}/status"
            hdrs = {"X-Relay-Token": relay_cfg["TOKEN"]} if relay_cfg.get("TOKEN") else {}
            try:
                rr = httpSession.get(test_url, headers=hdrs, timeout=(2, 4))
                if rr.status_code == 200:
                    ok(f"LAN relay server reachable at {test_url}")
                else:
                    warn(f"LAN relay server at {test_url} returned HTTP {rr.status_code}")
            except requests.exceptions.RequestException:
                warn(f"LAN relay server at {test_url} is unreachable (normal if Deck is asleep)")

    print("==========================================================")
    if failures == 0:
        print("All critical checks passed!")
        return 0
    print(f"{failures} critical check(s) failed. Fix the [FAIL] items above and re-run `--doctor`.")
    return 1


# --- Discord Detectable Games Cache (12h TTL, Persisted to Disk) ---
def getCustomGameIDs():
    global customGameIDsCache
    global customGameIDsLastMtime

    path = f"{BASE_DIR}/data/customGameIDs.json"
    if not exists(path):
        customGameIDsCache = {}
        customGameIDsLastMtime = None
        return customGameIDsCache

    try:
        currentMtime = getmtime(path)
    except OSError:
        return customGameIDsCache

    if currentMtime == customGameIDsLastMtime:
        return customGameIDsCache

    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        normalized = {}
        for name, cid in raw.items():
            normalized[removeChars(name.lower(), IGNORED_CHARS)] = str(cid)
            normalized[removeChars((name + " demo").lower(), IGNORED_CHARS)] = str(cid)
        customGameIDsCache = normalized
        customGameIDsLastMtime = currentMtime
        log(f"loaded {len(raw)} custom discord game IDs from disk")
    except (OSError, json.JSONDecodeError) as e:
        error(f"failed to load customGameIDs.json, keeping previous entries: {e}")

    return customGameIDsCache


def loadDiscordCacheFromDisk():
    global discordGamesCache
    global discordSteamIdCache
    global discordCacheTimestamp

    if not exists(DISCORD_CACHE_FILE):
        return False

    try:
        with open(DISCORD_CACHE_FILE, "r", encoding="utf-8") as f:
            cached = json.load(f)
        ts = float(cached.get("timestamp", 0))
        titles = cached.get("titles")
        steam_ids = cached.get("steam_ids")
        if isinstance(titles, dict) and isinstance(steam_ids, dict) and (time() - ts) < DISCORD_CACHE_TTL:
            discordGamesCache = titles
            discordSteamIdCache = steam_ids
            discordCacheTimestamp = ts
            age_hours = round((time() - ts) / 3600, 1)
            log(
                f"loaded Discord games cache from disk "
                f"({len(steam_ids)} Steam SKU links, {len(titles)} titles/aliases, {age_hours}h old)"
            )
            return True
    except (OSError, ValueError, json.JSONDecodeError) as e:
        error(f"could not read disk Discord cache, will refresh from API: {e}")

    return False


def saveDiscordCacheToDisk(timestamp, titles, steam_ids):
    try:
        os.makedirs(f"{BASE_DIR}/data", exist_ok=True)
        tmp_path = f"{DISCORD_CACHE_FILE}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump({
                "timestamp": timestamp,
                "titles": titles,
                "steam_ids": steam_ids
            }, f)
        os.replace(tmp_path, DISCORD_CACHE_FILE)
    except OSError as e:
        error(f"could not save Discord cache to disk (continuing in RAM): {e}")


def refreshDiscordGamesCache(force=False):
    global discordGamesCache
    global discordSteamIdCache
    global discordCacheTimestamp

    now = time()
    hasExistingCache = bool(discordGamesCache or discordSteamIdCache)
    if not force and hasExistingCache and (now - discordCacheTimestamp) < DISCORD_CACHE_TTL:
        return True

    if not force and not hasExistingCache:
        if loadDiscordCacheFromDisk():
            return True

    log("refreshing Discord detectable games cache...")
    r = makeWebRequest("https://discord.com/api/v10/applications/detectable")

    if r == "error" or r.status_code != 200:
        status = "request error" if r == "error" else f"status code {r.status_code}"
        if hasExistingCache:
            error(f"failed to refresh Discord games cache ({status}); keeping existing cache and retrying in 10 minutes")
            discordCacheTimestamp = now - DISCORD_CACHE_TTL + DISCORD_CACHE_RETRY_DELAY
            return True
        error(f"failed to fetch Discord detectable games ({status})")
        return False

    data = safeJson(r, "Discord detectable games")
    if not isinstance(data, list):
        if hasExistingCache:
            discordCacheTimestamp = now - DISCORD_CACHE_TTL + DISCORD_CACHE_RETRY_DELAY
            return True
        return False

    newTitleCache = {}
    newSteamIdCache = {}

    for entry in data:
        entry_id = entry.get("id")
        entry_name = entry.get("name")
        if not entry_id or not entry_name:
            continue

        cid = str(entry_id)

        # Index Steam App IDs from Discord's third_party_skus
        skus = entry.get("third_party_skus")
        if isinstance(skus, list):
            for sku in skus:
                if isinstance(sku, dict) and sku.get("distributor") == "steam":
                    sku_id = sku.get("id") or sku.get("sku")
                    if sku_id:
                        steam_id_str = str(sku_id).strip()
                        if steam_id_str and steam_id_str not in newSteamIdCache:
                            newSteamIdCache[steam_id_str] = cid

        # Index normalized names and aliases
        names = [entry_name, entry_name + " demo"]
        if "aliases" in entry and isinstance(entry["aliases"], list):
            names.extend(entry["aliases"])

        for name in names:
            key = removeChars(name.lower(), IGNORED_CHARS)
            if key not in newTitleCache:
                newTitleCache[key] = cid

    discordGamesCache = newTitleCache
    discordSteamIdCache = newSteamIdCache
    discordCacheTimestamp = now
    saveDiscordCacheToDisk(now, newTitleCache, newSteamIdCache)
    log(
        f"cached {len(data)} Discord games "
        f"({len(newSteamIdCache)} Steam SKU links, {len(newTitleCache)} titles/aliases) for 12 hours"
    )
    return True


def getGameDiscordID():
    global appID
    log(f"looking up Discord game ID for {gameName}")

    target = removeChars(gameName.lower(), IGNORED_CHARS)

    # 1. Check user's manual custom overrides first
    customIDs = getCustomGameIDs()
    if target in customIDs:
        appID = customIDs[target]
        log(f"found custom Discord game ID {appID} for {target}")
        return

    # Refresh 12-hour cache if empty or expired
    refreshDiscordGamesCache()

    # 2. Exact match by Steam App ID via Discord's third_party_skus
    if gameSteamID:
        steam_id_str = str(gameSteamID)
        if steam_id_str in discordSteamIdCache:
            appID = discordSteamIdCache[steam_id_str]
            log(f"matched Discord game ID {appID} via Steam App ID {steam_id_str}")
            return

    # 3. Fallback to normalized title/alias match
    if target in discordGamesCache:
        appID = discordGamesCache[target]
        log(f"found cached Discord game ID {appID} for {target}")
        return

    # 4. Fallback to default app ID (real title will be pushed via pypresence 4.6+ override)
    if isPlayingLocalGame or isPlayingEmulator:
        log(f"could not find the discord game ID for {gameName}, defaulting to the secondary, local game ID")
        appID = str(defaultLocalAppID)
        return

    log(f"could not find the discord game ID for {gameName}, defaulting to the default game ID")
    appID = str(defaultAppID)


def getImageFromDiscord():
    global coverImage
    global coverImageText

    log("getting icon from Discord")

    try:
        r = makeWebRequest(f"https://discord.com/api/v10/applications/{appID}/rpc")
        if r == "error":
            return

        if r.status_code != 200:
            error(f"status code {r.status_code} returned when requesting more info about {gameName} from Discord, ignoring")
            coverImage = None
            coverImageText = None
            return

        response = safeJson(r, f"Discord RPC app info ({gameName})")
        if not response:
            coverImage = None
            coverImageText = None
            return

        icon_hash = response.get("icon")
        if not icon_hash:
            coverImage = None
            coverImageText = None
            return

        coverImage = f"https://cdn.discordapp.com/app-icons/{appID}/{icon_hash}.webp"
        coverImageText = response.get("name") or gameName
        log(f"successfully found Discord icon for {gameName}")

    except Exception as e:
        error(f"Exception {e} raised when trying to fetch {gameName}'s icon from Discord, ignoring")
        coverImage = None
        coverImageText = None


def getLocalPresence():
    global gameName
    global startTime
    global isPlayingLocalGame
    global isPlayingSteamGame
    global isPlayingEmulator
    global gameSteamID

    config = getConfigFile()
    localGames = list(map(str.lower, config["LOCAL_GAMES"]["GAMES"]))

    gameFound = False

    try:
        processCreationTimes = []
        processNames = []

        for proc in psutil.process_iter():
            try:
                processCreationTimes.append(int(proc.create_time()))
                processNames.append(proc.name().lower())
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
    except Exception:
        return

    for game in localGames:
        if game in processNames:
            processCreationTime = processCreationTimes[processNames.index(game)]
            processName = game

            if not isPlaying:
                log(f"found {processName} running locally")

            gameFound = True
            break

    if not gameFound:
        isPlayingLocalGame = False
        return

    gamesFilePath = f"{BASE_DIR}/data/games.txt"
    if exists(gamesFilePath):
        with open(gamesFilePath, "r+", encoding="utf-8") as gamesFile:
            for i in gamesFile:
                game = i.strip().split("=", 1)
                if len(game) == 2 and game[0].lower() == processName.lower():
                    gameName = game[1]
                    startTime = processCreationTime
                    isPlayingLocalGame = True
                    isPlayingSteamGame = False
                    isPlayingEmulator = False
                    gameSteamID = 0

                    if not isPlaying:
                        log(f"found name for {gameName} on disk")
                    return

            log(f"could not find a name for {processName}, adding an entry to games.txt")
            gamesFile.write(f"{processName}={processName.title()}\n")
    else:
        log("games.txt does not exist, creating one")
        with open(gamesFilePath, "a", encoding="utf-8") as gamesFile:
            gamesFile.write(f"{processName}={processName.title()}\n")

    isPlayingLocalGame = True
    isPlayingSteamGame = False
    isPlayingEmulator = False
    gameSteamID = 0
    gameName = processName.title()
    startTime = processCreationTime


# --- Discord IPC Connection & Presence Push ---
def connectRPC():
    global RPC
    closeRPC()
    try:
        rpc_client = Presence(client_id=str(appID))
        rpc_client.connect()
        RPC = rpc_client
        return True
    except Exception as e:
        error(f"failed to connect to Discord RPC: {e}")
        RPC = None
        return False


def closeRPC():
    global RPC
    if RPC is None:
        return
    try:
        RPC.clear()
        RPC.close()
    except Exception as e:
        error(f"error closing previous RPC connection (ignoring): {e}")
    finally:
        RPC = None


def pushRpcUpdate(update_kwargs, allow_reconnect=True):
    """Send RPC.update(), automatically reconnecting if Discord restarted or woke from sleep."""
    if RPC is None:
        if not allow_reconnect or not connectRPC():
            return False

    try:
        res = RPC.update(**update_kwargs)
        log(f"Discord RPC response: {res}")
        return True
    except Exception as e:
        err_str = str(e).lower()
        pipe_broken = any(k in err_str for k in (
            "pipe", "closed", "broken", "connection", "event loop", "not connected", "eof"
        ))

        if allow_reconnect and pipe_broken:
            log("Discord IPC connection lost; attempting reconnect...")
            if connectRPC():
                return pushRpcUpdate(update_kwargs, allow_reconnect=False)
            return False

        # Fallback if Discord client rejects pypresence 4.6+ optional fields
        optional_fields = ("name", "status_display_type", "large_url", "details_url")
        if any(field in update_kwargs for field in optional_fields):
            error(f"RPC update with extended fields failed ({e}); retrying with standard payload")
            stripped = {k: v for k, v in update_kwargs.items() if k not in optional_fields}
            try:
                res = RPC.update(**stripped)
                log(f"Discord RPC response (standard payload): {res}")
                return True
            except Exception as retry_err:
                error(f"pushing presence failed...\nError encountered: {retry_err}")
                return False

        error(f"pushing presence failed...\nError encountered: {e}")
        return False


def setPresenceDetails():
    global activeRichPresence
    global startTime
    global currentGameBlacklisted

    details = None
    state = None
    buttons = None

    if gameName.casefold() in map(str.casefold, blacklist):
        if not currentGameBlacklisted:
            log(f"{gameName} is in blacklist, not creating RPC object.")
            currentGameBlacklisted = True
        return False

    currentGameBlacklisted = False

    if whitelist and gameName.casefold() not in map(str.casefold, whitelist):
        log(f"{gameName} is not in whitelist, not creating RPC object.")
        return False

    isFallbackApp = (appID == defaultAppID or appID == defaultLocalAppID)

    # Only put gameName into `details` if pypresence cannot override the activity `name`
    if isFallbackApp and not SUPPORTS_RPC_NAME:
        details = gameName

    if gameRichPresence:
        if details is None:
            log(f"setting the details for {gameName} to `{gameRichPresence}`")
            details = gameRichPresence
        elif state is None:
            log(f"setting the state for {gameName} to `{gameRichPresence}`")
            state = gameRichPresence

    activeRichPresence = gameRichPresence

    if state is None and gameReviewScore != 0:
        state = f"{gameReviewString} - {gameReviewScore}%"

    steam_store_url = f"https://store.steampowered.com/app/{gameSteamID}" if gameSteamID != 0 else None

    if addSteamStoreButton and steam_store_url:
        price = getGamePrice()
        log(f"price of {gameName} - {price}")
        if price is not None:
            label = f"{gameName} on steam - {price}"
            if len(label) > 32:
                label = f"{gameName} - {price}"
            if len(label) > 32:
                label = f"get it on steam! - {price}"
            if len(label) > 32:
                label = f"on steam! - {price}"

            buttons = [{"label": label[:32], "url": steam_store_url}]

    if not startTime:
        startTime = int(time())

    large_image = coverImage or None
    large_text = clean_rpc_text(coverImageText) if large_image else None
    small_image = customIconURL or None
    small_text = clean_rpc_text(customIconText) if small_image else None

    update_kwargs = {
        "details": clean_rpc_text(details),
        "state": clean_rpc_text(state),
        "start": int(startTime),
        "large_image": large_image,
        "large_text": large_text,
        "small_image": small_image,
        "small_text": small_text,
        "buttons": buttons,
    }

    # Clickable cover art & details linking to the Steam Store page (pypresence 4.6+)
    if SUPPORTS_RPC_URLS and steam_store_url:
        if large_image:
            update_kwargs["large_url"] = steam_store_url
        if update_kwargs["details"]:
            update_kwargs["details_url"] = steam_store_url

    # Override generic fallback title ("a game on steam") with the real game name when supported
    if isFallbackApp:
        clean_name = clean_rpc_text(gameName)
        if SUPPORTS_RPC_NAME and clean_name:
            update_kwargs["name"] = clean_name
            if SUPPORTS_STATUS_DISPLAY_TYPE:
                update_kwargs["status_display_type"] = StatusDisplayType.NAME
        elif SUPPORTS_STATUS_DISPLAY_TYPE and update_kwargs["details"]:
            update_kwargs["status_display_type"] = StatusDisplayType.DETAILS

    log("pushing presence to Discord")
    return pushRpcUpdate(update_kwargs)


def verifyProjectVersion():
    metaFile = getMetaFile()
    if metaFile["structure-version"] == "0":
        print("----------------------------------------------------------")
        log("updating meta.json's structure-version to `1`")
        log("importing libraries for meta update")
        try:
            import shutil
        except ImportError:
            error("import error whilst importing `shutil`, exiting")
            sys.exit(1)

        if not os.path.exists(f"{BASE_DIR}/data"):
            log(f"creating {BASE_DIR}/data/")
            os.makedirs(f"{BASE_DIR}/data")

        expectedFiles = {
            "icons.txt": "",
            "games.txt": "",
            "customGameIDs.json": "{}"
        }

        for i, content in expectedFiles.items():
            if not os.path.exists(f"{BASE_DIR}/{i}"):
                log(f"creating file `{i}` with content `{content}`")
                with open(f"{BASE_DIR}/{i}", "w", encoding="utf-8") as f:
                    f.write(content)

        try:
            log(f"moving {BASE_DIR}/icons.txt")
            shutil.move(f"{BASE_DIR}/icons.txt", f"{BASE_DIR}/data/icons.txt")
            log(f"moving {BASE_DIR}/games.txt")
            shutil.move(f"{BASE_DIR}/games.txt", f"{BASE_DIR}/data/games.txt")
            log(f"moving {BASE_DIR}/customGameIDs.json")
            shutil.move(f"{BASE_DIR}/customGameIDs.json", f"{BASE_DIR}/data/customGameIDs.json")
            log(f"moving {BASE_DIR}/meta.json")
            shutil.move(f"{BASE_DIR}/meta.json", f"{BASE_DIR}/data/meta.json")

            writeToMetaFile(["structure-version"], "1")
        except Exception as e:
            error(f"error encountered whilst trying to update the config-version to version 1, exiting\nError encountered: {e}")
            sys.exit(1)
        print("----------------------------------------------------------")
    elif metaFile["structure-version"] == "1":
        print("----------------------------------------------------------")
        log("program's current folder structure version is up to date...")
        print("----------------------------------------------------------")
    else:
        error("invalid structure-version found in meta.json, exiting")
        sys.exit(1)


def checkForUpdate():
    URL = "https://api.github.com/repos/itachi1621/omni-presence/releases/latest"
    r = makeWebRequest(URL)
    if r == "error":
        return

    if r.status_code == 404:
        # Fork has no published GitHub releases yet
        return

    if r.status_code != 200:
        error(f"status code {r.status_code} received when trying to find latest version of steam presence, ignoring")
        return

    data = safeJson(r, "GitHub update check")
    if not data or "tag_name" not in data:
        return

    newestVersion = data["tag_name"]

    parsableCurrentVersion = currentVersion.replace("v", "").split(".")
    parsableNewestVersion = newestVersion.replace("v", "").split(".")

    for i in [parsableNewestVersion, parsableCurrentVersion]:
        while len(i) < 4:
            i.append(0)

    for new, old in zip(parsableNewestVersion, parsableCurrentVersion):
        if int(new) > int(old):
            print("----------------------------------------------------------")
            print("there's a newer update available!")
            print(f"update from `{currentVersion}` to `{newestVersion}` by running `git pull` in the repo folder")
            print(f"commits: https://github.com/itachi1621/omni-presence/compare/{currentVersion}...{newestVersion}")
            print("----------------------------------------------------------")
            return
        if int(old) > int(new):
            return


def parseUserIDs(raw_user_ids):
    if isinstance(raw_user_ids, str):
        return raw_user_ids
    elif isinstance(raw_user_ids, list):
        return ",".join(str(i) for i in raw_user_ids)
    else:
        error(
            'type error whilst reading the USER_IDS field, please make sure the formatting is correct\n'
            'it should be something like `"USER_IDS": "76561198845672697",`'
        )
        sys.exit(1)


def main():
    global currentVersion
    currentVersion = "v1.1.1"

    checkForUpdate()
    verifyProjectVersion()

    if not (SUPPORTS_RPC_NAME and SUPPORTS_STATUS_DISPLAY_TYPE):
        log("note: installed pypresence is older than 4.6; run `python3 -m pip install -U pypresence` to enable real game title overrides and clickable Steam URLs")

    global userID
    global steamAPIKey
    global localGames
    global defaultAppID
    global defaultLocalAppID
    global blacklist
    global whitelist
    global currentGameBlacklisted
    currentGameBlacklisted = False

    global appID
    global startTime
    global gameName
    global gameRichPresence
    global activeRichPresence
    global gameSteamID
    global gameReviewScore
    global gameReviewString
    global isPlaying
    global isPlayingLocalGame
    global isPlayingSteamGame
    global isPlayingEmulator
    global emuRawRomName
    global emuSystemRepo

    global coverImage
    global coverImageText

    global RPC
    global sgdb

    global gridEnabled
    global steamStoreCoverartBackup
    global customIconURL
    global customIconText

    global addSteamStoreButton
    global steamStoreRegion

    log("loading config file")
    config = getConfigFile(force=True)
    lastAppliedConfig = None
    loadedGridKey = None
    sgdb = None

    # declare runtime state
    isPlaying = False
    isPlayingLocalGame = False
    isPlayingSteamGame = False
    isPlayingEmulator = False
    emuRawRomName = ""
    emuSystemRepo = None
    startTime = 0
    coverImage = None
    coverImageText = None
    gameSteamID = 0
    gameReviewScore = 0
    gameReviewString = ""
    gameName = ""
    previousGameName = ""
    gameRichPresence = ""
    activeRichPresence = "beaver"
    RPC = None
    appID = ""

    # Pre-warm the 12-hour Discord games cache (from disk if fresh, otherwise API)
    refreshDiscordGamesCache()

    log("everything is ready!")
    print("----------------------------------------------------------")

    try:
        while True:
            # Only reads disk & parses JSON when config.json's modified timestamp changes
            config = getConfigFile()
            if config is not lastAppliedConfig:
                steamAPIKey = config["STEAM_API_KEY"]
                userID = parseUserIDs(config["USER_IDS"])
                defaultAppID = str(config["DISCORD_APPLICATION_ID"])
                defaultLocalAppID = str(config["LOCAL_GAMES"]["LOCAL_DISCORD_APPLICATION_ID"])
                doLocalGames = config["LOCAL_GAMES"]["ENABLED"]
                localGames = config["LOCAL_GAMES"]["GAMES"]
                emuConfig = config["EMULATORS"]
                launcherConfig = config["LAUNCHERS"]
                pollingConfig = config["POLLING"]
                relayConfig = config["RELAY"]
                activePollInterval = max(5, int(pollingConfig.get("ACTIVE_INTERVAL", 15)))
                idlePollInterval = max(5, int(pollingConfig.get("IDLE_INTERVAL", 45)))
                blacklist = config["BLACKLIST"]
                whitelist = config["WHITELIST"]

                steamStoreCoverartBackup = config["COVER_ART"]["USE_STEAM_STORE_FALLBACK"]
                gridEnabled = config["COVER_ART"]["STEAM_GRID_DB"]["ENABLED"]
                gridKey = config["COVER_ART"]["STEAM_GRID_DB"]["STEAM_GRID_API_KEY"]

                if gridEnabled and (sgdb is None or gridKey != loadedGridKey):
                    log("initializing the SteamGrid database...")
                    sgdb = SteamGridDB(gridKey)
                    loadedGridKey = gridKey

                doCustomIcon = config["CUSTOM_ICON"]["ENABLED"]
                if doCustomIcon:
                    customIconURL = config["CUSTOM_ICON"]["URL"]
                    customIconText = config["CUSTOM_ICON"]["TEXT"]
                else:
                    customIconURL = None
                    customIconText = None

                doWebScraping = config["WEB_SCRAPE"]

                doCustomGame = config["GAME_OVERWRITE"]["ENABLED"]
                customGameName = config["GAME_OVERWRITE"]["NAME"]
                customGameStartOffset = config["GAME_OVERWRITE"]["SECONDS_SINCE_START"]

                doSteamRichPresence = config["FETCH_STEAM_RICH_PRESENCE"]
                fetchSteamReviews = config["FETCH_STEAM_REVIEWS"]
                addSteamStoreButton = config["ADD_STEAM_STORE_BUTTON"]
                steamStoreRegion = config["STEAM_STORE_REGION"]

                lastAppliedConfig = config

            if doCustomGame:
                gameName = customGameName
                isPlayingLocalGame = False
                isPlayingSteamGame = False
                isPlayingEmulator = False
                gameRichPresence = ""
            else:
                gameName = getSteamPresence()

                # Check emulators when idle OR when Steam only sees RetroArch / ES-DE
                if emuConfig.get("ENABLED", True) and (
                    gameName == "" or gameName.lower() in EMULATOR_LAUNCHER_TITLES
                ):
                    if not getEmulatorPresence(emuConfig, previousGameName):
                        isPlayingEmulator = False
                elif gameName == "":
                    isPlayingEmulator = False

                if gameName == "" and launcherConfig.get("ENABLED", True):
                    getLauncherPresence(launcherConfig, previousGameName)

                if gameName == "" and relayConfig.get("MODE") == "client":
                    getRelayPresence(relayConfig, previousGameName)

                if gameName == "" and doLocalGames:
                    getLocalPresence()

                if gameName == "" and doWebScraping:
                    getWebScrapePresence()

                if doSteamRichPresence and isPlayingSteamGame:
                    getSteamRichPresence()
                elif not isPlayingSteamGame and not isPlayingEmulator and not isPlayingLocalGame:
                    gameRichPresence = ""

            if previousGameName != gameName:
                if gameName == "":
                    if isPlaying:
                        log(f"closing previous rich presence object, no longer playing {previousGameName}")
                        print("----------------------------------------------------------")
                        closeRPC()

                        previousGameName = ""
                        startTime = 0
                        gameSteamID = 0
                        gameReviewScore = 0
                        gameRichPresence = ""
                        activeRichPresence = "beaver"
                        isPlaying = False
                        isPlayingLocalGame = False
                        isPlayingSteamGame = False
                        isPlayingEmulator = False
                        emuRawRomName = ""
                        emuSystemRepo = None
                else:
                    if doCustomGame:
                        gameSteamID = 0

                    getGameSteamID()

                    if fetchSteamReviews:
                        if gameSteamID != 0:
                            getGameReviews()
                        else:
                            gameReviewScore = 0

                    if not isPlayingLocalGame:
                        startTime = int(time())

                    if doCustomGame:
                        log(f"using custom game '{customGameName}'")
                        if customGameStartOffset != 0:
                            startTime = int(time() - customGameStartOffset)

                    log(f"game changed, updating to '{gameName}'")

                    getGameDiscordID()
                    getGameImage()

                    if isPlaying:
                        log(f"RPC for {previousGameName} still open, closing it")
                        closeRPC()

                    log(f"creating new rich presence object for {gameName} (appID={appID})")
                    if not connectRPC():
                        isPlaying = False
                        previousGameName = ""
                        sleep(idlePollInterval * (userID.count(",") + 1))
                        continue

                    setPresenceDetails()

                    isPlaying = True
                    previousGameName = gameName

                    print("----------------------------------------------------------")

            # Re-push if Rich Presence text changed OR if Discord dropped and needs reconnect
            if isPlaying and not currentGameBlacklisted:
                if activeRichPresence != gameRichPresence or RPC is None:
                    setPresenceDetails()
                    print("----------------------------------------------------------")

            poll_seconds = activePollInterval if isPlaying else idlePollInterval
            sleep(poll_seconds * (userID.count(",") + 1))

    except KeyboardInterrupt:
        log("shutting down cleanly...")
        closeRPC()
        try:
            httpSession.close()
        except Exception:
            pass


def cli():
    parser = argparse.ArgumentParser(description="Omni Presence - Discord Rich Presence for Steam, RetroArch, EmuDeck, Heroic, and Lutris")
    parser.add_argument("--doctor", action="store_true", help="Run self-diagnostics and exit")
    parser.add_argument("--relay-server", action="store_true", help="Run as a headless LAN relay server (e.g. on Steam Deck without Discord)")
    args = parser.parse_args()

    if args.doctor:
        sys.exit(runDoctor())

    if args.relay_server:
        runRelayServer()
        return

    # Also support starting relay server via config.json RELAY.MODE == "server"
    cfg = getConfigFile(force=True)
    if cfg.get("RELAY", {}).get("MODE") == "server":
        runRelayServer()
        return

    main()


if __name__ == "__main__":
    cli()
