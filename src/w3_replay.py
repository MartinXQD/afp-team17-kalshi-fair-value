"""Week 3. Causal forecasts and event-time execution on normalized private inputs.

The caller supplies observed BRTI ticks, verified contract records, live strike
observations and the window index plus its event Parquet. No network access.
"""

from decimal import Decimal, ROUND_CEILING
from datetime import datetime, timezone
from pathlib import Path
from collections import defaultdict
from functools import partial
import json
import duckdb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy.special import ndtr
from pricing import Index, execute, mid, quality, fee, cents, N

FIXED = ("A", "B", "C", "D", "D_scaled", "EWMA")
MODELS = (*FIXED, "D_walk")
DISTS = {
    "C": ("muC", "sdC"),
    "D": ("muD", "sdD"),
    "D_scaled": ("muD", "sdScale"),
    "EWMA": ("muC", "sdEWMA"),
    "D_walk": ("muD", "sdWalk"),
}
LEADS = (30, 60, 120, 300)
MAIN = "eligible"
KEY = ("ticker", "open_ns", "close_ns", "decision_ns", "horizon")
COSTS = ("mid", "realistic", "cross", "double")
DAY = 86400 * N


def askey(q):
    return tuple(q[k] for k in KEY)


def books(path, delay_ms=250):
    """Latest raw state first. Never filter invalid states out of the as-of join."""
    if not path:
        return {}
    if type(delay_ms) != int or not 0 <= delay_ms < 2000:
        raise ValueError("invalid latency")
    sql = """with events as (
       select *, receive_ns-decision_ns as offset_ns, row(receive_ns,archive_sha256,line_number) as ord,
       coalesce(quote_status='two_sided' and best_bid_e8>0 and best_ask_e8<100000000
       and best_bid_e8<best_ask_e8 and bid_size_e8>0 and ask_size_e8>0
       and sequence_status='numbered' and snapshot_receive_ns>0 and snapshot_receive_ns<=receive_ns
       and connection_id is not null and coalesce(exchange_ns<=receive_ns,true), false) as good
       from read_parquet(?,hive_partitioning=false)
       where receive_ns<=decision_ns+2000000000 and receive_ns<close_ns),
       packed as (select *,struct_pack(t:=receive_ns,e:=exchange_ns,b:=best_bid_e8,a:=best_ask_e8,
       bs:=bid_size_e8,az:=ask_size_e8,s:=quote_status,seq:=sequence_status,c:=connection_id,
       snap:=snapshot_receive_ns,sha:=archive_sha256,ln:=line_number,ok:=good,sid:=sid) as obs from events)
       select ticker,open_ns,close_ns,decision_ns,horizon,
       arg_max(obs,ord) filter(offset_ns<0) as pre,
       arg_max(obs,ord) filter(offset_ns<1000000000 and offset_ns>=-1000000000) as plus,
       arg_min(obs,ord) filter(offset_ns>0) as literal,
       arg_min(obs,ord) filter(offset_ns>0 and good) as eligible,
       arg_min(obs,ord) filter(offset_ns>? and good) as delayed,
       arg_min(obs,ord) filter(offset_ns>0 and good and ask_size_e8>=100000000) as buy_yes,
       arg_min(obs,ord) filter(offset_ns>0 and good and bid_size_e8>=100000000) as buy_no
       from packed group by 1,2,3,4,5 order by close_ns,horizon"""
    with duckdb.connect(config={"threads": 1, "memory_limit": "520MB"}) as db:
        q = (
            db.execute(sql, [str(path), delay_ms * 1000000])
            .to_arrow_table()
            .to_pylist()
        )
    return {askey(v): v for v in q}


def walk_fit(history, day_start, lead, min_n=47):
    use = [
        v
        for v in history
        if v["horizon"] == lead
        and v["close_ns"] <= day_start - 900 * N
        and v["settled_ns"] < day_start
        and v["last_fixing_rx"] < day_start
        and v.get("sdD", 0) > 0
    ]
    errs = [(v["settlement"] - v["muD"]) / v["sdD"] for v in use]
    factor = float(np.sqrt(np.mean(np.square(errs)))) if len(use) >= min_n else None
    return dict(
        train_n=len(use),
        walk_scale=factor,
        last_close_ns=max((v["close_ns"] for v in use), default=None),
        last_release_ns=max((v["settled_ns"] for v in use), default=None),
        last_receipt_ns=max((v["last_fixing_rx"] for v in use), default=None),
    )


