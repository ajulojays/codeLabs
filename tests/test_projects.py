"""Test durable local files without sending scripts to any AI provider."""
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import launch

ID = "synthetic-r--" + "a" * 32

def fixture():
    return {
        "schema": launch.PROJECT_SCHEMA, "id": ID,
        "project": {"projectId": ID, "file": "synthetic.R", "title": "Review",
                    "code": "x <- 1\ny <- 2", "currentStep": 0, "currentOperation": 1,
                    "steps": [{"a": 1, "b": 2, "title": "Setup", "text": "Overview",
                               "approved": True, "notes": "Private speaker note",
                               "operations": [
                                   {"a": 1, "b": 1, "title": "First", "what": "Set x", "how": "Assign 1",
                                    "why": "Example", "implications": "Synthetic"},
                                   {"a": 2, "b": 2, "title": "Second", "what": "Set y", "how": "Assign 2",
                                    "why": "Example", "implications": "Synthetic", "personalNote": "My note",
                                    "codeRefs": [{"a": 2, "b": 2, "label": "Assign"}]}]}]}
    }

class Projects(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name) / "projects"
        self.dir_patch = patch.object(launch, "PROJECT_DIR", self.folder)
        self.dir_patch.start()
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
        self.dir_patch.stop()
        self.temp.cleanup()

    def get(self, path="/api/projects"):
        with urlopen("http://" + self.host + path, timeout=3) as r:
            return json.load(r)

    def post(self, data, origin=None):
        req = Request("http://" + self.host + "/api/projects", json.dumps(data).encode(),
                      {"Content-Type":"application/json", "Origin": origin or "http://" + self.host})
        with urlopen(req, timeout=3) as r:
            return json.load(r)

    def test_save_update_and_reopen(self):
        self.assertEqual(self.get()["projects"], [])
        self.assertFalse(self.folder.exists())
        data = fixture()
        result = self.post(data)
        path = self.folder / (ID + ".codelabs.json")
        self.assertTrue(path.is_file())
        self.assertEqual(result["project"]["id"], ID)
        self.assertEqual(json.loads(path.read_text())["project"], data["project"])
        self.assertEqual(self.get()["projects"][0]["title"], "Review")
        self.assertEqual(self.get("/api/projects/" + ID)["project"], data["project"])
        data["project"]["title"] = "Updated review"
        data["project"]["steps"][0]["operations"][1]["personalNote"] = "Updated note"
        self.post(data)
        self.assertEqual(len(list(self.folder.iterdir())), 1)
        self.assertEqual(self.get("/api/projects/" + ID)["project"], data["project"])
        self.assertEqual(launch.list_projects()[0][0]["title"], "Updated review")
        if os.name == "posix":
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_bad_inputs_do_not_damage_saved_copy(self):
        data = fixture()
        self.post(data)
        path = launch.project_path(ID)
        original = path.read_bytes()
        data["project"]["steps"][0]["b"] = 999
        with self.assertRaises(HTTPError) as err:
            self.post(data)
        self.assertEqual(err.exception.code, 400)
        self.assertEqual(path.read_bytes(), original)
        data = fixture()
        data["id"] = data["project"]["projectId"] = "../escape"
        with self.assertRaises(HTTPError) as err:
            self.post(data)
        self.assertEqual(err.exception.code, 400)
        with self.assertRaises(HTTPError) as err:
            self.post(fixture(), "https://unrelated.example")
        self.assertEqual(err.exception.code, 403)
        self.assertEqual(len(list(self.folder.iterdir())), 1)

    def test_folder_scan_skips_invalid_files(self):
        self.post(fixture())
        (self.folder / "corrupt.codelabs.json").write_text("not JSON")
        (self.folder / ("other--" + "b"*32 + ".codelabs.json")).write_text(json.dumps(fixture()))
        info = self.get()
        self.assertEqual(info["skipped"], 2)
        self.assertEqual(len(info["projects"]), 1)
        with self.assertRaises(HTTPError) as err:
            self.get("/api/projects/../escape")
        self.assertEqual(err.exception.code, 400)

if __name__ == "__main__":
    unittest.main()
