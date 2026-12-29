"""Offline ETF accounting. All indices in arrays of decisions refer to the execution day."""

import json
import math
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import NormalDist

import numpy as np

DIGEST = "e0127ee7859127687e549b4a410b473f9163d734b14ab2b6e7cfcf9162d3d377"
SYMS = [
    "SPY",
    "QQQ",
    "IWM",
    "TLT",
    "GLD",
    "XLE",
    "XLK",
    "XLF",
    "XLV",
    "XLI",
    "SHY",
    "USO",
]
EQ = [SYMS.index(s) for s in ["SPY", "QQQ", "IWM", "XLK", "XLF", "XLV", "XLI", "XLE"]]
MAC = [3, 4, 11]
D = SYMS.index("SHY")
START = 293
WINDOWS = {"Early": slice(0, 1259), "Late": slice(1259, None), "Full": slice(None)}
COSTS = (0, 5, 8, 10, 15, 25, "CS", "AR", "Size")
SPREAD = np.array([1, 1, 2, 2, 2, 4, 4, 4, 4, 4, 1, 4])
BOOKS = ("A", "B0", "BS", "BG", "M0", "MS", "MG", "Band", "SPY", "SHY", "60/40")
PAIRS = (("MS", "M0"), ("BS", "B0"), ("MG", "MS"), ("BG", "BS"))
NBOOT = 5000
SEED = 20261228


@dataclass
class Market:
    dates: list
    o: np.ndarray
    h: np.ndarray
    low: np.ndarray
    c: np.ndarray
    v: np.ndarray

    @property
    def days(self):
        return self.dates[START:]

    @property
    def months(self):
        return np.array(
            [
                i == START or self.dates[i][:7] != self.dates[i - 1][:7]
                for i in range(START, len(self.dates))
            ]
        )

    def years(self):
        y = np.array([s[:4] for s in self.days])
        return {key: y == key for key in sorted(set(y))}


def read_cache(path):
    blob = Path(path).read_bytes()
    if sha256(blob).hexdigest() != DIGEST:
        raise ValueError("Not the audited snapshot. No substitutions.")
    raw = json.loads(blob)
    if (raw["feed"], raw["adjustment"], raw["timeframe"], raw["symbols"]) != (
        "sip",
        "all",
        "1Day",
        SYMS,
    ):
        raise ValueError("Unexpected feed or symbols")
    rows = [raw["bars"][s] for s in SYMS]
    dates = [[r["t"][:10] for r in block] for block in rows]
    d = dates[0]
    if (
        any(x != d for x in dates)
        or d != sorted(set(d))
        or (len(d), d[0], d[START], d[START + 1259], d[-1])
        != (2551, "2016-11-01", "2018-01-02", "2023-01-03", "2026-12-24")
    ):
        raise ValueError("Unexpected dates")
    x = np.array([[[r[k] for r in b] for b in rows] for k in "ohlcv"], float).transpose(
        0, 2, 1
    )
    o, h, low, c, _ = x
    if not (
        np.isfinite(x).all()
        and (x > 0).all()
        and (low <= np.minimum(o, c)).all()
        and (h >= np.maximum(o, c)).all()
    ):
        raise ValueError("Invalid bars")
    return Market(d, *x)


def rsi(c):
    diff = np.diff(c, axis=0)
    up = np.maximum(diff, 0)
    down = np.maximum(-diff, 0)
    g, loss = up[:2].mean(0), down[:2].mean(0)
    vals = np.full(c.shape, np.nan)
    for i in range(2, len(c)):
        if i > 2:
            g, loss = (g + up[i - 1]) / 2, (loss + down[i - 1]) / 2
        vals[i] = np.where(
            loss == 0,
            np.where((g == 0) & (i > 2), 50.0, 100.0),
            100 - 100 / (1 + g / np.where(loss == 0, 1, loss)),
        )
    return vals


