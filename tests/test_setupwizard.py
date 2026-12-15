import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import setupwizard


SAMPLE_VDF = """
"users"
{
\t"76561198000000001"
\t{
\t\t"AccountName"\t\t"olderacct"
\t\t"PersonaName"\t\t"OlderPlayer"
\t\t"RememberPassword"\t\t"1"
\t\t"MostRecent"\t\t"0"
\t}
\t"76561198000000002"
\t{
\t\t"AccountName"\t\t"mainacct"
\t\t"PersonaName"\t\t"MainPlayer"
\t\t"RememberPassword"\t\t"1"
\t\t"MostRecent"\t\t"1"
\t}
}
"""


class TestSetupWizard(unittest.TestCase):
    def test_parse_loginusers_vdf_sorts_most_recent_first(self):
        accounts = setupwizard.parse_loginusers_vdf(SAMPLE_VDF)
        self.assertEqual(len(accounts), 2)
        self.assertEqual(accounts[0]["steam_id"], "76561198000000002")
        self.assertEqual(accounts[0]["persona_name"], "MainPlayer")
        self.assertTrue(accounts[0]["most_recent"])
        self.assertEqual(accounts[1]["steam_id"], "76561198000000001")

    def test_extract_steam_id_or_vanity(self):
        self.assertEqual(
            setupwizard.extract_steam_id_or_vanity("76561198845672697"),
            ("steamid", "76561198845672697"),
        )
        self.assertEqual(
            setupwizard.extract_steam_id_or_vanity("https://steamcommunity.com/profiles/76561198845672697/"),
            ("steamid", "76561198845672697"),
        )
        self.assertEqual(
            setupwizard.extract_steam_id_or_vanity("https://steamcommunity.com/id/my_cool_name/"),
            ("vanity", "my_cool_name"),
        )
        self.assertEqual(
            setupwizard.extract_steam_id_or_vanity("plainuser"),
            ("vanity", "plainuser"),
        )
        self.assertEqual(
            setupwizard.extract_steam_id_or_vanity("https://steamdb.info/calculator/76561198845672697/"),
            ("steamid", "76561198845672697"),
        )
        self.assertEqual(setupwizard.extract_steam_id_or_vanity("   "), (None, None))

    def test_clean_api_key_and_gui_detection(self):
        self.assertEqual(setupwizard.clean_api_key("Key: ABCDEF1234567890"), "ABCDEF1234567890")
        self.assertEqual(setupwizard.clean_api_key('  "ABCDEF1234567890"  '), "ABCDEF1234567890")
        with patch.dict(os.environ, {}, clear=True), patch.object(setupwizard.sys, "platform", "linux"):
            self.assertFalse(setupwizard.has_gui_display())
        with patch.dict(os.environ, {"DISPLAY": ":0"}, clear=True), patch.object(setupwizard.sys, "platform", "linux"):
            self.assertTrue(setupwizard.has_gui_display())

    def test_resolve_vanity_url(self):
        with patch.object(
            setupwizard,
            "_http_get_json",
            return_value=(200, {"response": {"success": 1, "steamid": "76561198845672697"}}),
        ):
            self.assertEqual(
                setupwizard.resolve_vanity_url("FAKEKEY", "myname"),
                ("76561198845672697", "ok"),
            )

        with patch.object(setupwizard, "_http_get_json", return_value=(403, None)):
            self.assertEqual(
                setupwizard.resolve_vanity_url("BADKEY", "myname"),
                (None, "invalid_key"),
            )

        with patch.object(
            setupwizard,
            "_http_get_json",
            return_value=(200, {"response": {"success": 42, "message": "No match"}}),
        ):
            self.assertEqual(
                setupwizard.resolve_vanity_url("FAKEKEY", "nobody"),
                (None, "not_found"),
            )

    def test_validate_steam_credentials(self):
        with patch.object(
            setupwizard,
            "_http_get_json",
            return_value=(200, {"response": {"players": [{"steamid": "76561198845672697", "personaname": "Zero", "communityvisibilitystate": 3}]}}),
        ):
            status, players = setupwizard.validate_steam_credentials("KEY", ["76561198845672697"])
            self.assertEqual(status, "ok")
            self.assertEqual(players[0]["personaname"], "Zero")

        with patch.object(setupwizard, "_http_get_json", return_value=(403, None)):
            status, players = setupwizard.validate_steam_credentials("BAD", ["76561198845672697"])
            self.assertEqual(status, "invalid_key")
            self.assertEqual(players, [])

    def test_write_config_preserves_existing_extra_keys(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "config.json")
            with open(cfg_path, "w", encoding="utf-8") as f:
                json.dump({"BLACKLIST": ["Secret Game"], "CUSTOM_ICON": {"ENABLED": True}}, f)

            result = setupwizard.write_config(
                {"STEAM_API_KEY": "NEWKEY", "USER_IDS": "76561198845672697"},
                cfg_path,
            )
            self.assertEqual(result["STEAM_API_KEY"], "NEWKEY")
            self.assertEqual(result["BLACKLIST"], ["Secret Game"])
            self.assertTrue(result["CUSTOM_ICON"]["ENABLED"])

            with open(cfg_path, "r", encoding="utf-8") as f:
                on_disk = json.load(f)
            self.assertEqual(on_disk["USER_IDS"], "76561198845672697")

    def test_migrate_legacy_config_adds_new_keys_and_preserves_values(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "config.json")
            legacy = {
                "STEAM_API_KEY": "MY_SECRET_KEY",
                "USER_IDS": "76561198845672697",
                "FETCH_STEAM_REVIEWS": True,
                "CUSTOM_ICON": {
                    "ENABLED": False,
                    "URL": setupwizard.LEGACY_DEFAULT_ICON_URL,
                    "TEXT": "Steam Presence on Discord",
                },
                "BLACKLIST": ["Private Game"],
            }
            with open(cfg_path, "w", encoding="utf-8") as f:
                json.dump(legacy, f)

            changed, changes = setupwizard.migrate_config(cfg_path)
            self.assertTrue(changed)
            self.assertIn("EMULATORS", changes)
            self.assertIn("STEAM_STORE_REGION", changes)
            self.assertIn("WHITELIST", changes)
            self.assertTrue(os.path.exists(f"{cfg_path}.bak"))

            with open(cfg_path, "r", encoding="utf-8") as f:
                migrated = json.load(f)

            # User values preserved
            self.assertEqual(migrated["STEAM_API_KEY"], "MY_SECRET_KEY")
            self.assertEqual(migrated["USER_IDS"], "76561198845672697")
            self.assertTrue(migrated["FETCH_STEAM_REVIEWS"])
            self.assertEqual(migrated["BLACKLIST"], ["Private Game"])
            # New template keys added and legacy icon URL updated
            self.assertTrue(migrated["EMULATORS"]["ENABLED"])
            self.assertEqual(migrated["STEAM_STORE_REGION"], "us")
            self.assertEqual(migrated["WHITELIST"], [])
            self.assertEqual(migrated["LOCAL_GAMES"]["GAMES"], [])
            self.assertEqual(migrated["CUSTOM_ICON"]["URL"], setupwizard.FORK_DEFAULT_ICON_URL)

            # Re-running migrate is a no-op
            changed2, changes2 = setupwizard.migrate_config(cfg_path)
            self.assertFalse(changed2)
            self.assertEqual(changes2, [])

    def test_migrate_keeps_custom_icon_url_and_handles_bad_json(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "config.json")
            custom = dict(setupwizard.CONFIG_TEMPLATE)
            custom["CUSTOM_ICON"] = {
                "ENABLED": True,
                "URL": "https://example.com/my-custom-icon.png",
                "TEXT": "Custom",
            }
            with open(cfg_path, "w", encoding="utf-8") as f:
                json.dump(custom, f)

            changed, _ = setupwizard.migrate_config(cfg_path)
            self.assertFalse(changed)

            # Malformed JSON should not crash or overwrite the file
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write("{invalid json")
            changed_bad, _ = setupwizard.migrate_config(cfg_path)
            self.assertFalse(changed_bad)


if __name__ == "__main__":
    unittest.main()
