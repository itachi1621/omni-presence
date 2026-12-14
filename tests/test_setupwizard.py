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


if __name__ == "__main__":
    unittest.main()