def predict(t, opened, h, marks, slow, fast, width, walk):
    d = t - h * N
    seen = [a for a in marks if a[0] < d]
    if not seen:
        return dict(reason="missing_live_strike")
    rx, k, source, line = sorted(seen)[-1]
    if k <= 0 or k % 1000000:
        return dict(reason="strike_units")
    if slow is None:
        return dict(reason="no_benchmark")
    value = slow.forecast(d, t, k / 10**8, fast, width)
    value.update(strike=k / 10**8, strike_ns=rx, strike_sha=source, strike_line=line)
    if value["reason"] != "usable":
        return value
    if value["index_rx"] >= d or value.get("fast_rx", 0) >= d:
        raise ValueError("post-decision input")
    _, opening, when = slow.window(opened)
    if opening != k // 1000000 or when is None or when >= d:
        value.pop("EWMA", None)
    if walk and "D" in value:
        value["sdWalk"] = value["sdD"] * walk
        value["D_walk"] = ndtr((value["muD"] - value["strike"]) / value["sdWalk"])
    wanted = {
        "reason",
        "strike",
        "strike_ns",
        "strike_sha",
        "strike_line",
        "index_rx",
        "fast_rx",
        "last_ns",
        "fast_ns",
        "sigma",
        "locked",
        "spot",
        "known_sum",
        "muD",
        "sdD",
        "muC",
        "sdC",
        "sdScale",
        "sdWalk",
        "sdEWMA",
        *MODELS,
    }
    return {
        k: v.item() if isinstance(v, np.generic) else v
        for k, v in value.items()
        if k in wanted
    }


def scenario_names(lead, threshold):
    rules = [
        ("eligible", "0.0001", threshold),
        ("literal", "0.0001", threshold),
        ("depth", "0.0001", threshold),
        ("delay", "0.0001", threshold),
        ("cent", "0.01", threshold),
    ]
    if lead == 30:
        rules.extend(
            [("low_edge", "0.0001", "0.005"), ("high_edge", "0.0001", "0.015")]
        )
    return rules


def trade(book, p, y, d, t, mode, grid, threshold, delay_ms, rate, custom=None):
    k = mode if mode in ("literal", "depth") else "eligible"
    b = dict(book, eligible=book["delayed"]) if mode == "delay" else book
    if Decimal(rate) == Decimal("0.07") and Decimal(threshold) == Decimal(".01"):
        tx = execute(b, p, y, d, t, k, grid)
    else:
        if custom is None:
            raise ValueError("custom fee or threshold adapter is required")
        tx = custom(b, p, y, d, t, k, grid, Decimal(rate), Decimal(threshold))
    tx.update(
        mode=mode,
        threshold=threshold,
        grid=grid,
        rate=rate,
        delay_ms=delay_ms if mode == "delay" else 0,
        signal_sha=book["pre"]["sha"],
        signal_line=book["pre"]["ln"],
    )
    if tx["filled"]:
        if (
            not d + tx["delay_ms"] * 10**6 < tx["quote_ns"] <= d + 2 * N
            or tx["quote_ns"] >= t
            or tx["quantity"] != 1
            or tx["depth"] < 1
        ):
            raise ValueError("fill clock or depth")
    for line in COSTS[:3]:
        tx["gross_" + line] = (
            round(tx["payout"] - tx["price_" + line], 12) if tx["filled"] else 0.0
        )
        if not tx["filled"]:
            tx["fee_" + line] = 0.0
        if abs(tx["gross_" + line] - tx["fee_" + line] - tx["pnl_" + line]) > 1e-10:
            raise ValueError("debit")
    slip = round(tx["price_cross"] - tx["price_mid"], 12) if tx["filled"] else 0.0
    tx.update(
        extra_slippage=slip,
        gross_double=round(tx["gross_cross"] - slip, 12),
        fee_double=tx["fee_cross"],
        pnl_double=round(tx["pnl_cross"] - slip, 12),
    )
    return tx


