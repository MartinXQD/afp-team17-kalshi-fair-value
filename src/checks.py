"""Reconcile prior evidence, match external contract terms, and tabulate the gates."""

from pathlib import Path
from decimal import Decimal as D
import pandas as pd
import numpy as np
from scipy.optimize import isotonic_regression
from build import table
from pricing import fee, loss
from score import ci
from snapshot import N


def ladder(strikes, bid, ask, k):
    x = np.asarray(strikes)
    if not len(x):
        return 0.0, 1.0, None
    i = x.argsort()
    x = x[i]
    if len(set(x)) != len(x):
        raise ValueError("Duplicate threshold")
    b = np.asarray(bid)[i]
    a = np.asarray(ask)[i]
    if not np.all((b > 0) & (b < a) & (a < 1)):
        raise ValueError("Invalid market")
    v = isotonic_regression((b + a) / 2, weights=(a - b) ** -2, increasing=False).x
    lower = v[x >= k].max(initial=0)
    upper = v[x <= k].min(initial=1)
    point = float(np.interp(k, x, v)) if x.min() <= k <= x.max() else None
    return lower, upper, point


def masses(mid, spread, exhaustive):
    if not exhaustive:
        raise ValueError("Missing boundaries or tails")
    p = np.asarray(mid)
    w = np.asarray(spread) ** -2
    lo = min((p - 1) * w)
    hi = max(p * w)
    for _ in range(90):
        shift = (lo + hi) / 2
        if np.maximum(0, p - shift / w).sum() > 1:
            lo = shift
        else:
            hi = shift
    ans = np.maximum(0, p - hi / w)
    assert abs(ans.sum() - 1) < 1e-9
    return ans


def benchmark(out):
    p = pd.read_parquet(out / "predictions.parquet").query("reason=='usable'")
    ext = pd.read_parquet(out / "external.parquet")
    assert (ext.listed < ext.decision_ns).all() and (
        ext.receive_ns.dropna() < ext.loc[ext.receive_ns.notna(), "decision_ns"]
    ).all()
    ext["common"] = (
        ext.rule.str.contains("BRTI", regex=False)
        & ext.rule.str.contains("sixty seconds", regex=False)
        & ext.digits.eq("2")
    )
    ext["valid"] = ext.good.eq(True) & ext.common
    ext["threshold"] = np.where(
        ext.inequality == "greater", np.rint(ext.strike_e8 / 1e6) + 1, np.nan
    )
    ext["tail"] = ext.inequality.isin(["less", "greater"]) & ext.valid
    ext["low"] = ext.threshold.where(ext.valid)
    q = (
        ext.groupby(["series", "close_ns", "decision_ns"])
        .agg(
            terms=("common", "sum"),
            quotes=("valid", "sum"),
            lo=("low", "min"),
            hi=("low", "max"),
            tails=("tail", "sum"),
            available=("instrument", "size"),
        )
        .reset_index()
    )
    rows = []
    for series in ["KXBTC", "KXBTCD"]:
        j = p.merge(
            q[q.series == series],
            on=["close_ns", "decision_ns"],
            how="left",
            validate="1:1",
        )
        for (day, h), v in j.groupby(["day", "seconds"]):
            k = np.rint(100 * v.strike)
            bracket = (v.tails == 2) & (v.quotes == v.available)
            inside = (v.lo <= k) & (k <= v.hi)
            rows.append(
                dict(
                    day=day,
                    seconds=h,
                    series=series,
                    total=len(v),
                    hourly=(v.close_ns % (3600 * N) == 0).sum(),
                    created_visible=v.terms.count(),
                    common_index_grid=(v.terms > 0).sum(),
                    fresh_external=(v.quotes > 0).sum(),
                    same_mid=((v.quotes > 0) & v.market.notna()).sum(),
                    max_fresh_strikes=v.quotes.max(),
                    both_tails=(v.tails == 2).sum() if series == "KXBTC" else None,
                    bracketed=int((bracket if series == "KXBTC" else inside).sum()),
                    compatible_exception=0,
                    three_way=0,
                    reason="BTC no-data wording differs from CRYPTO incomplete-data rule",
                )
            )
    table(out / "aggregate", "benchmark_coverage", rows)


