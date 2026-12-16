import json
import os
import socket
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import MagicMock, patch

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import main


class TestRomAndEmulatorHelpers(unittest.TestCase):
    def test_clean_rom_title_standard_and_nointro(self):
        self.assertEqual(
            main.cleanRomTitle("/roms/snes/Super Mario World (USA) [!].sfc"),
            "Super Mario World",
        )
        self.assertEqual(
            main.cleanRomTitle("/roms/ps2/Metal Gear Solid 3 (USA) (Rev 1).chd"),
            "Metal Gear Solid 3",
        )
        self.assertEqual(
            main.cleanRomTitle("Legend of Zelda, The - A Link to the Past & Four Swords (USA)"),
            "The Legend of Zelda: A Link to the Past & Four Swords",
        )
        self.assertEqual(
            main.cleanRomTitle("Simpsons, The (USA).nes"),
            "The Simpsons",
        )
        self.assertEqual(
            main.cleanRomTitle("Chrono_Trigger_(USA).sfc"),
            "Chrono Trigger",
        )

    def test_clean_rom_title_eboot_and_wiiu_rpx(self):
        self.assertEqual(
            main.cleanRomTitle("/roms/ps3/Demon's Souls [BLUS30443]/PS3_GAME/USRDIR/EBOOT.BIN"),
            "Demon's Souls",
        )
        self.assertEqual(
            main.cleanRomTitle("/roms/wiiu/The Legend of Zelda Breath of the Wild/code/U-King.rpx"),
            "The Legend of Zelda Breath of the Wild",
        )
        self.assertEqual(
            main.cleanRomTitle("/roms/wiiu/Mario Kart 8 (USA).wua"),
            "Mario Kart 8",
        )

    def test_match_emulator_token(self):
        watched = set(main.EMULATOR_DISPLAY_NAMES.keys())
        self.assertEqual(main.matchEmulatorToken("pcsx2-qt", watched), "pcsx2-qt")
        self.assertEqual(main.matchEmulatorToken("org.DolphinEmu.dolphin-emu", watched), "dolphin-emu")
        self.assertEqual(main.matchEmulatorToken("net.pcsx2.PCSX2", watched), "pcsx2")
        self.assertEqual(
            main.matchEmulatorToken("/tmp/pcsx2-v2.0-linux-appimage-x64-Qt.AppImage", watched),
            "pcsx2",
        )
        # Avoid false positives on substrings (e.g. "eden" inside "sweden")
        self.assertIsNone(main.matchEmulatorToken("/home/deck/sweden/app", watched))
        self.assertIsNone(main.matchEmulatorToken("--branch=stable", watched))

    def test_extract_rom_arg(self):
        self.assertEqual(
            main.extractRomArg([
                "flatpak", "run", "--branch=stable", "--arch=x86_64",
                "org.DolphinEmu.dolphin-emu", "-b", "-e", "/roms/gc/Melee (USA).rvz",
            ]),
            "/roms/gc/Melee (USA).rvz",
        )
        self.assertEqual(
            main.extractRomArg(["dolphin-emu", "--exec=/roms/wii/Mario Galaxy.rvz"]),
            "/roms/wii/Mario Galaxy.rvz",
        )
        self.assertIsNone(main.extractRomArg(["pcsx2-qt", "-fullscreen"]))

    def test_resolve_libretro_repo(self):
        self.assertEqual(
            main.resolveLibretroRepo(system_hint="game_boy_advance"),
            "Nintendo_-_Game_Boy_Advance",
        )
        self.assertEqual(
            main.resolveLibretroRepo(rom_path="/home/deck/Emulation/roms/gc/Melee (USA).rvz", emu_key="dolphin-emu"),
            "Nintendo_-_GameCube",
        )
        self.assertEqual(
            main.resolveLibretroRepo(rom_path="/home/deck/Emulation/roms/wii/Galaxy (USA).rvz", emu_key="dolphin-emu"),
            "Nintendo_-_Wii",
        )
        self.assertEqual(
            main.resolveLibretroRepo(rom_path="/tmp/random/God of War.chd", emu_key="pcsx2-qt"),
            "Sony_-_PlayStation_2",
        )
        # Switch has no libretro-thumbnails repo
        self.assertIsNone(
            main.resolveLibretroRepo(rom_path="/home/deck/Emulation/roms/switch/Game.nsp", emu_key="ryujinx")
        )
        # Fallback by file extension (e.g. .gba in an unrecognized folder)
        self.assertEqual(
            main.resolveLibretroRepo(rom_path="/tmp/random/Legend of Zelda (USA).gba", emu_key="retroarch"),
            "Nintendo_-_Game_Boy_Advance",
        )
        # Fallback by RetroArch -L core name (e.g. zipped ROM in generic folder)
        self.assertEqual(
            main.resolveLibretroRepo(
                rom_path="/tmp/random/Legend of Zelda (USA).zip",
                emu_key="retroarch",
                cmdline=["retroarch", "-L", "/usr/lib/libretro/mgba_libretro.so", "/tmp/random/Legend of Zelda (USA).zip"],
            ),
            "Nintendo_-_Game_Boy_Advance",
        )
        # Spaced folder name like "Game Boy Advance"
        self.assertEqual(
            main.resolveLibretroRepo(rom_path="/media/Games/Game Boy Advance/Zelda.zip", emu_key="retroarch"),
            "Nintendo_-_Game_Boy_Advance",
        )

    def test_libretro_index_case_and_region_fallback(self):
        fake_index = [
            "Mega Man Battle Network 5 - Team Protoman (Europe).png",
            "Mega Man Battle Network 5 - Team Protoman (USA) (Virtual Console).png",
            "Mega Man Battle Network 5 - Team Protoman (USA).png",
        ]
        with patch.object(main, "_getLibretroBoxartIndex", return_value=fake_index):
            # Case mismatch: ProtoMan -> Protoman
            self.assertEqual(
                main._findLibretroBoxartInIndex("Nintendo_-_Game_Boy_Advance", "Mega Man Battle Network 5 - Team ProtoMan (USA)"),
                "Mega Man Battle Network 5 - Team Protoman (USA).png",
            )
            # Missing region tag + spacing difference: prefers non-VC USA
            self.assertEqual(
                main._findLibretroBoxartInIndex("Nintendo_-_Game_Boy_Advance", "Mega Man Battle Network 5 - Team Proto Man"),
                "Mega Man Battle Network 5 - Team Protoman (USA).png",
            )

        zelda_index = ["Legend of Zelda, The - A Link to the Past _ Four Swords (USA).png"]
        with patch.object(main, "_getLibretroBoxartIndex", return_value=zelda_index):
            # Human-named ROM ("The Legend of Zelda - ...") matches No-Intro ("Legend of Zelda, The - ...")
            self.assertEqual(
                main._findLibretroBoxartInIndex("Nintendo_-_Game_Boy_Advance", "The Legend of Zelda - A Link to the Past & Four Swords"),
                "Legend of Zelda, The - A Link to the Past _ Four Swords (USA).png",
            )

    def test_rpcs3_param_sfo_and_resolution(self):
        import struct

        def make_param_sfo(entries: dict) -> bytes:
            keys_blob = b""
            data_blob = b""
            index_entries = []
            for k, v in entries.items():
                k_bytes = k.encode("ascii") + b"\x00"
                v_bytes = v.encode("utf-8") + b"\x00"
                index_entries.append((len(keys_blob), 0x0204, len(v_bytes), len(v_bytes), len(data_blob)))
                keys_blob += k_bytes
                data_blob += v_bytes
            key_table_start = 20 + 16 * len(index_entries)
            # Align data table to 4 bytes
            pad = (4 - (len(keys_blob) % 4)) % 4
            keys_blob += b"\x00" * pad
            data_table_start = key_table_start + len(keys_blob)
            header = struct.pack("<4sIIII", b"\x00PSF", 0x00000101, key_table_start, data_table_start, len(index_entries))
            table = b"".join(struct.pack("<HHIII", *e) for e in index_entries)
            return header + table + keys_blob + data_blob

        with tempfile.TemporaryDirectory() as tmpdir:
            hdd_game = os.path.join(tmpdir, "dev_hdd0", "game")
            pkg_dir = os.path.join(hdd_game, "NPUB30932")
            os.makedirs(os.path.join(pkg_dir, "USRDIR"))
            sfo_path = os.path.join(pkg_dir, "PARAM.SFO")
            with open(sfo_path, "wb") as f:
                f.write(make_param_sfo({"CATEGORY": "HG", "TITLE": "Persona 5\nUltimate Edition", "TITLE_ID": "NPUB30932"}))

            self.assertEqual(main.parseParamSfoTitle(sfo_path), "Persona 5 Ultimate Edition")

            with patch.object(main, "_getRpcs3HddGameDirs", return_value=[hdd_game]):
                # 1. CLI Title-ID launch (e.g. ES-DE / SRM installed PKG)
                self.assertEqual(
                    main.resolveRpcs3Title(["rpcs3", "--no-gui", "NPUB30932"]),
                    "Persona 5 Ultimate Edition",
                )
                # 2. EBOOT.BIN path inside dev_hdd0/game/<TITLE_ID>/USRDIR/
                self.assertEqual(
                    main.resolveRpcs3Title(["rpcs3", os.path.join(pkg_dir, "USRDIR", "EBOOT.BIN")]),
                    "Persona 5 Ultimate Edition",
                )
                # 3. GUI launch (no CLI args, detected via open_files)
                fake_of = MagicMock()
                fake_of.path = os.path.join(pkg_dir, "USRDIR", "EBOOT.BIN")
                fake_proc = MagicMock()
                fake_proc.open_files.return_value = [fake_of]
                self.assertEqual(
                    main.resolveRpcs3Title(["rpcs3"], proc=fake_proc),
                    "Persona 5 Ultimate Edition",
                )

    def test_query_retroarch_udp(self):
        srv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        srv.bind(("127.0.0.1", 0))
        port = srv.getsockname()[1]

        def respond(reply_bytes):
            data, addr = srv.recvfrom(1024)
            self.assertEqual(data, b"GET_STATUS\n")
            srv.sendto(reply_bytes, addr)

        try:
            t = threading.Thread(
                target=respond,
                args=(b"GET_STATUS PLAYING nintendo_snes,Super Mario World (USA),crc32=b19ed489\n",),
            )
            t.start()
            self.assertEqual(
                main.queryRetroArchUDP("127.0.0.1", port),
                (
                    "Super Mario World",
                    "Playing on RetroArch (SNES)",
                    "Super Mario World (USA)",
                    "Nintendo_-_Super_Nintendo_Entertainment_System",
                ),
            )
            t.join()

            t = threading.Thread(
                target=respond,
                args=(b"GET_STATUS PAUSED game_boy_advance,Legend of Zelda, The - A Link to the Past & Four Swords (USA),crc32=8e91cd13\n",),
            )
            t.start()
            self.assertEqual(
                main.queryRetroArchUDP("127.0.0.1", port),
                (
                    "The Legend of Zelda: A Link to the Past & Four Swords",
                    "Paused on RetroArch (GBA)",
                    "Legend of Zelda, The - A Link to the Past & Four Swords (USA)",
                    "Nintendo_-_Game_Boy_Advance",
                ),
            )
            t.join()

            t = threading.Thread(target=respond, args=(b"GET_STATUS CONTENTLESS\n",))
            t.start()
            self.assertIsNone(main.queryRetroArchUDP("127.0.0.1", port))
            t.join()
        finally:
            srv.close()