def momentum(m, k=3, target=0.15):
    """Use no price from the execution day to choose a target."""
    c = m.c
    r = c[1:] / c[:-1] - 1
    w = np.zeros_like(c[START:])
    for t, monthly in enumerate(m.months):
        i = t + START - 1
        short, long = r[i - 20 : i], r[i - 60 : i]
        if monthly:
            ret = np.mean([c[i] / c[i - h] - 1 for h in (63, 126, 252)], axis=0)
            score = ret - ret[D]
            picks = [s for s in np.argsort(-score, kind="stable") if score[s] > 0][:k]
            base = np.zeros(len(SYMS))
            if picks:
                vol = np.array(
                    [z.std(axis=0, ddof=1) * np.sqrt(252) for z in (short, long)]
                )
                inv = 1 / np.maximum(np.where(vol == 0, 0.15, vol).max(0)[picks], 0.06)
                base[picks] = np.minimum(0.45, len(picks) / k * inv / inv.sum())
        risk = max(
            0.04, *[(z @ base).std(ddof=1) * np.sqrt(252) for z in (short, long)]
        )
        a = base * min(1.0, target / risk)
        if monthly or abs(a.sum() - (1 - w[t - 1, D])) > 0.15:
            a[D] = max(0.0, 1 - a.sum())
            w[t] = a
        else:
            w[t] = w[t - 1]
    return w


def reversal(m, threshold=5):
    """No prices beyond prior close; averages use sequential sums as in v1."""
    c = m.c.tolist()
    score = rsi(m.c)
    held = {}
    closed = 0
    w = np.zeros_like(m.c[START:])
    for t in range(len(w)):
        i = START + t - 1
        for s in list(held):
            held[s] += 1
            if held[s] >= 10 or c[i][s] > sum(row[s] for row in c[i - 4 : i + 1]) / 5:
                del held[s]
                closed += 1
        for s in sorted(EQ, key=lambda j: score[i, j]):
            if len(held) >= 3 or score[i, s] >= threshold:
                break
            if (
                s not in held
                and c[i][s] > sum(row[s] for row in c[i - 199 : i + 1]) / 200
            ):
                held[s] = 0
        w[t, list(held)] = 1 / 3
    return w, closed


def reserve(m, b, rule):
    w = b.copy()
    on = {
        "0": False,
        "S": True,
        "G": m.c[START - 1 : -1, D] > m.c[START - 127 : -127, D],
    }[rule]
    w[:, D] = (1 - b.sum(1)) * on
    return w


def prior_mean(x, n=20):
    """Execution at j. Take x[j-n:j], never x[j]."""
    return np.lib.stride_tricks.sliding_window_view(x, n, axis=0)[START - n : -1].mean(
        -1
    )


def frictions(m):
    """Daily nonnegative CS and AR estimates, indexed by second date of each pair."""
    h, low, c = m.h, m.low, m.c
    prev = c[:-1]
    shift = prev - np.clip(prev, low[1:], h[1:])
    h2, l2 = h[1:] + shift, low[1:] + shift
    beta = np.log(h[:-1] / low[:-1]) ** 2 + np.log(h2 / l2) ** 2
    gamma = np.log(np.maximum(h[:-1], h2) / np.minimum(low[:-1], l2)) ** 2
    den = 3 - 2 * np.sqrt(2.0)
    alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / den - np.sqrt(gamma / den)
    cs = 2 * np.tanh(np.maximum(alpha, 0) / 2)
    mid = (np.log(h) + np.log(low)) / 2
    ar = 2 * np.sqrt(
        np.maximum(0, (np.log(prev) - mid[:-1]) * (np.log(prev) - mid[1:]))
    )

    def lag(z):
        return prior_mean(np.vstack([np.zeros_like(c[0]), z]))

    dailyvol = np.lib.stride_tricks.sliding_window_view(c[1:] / c[:-1] - 1, 20, axis=0)[
        START - 21 : -1
    ].std(-1, ddof=1)
    return {
        "CS": lag(cs) * 1e4,
        "AR": lag(ar) * 1e4,
        "ADV": prior_mean(c * m.v),
        "vol": dailyvol,
    }


def reset_schedule(m, target, band):
    """Check at the previous close. Only then decide whether to trade at all."""
    hits = np.ones(len(target), bool)
    if band is not None:
        last = 0
        for t in range(1, len(target)):
            dollars = target[last] * m.c[START + t - 1] / m.o[START + last]
            prev = dollars / (dollars.sum() + 1 - target[last].sum())
            gap = target[t] - prev
            hits[t] = max(np.abs(gap).max(), abs(gap.sum())) > band
            if hits[t]:
                last = t
    return hits


