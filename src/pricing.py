"""Clock-based replay of the Team 17 family and the original volatility control."""

from decimal import Decimal, ROUND_CEILING
import numpy as np
import pandas as pd
from scipy.special import ndtr, stdtr

N = 10**9
D = Decimal


def cents(x):
    return int(D(str(x)) * 100)


def settle(values):
    if len(values) != 60 or any(pd.isna(x) for x in values):
        return None
    return (sum(map(int, values)) + 30) // 60


def gaussian(mu, sd, k):
    return ndtr((mu - k) / sd)


def crps(error, sd):
    z = error / sd
    return sd * (
        z * (2 * ndtr(z) - 1)
        + np.sqrt(2 / np.pi) * np.exp(-z * z / 2)
        - 1 / np.sqrt(np.pi)
    )


def loss(p, y, eps=0.001):
    pc = np.clip(p, eps, 1 - eps)
    return -np.log(np.where(y, pc, 1 - pc)), (p - y) ** 2


def fee(price, grid="0.0001"):
    p = D(str(price))
    if not 0 <= p <= 1:
        raise ValueError("Price must be in [0,1]")
    trade = (D(".07") * p * (1 - p)).quantize(D(".000001"), rounding=ROUND_CEILING)
    return (p + trade).quantize(D(grid), rounding=ROUND_CEILING) - p