class TestConfigAndUtilityHelpers(unittest.TestCase):
    def test_deep_merge_dict(self):
        defaults = {"a": 1, "nested": {"x": True, "y": False}}
        overrides = {"nested": {"y": True, "z": 3}}
        merged = main.deepMergeDict(defaults, overrides)
        self.assertEqual(merged, {"a": 1, "nested": {"x": True, "y": True, "z": 3}})
        # Original defaults must not be mutated
        self.assertFalse(defaults["nested"]["y"])

    def test_parse_user_ids(self):
        self.assertEqual(main.parseUserIDs("12345"), "12345")
        self.assertEqual(main.parseUserIDs(["111", 222]), "111,222")

    def test_clean_rpc_text_and_remove_chars(self):
        self.assertIsNone(main.clean_rpc_text(""))
        self.assertIsNone(main.clean_rpc_text("a"))
        self.assertEqual(main.clean_rpc_text("  Hades  "), "Hades")
        self.assertEqual(len(main.clean_rpc_text("x" * 200)), 128)
        self.assertEqual(main.removeChars("DOOM® Eternal™", main.IGNORED_CHARS), "DOOM Eternal")

    def test_get_config_file_mtime_and_mid_save_recovery(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "config.json")
            with open(cfg_path, "w") as f:
                json.dump({"STEAM_API_KEY": "k1", "USER_IDS": "123"}, f)

            with patch.object(main, "BASE_DIR", tmpdir), \
                 patch.object(main, "configCache", None), \
                 patch.object(main, "configFilePath", None), \
                 patch.object(main, "configLastMtime", None):
                cfg1 = main.getConfigFile(force=True)
                self.assertEqual(cfg1["STEAM_API_KEY"], "k1")
                self.assertTrue(cfg1["EMULATORS"]["ENABLED"])

                # Same mtime returns exact cached object
                cfg2 = main.getConfigFile()
                self.assertIs(cfg1, cfg2)

                # Simulate broken JSON mid-save with newer mtime: keeps previous config
                with open(cfg_path, "w") as f:
                    f.write("{broken json")
                future_mtime = os.path.getmtime(cfg_path) + 5
                os.utime(cfg_path, (future_mtime, future_mtime))
                cfg3 = main.getConfigFile()
                self.assertIs(cfg1, cfg3)

                # Valid update reloads settings
                with open(cfg_path, "w") as f:
                    json.dump({"STEAM_API_KEY": "k2", "USER_IDS": "456"}, f)
                future_mtime2 = future_mtime + 5
                os.utime(cfg_path, (future_mtime2, future_mtime2))
                cfg4 = main.getConfigFile()
                self.assertEqual(cfg4["STEAM_API_KEY"], "k2")