@dataclass
class Ledger:
    gross: np.ndarray
    trades: np.ndarray
    parts: np.ndarray
    opening: np.ndarray
    hits: np.ndarray
    tags: np.ndarray
    end: np.ndarray

    def priced(self, cost, f):
        if cost == "Size":
            rt = SPREAD * 1e-4 + f["vol"] * np.sqrt(self.trades * 1e6 / f["ADV"])
        elif isinstance(cost, str):
            rt = f[cost] * 1e-4
        else:
            rt = cost * 1e-4
        debit = (
            self.parts * (rt[:, None, :] if isinstance(rt, np.ndarray) else rt)
        ).sum(2) / 2
        fees = debit.sum(1)
        p = np.column_stack(
            [
                self.gross[:, :5] + self.gross[:, 5:] * (1 - fees[:, None]),
                -self.opening[:, None] * debit,
            ]
        )
        return p.sum(1), p

    @property
    def turn(self):
        return self.parts.sum(2) / 2

    def breakeven(self, index, other=None, ref=None):
        def netlog(book, cost):
            return (
                np.log1p(book.gross[index].sum(1)).sum()
                + np.log1p(-book.turn[index].sum(1) * cost * 1e-4).sum()
            )

        def diff(cost):
            return netlog(self, cost) - (
                netlog(other, cost)
                if other is not None
                else np.log1p(ref[index]).sum()
                if ref is not None
                else 0.0
            )

        lo, hi = 0.0, 1000.0
        if diff(lo) * diff(hi) > 0:
            return None
        up = diff(hi) > diff(lo)
        for _ in range(55):
            mid = (lo + hi) / 2
            if (diff(mid) < 0) != up:
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2


def ledger(m, a, b, band=None, hits=None):
    """Tag A and B separately for P&L; pool orders before charging either book."""
    o, c = m.o[START:], m.c[START:]
    target = a + b
    if hits is None:
        hits = reset_schedule(m, target, band)
    if not hits[0]:
        raise ValueError("first trade must be initialized")
    last = np.maximum.accumulate(np.where(hits, np.arange(len(o)), 0))
    tags = np.stack([a, b], axis=1)[last]
    close_dollars = tags * (c / o[last])[:, None, :]
    wealth = close_dollars.sum((1, 2)) + 1 - tags.sum((1, 2))
    end = close_dollars / wealth[:, None, None]
    yesterday = np.zeros_like(tags)
    yesterday[1:] = end[:-1]
    old = yesterday * (o / m.c[START - 1 : -1])[:, None, :]
    overnight = old - yesterday
    opening = 1 + overnight.sum((1, 2))
    pre = old / opening[:, None, None]
    after = np.where(hits[:, None, None], tags, pre)
    intraday = opening[:, None, None] * after * (c / o - 1)[:, None, :]

    def group(x):
        return np.column_stack(
            [
                x[:, 0, EQ].sum(1),
                x[:, 0, MAC].sum(1),
                x[:, 0, D],
                x[:, 1, EQ].sum(1),
                x[:, 1, D],
            ]
        )

    gross = np.column_stack([group(overnight), group(intraday)])
    net = (after - pre).sum(1)
    old_target = np.zeros_like(tags)
    old_target[1:] = tags[:-1]
    change = tags - old_target
    shuttle = np.zeros_like(net)
    shuttle[:, D] = change[:, 1, D]
    signal = change.sum(1) - shuttle
    drift = (old_target - pre).sum(1)
    same = np.maximum(
        0, np.stack([signal, shuttle, drift], axis=1) * np.sign(net)[:, None, :]
    )
    denom = same.sum(1, keepdims=True)
    parts = np.abs(net)[:, None, :] * same / np.where(denom == 0, 1, denom)
    np.testing.assert_allclose(parts.sum(1), np.abs(net), atol=3e-15)
    return Ledger(gross, np.abs(net), parts, opening, hits, tags, end)