def fee_at(p, grid, rate):
    if Decimal(rate) == Decimal(".07"):
        return fee(p, grid)
    raw = (Decimal(rate) * p * (1 - p)).quantize(
        Decimal(".000001"), rounding=ROUND_CEILING
    )
    return (p + raw).quantize(Decimal(grid), rounding=ROUND_CEILING) - p


def change_one(book, p, y, d, t, k, grid, rate, limit):
    """Use the original fill selector after a separate threshold comparison.

    The original routine hardcodes the 1-cent decision. Sensitivity rows
    keep that routine's event fields and implement a variable fee and limit.
    """
    pre = book["pre"]
    if quality(pre, d) != "valid":
        raise ValueError("signal")
    ask, no = Decimal(pre["a"]) / 10**8, 1 - Decimal(pre["b"]) / 10**8
    v = Decimal(str(p))
    yes_edge = v - ask - fee_at(ask, grid, rate)
    no_edge = 1 - v - no - fee_at(no, grid, rate)
    yes = yes_edge >= no_edge
    edge = max(yes_edge, no_edge)
    r = dict(
        pre_ns=pre["t"],
        pre_bid=pre["b"] / 1e8,
        pre_ask=pre["a"] / 1e8,
        p_yes=p,
        signal_ns=d,
        edge=float(edge),
        signal=edge >= limit,
        side="YES" if yes else "NO",
        payout=int(y == int(yes)),
        quantity=0,
        filled=False,
        reason="no_signal",
        pnl_mid=0.0,
        pnl_realistic=0.0,
        pnl_cross=0.0,
    )
    if not r["signal"]:
        return r
    q = book.get(("buy_yes" if yes else "buy_no") if k == "depth" else k)
    if not q:
        return dict(r, reason="no_update_within_limit")
    r["candidate_ns"] = q["t"]
    if not d < q["t"] <= d + 2 * N or q["t"] >= t:
        return dict(r, reason="time")
    if not q["ok"]:
        return dict(r, reason="invalid_first")
    if (
        q["c"] != pre["c"]
        or q.get("sid") != pre.get("sid")
        or (book.get("break_ns") and q["t"] >= book["break_ns"])
    ):
        return dict(r, reason="break")
    depth = q["az" if yes else "bs"] / 10**8
    if depth < 1:
        return dict(r, reason="depth")
    r.update(
        quote_ns=q["t"],
        quote_source=q["sha"],
        quote_line=q["ln"],
        quantity=1,
        depth=depth,
        filled=True,
        reason="filled",
    )
    center = Decimal(q["a"] + q["b"]) / (2 * 10**8)
    if not yes:
        center = 1 - center
    half = Decimal(q["a"] - q["b"]) / (2 * 10**8)
    for line, w in zip(COSTS, (0, Decimal(".75"), 1)):
        price = center + w * half
        debit = fee_at(price, grid, rate)
        r.update(
            {
                f"price_{line}": float(price),
                f"fee_{line}": float(debit),
                f"pnl_{line}": float(r["payout"] - price - debit),
            }
        )
    return r


def quote_match(win, book, d):
    if not win:
        return None, None, "missing_execution", False
    if win["market"] is None:
        return None, None, win["status"], False
    if not book or not book["pre"]:
        return None, None, "missing_events", False
    book["break_ns"] = win["break_ns"]
    pre = book["pre"]
    market = mid(pre, d)
    if not np.isfinite(market) or abs(market - win["market"]) > 1e-12:
        raise ValueError("signal as-of mismatch")
    usable = bool(win["replayable"])
    later = mid(book["plus"], d + N) if usable else np.nan
    return (
        float(market),
        float(later) if np.isfinite(later) else None,
        ("valid" if usable else win["window_status"]),
        usable,
    )