def week1(week, out):
    agg = out / "aggregate"
    a = pd.read_csv(week / "model_comparison.csv").query(
        "timing_sample=='primary_matched' and model in ['settlement_ewma','market_mid','digital_ewma','digital_rv']"
    )
    b = pd.read_csv(week / "pnl_and_foresight.csv")
    u = a.merge(
        b, left_on=["model", "segment"], right_on=["policy", "horizon"], how="left"
    )
    table(agg, "week1_archive", u)
    # Aggregate the existing 30 s ledger only. No new forecast on the validation window.
    import csv

    with open(week / "fill_log.csv") as fp:
        log = [
            r
            for r in csv.DictReader(fp)
            if r["policy"] == "settlement_ewma" and r["horizon_s"] == "30"
        ]
    v = b.query("horizon=='30' and policy=='settlement_ewma'").iloc[0]
    rows = []
    assert len(log) == int(v.expiries) == len(set(r["ticker"] for r in log))
    for k in ["mid", "realistic", "cross"]:
        pnl = []
        for r in log:
            if r["filled"] == "True":
                price = D(str(round(float(r["price_" + k]), 8)))
                assert abs(fee(price) - D(r["fee_" + k])) < D(".00000001")
                assert (
                    0 < int(r["fill_ns"]) - int(r["signal_ns"]) <= 2 * N
                    and float(r["fill_depth"]) >= 1
                    and float(r["signal_edge"]) >= 0.01
                )
                x = D(r["payout"]) - price - fee(price)
            else:
                x = D(0)
            assert abs(x - D(r["pnl_" + k])) < D(".00000001")
            pnl.append(float(x))
        draws = np.random.default_rng(217).integers(len(pnl), size=(2000, len(pnl)))
        lo, hi = np.quantile(np.array(pnl)[draws].mean(1), [0.025, 0.975])
        assert np.allclose(
            [np.mean(pnl), lo, hi],
            [v["pnl_" + k], v["pnl_" + k + "_lo"], v["pnl_" + k + "_hi"]],
        )
        rows.append(
            dict(
                line=k,
                n=len(pnl),
                signals=v.signals,
                fills=v.fills,
                per_expiry=np.mean(pnl),
                per_fill=sum(pnl) / v.fills,
                total=sum(pnl),
                lo=lo,
                hi=hi,
            )
        )
    table(agg, "week1_log_check", rows)
    orig = pd.read_csv(
        week / "settlement_verification.csv",
        usecols=["replication_status", "opening_1hz_exact"],
    )
    oracle = b.query("horizon=='30' and policy=='oracle_result'").iloc[0]
    sv = pd.read_csv(agg / "settlement_audit.csv").iloc[0]
    g = [
        dict(
            sample="W1",
            test="settlement",
            value=sv.matched,
            limit=sv.complete,
            verdict="PASS" if sv.matched == sv.complete else "FAIL",
        ),
        dict(
            sample="W1",
            test="outcome_oracle_lower",
            value=oracle.pnl_cross_lo,
            limit=0,
            verdict="PASS" if oracle.pnl_cross_lo > 0 else "FAIL",
        ),
    ]

    def gates(sample, n, fills, ll, br, x):
        for test, val, limit in [
            ("paired", n, 80),
            ("crossings", fills, 25),
            ("market_minus_ll_lower", ll, 0),
            ("market_minus_brier_lower", br, 0),
            ("cross_lower", x, 0),
        ]:
            verdict = (
                ("PASS" if val >= limit else "INSUFFICIENT")
                if limit
                else ("PASS" if val > 0 else "FAIL")
            )
            g.append(
                dict(sample=sample, test=test, value=val, limit=limit, verdict=verdict)
            )

    w = a.query("segment=='30' and model=='settlement_ewma'").iloc[0]
    gates(
        "W1",
        w.expiries,
        v.fills,
        w.market_minus_log_loss_lo,
        w.market_minus_brier_lo,
        v.pnl_cross_lo,
    )
    scores = pd.read_csv(agg / "matched_scores.csv").query(
        "seconds==30 and model!='market'"
    )
    costs = pd.read_csv(agg / "three_cost_lines.csv").query(
        "mode=='eligible' and grid==0.0001 and seconds==30"
    )
    for r in scores.merge(costs, on=["day", "seconds", "model", "n"]).itertuples():
        gates(
            r.day + " " + r.model,
            r.n,
            r.fills,
            -r.delta_ll_hi,
            -r.delta_brier_hi,
            r.cross_lo,
        )
    table(agg, "gates", g)
    table(
        agg,
        "prior_controls",
        [
            dict(
                oracle=oracle.pnl_cross,
                low=oracle.pnl_cross_lo,
                high=oracle.pnl_cross_hi,
                opens=int(
                    orig[orig.replication_status == "matched"].opening_1hz_exact.sum()
                ),
            )
        ],
    )


