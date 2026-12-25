"""Week 2 secondary probability diagnostics. No signal or tuning step."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from pricing import loss, N
from w3_run import make_index, check_cfg, dump
from w3_stats import Bootstrap

CONTROLS = {
    "C_lag": "C", "C_5s": "C", "t5": "C", "D_price": "C", "D_clock": "C",
    "A_cent": "A", "B_cent": "B", "C_cent": "C", "D_cent": "D",
    "D_scaled_cent": "D_scaled",
}


def audit(path, directory, target):
    doc = json.loads(Path(path).read_text())
    cfg = doc["config"]
    check_cfg(cfg)
    slow, fast = [make_index(doc["days"], hz, cfg["cap_ns"]) for hz in (1, 5)]
    columns = ["phase", "horizon", "close_ns", "decision_ns", "strike", "market",
               "y", "A", "B", "C", "D", "D_scaled"]
    panel = pd.read_csv(Path(directory) / "predictions.csv", usecols=columns)
    assert panel.close_ns.max() <= cfg["cap_ns"]
    assert not panel.duplicated(["horizon", "close_ns"]).any()
    panel = panel.dropna(subset=["market", "y", "strike"]).sort_values("close_ns")
    rows, bs = [], Bootstrap()
    for (phase, h), g in panel.groupby(["phase", "horizon"]):
        records = []
        for r in g.itertuples():
            t, d, k = r.close_ns, r.decision_ns, r.strike
            assert d == t - h * N
            z = slow.forecast(d, t, k, fast, cfg["scale"][str(h)])
            for name in set(CONTROLS.values()):
                if pd.notna(getattr(r, name)):
                    assert abs(z[name] - getattr(r, name)) < 1e-10
            z["C_lag"] = slow.forecast(d, t, k, None, lag=N).get("C")
            z.update(market=r.market, y=r.y)
            records.append(z)
        frame = pd.DataFrame(records)
        for model, base in CONTROLS.items():
            if model not in frame or base not in frame:
                continue
            v = frame.dropna(subset=[model, base])
            row = dict(scope=phase, horizon=h, model=model, reference=base, n=len(v))
            ll, br = loss(v[model].to_numpy(), v.y.to_numpy())
            for ref, prefix in [(base, "base"), ("market", "market")]:
                x, y = loss(v[ref].to_numpy(), v.y.to_numpy())
                bs.mean(row, "delta_ll_" + prefix, ll - x)
                bs.mean(row, "delta_brier_" + prefix, br - y)
            bs.mean(row, "log_loss", ll)
            bs.mean(row, "brier", br)
            rows.append(row)
    bs.finish()
    if Path(target).exists():
        raise FileExistsError("Provide a new output file")
    dump(pd.DataFrame(rows), Path(target))


if __name__ == "__main__":
    audit(*sys.argv[1:])