class TestDiscordCacheAndRpc(unittest.TestCase):
    def test_discord_cache_refresh_and_disk_roundtrip(self):
        fake_games = [
            {
                "id": "999999",
                "name": "Hades™",
                "aliases": ["Hades Game"],
                "third_party_skus": [{"distributor": "steam", "id": "1145360"}],
            }
        ]
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = fake_games

        with tempfile.TemporaryDirectory() as tmpdir:
            cache_file = os.path.join(tmpdir, "data", "discord_cache.json")
            with patch.object(main, "BASE_DIR", tmpdir), \
                 patch.object(main, "DISCORD_CACHE_FILE", cache_file), \
                 patch.object(main, "discordGamesCache", {}), \
                 patch.object(main, "discordSteamIdCache", {}), \
                 patch.object(main, "discordCacheTimestamp", 0.0), \
                 patch.object(main, "makeWebRequest", return_value=mock_resp):
                self.assertTrue(main.refreshDiscordGamesCache(force=True))
                self.assertEqual(main.discordSteamIdCache["1145360"], "999999")
                self.assertEqual(main.discordGamesCache["hades"], "999999")
                self.assertEqual(main.discordGamesCache["hades game"], "999999")
                self.assertTrue(os.path.exists(cache_file))

                # Clear RAM cache and verify reload from disk without network call
                main.discordGamesCache = {}
                main.discordSteamIdCache = {}
                main.discordCacheTimestamp = 0.0
                self.assertTrue(main.loadDiscordCacheFromDisk())
                self.assertEqual(main.discordSteamIdCache["1145360"], "999999")

    def test_push_rpc_update_reconnect_and_fallback(self):
        fake_rpc = MagicMock()
        # First call simulates broken pipe, second succeeds after reconnect
        fake_rpc.update.side_effect = [RuntimeError("Broken pipe"), {"evt": None}]

        with patch.object(main, "RPC", fake_rpc, create=True), \
             patch.object(main, "connectRPC", return_value=True) as mock_connect:
            self.assertTrue(main.pushRpcUpdate({"details": "Test"}))
            mock_connect.assert_called_once()
            self.assertEqual(fake_rpc.update.call_count, 2)

        # Fallback when extended pypresence 4.6 fields are rejected
        fake_rpc2 = MagicMock()
        fake_rpc2.update.side_effect = [ValueError("unknown field"), {"evt": None}]
        with patch.object(main, "RPC", fake_rpc2, create=True):
            ok = main.pushRpcUpdate({"details": "Playing", "name": "Game", "large_url": "https://example.com"})
            self.assertTrue(ok)
            self.assertEqual(fake_rpc2.update.call_args_list[1].kwargs, {"details": "Playing"})

    def test_set_presence_details_filtering_and_fallback_name(self):
        with patch.object(main, "blacklist", ["Hidden Game"], create=True), \
             patch.object(main, "whitelist", [], create=True), \
             patch.object(main, "currentGameBlacklisted", False, create=True), \
             patch.object(main, "gameName", "hidden game", create=True), \
             patch.object(main, "pushRpcUpdate") as mock_push:
            self.assertFalse(main.setPresenceDetails())
            mock_push.assert_not_called()

        with patch.object(main, "blacklist", [], create=True), \
             patch.object(main, "whitelist", [], create=True), \
             patch.object(main, "currentGameBlacklisted", False, create=True), \
             patch.object(main, "gameName", "The Legend of Zelda", create=True), \
             patch.object(main, "gameRichPresence", "Playing on RetroArch (GBA)", create=True), \
             patch.object(main, "activeRichPresence", "", create=True), \
             patch.object(main, "appID", "1062648118375616594", create=True), \
             patch.object(main, "defaultAppID", "869994714093465680", create=True), \
             patch.object(main, "defaultLocalAppID", "1062648118375616594", create=True), \
             patch.object(main, "gameReviewScore", 0, create=True), \
             patch.object(main, "gameReviewString", "", create=True), \
             patch.object(main, "gameSteamID", 0, create=True), \
             patch.object(main, "addSteamStoreButton", False, create=True), \
             patch.object(main, "startTime", int(time.time()), create=True), \
             patch.object(main, "coverImage", "https://example.com/boxart.png", create=True), \
             patch.object(main, "coverImageText", "The Legend of Zelda", create=True), \
             patch.object(main, "customIconURL", None, create=True), \
             patch.object(main, "customIconText", None, create=True), \
             patch.object(main, "SUPPORTS_RPC_NAME", True), \
             patch.object(main, "pushRpcUpdate", return_value=True) as mock_push:
            self.assertTrue(main.setPresenceDetails())
            payload = mock_push.call_args.args[0]
            self.assertEqual(payload["name"], "The Legend of Zelda")
            self.assertEqual(payload["details"], "Playing on RetroArch (GBA)")
            self.assertIsNone(payload["state"])


