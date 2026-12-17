"""Verify one full-source invocation without sending data to a real provider."""
import json
import subprocess
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import launch

class WholeSource(unittest.TestCase):
    def setUp(self):
        self.server = launch.ThreadingHTTPServer(("127.0.0.1", 0), launch.Studio)
        self.host = f"127.0.0.1:{self.server.server_port}"
        self.host_patch = patch.object(launch, "HOSTS", {self.host})
        self.host_patch.start()
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.host_patch.stop()

    def post(self, data, path="/api/whole-source", origin=None):
        req = Request(f"http://{self.host}{path}", data=json.dumps(data).encode(),
                      headers={"Content-Type": "application/json",
                               "Origin": origin or f"http://{self.host}"})
        try:
            with urlopen(req, timeout=5) as res:
                return res.status, json.load(res)
        except HTTPError as e:
            return e.code, json.load(e)

    def test_whole_source_one_cli_session(self):
        source = "\n".join(f"x{i} <- {i} # synthetic note" for i in range(1200)) + "\n"
        self.assertGreater(len(source), 24000)
        with patch.object(launch.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stdout='{"sections": []}')) as run:
            status, result = self.post({"provider": "claude", "prompt": "Explain all lines", "source": source, "start_line": 25})
            self.assertEqual(status, 200)
            self.assertEqual(result["text"], '{"sections": []}')
            run.assert_called_once()
            args, kwargs = run.call_args
            self.assertEqual(args[0], launch.COMMANDS["claude"])
            self.assertEqual(kwargs["timeout"], launch.WHOLE_TIMEOUT)
            numbered = "\n".join(f"{n} | {line}" for n, line in enumerate(source.split("\n"), 25))
            self.assertTrue(kwargs["input"].endswith(numbered))
            self.assertIn("SOURCE DATA", kwargs["input"])
    def test_codex_timeout_no_retry(self):
        with patch.object(launch.subprocess, "run", side_effect=subprocess.TimeoutExpired("codex", 600)) as run:
            status, body = self.post({"provider":"codex", "prompt":"review", "source":"x <- 1"})
            self.assertEqual(status, 504)
            self.assertIn("No automatic retry", body["error"])
            run.assert_called_once()
    def test_validation_precedes_invocation(self):
        with patch.object(launch.subprocess, "run") as run:
            base = {"provider":"claude", "prompt":"review", "source":"x <- 1"}
            self.assertEqual(self.post({**base, "source":" "})[0], 400)
            self.assertEqual(self.post({**base, "source":"x"*(launch.SOURCE_LIMIT+1)})[0], 413)
            self.assertEqual(self.post({**base, "start_line":True})[0], 400)
            self.assertEqual(self.post(base, origin="http://example.invalid")[0],403)
            run.assert_not_called()
    def test_legacy_endpoint_cap_unchanged(self):
        with patch.object(launch.subprocess, "run") as run:
            self.assertEqual(self.post({"provider":"claude","prompt":"x"*24001}, path="/api/summary")[0],413)
            run.assert_not_called()

if __name__ == "__main__":
    unittest.main()
