import unittest, sys, tempfile
from pathlib import Path
from decimal import Decimal
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from run import demo, sample
from snapshot import save_cache, ready
from pricing import Index, N, mid, execute, fee, settle, loss, crps
from score import clustered, ci, cash_summary
from checks import ladder, masses


class Replay(unittest.TestCase):
    def setUp(self):
        t = np.arange(430) * N
        self.grid = pd.DataFrame(
            dict(source_ns=t, receive_ns=t + 10, cents=100000 + np.arange(len(t)) % 5)
        )
        self.d = 390 * N
        self.t = 420 * N
        self.book = dict(
            pre=sample(self.d - 1, 0.47, 0.49),
            literal=sample(self.d + 1, 0.49, 0.51),
            eligible=sample(self.d + 1, 0.49, 0.51),
            buy_yes=sample(self.d + 2, 0.54, 0.56),
        )

    def trade(self, mode="eligible", p=0.70):
        return execute(self.book, p, True, self.d, self.t, mode)

    def test_no_lookahead(self):
        a = Index(self.grid)
        self.grid.loc[390:, "cents"] = 150000
        b = Index(self.grid)
        self.assertEqual(
            a.forecast(self.d, self.t, 1000.04, a),
            b.forecast(self.d, self.t, 1000.04, b),
        )
        self.assertEqual(a.forecast(self.d, self.t, 1000.04, None)["locked"], 30)

    def test_receive_cutoff(self):
        self.grid.loc[389, "receive_ns"] = self.d
        self.assertEqual(Index(self.grid).visible(self.d), 388)

    def test_window(self):
        self.grid.loc[420, "cents"] = 500000
        self.assertEqual(Index(self.grid).window(self.t)[1], 100002)
        self.assertIsNone(settle([1] * 59))
        self.assertEqual(settle([1] * 30 + [2] * 30), 2)

    def test_grid_gap(self):
        a = Index(self.grid.drop(index=377))
        self.assertEqual(
            a.forecast(self.d, self.t, 1000, None)["reason"], "gap_or_warmup"
        )

    def test_missing_fast(self):
        r = Index(self.grid).forecast(self.d, self.t, 1000, None)
        self.assertIn("C", r)
        self.assertNotIn("D", r)

    def test_sequence(self):
        self.book["break_ns"] = self.d + 1
        self.assertEqual(self.trade()["reason"], "break")
        self.book["break_ns"] = None
        self.book["eligible"]["c"] = "changed"
        self.assertEqual(self.trade()["reason"], "break")

    def test_latest_state(self):
        prior = [
            sample(self.d - 2, 0.39, 0.4),
            dict(sample(self.d - 1, 0.39, 0.4), s="one_sided"),
        ]
        self.assertTrue(np.isnan(mid(max(prior, key=lambda x: x["t"]), self.d)))
        self.assertTrue(np.isnan(mid(sample(self.d, 0.5, 0.6), self.d)))
        self.assertTrue(np.isnan(mid(sample(self.d - 2 * N - 1, 0.5, 0.6), self.d)))

    def test_fee(self):
        self.assertEqual(fee(".50"), Decimal(".0175"))
        self.assertEqual(fee(".51"), Decimal(".0175"))
        self.assertEqual(fee(".51", ".01"), Decimal(".02"))
        self.assertEqual(fee(".001"), Decimal(".0001"))
        self.assertEqual(fee(".505125"), Decimal(".017575"))

    def test_first(self):
        self.assertEqual(self.trade()["price_cross"], 0.51)
        self.book["literal"]["ok"] = False
        self.assertFalse(self.trade("literal")["filled"])
        self.book["eligible"]["az"] = 1
        self.assertFalse(self.trade()["filled"])
        self.assertEqual(self.trade("depth")["price_cross"], 0.56)

    def test_deadline(self):
        for val in [self.d, self.d + 2 * N + 1, self.t]:
            self.book["eligible"]["t"] = val
            self.assertFalse(self.trade()["filled"])

    def test_no_trade(self):
        a = self.trade(p=0.48)
        self.assertFalse(a["signal"])
        self.assertEqual(a["pnl_cross"], 0)
        x = cash_summary(
            pd.DataFrame([dict(print_count=0, **r) for r in [a, self.trade()]])
        )
        self.assertEqual(x["fills"], 1)
        self.assertAlmostEqual(x["cross"] * 2, x["cross_total"])

    def test_cluster(self):
        g = pd.DataFrame(dict(close_ns=[1, 1, 2, 3], x=[1, 3, 1, 4]))
        np.testing.assert_equal(clustered(g, "x"), ci([2, 1, 4]))

    def test_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            dst = Path(d) / "cache.parquet"
            tmp = Path(d) / "partial"
            tmp.write_text("test")
            self.assertFalse(ready(dst, "k"))
            save_cache(dst, tmp, "k")
            self.assertTrue(ready(dst, "k"))
            self.assertFalse(ready(dst, "next"))
            dst.write_text("changed")
            self.assertFalse(ready(dst, "k"))

    def test_repeat(self):
        self.assertEqual(demo(), demo())

    def test_curve(self):
        low, high, x = ladder([1, 2], [0.49, 0.57], [0.51, 0.59], 1.5)
        self.assertAlmostEqual(x, 0.54)
        self.assertAlmostEqual(low, high)
        self.assertIsNone(ladder([1], [0.3], [0.4], 2)[2])
        self.assertRaises(ValueError, masses, [0.3], [0.05], False)
        p = masses([0.5, 0.3, 0.4], [0.01, 0.02, 0.03], True)
        self.assertTrue((p >= 0).all())
        self.assertAlmostEqual(sum(p), 1)

    def test_loss(self):
        a, b = loss(np.array([0.0]), np.array([1]))
        self.assertEqual(b[0], 1)
        self.assertAlmostEqual(a[0], -np.log(0.001))
        self.assertAlmostEqual(crps(0, 1), (np.sqrt(2) - 1) / np.sqrt(np.pi))


if __name__ == "__main__":
    unittest.main()
