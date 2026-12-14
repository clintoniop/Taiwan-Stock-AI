import json
import tempfile
import unittest
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import urlopen

import app


class App(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.data = {
            "fetched": "2026-06-01T10:00:01+08:00",
            "quotes": [{"symbol": "tse_1234", "status": "recent", "last": 10}],
        }

    @patch("app.collect")
    def test_collect_once_default_no_egress_beyond_exchange(self, collect):
        collect.return_value = self.data
        with patch("delivery.post") as outbound:
            self.assertEqual(
                app.main(["collect", "--symbols", "1234", "--out", str(self.folder)]), 0
            )
            outbound.assert_not_called()
        saved = json.loads((self.folder / "latest.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, self.data)

    def test_dashboard_allowlist(self):
        state = {"data": self.data, "error": False}
        with app.server(0, state, "zh") as http:
            Thread(target=http.serve_forever, daemon=True).start()
            base = "http://127.0.0.1:" + str(http.server_port)
            try:
                with urlopen(base + "/") as res:
                    html = res.read().decode()
                    for word in ("台股", "Taiwan Stock AI", "/quotes", "localStorage"):
                        self.assertIn(word, html)
                with urlopen(base + "/quotes") as res:
                    self.assertEqual(json.load(res), state)
                with self.assertRaises(HTTPError) as error:
                    urlopen(base + "/models.json")
                error.exception.close()
                self.assertEqual(error.exception.code, 404)
            finally:
                http.shutdown()

    def test_atomic_latest(self):
        dest = self.folder / "latest.json"
        app.save(dest, self.data)
        with self.assertRaises(ValueError):
            app.save(dest, {"bad": float("nan")})
        self.assertEqual(json.loads(dest.read_text(encoding="utf-8")), self.data)
