"""Cross-check delivered aggregate output with a second performance calculation."""

import json
import os
import sys
from pathlib import Path

import numpy as np

import study as s


def alternative(x):
    wealth = np.cumprod(1 + x, axis=-1)
    highs = np.maximum.accumulate(np.maximum(wealth, 1), axis=-1)
    n = x.shape[-1]
    sr = (
        x.sum(axis=-1)
        * np.sqrt(252 * (n - 1))
        / (n * np.sqrt(((x - x.mean(-1, keepdims=True)) ** 2).sum(-1)))
    )
    return np.stack(
        [
            100 * (wealth[..., -1] ** (252 / n) - 1),
            sr,
            100 * ((wealth / highs).min(-1) - 1),
        ],
        axis=-1,
    )


def check(folder):
    root = Path(__file__).resolve().parent
    published = json.loads((root / "reference" / "tables.json").read_text())
    if published != json.loads((folder / "tables.json").read_text()):
        raise ValueError("Recomputed table text changed")
    print("Matched all published rows, including negative and null outcomes.")
    d = json.loads((folder / "results.json").read_text())
    m = s.read_cache(os.environ["CACHE"])
    b, _ = s.portfolio_set(m)
    f = s.frictions(m)
    paths = {}
    for k in ("BS", "BG", "B0", "MS", "MG", "M0"):
        paths[k] = b[k].priced(8, f)[0]
    # Same stationary draws, alternative estimator: direct products vs sums of logs.
    rng = np.random.Generator(np.random.PCG64(s.SEED))
    for w, idx in s.WINDOWS.items():
        paths_w = {k: path[idx] for k, path in paths.items()}
        obs = {k: alternative(x) for k, x in paths_w.items()}
        sim = {k: [] for k in paths}
        for _ in range(50):
            ids = s.stationary(rng, 100, len(paths_w["MS"]))
            for k in paths:
                sim[k].append(alternative(paths_w[k][ids]))
        for a, c in s.PAIRS:
            ref = np.array(d["bootstrap"][f"{w} {a}-{c}"])
            delta = obs[a] - obs[c]
            effects = np.vstack(sim[a]) - np.vstack(sim[c])
            quant = np.quantile(effects, [0.025, 0.975], axis=0)
            np.testing.assert_allclose(
                np.vstack([delta, quant]).T, ref[:, :3], atol=1.0e-9, rtol=0
            )
            error = np.abs(effects - delta)
            # Count exact drawdown ties as exceedances, allowing floating-point noise.
            prob = (1 + np.sum(error >= np.abs(delta) - 1e-10, axis=0)) / 5001
            np.testing.assert_allclose(prob, ref[:, 3], atol=1 / 5001 + 1e-10, rtol=0)
        print(
            w, "rechecked 12 effects and percentile intervals; p within one resample."
        )
    print("All three paired bootstrap windows reconciled.")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