def portfolio_set(m):
    a = momentum(m)
    b, n = reversal(m)
    z = np.zeros_like(a)
    books = {"A": ledger(m, a, z)}
    for key in "0SG":
        w = reserve(m, b, key)
        books["B" + key] = ledger(m, z, w)
        books["M" + key] = ledger(m, a / 2, w / 2)
        if key == "S":
            books["Band"] = ledger(m, a / 2, w / 2, band=0.02)
    for name in ("SPY", "SHY", "60/40"):
        w = z.copy()
        if name == "60/40":
            w[:, 0], w[:, 3] = 0.6, 0.4
            hits = m.months
        else:
            w[:, SYMS.index(name)] = 1
            hits = np.arange(len(w)) == 0
        books[name] = ledger(m, w, z, hits=hits)
    return books, n


def measures(r):
    """Last dimension is time. Start each new drawdown measurement at one."""
    log_path = np.cumsum(np.log1p(r), axis=-1)
    peak = np.maximum(0, np.maximum.accumulate(log_path, axis=-1))
    return np.stack(
        [
            100 * np.expm1(log_path[..., -1] * 252 / r.shape[-1]),
            np.sqrt(252) * r.mean(-1) / r.std(axis=-1, ddof=1),
            100 * np.expm1((log_path - peak).min(-1)),
        ],
        axis=-1,
    )


def link(p):
    wealth = np.cumprod(1 + p.sum(1))
    return 100 * np.r_[1, wealth[:-1]] @ p


def summary(r, p, book, idx):
    x = r[idx]
    gr, sr, dd = measures(x)
    return {
        "growth": gr,
        "sharpe": sr,
        "dd": dd,
        "vol": x.std(ddof=1) * np.sqrt(252) * 100,
        "total": np.expm1(np.log1p(x).sum()) * 100,
        "contribution": link(p[idx]).tolist(),
        "turn": book.turn[idx].mean(0).tolist(),
        "resets": int(book.hits[idx].sum()),
        "n": len(x),
    }


def grid(m, f):
    a = {(k, t): momentum(m, k, t) for k, t in product((2, 3, 4), (0.12, 0.15, 0.18))}
    b = {j: reversal(m, j)[0] for j in (3, 5, 10)}
    rows = []
    for key, j, v in product(a, b, "0S"):
        path = ledger(m, a[key] / 2, reserve(m, b[j], v) / 2).priced(8, f)[0]
        rows.append([measures(path[WINDOWS[w]])[1] for w in ("Full", "Late")])
    return np.array(rows)


def dsr(x, n, dispersion):
    normal = NormalDist()
    bench = dispersion * (
        (1 - np.euler_gamma) * normal.inv_cdf(1 - 1 / n)
        + np.euler_gamma * normal.inv_cdf(1 - 1 / (n * math.e))
    )
    z = (x - x.mean()) / x.std()
    sr = x.mean() / x.std(ddof=1)
    d = 1 - (z**3).mean() * sr + ((z**4).mean() - 1) * sr * sr / 4
    return bench, normal.cdf((sr - bench / np.sqrt(252)) * np.sqrt((len(x) - 1) / d))


def stationary(rng, count, n):
    """Continue circularly or restart at an independent uniform index."""
    new = rng.random((count, n)) < 0.05
    new[:, 0] = True
    j = np.arange(n)
    last = np.maximum.accumulate(np.where(new, j, 0), axis=1)
    start = rng.integers(n, size=(count, n))
    return (np.take_along_axis(start, last, axis=1) + j - last) % n


def inference(paths):
    rng = np.random.Generator(np.random.PCG64(SEED))
    results = {}
    for label, idx in WINDOWS.items():
        names = sorted({k for pair in PAIRS for k in pair})
        obs = {k: measures(paths[k][idx]) for k in names}
        sims = {k: [] for k in names}
        for start in range(0, NBOOT, 100):
            ids = stationary(rng, min(100, NBOOT - start), len(paths[names[0]][idx]))
            for k in names:
                sims[k].append(measures(paths[k][idx][ids]))
        for a, b in PAIRS:
            est = obs[a] - obs[b]
            draws = np.vstack(sims[a]) - np.vstack(sims[b])
            ci = np.percentile(draws, [2.5, 97.5], axis=0)
            # Round machine-scale ties only; the gate and sweep can share the exact trough.
            p = (
                1
                + (np.round(np.abs(draws - est), 12) >= np.round(np.abs(est), 12)).sum(
                    0
                )
            ) / (1 + NBOOT)
            results[label + " " + a + "-" + b] = np.column_stack(
                [est, ci.T, p]
            ).tolist()
    return results