def replay_day(day, materials, cfg, slow, fast, history):
    start = int(pd.Timestamp(day, tz="UTC").value)
    cap = cfg["cap_ns"]
    first = cfg["first_new_close_exclusive"]
    phase = "reference" if start == cfg["dec7_anchor_ns"] else "expanded"
    if start >= cap or cap > cfg["week4"]:
        raise ValueError("protected day")
    # Pre-pilot observations supply causal tick warmup only, never fit residuals.
    if start < cfg["dec7_anchor_ns"] - DAY:
        return [], [], []
    schedule = materials["schedule"]
    calibration = start < cfg["dec7_anchor_ns"]
    fits = {}
    for h in LEADS:
        fits[h] = dict(
            day=day,
            horizon=h,
            train_asof=start,
            **walk_fit(history, start, h, cfg["walk_min"]),
        )
    ev = books(materials.get("events"), cfg["delay_ms"]) if not calibration else {}
    wins = {askey(w): w for w in materials["windows"]} if not calibration else {}
    records = materials["records"]
    proposals = []
    ledger = []
    past = []
    for c in schedule:
        t = c["close_ns"]
        if t > cap:
            continue
        meta = records[c["ticker"]]
        for h in LEADS:
            d = t - h * N
            row = dict(
                day=day,
                phase=phase,
                ticker=c["ticker"],
                open_ns=c["open_ns"],
                close_ns=t,
                decision_ns=d,
                horizon=h,
            )
            k = askey(row)
            valid = (
                meta["status"] == "matched" and t <= c["settled_ns"] < cfg["reserve_ns"]
            )
            fc = predict(
                t,
                c["open_ns"],
                h,
                meta["strikes"],
                slow,
                fast,
                cfg["scale"][str(h)] if not calibration else None,
                fits[h]["walk_scale"]
                if phase == "expanded" and not calibration
                else None,
            )
            if (
                fc.get("strike")
                and c.get("floor_strike")
                and Decimal(str(fc["strike"])) != Decimal(str(c["floor_strike"]))
            ):
                fc = dict(reason="live_strike_conflict")
            if not valid:
                fc = dict(
                    reason=meta["status"]
                    if meta["status"] != "matched"
                    else "publication_guard"
                )
            if valid and "D" in fc:
                past.append(
                    dict(
                        horizon=h,
                        close_ns=t,
                        settled_ns=c["settled_ns"],
                        last_fixing_rx=meta["last_fixing_rx"],
                        settlement=float(c["expiration_value"]),
                        muD=fc["muD"],
                        sdD=fc["sdD"],
                    )
                )
            # Previously studied expiries may inform later training, not test scores.
            if calibration or (phase == "expanded" and t <= first):
                continue
            win = wins.get(k)
            b = ev.get(k)
            market, plus, why, ok = quote_match(win, b, d)
            y = int(c["result"] == "yes") if valid else None
            proposals.append(
                dict(
                    row,
                    **fc,
                    market=market,
                    market_plus=plus,
                    book_status=why,
                    replayable=ok,
                    label=meta["status"],
                    settled_ns=c["settled_ns"],
                    y=y,
                    settlement=float(c["expiration_value"]) if valid else None,
                )
            )
            for m in MODELS:
                if phase == "reference" and m == "D_walk":
                    continue
                if fc.get(m) is None:
                    problem = (
                        fc["reason"]
                        if fc["reason"] != "usable"
                        else ("opening_check" if m == "EWMA" else "missing_fast_or_fit")
                    )
                elif not ok:
                    problem = why
                else:
                    problem = None
                for mode, grid, edge in scenario_names(h, cfg["threshold"]):
                    a = dict(
                        row,
                        model=m,
                        eligible=problem is None,
                        reason=problem,
                        mode=mode,
                        grid=grid,
                        threshold=edge,
                        rate=cfg["rate"],
                    )
                    if problem is None:
                        a.update(
                            trade(
                                b,
                                fc[m],
                                y,
                                d,
                                t,
                                mode,
                                grid,
                                edge,
                                cfg["delay_ms"],
                                cfg["rate"],
                                change_one,
                            )
                        )
                    ledger.append(a)
    history.extend(past)
    return (
        proposals,
        ledger,
        list(fits.values()) if phase == "expanded" and not calibration else [],
    )
