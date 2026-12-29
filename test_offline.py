"""Small falsification cases that need neither an account nor market data."""

import unittest
from types import SimpleNamespace

import numpy as np

import study as s


class OfflineTests(unittest.TestCase):
    def setUp(self):
        prices = np.full((s.START + 3, len(s.SYMS)), 100.0)
        self.market = SimpleNamespace(o=prices, c=prices.copy())
        self.empty = np.zeros_like(prices[s.START:])

    def test_filter_uses_only_previous_close_and_ignores_ties(self):
        m, positions = self.market, self.empty
        positions[:, 0] = 1 / 3
        m.c[s.START:, s.D] = [110, 90, 110]
        gated = s.reserve(m, positions, "G")
        np.testing.assert_allclose(gated[:, s.D], [0, 2 / 3, 0])
        np.testing.assert_array_equal(gated[:, 0], positions[:, 0])
        np.testing.assert_allclose(s.reserve(m, positions, "S")[:, s.D], 2 / 3)
        np.testing.assert_array_equal(s.reserve(m, positions, "0"), positions)

    def test_band_ignores_open_price_before_decision(self):
        m, target = self.market, self.empty
        target[:, 0] = 0.5
        m.c[s.START:, 0] = [101, 120, 100]
        m.o[s.START + 1, 0] = 170
        np.testing.assert_array_equal(
            s.reset_schedule(m, target, 0.02), [True, False, True]
        )

    def test_overnight_gain_goes_to_old_units_and_both_sides_pay(self):
        m, weights = self.market, self.empty.copy()
        weights[0, 0] = 1
        m.o[s.START + 1:, 0] = 110
        m.c[s.START + 1:, 0] = 110
        book = s.ledger(m, self.empty, weights)
        gross, _ = book.priced(0, {})
        net, pieces = book.priced(8, {})
        np.testing.assert_allclose(gross, [0, 0.1, 0])
        np.testing.assert_allclose(net, [-0.0004, 0.1 - 1.1 * 0.0004, 0])
        np.testing.assert_allclose(pieces.sum(axis=1), net)

    def test_stationary_indices_keep_paired_constant_difference(self):
        ids = s.stationary(np.random.default_rng(s.SEED), 25, 64)
        self.assertEqual(ids.shape, (25, 64))
        self.assertTrue(np.all((0 <= ids) & (ids < 64)))
        cash = np.arange(64)
        sweep = cash + 1
        np.testing.assert_array_equal(sweep[ids] - cash[ids], np.ones_like(ids))
        continuation = (np.diff(ids, axis=1) % 64) == 1
        self.assertTrue(0.90 < continuation.mean() < 0.99)
