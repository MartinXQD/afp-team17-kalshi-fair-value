"""Align official schedules, live metadata, recorded prices, and before/after quotes."""

import json, io, zipfile
from pathlib import Path
import pandas as pd
import pyarrow.parquet as pq
from snapshot import N, START, END, TRANSFER, H, CUT
from pricing import Index, cents, mid, quality


def table(out, name, rows):
    x = pd.DataFrame(rows)
    x.to_csv(out / (name + ".csv"), index=False, float_format="%.12g")
    return x


def build(week, archive, out):
    agg = out / "aggregate"
    agg.mkdir(exist_ok=True)
    pp = out / "pilot/results"
    ref = json.loads((week / "official_markets.json").read_text())
    assert (
        ref["series"]["fee_type"] == "quadratic"
        and ref["series"]["fee_multiplier"] == 1
        and ref["fee_changes"] == {"series_fee_change_arr": []}
    )
    slow = pd.read_parquet(
        week / "live_brti.parquet",
        filters=[("hz", "=", 1)],
        columns=["source_ns", "receive_ns", "cents", "record_state"],
    ).sort_values("source_ns")
    fast = pd.read_parquet(
        week / "live_brti.parquet",
        filters=[("hz", "=", 5), ("source_ns", "<", END)],
        columns=["source_ns", "receive_ns", "cents", "record_state"],
    ).sort_values("source_ns")
    assert set(slow.record_state) == set(fast.record_state) == {"observed"}
    allslow = Index(slow, False)
    dev = slow[slow.source_ns < END]
    s = Index(dev)
    f = Index(fast, False)
    days = []
    for date in sorted(pd.to_datetime(dev.source_ns, utc=True).dt.date.unique()):
        day = pd.Timestamp(date, tz="UTC").value
        a = {"day": str(date)}
        for hz, g in [(1, dev), (5, fast)]:
            u = g[g.source_ns.between(day, day + 86400 * N - 1)]
            a.update(
                {
                    f"hz{hz}": len(u),
                    f"late{hz}": int((u.receive_ns - u.source_ns > 2 * N).sum()),
                    f"regress{hz}": int((u.receive_ns.diff() < 0).sum()),
                    f"duplicate{hz}": int(u.source_ns.duplicated().sum()),
                }
            )
        days.append(a)
    table(agg, "development_grids", days)
    original = pd.read_csv(
        week / "settlement_verification.csv", usecols=["ticker", "replication_status"]
    )
    split = (
        pd.read_parquet(week / "research_panel.parquet", columns=["ticker", "split"])
        .drop_duplicates()
        .set_index("ticker")
        .split.to_dict()
    )
    marks = pd.read_parquet(
        out / "markets.parquet",
        filters=[("feed", "=", "KXBTC15M"), ("event_type", "=", "metadata_updated")],
    ).dropna(subset=["strike_e8"])
    assert marks.instrument.is_unique
    metadata = marks.set_index("instrument").to_dict("index")
    allrows = []
    for o in ref["markets"]:
        if o["ticker"] not in set(original.ticker):
            continue
        op, t, pub = [
            pd.Timestamp(o[k]).value
            for k in ["open_time", "close_time", "settlement_ts"]
        ]
        assert o["strike_type"] == "greater_or_equal" and o["status"] == "finalized"
        n, rep, last = allslow.window(t)
        k = cents(o["floor_strike"])
        v = cents(o["expiration_value"])
        y = o["result"] == "yes"
        _, opening, opening_rx = allslow.window(op)
        meta = metadata.get(o["ticker"])
        if meta:
            assert meta["strike_e8"] == k * 1000000
        match = rep == v and (rep >= k) == y if n == 60 else False
        a = dict(
            day=str(pd.Timestamp(op, tz="UTC").date()),
            ticker=o["ticker"],
            open_ns=op,
            close_ns=t,
            settled_ns=pub,
            published_utc=str(pd.Timestamp(pub, tz="UTC")),
            close_utc=str(pd.Timestamp(t, tz="UTC")),
            n_1hz=n,
            complete=n == 60,
            matched=match,
            opening_match=opening == k,
            opening_rx=opening_rx,
            scheduled_strike=k / 100,
            strike_ns=meta["receive_ns"] if meta else None,
            settlement=v / 100,
            replica=rep / 100 if rep else None,
            result_yes=int(y),
            last_rx=last,
            week1=split.get(o["ticker"], "outside"),
            tie=v == k,
            exact_half=bool(
                n == 60
                and allslow.v[
                    allslow.t.searchsorted(t - 60 * N) : allslow.t.searchsorted(t)
                ].sum()
                % 60
                == 30
            ),
        )
        allrows.append(a)
    frame = pd.DataFrame(allrows, dtype=object).sort_values("close_ns")
    frame.to_csv(out / "expiry_audit.csv", index=False)
    audit = []
    for label, g in [
        ("W1 archive", frame),
        *frame[frame.close_ns <= END].groupby("day"),
    ]:
        audit.append(
            dict(
                sample=label,
                total=len(g),
                complete=g.complete.sum(),
                matched=g.matched.sum(),
                missing=(g.complete == False).sum(),
                half_cent=g.exact_half.sum(),
                ties=g.tie.sum(),
                opening_matched=(g.opening_match & g.matched).sum(),
                first_utc=g.close_utc.min(),
                last_utc=g.close_utc.max(),
                W1_holdout=(g.week1 == "holdout").sum(),
                W1_train=(g.week1 == "train").sum(),
                W1_embargo=(g.week1 == "embargo").sum(),
            )
        )
    table(agg, "settlement_audit", audit)
    assert frame.matched.sum() == sum(original.replication_status == "matched")
    assert not any(frame.complete & (frame.matched == False))
    scale = pd.read_csv(pp / "scale_scores.csv").set_index("seconds").scale
    pilot = pd.read_csv(pp / "predictions.csv")
    fit = pilot.query("split=='first47'")
    held = pilot.query("split=='last48'")
    assert (
        fit.settled_ns.max() < held.decision_ns.min()
        and held.open_ns.min() - fit.close_ns.max() >= 900 * N
    )
    carry_start = held.open_ns.min()
    events = {
        (a["instrument"], a["anchor"]): a
        for a in pq.read_table(out / "candidates.parquet").to_pylist()
    }
    prints = {
        (a["instrument"], a["anchor"]): a["prints"]
        for a in pq.read_table(out / "prints.parquet").to_pylist()
    }
    rows = []
    for o in frame[(frame.close_ns <= END) & (frame.close_ns > START)].itertuples():
        assert o.close_ns % 900000000000 == 0 and o.settled_ns < CUT
        for h in H:
            d = o.close_ns - h * N
            if d < o.open_ns:
                continue
            b = events.get((o.ticker, d), {})
            pre = b.get("pre")
            status = quality(pre, d)
            row = dict(
                day=o.day,
                ticker=o.ticker,
                open_ns=o.open_ns,
                close_ns=o.close_ns,
                decision_ns=d,
                seconds=h,
                settled_ns=o.settled_ns,
                week1=o.week1,
                settlement=o.settlement,
                y=o.result_yes,
                strike=o.scheduled_strike,
                status=status,
                market=mid(pre, d),
                market_plus=mid(b.get("plus"), d + N),
                pre_ns=pre["t"] if pre else None,
                print_count=prints.get((o.ticker, d), 0),
                strike_ns=o.strike_ns,
            )
            if not o.matched:
                row.update(reason="incomplete_label")
            elif not o.strike_ns or o.strike_ns >= d:
                row.update(reason="missing_live_strike")
            else:
                z = s.forecast(
                    d,
                    o.close_ns,
                    o.scheduled_strike,
                    f,
                    scale.loc[h] if o.open_ns >= carry_start else None,
                )
                row.update(z)
                later = s.forecast(
                    d + N,
                    o.close_ns,
                    o.scheduled_strike,
                    f,
                    scale.loc[h] if o.open_ns >= carry_start else None,
                )
                for name in ("A", "B", "C", "D", "D_scaled", "EWMA"):
                    row[name + "_next"] = later.get(name)
                row["C_lag"] = s.forecast(
                    d, o.close_ns, o.scheduled_strike, None, lag=N
                ).get("C")
                if not o.opening_match or o.opening_rx >= d:
                    row["EWMA"] = None
            rows.append(row)
    panel = pd.DataFrame(rows)
    for k in ("index_rx", "pre_ns", "fast_rx", "fast_ns", "last_ns", "strike_ns"):
        panel[k] = pd.array([x.get(k) for x in rows], dtype="Int64")
    assert not panel.duplicated(["close_ns", "seconds"]).any()
    aligned = panel.merge(
        pilot, on=["ticker", "seconds"], suffixes=("", "_pilot"), validate="1:1"
    )
    assert len(aligned) == len(pilot)
    check = []
    for a, b in [
        ("A", "terminal"),
        ("B", "future_only"),
        ("C", "averaging"),
        ("D", "fast"),
        ("market", "market_pilot"),
        ("C_lag", "lagged"),
        ("C_5s", "averaging_5s"),
        ("t5", "heavy"),
    ]:
        diff = (aligned[a] - aligned[b]).abs()
        check.append(
            dict(
                input="Dec 6 original",
                field=a,
                n=diff.count(),
                missing_disagreement=(aligned[a].isna() != aligned[b].isna()).sum(),
                max_abs_error=diff.max(),
            )
        )
    light = archive / "Team17-Light"
    lr = []
    for path in sorted((light / "reports").glob("2026-*_core.json")):
        a = json.loads(path.read_text())
        b = path.with_name(path.name.replace("core", "book"))
        b = json.loads(b.read_text()) if b.exists() else {}
        info = dict(
            day=a["day"],
            status=a["status"],
            core_revision=a.get("revision"),
            book_revision=(
                b.get("revision") or int(b["zip_file"].split("_v")[-1].split(".")[0])
            )
            if b
            else None,
            scheduled=a["calendar"]["expected"],
            strike_ready=a["strike_before_T300"],
            official=a["official_labels"],
            matched=a["settlement_states"].get("matched", 0),
            fresh_T30=b.get("quotes", {})
            .get("by_horizon", {})
            .get("30", {})
            .get("fresh"),
            maintenance=len(a["calendar"]["maintenance_excluded_starts"]),
        )
        for hz in (1, 5):
            for name in [
                "accepted",
                "duplicate",
                "conflicts",
                "receive_regressions",
                "sequence_discontinuities",
                "unusual_delay_gt_2s",
            ]:
                info[f"{name}_{hz}"] = a[f"index_{hz}hz"][name]
        lr.append(info)
        if a["day"] != str(pd.Timestamp(TRANSFER, tz="UTC").date()):
            continue
        with zipfile.ZipFile(light / "exports" / b["zip_file"]) as z:
            snap = pd.read_parquet(
                io.BytesIO(
                    z.read(
                        next(
                            k for k in z.namelist() if k.endswith("data/panel.parquet")
                        )
                    )
                )
            )
        chk = panel.merge(
            snap, on=["ticker", "seconds"], suffixes=("", "_light"), validate="1:1"
        )
        assert len(chk) == len(snap)
        for col, compare in [
            ("market", "market_mid"),
            ("strike", "strike_light"),
            ("settlement", "settlement_light"),
            ("fast_rx", "fast_receive_ns"),
            ("strike_ns", "strike_ns_light"),
        ]:
            diff = (chk[col] - chk[compare]).abs()
            check.append(
                dict(
                    input="Dec 7 Light",
                    field=col,
                    n=diff.count(),
                    missing_disagreement=(chk[col].isna() != chk[compare].isna()).sum(),
                    max_abs_error=diff.max(),
                )
            )
    table(agg, "light_coverage", lr)
    table(agg, "reproduction_checks", check)

    def add_extra(file, names):
        v = pd.read_csv(pp / file)
        return v[["ticker", "seconds", *names]]

    panel = panel.merge(
        add_extra("rolling_predictions.csv", ["calibrated", "hybrid"]),
        how="left",
        validate="1:1",
    ).merge(
        add_extra("transfer_predictions.csv", ["coinbase_model"]),
        how="left",
        validate="1:1",
    )
    panel.to_parquet(out / "predictions.parquet", index=False)
    print(pd.DataFrame(audit).to_string(index=False))
    print(pd.DataFrame(check).to_string(index=False))
    return panel


if __name__ == "__main__":
    import sys

    build(*map(Path, sys.argv[1:]))
