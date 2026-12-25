"""Deterministic synthetic tests. No data access required."""

import sys, unittest, tempfile
from pathlib import Path
from decimal import Decimal
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from w3_replay import (
    books,
    askey,
    quote_match,
    walk_fit,
    trade,
    change_one,
    fee_at,
    scenario_names,
    predict,
)
from pricing import Index, N, execute, fee
from w3_stats import Bootstrap, drawdown, economics, outcomes
from w3_run import frame, check_cfg
from score import ci

D = 1796810400000000000
T = D + 30 * N


def event(rx, line=1, **overrides):
    row = dict(
        ticker="EXAMPLE",
        close_ns=T,
        open_ns=T - 900 * N,
        decision_ns=D,
        horizon=30,
        receive_ns=rx,
        archive_sha256="sample",
        line_number=line,
        connection_id="test",
        sid=1,
        snapshot_receive_ns=D - 3 * N,
        best_bid_e8=46000000,
        best_ask_e8=48000000,
        bid_size_e8=10**8,
        ask_size_e8=10**8,
        quote_status="two_sided",
        sequence_status="numbered",
        exchange_ns=rx - 1,
    )
    return dict(row, **overrides)


def book(*events, delay=250):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "inputs.parquet"
        pd.DataFrame(events).to_parquet(p)
        return dict(books(p, delay)[askey(events[0])], break_ns=None)


