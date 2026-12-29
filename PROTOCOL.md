# Parking Spot | v2 analysis lock
Locked locally 2026-12-28T05:27:01Z, before running the new variants.

This is a retrospective, local specification lock, not an independent registry.
The original outcomes (including 2022 and the later window) were known.
No tuning or winner selection. No external price, rate, quote or volume inputs.
Only the audited Alpaca SIP 1Day adjustment=all cache:
e0127ee7859127687e549b4a410b473f9163d734b14ab2b6e7cfcf9162d3d377
Rebuild the original long-only A, B and netted 50/50 (Mix) book; carry positions
over all reporting boundaries. First open 2018-01-02 through 2026-12-24.
Prior close decisions, next open weights; old units earn the gap. Eight bp
round trip unless noted, zero on residual cash. Split at 2023-01-03.
Report each window and 2022, distinguishing partial-year and annualized returns.

1. Tag A equities, A macro (TLT, GLD, USO), defensive A SHY, B equities
and B reserve SHY. Attribute gap and after-fee intraday P&L, plus negative
fee debits, in units of window-start wealth using prior wealth linkage.
Allocate absolute traded notional after netting per ticker to same-direction
changes pro rata: signal targets including defensive A, B reserve target
changes, market drift from last reset. Include initial trades. Separately give
exact compounded growth differences from switching B's reserve. No claim
that total SHY price return is yield or incremental return is gross P&L.
2. One gate: B idle goes to SHY iff prior adjusted close / close 126 sessions
earlier > 1. No alternate lookback, tie to zero cash. A unchanged.
3. One band on the always swept Mix: reset all at the next open if any absolute
prior-close weight gap to new target exceeds 0.02; otherwise hold units.
No test at the execution open. Show cost drag, turnover split and flat RT
breakeven versus SHY, zero growth and cash Mix charged the same rate.
4. Repeat flat RT 0,5,8,10,15,25 bp and test three symbol scenarios for A, B
cash, Mix cash and Mix sweep. CS and AR: 20 most recent completed two-day pairs,
average nonnegative (clip at zero before averaging) spread estimates including
CS gap shift, AR close vs two midranges. Charge half on each side. No clipping
to fitted plausible ranges. Third scenario: hypothetical RT spread 1 bp
(SPY QQQ SHY), 2 (GLD TLT IWM), 4 (USO and sectors); per-side impact
0.5 * trailing 20-day daily sample volatility * sqrt(traded dollars / ADV20)
at a constant $1m opening scale. Not calibrated. ADV20 = mean prior 20 closes
times corresponding volume (mean of products). Report each ticker's median
ADV20 * 1% / max absolute opening trade fraction on Mix sweep, and the minimum
matched day ratio. Not auction capacity.
5. Primary comparison Mix sweep minus cash over the full sample. Also B sweep
minus cash and both gate minus sweep. Window-specific paired stationary
bootstrap: PCG64 seed 20261228, 5000 draws, circular, restart probability
1/20, shared indices, net returns, local unit peak. CAGR, annualized zero
hurdle Sharpe and signed maximum drawdown differences. Percentile 95% intervals;
two-sided centered absolute bootstrap p with plus-one correction. All tests
descriptive, especially path extrema and overlapping subperiods.
6. Rebuild original 54 Mix grid (2/3/4 slots A, 12/15/18% vol, 3/5/10 RSI,
cash/sweep). DSR sensitivity: 54 original, 55 with gate, 56 with band, 62
including six new Mix cost scenarios. Also charge B gate and six A/B cost
outputs at N=69 and show N=100. Use original grid dispersion as fixed reference
and 0.20 broad prior. Costed variants are not independent trials.
