"""Paired expiry inference, distribution scoring and replay accounting."""

from functools import lru_cache
import numpy as np
import pandas as pd
from scipy.special import ndtri
import pyarrow.parquet as pq
from pricing import crps, execute, loss
from build import table

MODELS = [
    "A",
    "B",
    "C",
    "D",
    "D_scaled",
    "A_cent",
    "B_cent",
    "C_cent",
    "D_cent",
    "D_scaled_cent",
    "EWMA",
    "C_5s",
    "t5",
    "C_lag",
    "D_price",
    "D_clock",
    "calibrated",
    "hybrid",
    "coinbase_model",
]


@lru_cache(96)
def weights(n, block):
    rng = np.random.default_rng(612)
    start = rng.integers(n, size=(10000, (n + block - 1) // block))
    indexes = ((start[:, :, None] + np.arange(block)) % n).reshape(10000, -1)[:, :n]
    return (
        np.bincount(
            (indexes + np.arange(10000)[:, None] * n).ravel(), minlength=10000 * n
        )
        .reshape(10000, n)
        .astype(float)
        / n
    )


def ci(v, block=1):
    v = np.asarray(v, float)
    if len(v) < 2:
        return [np.nan, np.nan]
    return np.quantile(weights(len(v), block) @ v, [0.025, 0.975])


def clustered(g, key):
    return ci(g.groupby("close_ns")[key].mean())


def stats(row, name, v, blocks=True):
    row[name] = np.mean(v)
    row[name + "_lo"], row[name + "_hi"] = ci(v)
    if blocks:
        row[name + "_block_lo"], row[name + "_block_hi"] = ci(v, 8)


def cash_summary(g):
    r = dict(
        signals=int(g.signal.sum()),
        fills=int(g.filled.sum()),
        with_print=int(((g.print_count > 0) & g.filled).sum()),
    )
    for line in ["mid", "realistic", "cross"]:
        v = g["pnl_" + line].to_numpy()
        assert (v[~g.filled] == 0).all()
        stats(r, line, v, blocks=line == "cross")
        r[line + "_total"] = round(v.sum(), 8)
        r[line + "_per_fill"] = v.sum() / r["fills"] if r["fills"] else np.nan
        assert abs(r[line + "_total"] - r[line] * len(g)) < 1e-7
        if r["fills"]:
            assert abs(r[line + "_total"] - r[line + "_per_fill"] * r["fills"]) < 1e-7
    assert r["cross_total"] <= r["mid_total"]
    return r


def calc(out):
    agg = out / "aggregate"
    p = pd.read_parquet(out / "predictions.parquet").sort_values("close_ns")
    events = {
        (a["instrument"], a["anchor"]): a
        for a in pq.read_table(out / "candidates.parquet").to_pylist()
    }
    coverage = []
    scores = []
    dist = []
    fills = []
    timing = []
    allrows = []
    costs = []
    effects = []
    for (day, h), g in p.groupby(["day", "seconds"]):
        base = dict(day=day, seconds=h, total=len(g))
        q = g.query("reason=='usable'")
        matched = q.dropna(subset=["market"])
        coverage.append(
            dict(
                **base,
                missing_strike=sum(g.reason == "missing_live_strike"),
                gap=sum(g.reason == "gap_or_warmup"),
                predictable=len(q),
                fast=q.D.count(),
                matched=len(matched),
                middle=matched.market.between(0.1, 0.9).sum(),
                with_trade=(matched.print_count > 0).sum(),
                **{
                    k: int((q.status == k).sum())
                    for k in [
                        "one_sided",
                        "missing",
                        "stale",
                        "out_of_order",
                        "invalid",
                    ]
                },
            )
        )
        assert g.close_ns.is_unique
        if len(q):
            assert (q.strike_ns < q.decision_ns).all() and (
                q.index_rx < q.decision_ns
            ).all()
            assert (q.fast_rx.dropna() < q.loc[q.fast_rx.notna(), "decision_ns"]).all()
            assert (matched.pre_ns < matched.decision_ns).all()
        for model in ["market", *MODELS]:
            z = q.dropna(subset=[model])
            if z.empty:
                continue
            ll, bs = loss(z[model].values, z.y.values)
            allrows.append(
                dict(**base, model=model, n=len(z), log_loss=ll.mean(), brier=bs.mean())
            )
            m = z.dropna(subset=["market"])
            if m.empty:
                continue
            row = dict(**base, model=model, n=len(m), predictable=len(z))
            lm, bm = loss(m.market.values, m.y.values)
            l, b = loss(m[model].values, m.y.values)
            row.update(
                log_loss=l.mean(),
                brier=b.mean(),
                market_ll=lm.mean(),
                market_brier=bm.mean(),
            )
            stats(row, "delta_ll", l - lm)
            stats(row, "delta_brier", b - bm)
            scores.append(row)
            both = m.dropna(subset=["market_plus"])
            if len(both):
                lm0, bm0 = loss(both.market.values, both.y.values)
                lm1, bm1 = loss(both.market_plus.values, both.y.values)
                ll, bb = loss(both[model].values, both.y.values)
                next_score = {}
                if model + "_next" in both and both[model + "_next"].notna().all():
                    lv, bv = loss(both[model + "_next"].values, both.y.values)
                    next_score = dict(refreshed_ll=lv.mean(), refreshed_brier=bv.mean())
                timing.append(
                    dict(
                        **base,
                        model=model,
                        starts=len(m),
                        paired=len(both),
                        **next_score,
                        frozen_ll=ll.mean(),
                        mid_now_ll=lm0.mean(),
                        mid_next_ll=lm1.mean(),
                        frozen_brier=bb.mean(),
                        mid_now_brier=bm0.mean(),
                        mid_next_brier=bm1.mean(),
                        delta_now=(ll - lm0).mean(),
                        delta_next=(ll - lm1).mean(),
                    )
                )
            if model == "market":
                continue
            for mode, grid in [
                ("eligible", "0.0001"),
                ("literal", "0.0001"),
                ("depth", "0.0001"),
                ("delay250", "0.0001"),
                ("eligible", "0.01"),
            ]:
                batch = []
                for e in m.itertuples():
                    book = events[e.ticker, e.decision_ns]
                    a = execute(
                        book,
                        getattr(e, model),
                        e.y,
                        e.decision_ns,
                        e.close_ns,
                        mode,
                        grid,
                    )
                    batch.append(
                        dict(
                            day=day,
                            seconds=h,
                            model=model,
                            ticker=e.ticker,
                            close_ns=e.close_ns,
                            settled_ns=e.settled_ns,
                            settlement=e.settlement,
                            y=e.y,
                            print_count=e.print_count,
                            grid=grid,
                            **a,
                        )
                    )
                fills.extend(batch)
                r = dict(
                    **base,
                    model=model,
                    n=len(m),
                    mode=mode,
                    grid=grid,
                    **cash_summary(pd.DataFrame(batch)),
                )
                costs.append(r)
        for name, mu, sd in [
            ("C", "muC", "sdC"),
            ("D", "muD", "sdD"),
            ("D_scaled", "muD", "sdScale"),
            ("EWMA", "muC", "sdEWMA"),
        ]:
            z = q.dropna(subset=[mu, sd])
            if not len(z):
                continue
            err = (z.settlement - z[mu]).values
            sig = z[sd].values
            raw = crps(err, sig)
            z90 = ndtri(0.95) * sig
            r = dict(
                **base,
                model=name,
                n=len(z),
                mae=np.abs(err).mean(),
                coverage90=np.mean(abs(err) <= z90),
                width90=2 * z90.mean(),
                matched=z.market.count(),
            )
            stats(r, "crps", raw)
            if name == "D_scaled":
                ref = crps(err, z.sdD.values)
                r.update(
                    scale=(z.sdScale / z.sdD).mean(),
                    raw_crps=ref.mean(),
                    improved=int((raw < ref).sum()),
                    raw_width=2 * ndtri(0.95) * z.sdD.mean(),
                    raw_coverage=np.mean(abs(err) <= ndtri(0.95) * z.sdD.values),
                    mae_change=0,
                )
                stats(r, "delta_crps", raw - ref)
            dist.append(r)
        for first, second in [
            ("A", "B"),
            ("B", "C"),
            ("C", "D"),
            ("D", "D_scaled"),
            ("D", "D_cent"),
            ("C", "EWMA"),
            ("C", "C_lag"),
        ]:
            paired = matched.dropna(subset=[first, second])
            if not len(paired):
                continue
            r = dict(**base, before=first, after=second, n=len(paired))
            a, b = loss(paired[first].values, paired.y.values)
            c, d = loss(paired[second].values, paired.y.values)
            stats(r, "delta_ll", c - a)
            stats(r, "delta_brier", d - b)
            effects.append(r)
    table(agg, "coverage", coverage)
    table(agg, "all_scores", allrows)
    table(agg, "distribution_scores", dist)
    table(agg, "timing_scores", timing)
    table(agg, "paired_changes", effects)
    table(agg, "matched_scores", scores)
    table(agg, "three_cost_lines", costs)
    log = pd.DataFrame(fills)
    for name in ["quote_ns", "candidate_ns", "quote_line"]:
        log[name] = pd.array([x.get(name) for x in fills], dtype="Int64")
    log.to_csv(out / "fill_log.csv", index=False)
    counts = (
        log.groupby(["day", "seconds", "model", "mode", "grid", "reason"])
        .size()
        .reset_index(name="count")
    )
    table(agg, "execution_filters", counts)
    return log


if __name__ == "__main__":
    import sys
    from pathlib import Path

    calc(Path(sys.argv[1]))