class WeekThree(unittest.TestCase):
    def test_pre_pilot_is_warmup_only(self):
        from w3_replay import replay_day

        cfg = dict(
            cap_ns=1797552000000000000,
            first_new_close_exclusive=1796691531578105317,
            week4=1798416000000000000,
            dec7_anchor_ns=1796601600000000000,
        )
        history = []
        self.assertEqual(
            replay_day("2026-12-05", {}, cfg, None, None, history), ([], [], [])
        )
        self.assertFalse(history)

    def test_bootstrap(self):
        for n in (7, 19, 102):
            a = np.arange(n, dtype=float) ** 1.5
            r = {}
            b = Bootstrap()
            b.mean(r, "x", a)
            b.mean(r, "again", a)
            b.finish()
            for h, tag in ((1, ""), (8, "_block")):
                np.testing.assert_allclose(
                    ci(a, h),
                    [r["x" + tag + "_lo"], r["again" + tag + "_hi"]],
                    atol=1e-12,
                )

    def test_sign_and_gate(self):
        x = dict(model="sample", paired=80, delta_ll_hi=0.0, delta_brier_hi=-0.01)
        r = list(outcomes(x, dict(fills=24, cross_lo=None), 1, 0.01))
        self.assertEqual(
            [q["status"] for q in r],
            ["PASS", "PASS", "INSUFFICIENT", "FAIL", "PASS", "N/A", "PASS"],
        )

    def test_overnight_fit(self):
        first = dict(
            horizon=30,
            close_ns=D - 900 * N,
            settled_ns=D - N,
            last_fixing_rx=D - 901 * N,
            settlement=101,
            muD=98,
            sdD=2,
        )
        for change in (
            dict(close_ns=D - 900 * N + 1),
            dict(settled_ns=D),
            dict(last_fixing_rx=D),
            dict(horizon=60),
        ):
            fit = walk_fit([first, dict(first, **change)], D, 30, 1)
            self.assertEqual((fit["train_n"], fit["walk_scale"]), (1, 1.5))
        self.assertIsNone(walk_fit([first], D, 30)["walk_scale"])

    def test_no_roll_forward(self):
        c = dict(
            first_new_close_exclusive=D,
            cap_ns=1797552000000000001,
            reserve_ns=1798400000000000000,
            week4=1798416000000000000,
        )
        self.assertRaises(ValueError, check_cfg, c)

    def test_integer_clocks(self):
        data = frame([{"quote_ns": D + 1, "fast_rx": D - 2}, {}])
        self.assertEqual(int(data.quote_ns[0]), D + 1)
        self.assertEqual(int(data.fast_rx[0]), D - 2)

    def test_tie_and_no_rollback(self):
        b = book(
            event(D - 1),
            event(D - 1, 2, quote_status="one_sided"),
            event(D, 3),
            event(D + 1, 4),
        )
        self.assertEqual(b["pre"]["ln"], 2)
        self.assertEqual(b["eligible"]["ln"], 4)
        self.assertRaises(ValueError, execute, b, 0.8, 1, D, T)

    def test_plus_clock(self):
        b = book(event(D - 1), event(D + N - 1, 2), event(D + N, 3))
        self.assertEqual(b["plus"]["ln"], 2)
        self.assertFalse(quote_match(None, b, D)[3])
        win = dict(market=0.47, replayable=False, break_ns=D + 18, window_status="gap")
        self.assertEqual(quote_match(win, b, D), (0.47, None, "gap", False))

    def test_price_selection(self):
        b = book(
            event(D - 1),
            event(D + 1, 2, ask_size_e8=2),
            event(D + 250000000, 3),
            event(D + 250000001, 4, best_ask_e8=60000000),
        )
        call = lambda mode: trade(b, 0.8, 1, D, T, mode, "0.0001", "0.01", 250, "0.07")
        self.assertEqual(call("eligible")["reason"], "depth")
        self.assertEqual(call("depth")["quote_line"], 3)
        delayed = call("delay")
        self.assertEqual(delayed["quote_line"], 4)
        self.assertAlmostEqual(delayed["pnl_cross"] - delayed["pnl_double"], 0.07)
        b["break_ns"] = D + 2
        self.assertEqual(call("delay")["reason"], "break")

    def test_decimals(self):
        b = book(event(D - 1), event(D + 1, 2))
        for grid in ("0.0001", "0.01"):
            for p in (0.001, 0.49, 0.94):
                for k in ("eligible", "depth", "literal"):
                    original = execute(b, p, 1, D, T, k, grid)
                    varied = change_one(
                        b, p, 1, D, T, k, grid, Decimal(".07"), Decimal(".01")
                    )
                    for field in (
                        "pre_ns",
                        "side",
                        "signal",
                        "filled",
                        "pnl_mid",
                        "pnl_realistic",
                        "pnl_cross",
                    ):
                        self.assertEqual(original[field], varied[field])
            self.assertEqual(fee_at(Decimal(".51"), grid, ".07"), fee(".51", grid))

    def test_skip_future(self):
        times = np.arange(-500, 50, dtype=np.int64)
        f = pd.DataFrame(
            dict(
                source_ns=D + times * N,
                receive_ns=D + times * N + 1,
                cents=4500000 + times % 7,
            )
        )

        def run():
            return predict(
                T,
                T - 900 * N,
                30,
                [(D - 1, 4500000000000, "test", 1), (D, 12000000000, "test", 2)],
                Index(f),
                None,
                0.9,
                None,
            )

        result = run()
        self.assertEqual(result["strike"], 45000)
        self.assertNotIn("D", result)
        self.assertIn("C", result)
        f.loc[f.receive_ns >= D, "cents"] += 10000
        self.assertEqual(result, run())

    def test_denominator_and_drawdown(self):
        self.assertAlmostEqual(drawdown([-0.2, 0.8, -0.1, -0.6, 0.1]), 0.7)
        b = book(event(D - 1))
        z = trade(b, 0.8, 1, D, T, "eligible", "0.0001", "0.01", 250, "0.07")
        frame0 = pd.DataFrame(
            [
                dict(z, close_ns=T, eligible=True),
                dict(close_ns=T + 900 * N, eligible=False, reason="gap"),
            ]
        )
        q = economics(frame0, {}, Bootstrap())
        self.assertEqual((q["eligible"], q["unavailable"], q["cross"]), (1, 1, 0.0))
        self.assertEqual(len(scenario_names(30, "0.01")), 7)


if __name__ == "__main__":
    unittest.main()
