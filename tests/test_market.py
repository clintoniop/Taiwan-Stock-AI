import unittest
from datetime import datetime

import market


class Quotes(unittest.TestCase):
    def setUp(self):
        self.now = datetime.fromisoformat("2026-06-01T10:00:00+08:00")
        self.row = {
            "c": "1234",
            "ex": "tse",
            "d": "20260601",
            "t": "09:59:59",
            "n": "測試",
            "z": "101",
            "y": "100",
            "b": "100_99_",
            "a": "102_103_",
            "f": "2_3_",
            "g": "5_6_",
        }

    def quote(self, **changes):
        return market.quote(self.row | changes, self.now)

    def test_book_and_change(self):
        q = self.quote()
        self.assertEqual(q["pct"], 1)
        self.assertEqual(q["bids"][0], [100, 5])
        self.assertEqual(q["asks"][1], [103, 3])
        self.assertEqual(q["status"], "recent")

    def test_last_trade_is_not_a_bid_or_auction(self):
        for fields in [{"z": "-"}, {"z": "NaN"}, {"t": "08:59:59"}, {"t": "10:01:00"}]:
            self.assertIsNone(self.quote(**fields)["last"])
        self.assertIsNone(self.quote(y="-")["pct"])
        self.assertEqual(self.quote(d="20260529")["status"], "archive")
        self.assertEqual(self.quote(t="09:10:00")["status"], "stale")

    def test_watchlist(self):
        self.assertEqual(market.symbols("0050,otc_1234,0050"), ["tse_0050", "otc_1234"])
        with self.assertRaises(ValueError):
            market.symbols("1234&other")

    def test_daily_history(self):
        row = ["115/06/01", "3,001", "0", "1,000", "1,010", "995", "1,005"]
        (bar,) = market.daily([row])
        self.assertEqual(
            (bar["date"], bar["close"], bar["shares"]), ("2026-06-01", 1005, 3001)
        )
