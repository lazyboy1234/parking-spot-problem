"""Offline falsification tests. Set CACHE to the pinned JSON before running."""

import os
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np

import study as s


@unittest.skipUnless(os.environ.get("CACHE"), "Set CACHE to the frozen Alpaca snapshot")
class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = s.read_cache(os.environ["CACHE"])
        cls.books, cls.n = s.portfolio_set(cls.m)
        cls.f = s.frictions(cls.m)

    def test_hash_lock(self):
        with self.assertRaises(ValueError):
            s.read_cache(Path(__file__))

    def test_audit(self):
        self.assertEqual(self.n, 255)
        for key, vals in {
            "B0": (5.33, 0.821, -7.39),
            "BS": (7.75, 1.138, -6.68),
            "M0": (9.58, 1.121, -9.50),
            "MS": (10.83, 1.248, -8.83),
        }.items():
            r = self.books[key].priced(8, self.f)[0]
            for v, ref, n in zip(s.measures(r[1259:]), vals, [2, 3, 2], strict=True):
                self.assertAlmostEqual(v, ref, places=n)
        self.assertAlmostEqual(
            self.books["MS"].turn[1259:].sum(1).mean() * 252, 13.87, places=2
        )

    def test_no_future_prices_or_volume(self):
        """Perturb the execution session itself, not just later marks."""
        for date in (
            "2018-02-01",
            "2022-12-14",
            "2023-01-03",
            "2024-07-01",
            "2026-12-24",
        ):
            m = deepcopy(self.m)
            i = m.dates.index(date)
            n = i - s.START
            for col in (m.o, m.h, m.low, m.c, m.v):
                col[i:] *= np.linspace(0.65, 1.65, len(s.SYMS))
            changed, _ = s.portfolio_set(m)
            for name, b in changed.items():
                old = self.books[name]
                np.testing.assert_array_equal(b.tags[: n + 1], old.tags[: n + 1])
                np.testing.assert_array_equal(b.hits[: n + 1], old.hits[: n + 1])
                np.testing.assert_array_equal(
                    b.priced(8, self.f)[0][:n], old.priced(8, self.f)[0][:n]
                )
            for name, series in s.frictions(m).items():
                np.testing.assert_array_equal(series[: n + 1], self.f[name][: n + 1])

    def test_weight_and_cost_conservation(self):
        for k, b in self.books.items():
            self.assertTrue(np.all(b.tags >= 0))
            self.assertLess(b.tags.sum((1, 2)).max(), 1 + 1e-12)
            np.testing.assert_allclose(b.parts.sum(1), b.trades, atol=1e-15)
            for fee in s.COSTS:
                r, p = b.priced(fee, self.f)
                self.assertTrue(np.isfinite(p).all())
                self.assertTrue((p[:, 5:] <= 0).all())
                for i in (s.WINDOWS | self.m.years()).values():
                    self.assertAlmostEqual(
                        sum(s.link(p[i])), 100 * (np.prod(1 + r[i]) - 1), places=9
                    )
                if fee == 8:
                    np.testing.assert_allclose(
                        -p[:, 5:].sum(1),
                        0.0004 * b.opening * b.trades.sum(1),
                        atol=1e-15,
                    )
            if k in ("M0", "B0"):
                np.testing.assert_array_equal(p[:, [4, 6]], 0)

    def test_independent_units(self):
        """Mark units recursively, not from the last reset as in the study."""
        for k in s.BOOKS:
            b = self.books[k]
            cash = prev = 1.0
            units = np.zeros(len(s.SYMS))
            recorded = []
            for t, (o, c) in enumerate(
                zip(self.m.o[s.START :], self.m.c[s.START :], strict=True)
            ):
                if b.hits[t]:
                    before = cash + units @ o
                    target = b.tags[t].sum(0)
                    cost = 0.0 if k in ("SPY", "SHY", "60/40") else 0.0004
                    post = before - cost * np.abs(before * target - units * o).sum()
                    units = post * target / o
                    cash = post * (1 - target.sum())
                now = cash + units @ c
                recorded.append(now / prev - 1)
                prev = now
            r = b.priced(cost, self.f)[0] if cost == 0 else b.priced(8, self.f)[0]
            np.testing.assert_allclose(recorded, r, atol=4e-15, rtol=0)

    def test_gate_and_band(self):
        b = self.books["Band"]
        a = self.books["MS"]
        delta = a.tags[1:].sum(1) - b.end[:-1].sum(1)
        expected = np.max(abs(delta), axis=1) > 0.02
        np.testing.assert_array_equal(b.hits[1:], expected)
        np.testing.assert_array_equal(b.trades[~b.hits], 0)
        g = self.books["BG"]
        self.assertEqual(
            [
                d
                for d, w in zip(self.m.days, g.tags[:, 1, s.D], strict=True)
                if d.startswith("2022") and w > 0
            ],
            ["2022-12-14"],
        )
        np.testing.assert_array_equal(
            g.tags[:, :, : s.D], self.books["B0"].tags[:, :, : s.D]
        )
        m = deepcopy(self.m)
        m.c[s.START - 1, s.D] = m.c[s.START - 1 - 126, s.D]
        self.assertEqual(s.reserve(m, np.zeros_like(m.o[s.START :]), "G")[0, s.D], 0)

    def test_lagged_costs(self):
        for j in (293, 294, 1000, 2001, 2550):
            k = j - s.START
            window = slice(j - 20, j)
            np.testing.assert_allclose(
                self.f["ADV"][k], (self.m.c[window] * self.m.v[window]).mean(0)
            )
            np.testing.assert_allclose(
                self.f["vol"][k],
                (self.m.c[window] / self.m.c[j - 21 : j - 1] - 1).std(0, ddof=1),
            )
            h, low, c = self.m.h, self.m.low, self.m.c
            ar = []
            cs = []
            for i in range(j - 20, j):
                x = np.log(c[i - 1])
                u = np.log(h[i - 1] * low[i - 1]) / 2
                v = np.log(h[i] * low[i]) / 2
                ar.append(np.sqrt(np.maximum(0, 4 * (x - u) * (x - v))))
                gap = np.maximum(0, low[i] - c[i - 1]) + np.minimum(0, h[i] - c[i - 1])
                hi, lo = h[i] - gap, low[i] - gap
                beta = np.hypot(np.log(hi / lo), np.log(h[i - 1] / low[i - 1]))
                total = np.log(np.maximum(hi, h[i - 1]) / np.minimum(lo, low[i - 1]))
                ex = np.exp(np.maximum(0, (beta - total) / (np.sqrt(2) - 1)))
                cs.append(2 * (ex - 1) / (ex + 1))
            np.testing.assert_allclose(
                self.f["CS"][k], np.mean(cs, axis=0) * 10000, atol=2e-10
            )
            np.testing.assert_allclose(
                self.f["AR"][k], np.mean(ar, axis=0) * 10000, atol=2e-10
            )

    def test_adv_ceiling(self):
        b = self.books["MS"]
        cap = np.array(s.liquidity(b, self.f))[:, 3] * 1e6
        np.testing.assert_allclose(np.max(b.trades * cap / self.f["ADV"], axis=0), 0.01)

    def test_crossovers(self):
        ref = self.books["M0"]
        for b in (self.books["MS"], self.books["Band"]):
            for idx in s.WINDOWS.values():
                cost = b.breakeven(idx, other=ref)
                lhs, rhs = [
                    np.prod(1 + x.priced(cost, self.f)[0][idx]) for x in (b, ref)
                ]
                self.assertAlmostEqual(lhs, rhs, places=11)

    def test_stationary_blocks(self):
        x = s.stationary(np.random.default_rng(s.SEED), 1000, 500)
        self.assertTrue(((x >= 0) & (x < 500)).all())
        self.assertAlmostEqual(((np.diff(x, axis=1) % 500) != 1).mean(), 0.05, places=2)
        self.assertTrue(((x[:, :-1] == 499) & (x[:, 1:] == 0)).any())
        np.testing.assert_array_equal(
            x, s.stationary(np.random.default_rng(s.SEED), 1000, 500)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