class Index:
    def __init__(self, df, slow=True):
        self.t, self.r, self.v = [
            df[k].to_numpy(dtype="int64") for k in ["source_ns", "receive_ns", "cents"]
        ]
        assert (np.diff(self.t) > 0).all() and (self.r >= self.t).all()
        self.ordered = np.maximum.accumulate(self.r)
        if not slow:
            return
        self.vol = np.full(len(df), np.nan)
        changes = np.diff(np.log(self.v / 100)) ** 2
        alpha = 1 - 2 ** (-1 / 60)
        boundaries = np.r_[0, np.where(np.diff(self.t) != N)[0] + 1, len(self.t)]
        for a, b in zip(boundaries, boundaries[1:]):
            if b - a <= 300:
                continue
            state = changes[a : a + 300].mean()
            for j in range(a + 300, b):
                if j > a + 300:
                    state = (1 - alpha) * state + alpha * changes[j - 1]
                self.vol[j] = max(1e-6, np.sqrt(state))

    def visible(self, d):
        j = self.t.searchsorted(d) - 1
        while j >= 0 and self.t[j] >= d - 2 * N:
            if self.r[j] < d:
                return j
            j -= 1
        return None

    def window(self, t):
        a, b = self.t.searchsorted([t - 60 * N, t])
        if b - a != 60 or self.t[a] != t - 60 * N or self.t[b - 1] != t - N:
            return b - a, None, None
        return 60, settle(self.v[a:b]), self.r[a:b].max()

    def forecast(self, d, t, k, fast, scale=None, lag=0):
        j = self.visible(d - lag)
        if j is None:
            return dict(reason="stale_index")
        if (
            j < 300
            or self.t[j] - self.t[j - 300] != 300 * N
            or self.ordered[j] >= d - lag
        ):
            return dict(reason="gap_or_warmup")
        origin = self.t[j]
        history = self.v[j - 300 : j + 1] / 100
        sigma = np.sqrt(np.mean(np.diff(history) ** 2))
        s5 = np.sqrt(np.mean(np.diff(history[::5]) ** 2) / 5)
        if sigma <= 0:
            return dict(reason="zero_volatility")
        a = self.t.searchsorted(t - 60 * N)
        fixed = self.v[a : j + 1]
        known = len(fixed)
        if known != max(0, (origin - t + 61 * N) // N):
            return dict(reason="prefix_gap")
        steps = (t - N - origin) // N
        rem = 60 - known
        weights = np.minimum(np.arange(1, steps + 1), rem)
        unit = np.linalg.norm(weights) / 60
        spot = history[-1]
        mean = (fixed.sum() / 100 + rem * spot) / 60
        sd = sigma * unit
        wsd = spot * self.vol[j] * unit
        result = dict(
            reason="usable",
            spot=spot,
            last_ns=origin,
            index_rx=self.r[j],
            locked=known,
            known_sum=fixed.sum() / 100,
            sigma=sigma,
            A=gaussian(spot, sigma * np.sqrt(steps), k),
            B=gaussian(spot, sigma * unit * 60 / rem, k),
            C=gaussian(mean, sd, k),
            muC=mean,
            sdC=sd,
            A_cent=gaussian(spot, sigma * np.sqrt(steps), k - 0.005),
            B_cent=gaussian(spot, sigma * unit * 60 / rem, k - 0.005),
            C_cent=gaussian(mean, sd, k - 0.005),
            C_5s=gaussian(mean, s5 * unit, k) if s5 else np.nan,
            t5=stdtr(5, (mean - k) / sd),
            EWMA=gaussian(mean, wsd, k - 0.005),
            sdEWMA=wsd,
        )
        if fast is None:
            return result
        f = fast.visible(d - lag)
        if f is None or not origin <= fast.t[f] < origin + N:
            return result
        dt = (fast.t[f] - origin) / N
        fmu = mean + rem / 60 * (fast.v[f] / 100 - spot)
        fsd = np.sqrt(sd * sd - dt * (sigma * rem / 60) ** 2)
        result.update(
            fast_rx=fast.r[f],
            fast_ns=fast.t[f],
            muD=fmu,
            sdD=fsd,
            D=gaussian(fmu, fsd, k),
            D_cent=gaussian(fmu, fsd, k - 0.005),
            D_price=gaussian(fmu, sd, k),
            D_clock=gaussian(mean, fsd, k),
        )
        if scale is not None:
            result.update(
                sdScale=fsd * scale,
                D_scaled=gaussian(fmu, fsd * scale, k),
                D_scaled_cent=gaussian(fmu, fsd * scale, k - 0.005),
            )
        return result


def quality(q, d):
    if not q:
        return "missing"
    if q["t"] >= d:
        return "out_of_order"
    if q["seq"] != "numbered" or q["snap"] is None or q["snap"] > q["t"]:
        return "out_of_order"
    if q["s"] == "one_sided":
        return "one_sided"
    if d - q["t"] > 2 * N:
        return "stale"
    if not q["ok"]:
        return "invalid"
    return "valid"


def mid(q, d):
    if quality(q, d) != "valid":
        return np.nan
    return (q["b"] + q["a"]) / 2e8


def execute(book, p, y, d, t, mode="eligible", grid="0.0001"):
    pre = book.get("pre")
    if quality(pre, d) != "valid":
        raise ValueError("Missing signal market")
    ask = D(int(pre["a"])) / D(10**8)
    no = 1 - D(int(pre["b"])) / D(10**8)
    py = D(str(p))
    yes_edge = py - ask - fee(ask, grid)
    no_edge = 1 - py - no - fee(no, grid)
    yes = yes_edge >= no_edge
    edge = max(yes_edge, no_edge)
    signal = edge >= D(".01")
    row = dict(
        mode=mode,
        side="YES" if yes else "NO",
        signal=signal,
        edge=float(edge),
        signal_ns=d,
        pre_ns=pre["t"],
        pre_bid=pre["b"] / 1e8,
        pre_ask=pre["a"] / 1e8,
        quantity=0,
        filled=False,
        reason="no_signal",
        p_yes=p,
        pnl_mid=0.0,
        pnl_realistic=0.0,
        pnl_cross=0.0,
        payout=int(bool(y) == yes),
    )
    if not signal:
        return row
    key = ("buy_yes" if yes else "buy_no") if mode == "depth" else mode
    q = book.get(key)
    if not q:
        return dict(row, reason="no_update_within_limit")
    row.update(candidate_ns=q["t"])
    if (
        not d + (250000000 if mode == "delay250" else 0) < q["t"] <= d + 2 * N
        or q["t"] >= t
    ):
        return dict(row, reason="time")
    if not q["ok"]:
        return dict(row, reason="invalid_first")
    if q["c"] != pre["c"] or (book.get("break_ns") and q["t"] >= book["break_ns"]):
        return dict(row, reason="break")
    depth = q["az" if yes else "bs"] / 1e8
    if depth < 1:
        return dict(row, reason="depth")
    bid, ask = [D(int(q[x])) / D(10**8) for x in ("b", "a")]
    midpoint = (bid + ask) / 2
    if not yes:
        midpoint = 1 - midpoint
    half = (ask - bid) / 2
    row.update(
        quantity=1,
        filled=True,
        depth=depth,
        quote_ns=q["t"],
        quote_source=q["sha"],
        quote_line=q["ln"],
        reason="filled",
    )
    for line, price in [
        ("mid", midpoint),
        ("realistic", midpoint + D(".75") * half),
        ("cross", midpoint + half),
    ]:
        charge = fee(price, grid)
        row.update(
            {
                "price_" + line: float(price),
                "fee_" + line: float(charge),
                "pnl_" + line: float(D(row["payout"]) - price - charge),
            }
        )
    assert row["pnl_cross"] <= row["pnl_realistic"] <= row["pnl_mid"]
    return row
