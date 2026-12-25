"""Rebuild a study from the private normalized snapshot. No upstream writes."""

import sys, json, hashlib, os
from pathlib import Path
import csv, math, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from pricing import Index, N
from w3_replay import LEADS, MODELS, DAY, replay_day
from w3_stats import summarize


def digest(p):
    with Path(p).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(rel):
    p = Path(rel["path"])
    if not p.is_file() or digest(p) != rel["sha256"]:
        raise ValueError("Snapshot mismatch: " + p.name)
    return p


def utc(t):
    return pd.Timestamp(t, tz="UTC").isoformat()


def clock(day):
    return int(pd.Timestamp(day, tz="UTC").value)


def make_index(days, hz, cutoff):
    parts = []
    for item in days:
        f = (
            pq.ParquetFile(check(item["hz" + str(hz)]))
            .read(use_threads=False)
            .to_pandas()
        )
        if len(f):
            assert all(
                f[k].dtype == np.int64 for k in ("source_ns", "receive_ns", "cents")
            )
            lo = clock(item["day"])
            assert lo <= int(f.source_ns.min()) <= int(f.source_ns.max()) < lo + DAY
            parts.append(f[f.source_ns < cutoff])
    if not parts:
        return None
    return Index(pd.concat(parts, ignore_index=True), hz == 1)


def load_materials(item):
    meta = json.loads(check(item["cohort"]).read_text())
    records = {a["ticker"]: a for a in meta["records"]}
    assert len(records) == len(meta["records"]) == len(item["schedule"])
    for c in item["schedule"]:
        m = records[c["ticker"]]
        assert c["open_ns"] == m["open_ns"] and c["close_ns"] == m["close_ns"]
    ev = check(item["events"]) if item.get("events") else None
    w = (
        pq.ParquetFile(check(item["windows"])).read(use_threads=False).to_pylist()
        if ev
        else []
    )
    return dict(schedule=item["schedule"], records=records, events=ev, windows=w)


def frame(records):
    """Keep potentially missing receive clocks nullable from the very first conversion."""
    keys = dict.fromkeys(k for r in records for k in r)
    out = {}
    for k in keys:
        a = [r.get(k) for r in records]
        if k.endswith(("_ns", "_rx")):
            out[k] = pd.array(a, dtype="Int64")
        else:
            out[k] = a
    return pd.DataFrame(out)


def dump(table, p):
    table.to_csv(p, index=False, float_format="%.15g", lineterminator="\n")


def check_cfg(c):
    if (
        not c["first_new_close_exclusive"]
        < c["cap_ns"]
        <= min(1797552000000000000, c["reserve_ns"], c["week4"])
    ):
        raise ValueError("The Week 3 ceiling cannot roll forward automatically")
    if sorted(c["horizons"]) != list(LEADS):
        raise ValueError("Four fixed leads required")
    if not (0 <= float(c["rate"]) <= 1 and 0 <= float(c["threshold"]) <= 1):
        raise ValueError("Invalid economics")


def replay(snapshot, out):
    job = json.loads(Path(snapshot).read_text())
    cfg = job["config"]
    check_cfg(cfg)
    out = Path(out)
    out.mkdir(exist_ok=True, parents=True)
    if (out / "predictions.csv").exists():
        raise FileExistsError("Use a fresh output directory")
    days = sorted(job["days"], key=lambda a: a["day"])
    if not days or any(clock(a["day"]) >= cfg["cap_ns"] for a in days):
        raise ValueError("Protected inputs")
    ts = time.monotonic()
    slow = make_index(days, 1, cfg["cap_ns"])
    fast = make_index(days, 5, cfg["cap_ns"])
    history = []
    predicted = []
    orders = []
    fitted = []
    for i, item in enumerate(days, 1):
        inputs = load_materials(item)
        preds, trades, walk = replay_day(item["day"], inputs, cfg, slow, fast, history)
        predicted += preds
        orders += trades
        fitted += walk
        print(
            "Replay",
            i,
            len(days),
            item["day"],
            round(time.monotonic() - ts, 2),
            "s",
            flush=True,
        )
    if not predicted:
        raise ValueError("No non-protected schedules")
    p = frame(predicted)
    f = frame(orders)
    del orders, predicted, slow, fast
    assert p.close_ns.max() <= cfg["cap_ns"] and f.close_ns.max() <= cfg["cap_ns"]
    for k in ["strike_ns", "index_rx", "fast_rx"]:
        if k in p:
            assert (p[k].isna() | (p[k] < p.decision_ns)).all()
    dump(p, out / "predictions.csv")
    dump(f, out / "fills.csv")
    train = frame(fitted)
    if len(train):
        assert (train.last_close_ns <= train.train_asof - 900 * N).all() and (
            train.last_release_ns < train.train_asof
        ).all()
    dump(train, out / "fits.csv")
    print("Paired inference", flush=True)
    tables = summarize(p, f, cfg["oracle_lower"])
    for name, df in tables.items():
        dump(df, out / (name + ".csv"))
    return tables


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(
            "Usage: python src/w3_run.py SNAPSHOT.json NEW_PRIVATE_DIRECTORY"
        )
    os.umask(0o077)
    replay(*sys.argv[1:])
