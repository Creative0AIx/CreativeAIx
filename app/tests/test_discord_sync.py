"""No network: a failed digest must not advance the last successful publication."""
import importlib.util
import io
from pathlib import Path
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError


SCRIPT = Path(__file__).resolve().parents[2] / ".github/scripts/discord_sync.py"
SPEC = importlib.util.spec_from_file_location("discord_sync_fixture", SCRIPT)
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)
FAKE_URL = "https://discord.com/api/webhooks/fixture/not-a-secret"


class DiscordSyncTests(unittest.TestCase):
    def throttled(self):
        return HTTPError(FAKE_URL, 429, "fixture rate limit", {}, io.BytesIO(b'{"retry_after":0}'))

    def test_exhausted_rate_limit_fails_instead_of_reporting_success(self):
        with patch.object(SYNC, "DRY", False), \
                patch.object(SYNC.urllib.request, "urlopen", side_effect=[self.throttled() for _ in range(5)]) as request, \
                patch.object(SYNC.time, "sleep"), patch("builtins.print") as output:
            with self.assertRaises(SystemExit) as stop:
                SYNC.post(FAKE_URL, [SYNC.E("Fixture", "Texto sintético")])
        self.assertEqual(stop.exception.code, 1)
        self.assertEqual(request.call_count, 5)
        self.assertTrue(any("não foi concluída" in str(call) for call in output.call_args_list))
        self.assertFalse(any(FAKE_URL in str(call) for call in output.call_args_list))

    def test_retry_success_preserves_disabled_mentions(self):
        with patch.object(SYNC, "DRY", False), \
                patch.object(SYNC.urllib.request, "urlopen", side_effect=[self.throttled(), Mock()]) as request, \
                patch.object(SYNC.time, "sleep"):
            SYNC.post(FAKE_URL, [SYNC.E("Fixture", "@everyone texto de commit")])
        import json
        payload = json.loads(request.call_args.args[0].data)
        self.assertEqual(request.call_count, 2)
        self.assertEqual(payload["allowed_mentions"], {"parse": []})

    def test_dry_run_never_posts(self):
        with patch.object(SYNC, "DRY", True), \
                patch.object(SYNC.urllib.request, "urlopen", side_effect=AssertionError("rede proibida")) as request, \
                patch("builtins.print"):
            SYNC.post(FAKE_URL, [SYNC.E("Fixture", "Sem envio")])
        request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
