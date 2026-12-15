"""Offline synthetic smoke test and gated reconstruction on licensed inputs."""

from pathlib import Path
import sys, hashlib
import pandas as pd
import numpy as np
from pricing import N, Index, execute
from score import cash_summary, calc
from build import build
from events import reduce_events
from snapshot import audit_inputs, project_book
from pilot import replay
from checks import more, benchmark, week1


def sample(t, bid, ask, depth=1):
    return dict(
        t=t,
        b=round(bid * 1e8),
        a=round(ask * 1e8),
        bs=round(depth * 1e8),
        az=round(depth * 1e8),
        s="two_sided",
        seq="numbered",
        snap=0,
        ok=True,
        c="demo",
        sha="synthetic",
        ln=1,
    )


def demo():
    entries = []
    for e in pd.read_csv(
        Path(__file__).resolve().parents[1] / "data/synthetic.csv"
    ).itertuples():
        book = dict(
            pre=sample(N - 1, e.bid, e.ask),
            eligible=sample(N + 1, e.first_bid, e.first_ask, e.depth),
        )
        entries.append(dict(print_count=0, **execute(book, e.p_yes, e.yes, N, 31 * N)))
    summary = cash_summary(pd.DataFrame(entries))
    clock = np.arange(421, dtype="int64") * N
    ix = Index(
        pd.DataFrame(
            dict(
                source_ns=clock,
                receive_ns=clock + 1,
                cents=100000 + np.arange(len(clock)) % 9,
            )
        )
    )
    result = ix.forecast(390 * N, 420 * N, 1000.04, ix, 0.8)
    print(
        "SYNTHETIC ONLY",
        round(result["D"], 6),
        summary["fills"],
        summary["cross_total"],
    )
    return summary


def real(project, archive, out):
    project, archive, out = [p.expanduser().resolve() for p in [project, archive, out]]
    if out.is_relative_to(archive) or out.is_relative_to(
        Path(__file__).resolve().parents[1]
    ):
        raise ValueError(
            "Choose an isolated private output folder outside Git and the archive"
        )
    if out.exists() and any(out.iterdir()) and not (out / "inputs.csv").is_file():
        raise ValueError("Use an empty directory or an existing audit snapshot")
    week = project / "week1_research/results"
    frame = audit_inputs(project, archive, out)
    pin = hashlib.sha256("".join(sorted(frame.sha256)).encode()).hexdigest()
    if pin != "f3d4f3f0c30abee6a5e88e03cd3e54cf67fbfede7ff24b6ec6f5db463d852077":
        raise ValueError(
            "Input set changed. Review the snapshot and re-lock before scoring."
        )
    replay(project, out)
    project_book(frame, out)
    reduce_events(out, week)
    build(week, archive, out)
    calc(out)
    benchmark(out)
    week1(week, out)
    more(out)
    print("PASS", out / "aggregate")


if __name__ == "__main__":
    if sys.argv[1:] == ["demo"]:
        demo()
    elif len(sys.argv) == 5 and sys.argv[1] == "real":
        real(*map(Path, sys.argv[2:]))
    else:
        raise SystemExit("Use demo or real PROJECT ARCHIVE PRIVATE_OUTPUT")
