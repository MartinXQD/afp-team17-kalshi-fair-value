"""Expiry-paired inference, fixed evaluation cells and complete search accounting."""

from collections import Counter, defaultdict
import json
import numpy as np
import pandas as pd
from scipy.special import ndtri
from pricing import crps, loss
from w3_replay import FIXED, MODELS, DISTS, COSTS, MAIN, LEADS


class Bootstrap:
    """Group equal sample lengths. Match score.weights, limiting temporary arrays."""

    def __init__(self):
        self.tasks = defaultdict(list)

    def mean(self, row, name, values):
        v = np.asarray(values, dtype=float)
        if not len(v):
            return
        if not np.all(np.isfinite(v)):
            raise ValueError("nonfinite bootstrap input")
        row[name] = float(v.mean())
        if len(v) > 1:
            self.tasks[len(v)].append((row, name, v))

    def finish(self):
        for n, group in self.tasks.items():
            # Identical ordered vectors arise across many execution policies.
            unique = {}
            mapping = []
            for row, name, v in group:
                mapping.append(unique.setdefault(v.tobytes(), len(unique)))
            x = np.column_stack([np.frombuffer(a, dtype=np.float64) for a in unique])
            for block, stem in [(1, ""), (8, "_block")]:
                rng = np.random.default_rng(612)
                sample = np.empty((10000, x.shape[1]))
                for i in range(0, 10000, 500):
                    starts = rng.integers(n, size=(500, (n + block - 1) // block))
                    idx = ((starts[:, :, None] + np.arange(block)) % n).reshape(
                        500, -1
                    )[:, :n]
                    w = np.bincount(
                        (idx + np.arange(500)[:, None] * n).ravel(), minlength=500 * n
                    ).reshape(500, n)
                    sample[i : i + 500] = (w / n) @ x
                lo, hi = np.quantile(sample, [0.025, 0.975], axis=0)
                for (row, name, _), index in zip(group, mapping):
                    row[name + stem + "_lo"] = float(lo[index])
                    row[name + stem + "_hi"] = float(hi[index])
        self.tasks.clear()


def drawdown(v):
    curve = np.cumsum(np.r_[0.0, np.asarray(v, dtype=float)])
    return float((np.maximum.accumulate(curve) - curve).max())


def valid(g, m):
    return g[g[m].notna() & g.y.notna()]


def losses(g, m):
    return loss(g[m].to_numpy(float), g.y.to_numpy(int))


def scores(g, m, base, bs, cal):
    a = valid(g, m)
    z = a.dropna(subset=["market"])
    q = dict(
        base,
        model=m,
        scheduled=len(g),
        predictable=len(a),
        paired=len(z),
        paired_share=len(z) / len(g),
        lost_prediction=len(g) - len(a),
        lost_market_given_prediction=len(a) - len(z),
    )
    misses = g.loc[~g.index.isin(a.index)]
    q["prediction_exclusions"] = json.dumps(
        dict(Counter(misses.reason.where(misses.reason != "usable", "model_input"))),
        sort_keys=True,
    )
    q["market_exclusions"] = json.dumps(
        dict(Counter(a[a.market.isna()].book_status)), sort_keys=True
    )
    for frame, name in [(a, "all_"), (z, "")]:
        if not len(frame):
            continue
        ll, b = losses(frame, m)
        bs.mean(q, name + "log_loss", ll)
        bs.mean(q, name + "brier", b)
        if name == "":
            lm, bm = losses(frame, "market")
            q.update(market_ll=lm.mean(), market_brier=bm.mean())
            bs.mean(q, "delta_ll", ll - lm)
            bs.mean(q, "delta_brier", b - bm)
        p = frame[m].to_numpy(float)
        bins = np.minimum(4, (p * 5).astype(int))
        for j in range(5):
            vv = frame.loc[bins == j]
            r = dict(
                base,
                model=m,
                sample="all" if name else "paired",
                bin=j,
                lower=j / 5,
                upper=(j + 1) / 5,
                n=len(vv),
            )
            if len(vv):
                r.update(probability=vv[m].mean(), frequency=vv.y.mean())
                if base["scope"] in ("common", "expanded"):
                    bs.mean(r, "frequency", vv.y)
            cal.append(r)
    if m in DISTS and len(a):
        mu, sd = DISTS[m]
        err = (a.settlement - a[mu]).to_numpy(float)
        s = a[sd].to_numpy(float)
        bs.mean(q, "crps", crps(err, s))
        bs.mean(q, "mae", abs(err))
        bs.mean(q, "cover90", abs(err) <= ndtri(0.95) * s)
        q["width90"] = (2 * ndtri(0.95) * s).mean()
    return q


def contrasts(g, base, bs, models):
    comparisons = [
        ("B", "A"),
        ("C", "B"),
        ("C", "A"),
        ("D", "C"),
        ("D_scaled", "D"),
        ("D_walk", "D_scaled"),
        ("EWMA", "C"),
        ("D_scaled", "C"),
    ]
    for m, ref in comparisons:
        if m not in models:
            continue
        z = g.dropna(subset=[m, ref, "y"])
        row = dict(base, model=m, reference=ref, n=len(z))
        if len(z):
            ll, b = losses(z, m)
            l0, b0 = losses(z, ref)
            bs.mean(row, "delta_ll", ll - l0)
            bs.mean(row, "delta_brier", b - b0)
            if m in DISTS and ref in DISTS:

                def dist(k):
                    mu, sd = DISTS[k]
                    return crps(
                        (z.settlement - z[mu]).to_numpy(float), z[sd].to_numpy(float)
                    )

                bs.mean(row, "delta_crps", dist(m) - dist(ref))
        yield row


def timing(g, m, base, bs):
    z = g.dropna(subset=["y", m, "market", "market_plus"])
    r = dict(base, model=m, n=len(z))
    if len(z):
        for i, k in enumerate(["ll", "brier"]):
            v = losses(z, m)[i]
            r[k] = v.mean()
            for a, j in [("now", "market"), ("later", "market_plus")]:
                b = losses(z, j)[i]
                r[k + "_" + a] = b.mean()
                bs.mean(r, "delta_" + k + "_" + a, v - b)
    return r


def economics(g, base, bs):
    z = g[g.eligible].sort_values("close_ns")
    if z.close_ns.duplicated().any():
        raise ValueError("duplicate expiry")
    row = dict(
        base,
        eligible=len(z),
        unavailable=len(g) - len(z),
        signals=int(z.signal.eq(True).sum()),
        fills=int(z.filled.eq(True).sum()),
        reasons=json.dumps(dict(Counter(g.reason)), sort_keys=True),
    )
    if not len(z):
        return row
    for k in COSTS:
        v = z["pnl_" + k].to_numpy(float)
        gross = z["gross_" + k].to_numpy(float)
        fees = z["fee_" + k].to_numpy(float)
        if not np.allclose(gross - fees, v, rtol=0, atol=1e-11):
            raise ValueError("cash identity")
        if np.any(v[z.filled.eq(False)] != 0):
            raise ValueError("unfilled cash")
        row[k + "_gross"] = round(gross.sum(), 10)
        row[k + "_fees"] = round(fees.sum(), 10)
        row[k + "_total"] = round(v.sum(), 10)
        row[k + "_per_fill"] = v.sum() / row["fills"] if row["fills"] else None
        row[k + "_drawdown"] = drawdown(v)
        bs.mean(row, k, v)
    if (z.pnl_mid + 1e-10 < z.pnl_cross).any() or (
        z.pnl_cross + 1e-10 < z.pnl_double
    ).any():
        raise ValueError("cost ordering")
    return row


def stability(p, f, m, base, bs):
    q = valid(p, m).dropna(subset=["market"])
    z = f[(f.model == m) & f.eligible]
    line = dict(
        base,
        model=m,
        scheduled=len(p),
        n=len(q),
        eligible=len(z),
        fills=int(z.filled.eq(True).sum()),
    )
    if len(q):
        u, b = losses(q, m)
        v, a = losses(q, "market")
        bs.mean(line, "delta_ll", u - v)
        bs.mean(line, "delta_brier", b - a)
    if len(z):
        line["net"] = z.pnl_cross.sum()
        bs.mean(line, "net_mean", z.pnl_cross)
    return line


def outcomes(sc, cash, settlement, oracle):
    for name, val, limit, direction in [
        ("settlement", settlement, 1, "ge"),
        ("pairs", sc["paired"], 80, "ge"),
        ("fills", cash["fills"], 25, "ge"),
        ("delta_ll_hi", sc.get("delta_ll_hi"), 0, "lt"),
        ("delta_brier_hi", sc.get("delta_brier_hi"), 0, "lt"),
        ("net_lo", cash.get("cross_lo"), 0, "gt"),
        ("week1_oracle_lo", oracle, 0, "gt"),
    ]:
        if val is None or not np.isfinite(val):
            decision = "N/A"
        elif {"ge": val >= limit, "lt": val < limit, "gt": val > limit}[direction]:
            decision = "PASS"
        elif name in ("pairs", "fills"):
            decision = "INSUFFICIENT"
        else:
            decision = "FAIL"
        yield dict(
            model=sc["model"],
            test=name,
            value=val,
            rule=direction,
            limit=limit,
            status=decision,
        )


def summarize(p, f, oracle):
    bs = Bootstrap()
    tables = defaultdict(list)
    p = p.sort_values(["close_ns", "horizon"]).reset_index(drop=True)
    f = f.sort_values(["close_ns", "horizon", "model", "mode"]).reset_index(drop=True)
    if (
        p.duplicated(["close_ns", "horizon"]).any()
        or f.duplicated(["model", "close_ns", "horizon", "mode"]).any()
    ):
        raise ValueError("nonunique experiment key")
    for field in [*MODELS, "market", "market_plus", "sigma", "y", "settlement"]:
        if field not in p:
            p[field] = np.nan
    for col in ["signal", "filled", "pnl_cross"]:
        if col not in f:
            f[col] = np.nan
    stamps = pd.to_datetime(p.decision_ns, unit="ns", utc=True).dt.tz_convert(
        "America/Los_Angeles"
    )
    p["clock"] = np.where(stamps.dt.hour.between(8, 19), "day", "night")
    p["week"] = np.where(stamps.dt.dayofweek >= 5, "weekend", "weekday")
    p["vol"] = "unavailable"
    for h in LEADS:
        threshold = p[(p.phase == "reference") & (p.horizon == h)].sigma.median()
        if pd.notna(threshold):
            p.loc[(p.horizon == h) & p.sigma.notna(), "vol"] = np.where(
                p.loc[(p.horizon == h) & p.sigma.notna(), "sigma"] > threshold,
                "high",
                "low",
            )
        tables["volatility_cuts"].append(dict(horizon=h, rms_median=threshold))
    for (phase, h), g in p.groupby(["phase", "horizon"], sort=True):
        models = MODELS if phase == "expanded" else FIXED
        trades = f[(f.phase == phase) & (f.horizon == h)]
        slices = [
            (phase, "all", g),
            (
                "common" if phase == "expanded" else "ref_common",
                "all",
                g.dropna(subset=["y", "market", *models]),
            ),
        ]
        if phase == "expanded":
            slices.extend(("daily", day, z) for day, z in g.groupby("day"))
            slices.append(("after_checks", "Dec11-17", g[g.day >= "2026-12-11"]))
        for scope, label, z in slices:
            if not len(z):
                continue
            base = dict(scope=scope, period=label, horizon=int(h))
            for m in (*models, "market"):
                tables["scores"].append(scores(z, m, base, bs, tables["calibration"]))
                if m != "market":
                    tables["timing"].append(timing(z, m, base, bs))
            tables["ablation"].extend(contrasts(z, base, bs, models))
            tx = trades[trades.close_ns.isin(z.close_ns)]
            if scope in ("common", "ref_common", "after_checks"):
                tx = tx[tx["mode"] == MAIN]
            for (m, mode), u in tx.groupby(["model", "mode"], sort=True):
                item = dict(
                    base,
                    model=m,
                    mode=mode,
                    grid=u.grid.iloc[0],
                    threshold=u.threshold.iloc[0],
                    rate=u.rate.iloc[0],
                )
                tables["cash"].append(economics(u, item, bs))
        if phase != "expanded":
            continue
        main = trades[trades["mode"] == MAIN]
        for cell in ["clock", "week", "vol"]:
            for value, z in g.groupby(cell, sort=True):
                sub = main[main.close_ns.isin(z.close_ns)]
                for m in models:
                    tables["cells"].append(
                        stability(
                            z, sub, m, dict(horizon=h, cell=cell, value=value), bs
                        )
                    )
        common = (
            main[main.eligible]
            .pivot(index="close_ns", columns="model", values="pnl_cross")
            .reindex(columns=models)
            .dropna()
        )
        for m1, m0 in [
            ("D_walk", "D_scaled"),
            ("D_scaled", "D"),
            ("D", "C"),
            ("C", "B"),
            ("EWMA", "C"),
        ]:
            result = dict(model=m1, reference=m0, horizon=h, n=len(common))
            bs.mean(result, "net_difference", common[m1] - common[m0])
            tables["cash_contrasts"].append(result)
        for m in models:
            eligible = main[(main.model == m) & main.eligible].sort_values("close_ns")
            vals = eligible.pnl_cross
            if len(vals):
                byday = eligible.groupby("day").pnl_cross.sum()
                tops = vals[vals > 0].nlargest(3)
                tables["influence"].append(
                    dict(
                        model=m,
                        horizon=h,
                        n=len(vals),
                        positive_days=int((byday > 0).sum()),
                        days=len(byday),
                        net=vals.sum(),
                        without_best=vals.sum() - tops.head(1).sum(),
                        without_top3=vals.sum() - tops.sum(),
                        leave_day_min=vals.sum() - byday.max(),
                        leave_day_max=vals.sum() - byday.min(),
                        worst_day=byday.min(),
                        best_day=byday.max(),
                    )
                )
            curve = vals.cumsum()
            for day, w in eligible.assign(cumulative=curve).groupby("day"):
                tables["curve_daily"].append(
                    dict(
                        model=m,
                        horizon=h,
                        day=day,
                        eligible=len(w),
                        net=w.pnl_cross.sum(),
                        cumulative=w.cumulative.iloc[-1],
                    )
                )
    bs.finish()
    ds = p[(p.phase == "expanded") & (p.horizon == 30)]
    complete = ds[ds.label.isin(["matched", "settlement_mismatch"])]
    settlement = (complete.label == "matched").mean() if len(complete) else None
    for sc in tables["scores"]:
        if sc["scope"] == "expanded" and sc["horizon"] == 30 and sc["model"] in MODELS:
            ca = next(
                r
                for r in tables["cash"]
                if r["scope"] == "expanded"
                and r["horizon"] == 30
                and r["model"] == sc["model"]
                and r["mode"] == MAIN
            )
            tables["gates"].extend(outcomes(sc, ca, settlement, oracle))
    result = {k: pd.DataFrame(v) for k, v in tables.items()}
    scores_df = result["scores"]
    cash_df = result["cash"]
    keys = ["scope", "period", "horizon", "model"]
    trials = scores_df.merge(cash_df, on=keys, how="left", validate="1:m")
    result["Week3_Experiment_Register"] = trials
    result["Week3_Comparison"] = trials[
        trials.scope.isin(["reference", "expanded"])
    ].assign(
        study=lambda x: x.scope.map(
            {"reference": "Week 2 transfer", "expanded": "Week 3 extension"}
        )
    )
    return result
