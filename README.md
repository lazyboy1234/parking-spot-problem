# The Parking Spot Problem

Holding equity signals fixed, investing idle cash in SHY raised reversal growth by 2.42 percentage points a year in 2023 to 2026, but cost 4.28 points in 2022. [Read the paper offline](paper.html) or [inspect the 13 tables](reference/tables.json).

![Python 3.12](https://img.shields.io/badge/Python-3.12-153449) ![NumPy 2.5.5](https://img.shields.io/badge/NumPy-2.5.5-087069) ![Study: retrospective](https://img.shields.io/badge/study-retrospective-465967) ![Reproduction: offline](https://img.shields.io/badge/reproduction-offline-087069)

**Cody Wong** / Independent Quantitative Research / December 28, 2026

## What changed?

The reversal rule can occupy up to three equity positions. From January 2023 through December 24, 2026 it held no equities on 74% of sessions and left 84% of capital unused on average. That leaves substantial room for a reserve policy to change reported returns.

| Strategy and period | Cash at 0% | SHY sweep | Difference |
|:---|---:|---:|---:|
| Reversal, 2022 return | -1.07% | -5.35% | -4.28 pp |
| Reversal, 2023 to 2026 CAGR | 5.33% | 7.75% | +2.42 pp |
| 50/50 mix, 2018 to 2026 CAGR | 7.53% | 7.97% | +0.43 pp |
| Same mix at 25 bp round trip | 6.18% | 5.78% | -0.40 pp |

CAGR means compound annual growth rate. Differences use unrounded returns. The first three rows assume 8 basis points (bp) per round trip. The reversal gain equals **31.25% of swept CAGR**, not 31.25% of profits. It includes changes in reinvestment and fees. SHY holds short Treasuries and can lose value.

![Annual difference in reversal return, SHY minus cash, percentage points. The largest decline is 4.28 points in 2022.](reference/annual.svg)

The primary test compares the equally weighted momentum and reversal mix over 2,258 sessions. Its paired 95% stationary bootstrap interval spans **-0.13 to +1.01 pp** (two-sided centered p = 0.1390). The sample does not establish a persistent advantage. The trailing SHY rule and the drift band are separate retrospective tests. [Read the analysis plan and limits](PROTOCOL.md).

## Run without market data

Download the repository, open `paper.html` in a browser, or run the public tests from the repository root with Python 3.12. These commands use a POSIX shell.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m pytest -q
```

Four synthetic tests exercise the reserve decision, reset timing, overnight P&L with fees, and paired resampling. The ten historical tests explicitly skip if `CACHE` is unset. A mismatched snapshot fails; the code never silently substitutes sample prices. Check file integrity with `shasum -a 256 -c SHA256SUMS` or `sha256sum -c SHA256SUMS`.

## Reproduce the historical study

The raw market data are **not distributed**. With the original licensed snapshot stored outside the repository, the environment above and Make, run:

```sh
CACHE=/absolute/path/to/etf_daily_bars_alpaca_sip_all.json make reproduce
```

This runs all 14 tests, rebuilds the statistics, five SVGs and standalone HTML, compares 162 data rows with the reference, then independently recomputes 36 paired effects using wealth products. It writes to `build/`. Equivalent steps without Make:

```sh
export CACHE=/absolute/path/to/etf_daily_bars_alpaca_sip_all.json
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m pytest -q
python -B run.py "$CACHE" build
python -B paper.py build --no-pdf
python -B check_results.py build
```

**Input contract.** Alpaca Market Data API v2 stock bars, SIP, 1Day, adjustment=all. JSON fields: source, feed, adjustment, timeframe, start, end, symbols and bars. Each ticker maps to time-ordered t, o, h, l, c, v, vw and n fields. The 12 series share 2,551 dates from November 1, 2016 to December 24, 2026. The first 293 sessions initialize the indicators. A new vendor download may differ.

```text
Snapshot SHA-256
e0127ee7859127687e549b4a410b473f9163d734b14ab2b6e7cfcf9162d3d377
```

## How the test works

```mermaid
flowchart LR
  A[Locked daily bars] --> B[Prior close targets]
  B --> C[Next open ledger]
  C --> D[Paired bootstrap]
  D --> E[Tables and figures]
```

| File | What to inspect |
|---|---|
| [study.py](study.py) | Prior-close signals, unfilled slots, next-open netting, trading costs, resampling and capacity |
| [test_offline.py](test_offline.py) and [test_study.py](test_study.py) | Synthetic counterexamples, independent share ledger and five execution-date perturbations |
| [run.py](run.py) and [check_results.py](check_results.py) | Historical run, exact table matching and alternative bootstrap calculation |
| [charts.py](charts.py), [paper.py](paper.py) and [paper.css](paper.css) | Figure generation and manuscript |
| [verify_pdf.py](verify_pdf.py) | Poppler checks of the optional 14-page paper against the reference text |

The ledger credits overnight gaps to existing holdings. It nets trades at the next open and charges 4 bp per side in the main comparison. The primary bootstrap uses 5,000 circular draws with mean block length 20 sessions, matching indices across strategies. The seed is 20261228. Other periods and variants are descriptive. Neither the freeze nor the perturbation checks create a fresh holdout.

### Optional PDF

With Pango, Poppler, Charter and Inter available, run the following after reproducing the study. Rendering environments can change pagination.

```sh
python -m pip install -r requirements-pdf.txt
python -B paper.py build
python -B verify_pdf.py reference build/quantpedia_2027_v2_submission.pdf
```

The reference HTML is self-contained. Research calculations run locally and require neither an API key nor a broker connection. The study models fractional orders, not live fills, taxes or future performance. OpenAI Codex helped design and implement the study, run checks, draft and revise the paper, and build the exhibits.