def more(out):
    agg = out / "aggregate"
    pp = out / "pilot/results"
    for f in [
        "rolling_scores",
        "decomposition",
        "disagreement",
        "timing",
        "window_scores",
        "transfer_scores",
        "scale_scores",
        "simulation",
    ]:
        table(agg, "pilot_" + f, pd.read_csv(pp / (f + ".csv")))
    p = pd.read_parquet(out / "predictions.parquet")
    changes = []
    for (day, h), g in p.dropna(subset=["D_scaled", "market"]).groupby(
        ["day", "seconds"]
    ):
        for name in ["D", "D_scaled", "market", "C"]:
            l, b = loss(g[name].values, g.y.values)
            lm, bm = loss(g.market.values, g.y.values)
            lo, hi = ci(l - lm)
            lb, hb = ci(b - bm)
            changes.append(
                dict(
                    day=day,
                    seconds=h,
                    model=name,
                    n=len(g),
                    total=p.query("day==@day and seconds==@h").D_scaled.count(),
                    log_loss=l.mean(),
                    brier=b.mean(),
                    delta_ll=(l - lm).mean(),
                    lo=lo,
                    hi=hi,
                    delta_brier=(b - bm).mean(),
                    brier_lo=lb,
                    brier_hi=hb,
                )
            )
    table(agg, "scaled_common", changes)
    score = pd.read_csv(agg / "matched_scores.csv")
    cash = pd.read_csv(agg / "three_cost_lines.csv")
    roll = score.merge(
        cash.query("mode=='eligible' and grid==0.0001"),
        on=["day", "seconds", "total", "model", "n"],
        how="left",
        validate="1:1",
    )
    roll["stage"] = np.select(
        [roll.day == "2026-12-05", roll.day == "2026-12-06"],
        ["partial control", "explored pilot"],
        default="frozen carry on seen dates",
    )
    roll["purpose"] = np.select(
        [roll.seconds == 30, roll.seconds.isin([60, 120]), roll.seconds == 300],
        ["primary", "control", "coverage"],
        default="exploratory",
    )
    roll["basis"] = np.select(
        [
            roll.model.eq("market"),
            roll.model.isin(["hybrid", "calibrated"]),
            roll.model.eq("coinbase_model"),
            roll.model.str.contains("scaled"),
        ],
        ["benchmark only", "rolling pilot only", "pilot basis only", "post-fit only"],
        default="full available",
    )
    table(agg, "experiment_register", roll)
    dates = []
    for name in ["A", "B", "C", "D", "D_scaled", "EWMA"]:
        pair = (
            p[(p.seconds == 30) & p.market.notna() & p[name].notna()]
            .sort_values("close_ns")
            .copy()
        )
        pair["diff"] = (
            loss(pair[name].values, pair.y.values)[0]
            - loss(pair.market.values, pair.y.values)[0]
        )
        for day, f in pair.groupby("day"):
            x = f["diff"].to_numpy()
            dates.append(
                dict(
                    day=day,
                    model=name,
                    n=len(x),
                    lag1=pd.Series(x).autocorr(),
                    delta_ll=x.mean(),
                    loo_min=(x.sum() - x.max()) / (len(x) - 1),
                    loo_max=(x.sum() - x.min()) / (len(x) - 1),
                )
            )
    table(agg, "date_sensitivity", dates)
    checks = pd.read_csv(agg / "reproduction_checks.csv")
    assert checks.missing_disagreement.sum() == 0 and checks.max_abs_error.max() < 1e-8
    cashlog = pd.read_csv(out / "fill_log.csv")
    totals = cashlog.groupby(
        ["day", "seconds", "model", "mode", "grid"], as_index=False
    ).agg(total=("pnl_cross", "sum"), hits=("filled", "sum"), rows=("filled", "size"))
    test = cash.merge(
        totals, on=["day", "seconds", "model", "mode", "grid"], validate="1:1"
    )
    assert (
        len(cash) == len(test)
        and np.allclose(test.total_y, test.cross_total)
        and (test.hits == test.fills).all()
        and (test.rows == test.n).all()
    )
    assert (cashlog.pnl_cross <= cashlog.pnl_mid + 1e-10).all()
    table(
        agg,
        "log_reconciliation",
        [
            dict(
                policies=len(cash),
                ledger_rows=len(cashlog),
                max_discrepancy_usd=round(
                    (test.total_y - test.cross_total).abs().max(), 10
                ),
                ordering_violations=int((cashlog.pnl_cross > cashlog.pnl_mid).sum()),
            )
        ],
    )
    sample = (
        pd.read_csv(pp / "predictions.csv")
        .query("ticker=='KXBTC15M-26DEC052045-45' and seconds==30")
        .iloc[0]
    )
    # Only rounded public contract facts, no message identifiers or quotes.
    table(
        agg,
        "example",
        [
            dict(
                close_utc=sample.time_utc,
                strike=sample.strike,
                settlement=sample.settlement,
                known_mean=round(sample.locked_mean, 2),
                required=round(sample.required, 2),
                A=round(sample.terminal, 4),
                D=round(sample.fast, 4),
            )
        ],
    )
    table(agg, "source_clocks", pd.read_csv(out / "source_clocks.csv"))


if __name__ == "__main__":
    import sys

    week, out = map(Path, sys.argv[1:])
    benchmark(out)
    week1(week, out)
    more(out)
