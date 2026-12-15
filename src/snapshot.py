"""Inventory sealed local inputs and cache only the book windows needed for replay."""

import sqlite3, hashlib, json, gzip
from pathlib import Path
import duckdb
import pandas as pd

N = 10**9
H = tuple(range(300, 0, -15))
END = pd.Timestamp("2026-12-08T00:00:00Z").value
CUT = pd.Timestamp("2026-12-08T00:17:13.727676210Z").value
START = pd.Timestamp("2026-12-05T06:42:23Z").value
PILOT = pd.Timestamp("2026-12-06T00:00:00Z").value
TRANSFER = pd.Timestamp("2026-12-07T00:00:00Z").value
GROUP = "AFP_Team17_Group_Update.zip"


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def audit_inputs(project, archive, out):
    out.mkdir(exist_ok=True, parents=True)
    ww = project / "week1_research"
    dd = archive / "processed"
    conn = sqlite3.connect(
        (dd / "Pipeline_State/manifest.sqlite3").resolve().as_uri() + "?immutable=1",
        uri=True,
    )
    entries = conn.execute(
        "select kind,path,lo,hi,rows from parts where active=1 and source='kalshi' and kind in ('markets','book_state') and lo<? order by kind,lo,path",
        (END,),
    ).fetchall()
    conn.close()
    paths = [(k, dd / "Cleaned_Data" / p, a, b, n) for k, p, a, b, n in entries]
    light = archive / "Team17-Light"
    files = [
        project / GROUP,
        ww / "PROTOCOL.md",
        ww / "model.py",
        ww / "evaluate.py",
        project / "kalshi_syllabus 2.pdf",
        project / "WEEK1_RESEARCH_DIRECTION_EN.md",
        project / "WEEK1_RESEARCH_FEASIBILITY_CN.md",
        project / "Process AFP Team17 Light.command",
    ]
    files += list((project / "team17_light").glob("*.py")) + [
        project / "team17_light/config.json"
    ]
    files += [
        ww / "results" / k
        for k in [
            "official_markets.json",
            "model_comparison.csv",
            "pnl_and_foresight.csv",
            "live_brti.parquet",
            "research_panel.parquet",
            "research_trades.parquet",
            "research_quote_events.parquet",
            "fill_log.csv",
            "settlement_verification.csv",
            "market_lifecycle.parquet",
        ]
    ]
    files += list((light / "exports").glob("*.zip")) + list(
        (light / "reports").glob("*.json")
    )
    tails = []
    for feed in ["brti", "kalshi", "coinbase", "binance_us"]:
        fs = sorted((archive / feed).glob("*.jsonl.gz"))

        def clock(f):
            with gzip.open(f) as stream:
                return [json.loads(row)["receive_time_unix_ns"] for row in stream]

        first = min(clock(fs[0]))
        last = max(max(clock(f)) for f in fs[-3:])
        files.extend([fs[0], *fs[-3:]])
        tails.append(
            dict(
                source=feed,
                archives=len(fs),
                first_utc=str(pd.Timestamp(first, tz="UTC")),
                last_utc=str(pd.Timestamp(last, tz="UTC")),
                last_la=str(
                    pd.Timestamp(last, tz="UTC").tz_convert("America/Los_Angeles")
                ),
            )
        )
    pd.DataFrame(tails).to_csv(out / "source_clocks.csv", index=False)
    assert (
        max(pd.Timestamp(t["last_utc"]).value for t in tails) == CUT + 7 * 86400 * N
    ), "Use the frozen source snapshot"
    paths.extend(("reference", p, None, None, None) for p in sorted(files))
    rows = []
    for kind, p, lo, hi, n in paths:
        rows.append([kind, str(p.resolve()), p.stat().st_size, lo, hi, n, digest(p)])
    frame = pd.DataFrame(
        rows,
        columns=["kind", "file", "bytes", "start_ns", "end_ns", "rows", "sha256"],
        dtype=object,
    )
    frame.to_csv(out / "inputs.csv", index=False)
    print("Snapshot", len(frame), digest(out / "inputs.csv"), flush=True)
    return frame


def ready(cache, key):
    receipt = cache.with_suffix(".sha256")
    return (
        cache.exists()
        and receipt.exists()
        and receipt.read_text() == key + " " + digest(cache)
    )


def save_cache(cache, tmp, key):
    tmp.replace(cache)
    cache.with_suffix(".sha256").write_text(key + " " + digest(cache))


def project_book(frame, out):
    c = duckdb.connect(
        config={
            "threads": "2",
            "memory_limit": "1500MB",
            "temp_directory": str(out / "work"),
        }
    )
    m = frame[frame.kind == "markets"]
    c.read_parquet(m.file.tolist(), hive_partitioning=False).filter(
        f"receive_ns<{END}"
    ).project(
        "instrument,feed,receive_ns,event_type,open_ns,close_ns,strike_e8,cap_e8,archive_sha256,line_number,payload"
    ).write_parquet(str(out / "markets.parquet"), compression="zstd")
    q = frame[frame.kind == "book_state"].sort_values("start_ns")
    folder = out / "windows"
    folder.mkdir(exist_ok=True)
    # This prefilter is valid only on verified 15-second close grids.
    assert not c.execute(
        "select count(*) from read_parquet(?) where close_ns is not null and close_ns % 15000000000 != 0",
        [str(out / "markets.parquet")],
    ).fetchone()[0]
    query = f"""WITH book AS (
      SELECT receive_ns,exchange_ns,feed,instrument,connection_id,archive_sha256,line_number,quote_status,
        best_bid_e8,best_ask_e8,bid_size_e8,ask_size_e8,snapshot_receive_ns,sequence_status,
        ((receive_ns+2000000000)//15000000000)*15000000000 as anchor
      FROM source_data WHERE receive_ns<{END} AND feed in ('KXBTC15M','KXBTC','KXBTCD'))
      SELECT * FROM book WHERE receive_ns <= anchor + 3000000000 AND
      ((feed='KXBTC15M' and (anchor%900000000000) between 600000000000 and 885000000000)
      or (feed!='KXBTC15M' and (anchor%3600000000000) in ({",".join(str((3600 - h) * N) for h in H)})))"""
    expected = set()
    for i in range(0, len(q), 60):
        chunk = q.iloc[i : i + 60]
        key = hashlib.sha256((query + "".join(chunk.sha256)).encode()).hexdigest()
        cache = folder / (key + ".parquet")
        expected.add(cache)
        if ready(cache, key):
            continue
        c.read_parquet(chunk.file.tolist(), hive_partitioning=False).create_view(
            "source_data", replace=True
        )
        tmp = cache.with_suffix(".tmp")
        c.sql(query).write_parquet(str(tmp), compression="zstd", row_group_size=50000)
        save_cache(cache, tmp, key)
        print(i, len(q), flush=True)
    assert set(folder.glob("*.parquet")) == expected, "Unexpected shards in output"
    c.close()


if __name__ == "__main__":
    import sys

    a, b, d = map(Path, sys.argv[1:])
    project_book(audit_inputs(a, b, d), d)