class TestLaunchersAndRelay(unittest.TestCase):
    def test_match_launcher_game_heroic_and_lutris(self):
        heroic_map = {
            "/home/deck/games/heroic/alan wake 2": ("Alan Wake 2", "Epic"),
            "/home/deck/games/heroic/cyberpunk 2077": ("Cyberpunk 2077", "GOG"),
        }
        lutris_games = [
            ("Overwatch 2", "overwatch-2", "/home/deck/games/overwatch-2"),
            ("Guild Wars 2", "guild-wars-2", ""),
        ]

        self.assertEqual(
            main.matchLauncherGameFromCmdline(
                "wine64 /home/deck/games/heroic/alan wake 2/alanwake2.exe",
                heroic_map,
                lutris_games,
            ),
            ("Alan Wake 2", "Playing via Heroic (Epic)"),
        )
        self.assertEqual(
            main.matchLauncherGameFromCmdline(
                "proton run /home/deck/games/overwatch-2/overwatch.exe",
                heroic_map,
                lutris_games,
            ),
            ("Overwatch 2", "Playing via Lutris"),
        )
        self.assertEqual(
            main.matchLauncherGameFromCmdline(
                "python3 /usr/share/lutris/bin/lutris-wrapper guild-wars-2 0 0",
                heroic_map,
                lutris_games,
            ),
            ("Guild Wars 2", "Playing via Lutris"),
        )
        self.assertIsNone(
            main.matchLauncherGameFromCmdline("/usr/bin/firefox", heroic_map, lutris_games)
        )

    def test_load_heroic_and_lutris_metadata(self):
        import sqlite3

        with tempfile.TemporaryDirectory() as tmpdir:
            heroic_root = os.path.join(tmpdir, "heroic")
            os.makedirs(os.path.join(heroic_root, "legendaryConfig", "legendary"))
            with open(os.path.join(heroic_root, "legendaryConfig", "legendary", "installed.json"), "w", encoding="utf-8") as f:
                json.dump({"App1": {"title": "Control", "install_path": "/games/Control"}}, f)

            with patch.object(main, "_getHeroicConfigRoots", return_value=[heroic_root]), \
                 patch.object(main, "heroicGamesCache", {}), \
                 patch.object(main, "heroicCacheMtimes", {}):
                loaded = main._loadHeroicInstalledGames()
                self.assertEqual(loaded["/games/control"], ("Control", "Epic"))

            db_path = os.path.join(tmpdir, "pga.db")
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE games (name TEXT, slug TEXT, directory TEXT, installed INTEGER)")
            conn.execute("INSERT INTO games VALUES ('Diablo IV', 'diablo-iv', '/games/DiabloIV', 1)")
            conn.execute("INSERT INTO games VALUES ('Uninstalled', 'uninstalled', '/games/Old', 0)")
            conn.commit()
            conn.close()

            with patch.object(main, "_getLutrisDbPaths", return_value=[db_path]), \
                 patch.object(main, "lutrisGamesCache", []), \
                 patch.object(main, "lutrisCacheMtime", None):
                lutris = main._loadLutrisInstalledGames()
                self.assertEqual(lutris, [("Diablo IV", "diablo-iv", "/games/diabloiv")])

    def test_get_relay_presence_client(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "active": True,
            "game_name": "Super Smash Bros. Melee",
            "rich_presence": "Playing on Dolphin",
            "start_time": 1700000000,
            "is_emulator": True,
            "emu_raw_rom": "Super Smash Bros. Melee (USA).rvz",
            "emu_system_repo": "Nintendo_-_GameCube",
        }
        with patch.object(main.httpSession, "get", return_value=mock_resp) as mock_get, \
             patch.object(main, "gameName", "", create=True), \
             patch.object(main, "gameRichPresence", "", create=True), \
             patch.object(main, "startTime", 0, create=True), \
             patch.object(main, "isPlayingLocalGame", False, create=True), \
             patch.object(main, "isPlayingSteamGame", False, create=True), \
             patch.object(main, "isPlayingEmulator", False, create=True), \
             patch.object(main, "gameSteamID", 0, create=True), \
             patch.object(main, "emuRawRomName", "", create=True), \
             patch.object(main, "emuSystemRepo", None, create=True):
            ok = main.getRelayPresence({"REMOTE_URL": "http://192.168.1.50:58420", "TOKEN": "secret"})
            self.assertTrue(ok)
            self.assertEqual(main.gameName, "Super Smash Bros. Melee")
            self.assertEqual(main.emuSystemRepo, "Nintendo_-_GameCube")
            self.assertTrue(main.isPlayingEmulator)
            self.assertEqual(mock_get.call_args.kwargs["headers"]["X-Relay-Token"], "secret")


if __name__ == "__main__":
    unittest.main()