def liquidity(book, f):
    adv = f["ADV"] / 1e6
    peak = book.trades.max(0)
    med = np.median(adv, axis=0)
    matched = 0.01 * adv / np.where(book.trades > 0, book.trades, np.nan)
    return np.column_stack(
        [
            med,
            100 * peak,
            0.01 * med / peak,
            np.nanmin(matched, axis=0),
            f["CS"].mean(0),
            f["AR"].mean(0),
            SPREAD,
        ]
    ).tolist()


def analyze(m):
    f = frictions(m)
    books, closed = portfolio_set(m)
    rows = {}
    paths = {}
    periods = WINDOWS | m.years()
    for key in BOOKS:
        bk = books[key]
        r, p = bk.priced(0 if key in ("SPY", "SHY", "60/40") else 8, f)
        paths[key] = r
        rows[key] = {w: summary(r, p, bk, ix) for w, ix in periods.items()}
    for book in rows.values():
        for v in book.values():
            v["turn"] = (np.array(v["turn"]) * 252).tolist()
            np.testing.assert_allclose(sum(v["contribution"]), v["total"], atol=1e-10)
    idle = books["BS"].tags[:, 1, D]
    gate = m.c[START - 1 : -1, D] > m.c[START - 127 : -127, D]
    exposure = {
        w: {
            "idle": idle[i].mean() * 100,
            "flat": (idle[i] == 1).mean() * 100,
            "gate": gate[i].mean() * 100,
            "in_shy": (idle[i] * gate[i]).mean() * 100,
            "days": int(gate[i].sum()),
            "switches": int((gate != np.r_[False, gate[:-1]])[i].sum()),
        }
        for w, i in periods.items()
    }
    costs = {}
    breaks = {}
    for label, idx in WINDOWS.items():
        costs[label] = {}
        for name in ("A", "B0", "M0", "MS"):
            bk = books[name]
            costs[label][name] = {
                str(c): measures(bk.priced(c, f)[0][idx]).tolist() for c in COSTS
            }
        for name in ("M0", "MS", "Band"):
            bk = books[name]
            breaks[label + " " + name] = [
                measures(bk.priced(0, f)[0][idx])[0] - rows[name][label]["growth"],
                bk.breakeven(idx),
                bk.breakeven(idx, ref=paths["SHY"]),
                bk.breakeven(idx, other=books["M0"]) if name != "M0" else None,
            ]
    rel = {
        w: {
            name: measures((paths[name] - paths["SHY"])[idx])[1]
            for name in BOOKS
            if name != "SHY"
        }
        for w, idx in WINDOWS.items()
    }
    onday = [t for t, d in enumerate(m.days) if d[:4] == "2022" and gate[t]]
    days = [
        [
            m.days[t],
            m.dates[START + t - 1],
            m.c[START + t - 1, D],
            m.dates[START + t - 127],
            m.c[START + t - 127, D],
        ]
        for t in onday
    ]
    worst = np.unravel_index((books["MS"].trades / f["ADV"]).argmax(), f["ADV"].shape)
    u, v = worst
    binding = [SYMS[v], m.days[u], books["MS"].trades[u, v], f["ADV"][u, v] / 1e6]
    g = grid(m, f)
    spread = g.std(0, ddof=1)
    checks = {}
    for j, w in enumerate(("Full", "Late")):
        for n in (54, 55, 56, 62, 69, 100):
            checks[f"{w} {n}"] = [
                [dsr(paths[k][WINDOWS[w]], n, d)[1] for k in ("M0", "MS", "MG", "Band")]
                for d in (spread[j], 0.20)
            ]
    boot = inference(paths)
    return {
        "digest": DIGEST,
        "relative": rel,
        "onday": days,
        "binding": binding,
        "closed": closed,
        "metrics": rows,
        "exposure": exposure,
        "costs": costs,
        "breakeven": breaks,
        "bootstrap": boot,
        "capacity": liquidity(books["MS"], f),
        "dsr": checks,
        "grid_std": spread.tolist(),
        "grid_median": np.median(g, axis=0).tolist(),
    }
