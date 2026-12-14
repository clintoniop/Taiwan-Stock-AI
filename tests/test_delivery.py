import json
import unittest
from unittest.mock import patch

import delivery

SNAP = {
    "fetched": "2026-06-01T12:00:00+08:00",
    "quotes": [
        {
            "symbol": "tse_1234",
            "name": "測試",
            "time": "2026-06-01T11:59:55+08:00",
            "last": 101,
            "pct": 1,
            "status": "recent",
        },
        {"symbol": "otc_4321", "last": None, "status": "missing"},
    ],
}


class Delivery(unittest.TestCase):
    def test_bilingual(self):
        for lang, expected in [("en", "Missing"), ("zh", "缺資料")]:
            text = delivery.report(SNAP, {}, lang)
            self.assertIn(expected, text)
            self.assertIn("1234 測試", text)
            self.assertIn("101.00", text)
            self.assertIn("11:59:55", text)

    def test_chunking(self):
        text = "測試😀" * 2900
        parts = list(delivery.chunks(text))
        self.assertEqual("".join(parts), text)
        self.assertTrue(all(0 < len(s.encode("utf-16-le")) <= 8192 for s in parts))

    @patch("delivery.post")
    def test_telegram_checks_reply(self, post):
        post.return_value = {"ok": False}
        with self.assertRaises(RuntimeError):
            delivery.telegram("summary", "bot", "target")
        post.return_value = {"ok": True, "result": {"message_id": 8}}
        self.assertEqual(delivery.telegram("summary", "bot", "target"), [8])
        self.assertEqual(post.call_args.args[1]["chat_id"], "target")

    @patch("delivery.post")
    def test_identical_input_partial_failure(self, post):
        def provider(url, payload, key):
            if payload["model"] == "b":
                raise OSError("confidential")
            return {"choices": [{"message": {"content": "ok"}}]}

        post.side_effect = provider
        models = [
            {"model": m, "url": "http://127.0.0.1:8080/v1/chat/completions"}
            for m in "ab"
        ]
        result = delivery.analyze(SNAP, models, "en")
        self.assertEqual(result, {"a": "ok", "b": None})
        inputs = [call.args[1]["messages"] for call in post.call_args_list]
        self.assertEqual(inputs[0], inputs[1])
        self.assertEqual(json.loads(inputs[0][1]["content"]), SNAP)

    @patch("delivery.post")
    def test_insecure_remote_is_rejected(self, post):
        with self.assertRaises(ValueError):
            delivery.analyze(SNAP, [{"model": "x", "url": "http://example.org"}], "en")
        post.assert_not_called()
