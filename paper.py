"""Build all tables, figures, and authored text from a single offline study snapshot."""

import json
import sys
from html import escape
from pathlib import Path

from charts import graphics
from study import BOOKS, COSTS, SYMS, WINDOWS

TITLE = "The Parking Spot Problem: Idle-Cash Reserve Policy, Rate-Regime Sensitivity, and Implementation Friction in Multi-Strategy ETF Portfolios (2018-2026)"
BYLINE = (
    "Cody Wong | Independent Quantitative Research, New York, NY | December 28, 2026"
)
AI = "AI disclosure: OpenAI Codex helped design and implement the analysis, run checks, draft and revise the manuscript, and build the figures and tables. Market observations come only from the frozen Alpaca file."
KEYWORDS = "ETF portfolios; cash management; short-term reversal; Treasury ETFs; return attribution; transaction costs; stationary bootstrap"
JEL = "G11, G12, G14, C58"
LABELS = dict(
    zip(
        BOOKS,
        [
            "A",
            "B cash",
            "B sweep",
            "B gate",
            "Mix cash",
            "Mix sweep",
            "Mix gate",
            "Mix band",
            "SPY",
            "SHY",
            "60/40",
        ],
        strict=True,
    )
)


def num(v, d=2):
    return "na" if v is None else f"{v:.{d}f}".replace("-0." + "0" * d, "0." + "0" * d)


def build(folder, make_pdf=True):
    folder = Path(folder)
    data = json.loads((folder / "results.json").read_text())
    charts = graphics(data)
    for name, chart in charts.items():
        (folder / (name + ".svg")).write_text(chart)
    m = data["metrics"]
    e = data["exposure"]
    c = data["costs"]
    expo = e["Late"]
    boot = data["bootstrap"]
    late = boot["Late BS-B0"][0]
    full = boot["Full MS-M0"][0]
    years = [str(y) for y in range(2018, 2027)]

    def val(k, w, f="growth", d=2):
        return num(m[k][w][f], d)

    def total(k, w):
        return val(k, w, "total")

    def turn(k, w):
        return sum(m[k][w]["turn"])

    def gap(k1, k2, w, measure="growth"):
        return m[k1][w][measure] - m[k2][w][measure]

    pages = []
    tables = []

    def table(title, headers, rows, cls="", marks=(), lines=()):
        n = len(tables) + 1
        cells = [headers.split("|")] + [[str(a) for a in row] for row in rows]
        assert all(len(row) == len(cells[0]) for row in cells)
        tables.append(
            {"page": len(pages) + 1, "number": n, "title": title, "cells": cells}
        )
        html = (
            f'<div class="caption"><b>Table {n}</b> {title}</div><table class="{cls}">'
        )
        for i, row in enumerate(cells):
            tag = "th" if not i else "td"
            style = ("mark " if i in marks else "") + ("line" if i in lines else "")
            html += (
                f'<tr class="{style}">'
                + "".join(f"<{tag}>{escape(q)}</{tag}>" for q in row)
                + "</tr>"
            )
        return html + "</table>"

    def page(title, section, content, front=False):
        pages.append(
            f'<section class="{"front" if front else ""}"><header>{section}<span>{"December 2026" if front else "ETF portfolio research"}</span></header>'
            + ("" if front else f"<h2>{title}</h2>")
            + content
            + "</section>"
        )

    def fig(n, key, title):
        return f'<figure><figcaption class="caption"><b>Figure {n}</b> {title}</figcaption>{charts[key]}</figure>'

    abstract = f"""An equity reversal rule left {expo["idle"]:.1f}% of its capital unused on average in 2023-2026. Investing that balance in SHY, an exchange-traded fund holding short Treasury bonds, instead of zero-interest cash raised annualized growth from {val("B0", "Late")}% to {val("BS", "Late")}%. The same change cost {-gap("BS", "B0", "2022", "total"):.2f} percentage points in 2022. We hold the equity signals fixed and trace the difference through reserve returns, reinvestment and trading costs. In a portfolio split equally between reversal and cross-asset momentum, the full-sample gain was {full[0]:.2f} percentage points a year at 8 basis points per round trip. Its paired 95% bootstrap interval ran from {full[1]:.2f} to {full[2]:.2f} points. A trailing-return filter avoided most of the 2022 loss but gave up part of the recovery. The reserve belongs in the strategy specification: its return can change the verdict on an unchanged trading rule."""
    (folder / "metadata.json").write_text(
        json.dumps(
            {
                "title": TITLE,
                "author": "Cody Wong",
                "byline": BYLINE,
                "abstract": abstract,
                "disclosure": AI,
                "keywords": KEYWORDS,
                "jel": JEL,
            },
            indent=2,
        )
        + "\n"
    )
    page(
        "",
        "Working paper     /     Portfolio management",
        f"""
    <h1>The Parking Spot Problem:<small>Idle-Cash Reserve Policy, Rate-Regime Sensitivity,<br>and Implementation Friction in Multi-Strategy<br>ETF Portfolios (2018-2026)</small></h1>
    <div class="author">{BYLINE}</div>
    <h3>Abstract</h3><p class="abstract">{abstract}</p>
    {fig(1, "annual", "Change in the reversal sleeve's annual return, SHY minus cash (percentage points)")}
    <p class="note">Each pair uses the same equity targets and next-open clock. Both pay 8 basis points round trip on ETF turnover. The last year ends December 24. Differences use unrounded returns.</p>
    <p class="tiny"><b>JEL</b> &nbsp; {JEL} &nbsp; &nbsp; <b>Keywords</b> &nbsp; {KEYWORDS}.<br/>{AI}</p>""",
        True,
    )
    page(
        "What happens between trades?",
        "01     /     Research design",
        f"""
    <p class="lead">Imagine a pullback rule with three equal slots. One ETF qualifies. The rule tells us where to put the first third of the account. What earns a return on the other two thirds?</p>
    <p>There are three separate questions. How much money did each holding earn? How much did switching the reserve change terminal wealth? Could the extra trades have consumed the gain? A single performance ratio cannot answer all three.</p>
    <h3>Strategy card</h3>
    <dl>
    <dt>Universe</dt><dd>Eight equity ETFs in tie order for reversal: SPY, QQQ, IWM, XLK, XLF, XLV, XLI, XLE. Momentum adds TLT, GLD and USO. SHY is the defensive asset and, separately, the optional reserve.</dd>
    <dt>A / Momentum</dt><dd>At inception and each month end, rank the eleven risky funds by their mean return in excess of SHY over 63, 126 and 252 sessions. Keep up to three positive scores. Weight by inverse volatility, multiply by slots filled divided by three, and cap each weight at 45% without redistribution.</dd>
    <dt>Risk control</dt><dd>Use the larger of 20- and 60-session annualized sample volatilities, with floors of 6% per fund and 4% for the fixed-weight risky basket. Scale down to a 15% basket target, never up. Between selections, rescale the original basket only if proposed risky exposure moves by more than 15 percentage points from its last target. SHY fills the balance.</dd>
    <dt>B / Reversal</dt><dd>Exit above the five-close average or after ten sessions. Then buy names above their 200-close average with a two-period relative strength index (RSI) below five. Rank lowest RSI first; allow immediate reentry. Each of three slots uses one third of B. No stop or leverage.</dd>
    <dt>Reserve</dt><dd>Cash earns zero. Sweep puts every idle B slot in SHY. Gate requires a positive trailing 126-session SHY return. A never changes its defensive rule. Band is a separate execution test on the always swept blend.</dd>
    <dt>Mix / 50:50</dt><dd>Average A and B target weights, net by ticker and reset at the next open after each close. Old holdings earn the gap. Deduct 4 basis points per side of traded ETF notional. Residual cash has no trading fee.</dd>
    <dt>Full sample</dt><dd>Mix sweep: {val("MS", "Full")}% annual growth, {val("MS", "Full", "sharpe", 3)} Sharpe, {val("MS", "Full", "dd")}% worst drawdown and {turn("MS", "Full"):.2f}x annual turnover. Mix cash: {val("M0", "Full")}%, {val("M0", "Full", "sharpe", 3)}, {val("M0", "Full", "dd")}% and {turn("M0", "Full"):.2f}x.</dd>
    </dl>
    <p class="note">Zero interest is a comparison floor, not a realistic estimate of what an investor could earn in bills. The data contain no deposit or bill rate. All performance is simulated.</p>""",
    )
    rows = []
    for w in WINDOWS:
        for k in BOOKS:
            a = m[k][w]
            rel = data["relative"][w].get(k)
            rows.append(
                [
                    w,
                    LABELS[k],
                    num(a["total"]),
                    num(a["growth"]),
                    num(a["vol"]),
                    num(a["sharpe"], 3),
                    num(rel, 3),
                    num(a["dd"]),
                    num(turn(k, w)),
                ]
            )
    page(
        "Performance at the next open",
        "02     /     Returns and risk",
        f"""
    <p>SHY compounded at {val("SHY", "Early")}% in the early window and {val("SHY", "Late")}% in the late one. The low-rate and high-rate labels refer to calendar windows, not observed yields. This retrospective comparison cannot isolate monetary policy.</p>
    {table("Net performance by window. Returns, volatility and drawdown in percent", "Window|Book|Total|CAGR|Vol.|Sharpe|vs SHY|MaxDD|Turn (x)", rows, "two dense", (6, 17, 28), (12, 23))}
    <p class="note">Early: Jan 2, 2018 to Dec 30, 2022 ({m["MS"]["Early"]["n"]:,} sessions). Late: Jan 3, 2023 to Dec 24, 2026 ({m["MS"]["Late"]["n"]:,}). Full combines both without liquidating. Volatility and Sharpe use sample deviations and 252 sessions. Sharpe uses zero; vs SHY uses the daily return difference and its own deviation. A constant difference gives na. MaxDD is the worst signed decline from a closing peak, starting each window at one.</p>
    <p>SPY earned more than either Mix over the full sample. The late sweep barely led SPY on raw Sharpe but trailed it relative to SHY. SPY and SHY start at the first open; 60/40 resets SPY and TLT monthly. These three benchmarks pay no modeled costs.</p>""",
    )

    def attr(keys, periods):
        out = []
        for period in periods:
            for k in keys:
                row = m[k][period]
                out.append(
                    [
                        period,
                        {"A": "A", "BS": "B", "MS": "Mix"}[k],
                        *[num(z) for z in row["contribution"]],
                        num(row["total"]),
                    ]
                )
        return out

    head = "Window|Book|A eq.|Macro|A SHY|B eq.|B SHY|Signal|Shuttle|Drift|Net"
    bs = m["BS"]["Late"]["contribution"]
    ms = m["MS"]["Late"]["contribution"]
    page(
        "What each holding earned",
        "03     /     Return attribution",
        f"""
    <p class="lead">With $100 at the start of the late window, B earned ${bs[3]:.2f} on equity positions and ${bs[4]:.2f} on SHY, then paid ${-sum(bs[5:]):.2f} in trading costs. The net gain was ${total("BS", "Late")}.</p>
    {table("Contributions per $100 of starting wealth, always swept", head, attr(("A", "BS", "MS"), WINDOWS), "two tight", (5, 6), (4, 7))}
    <p class="note">A eq. and B eq. are equity holdings. Macro covers TLT, GLD and USO. A SHY is defensive exposure. Only B SHY is the optional parking spot. Signal, Shuttle and Drift are fee debits. Small differences in displayed sums reflect rounding. Book labels B and Mix here refer to the always swept portfolios.</p>
    {fig(2, "attribution", "B sweep: contributions per $100 at each year start")}
    <p class="note">Positive and negative contributions stack on opposite sides of zero. The dot nets the entire stack. SHY includes both price changes and vendor adjustments, not interest alone.</p>
    <h3>The value of switching is a different number</h3>
    <p>Without SHY, B finished the late window with a gain of ${total("B0", "Late")}. Switching added ${gap("BS", "B0", "Late", "total"):.2f}, less than the ${bs[4]:.2f} gross reserve contribution. The extra fees reduced wealth, while the different capital base changed dollar profits on identical equity targets.</p>
    <p>In the Mix, equities contributed ${ms[0] + ms[3]:.2f} and the optional reserve ${ms[4]:.2f}. The latter excludes ${ms[2]:.2f} from A's defensive allocation. Counting all Treasury profits as the benefit of sweeping would misstate both the source and the size of the effect.</p>""",
    )
    annual = attr(("A", "BS", "MS"), years)
    page(
        "The annual ledger",
        "04     /     Return attribution",
        f"""
    <p>The weights determine who earned each dollar. The account value determines how many dollars were at work. Applying the same rule to each year reveals the loss in 2022 and the smaller reserve contribution in the partial final year.</p>
    {table("Contributions per $100 at each year start, always swept", head.replace("Window", "Year"), annual, "two tight", range(13, 16), range(4, 28, 3))}
    <h3>How the components reconcile</h3>
    <p>Start each reporting period with unit wealth but retain incoming positions. Credit each sleeve's old positions with their overnight change. At the open, charge fees on pooled orders. Credit each new position with its open-to-close return times its after-fee notional. Sum those dollar changes over time and multiply by 100.</p>
    <p class="eq">Net gain = equity P&amp;L + macro P&amp;L + defensive P&amp;L + reserve P&amp;L - fees</p>
    <p class="note">The ledger is additive within a row. Rows restart at $100, so they do not add across years. A and B are separately capitalized books. Their simple average need not equal the daily rebalanced Mix.</p>""",
    )
    gate_rows = []
    for y in years:
        row = e[y]
        gate_rows.append(
            [
                y,
                m["BS"][y]["n"],
                num(row["idle"], 1),
                row["days"],
                *[total(k, y) for k in ("SHY", "B0", "BS", "BG", "M0", "MS", "MG")],
            ]
        )
    dt, prev, px, ref, refpx = data["onday"][0]
    page(
        "One filter, two very different years",
        "05     /     Reserve timing",
        f"""
    <p class="lead">The gate nearly removed B's Treasury loss in 2022. In 2023 it cost B {-gap("BG", "BS", "2023", "total"):.2f} points relative to a continuous sweep. Both observations matter because the rule was proposed after the selloff was known.</p>
    <p>At the prior close, compare SHY's adjusted price with its level 126 trading sessions earlier. If it is strictly higher, put all idle B slots in SHY at the next open. Otherwise hold zero-interest cash. This tests past total return, not the level or direction of yields.</p>
    {fig(3, "gate", "Share of sessions on which the gate allowed SHY (%)")}
    {table("Calendar returns (%) and B reserve use", "Year|Days|Idle %|On|SHY|B cash|B sweep|B gate|M cash|M sweep|M gate", gate_rows, "tight", (5, 6))}
    <p class="note">Idle is the mean share of B outside equities. On counts eligible sessions, even when no slots were vacant. M means Mix. Calendar returns include the incoming overnight move. The final year ends December 24.</p>
    <h3>The one qualifying open in 2022</h3>
    <p>On {prev}, SHY closed at an adjusted {px:.2f}, above {refpx:.2f} on {ref}. The rule therefore allowed the sweep on {dt}. B lost {abs(m["BG"]["2022"]["total"]):.2f}% that year, versus {abs(m["BS"]["2022"]["total"]):.2f}% with a permanent sweep and {abs(m["B0"]["2022"]["total"]):.2f}% with cash. A's defensive exposure remained intact.</p>
    <p>Full-sample Mix growth rose by {gap("MG", "MS", "Full"):.2f} points relative to a continuous sweep. Late growth fell by {-gap("MG", "MS", "Late"):.2f} points. One rate cycle cannot establish that this filter will work again.</p>""",
    )
    trading = []
    breaks = []
    for w in WINDOWS:
        for k in ("M0", "MS", "Band"):
            r = m[k][w]
            br = data["breakeven"][w + " " + k]
            trading.append(
                [
                    w,
                    LABELS[k],
                    r["resets"],
                    *[num(v, 3) for v in r["turn"]],
                    num(turn(k, w), 3),
                    num(br[0], 3),
                    num(r["growth"], 3),
                ]
            )
            breaks.append([w, LABELS[k], *[num(z, 2) for z in br[1:]]])
    saved = 100 * (1 - turn("Band", "Full") / turn("MS", "Full"))
    page(
        "Fewer resets, little turnover relief",
        "06     /     Rebalancing",
        f"""
    <p class="lead">A two-point band cut full-book resets from {m["MS"]["Full"]["resets"]:,} to {m["Band"]["Full"]["resets"]:,}, but annual turnover fell only {saved:.1f}%. The expensive orders were the large moves into and out of positions, not the small corrections between them.</p>
    <p>The band applies only to the always swept Mix. At the prior close compare actual weights with new targets. If any gap exceeds two percentage points, reset the entire book at the next open. Otherwise keep the units unchanged. Do not use the opening price to decide whether to trade.</p>
    {table("Annual turnover by source (x), fee drag and net growth", "Window|Book|Resets|Signal|Shuttle|Drift|Total|Drag (pp)|CAGR %", trading, "two", (6, 9), (4, 7))}
    <p class="note">Resets count instructions, not individual trades. Half the sum of absolute ETF weight changes gives daily turnover. Drag is the difference in annualized growth between zero and 8 bp, with the same instructions.</p>
    <h3>Who pays after orders cancel?</h3>
    <p>Split each order into changes in the A and B signal targets, changes in B's reserve target, and drift since the last reset. A's defensive trades stay with its signal. After netting each ticker, allocate the executed amount pro rata among components pointing in the trade direction. A canceled order never incurs a fee.</p>
    {table("Flat round-trip cost at equal terminal wealth (basis points)", "Window|Book|Zero growth|Equal to SHY|Equal to Mix cash", breaks, "two tight", (8, 9), (4, 7))}
    <p class="note">Each column solves a different equality using unrounded log wealth. SHY pays no fees. The final column charges both Mix policies the same rate; the cash book cannot cross itself. Full-period parity moved by only {data["breakeven"]["Full Band"][3] - data["breakeven"]["Full MS"][3]:.2f} bp with the band.</p>""",
    )

    def costs(w):
        out = []
        for fee in COSTS:
            v = c[w]
            row = [str(fee) if isinstance(fee, str) else f"{fee} bp"]
            for k in ("A", "B0", "M0", "MS"):
                g, r, d = v[k][str(fee)]
                row.extend([num(g), num(r, 3)])
                if k in ("M0", "MS"):
                    row.append(num(d))
            out.append(row)
        return table(
            f"{w} window. Growth and drawdowns in percent",
            "Cost|A-g|A-SR|B-g|B-SR|Cash-g|SR|DD|Sweep-g|SR|DD",
            out,
            "tight",
            (3,),
            (7,),
        )

    page(
        "The price of moving cash",
        "07     /     Trading costs",
        f"""
    <p>The full-sample growth advantage vanished at {data["breakeven"]["Full MS"][3]:.2f} basis points per round trip. Charging every ETF the same rate hides how much the result depends on one ticker: SHY.</p>
    {fig(4, "costs", "Mix sweep less Mix cash: annual growth (points) versus flat round-trip cost (bp)")}
    {costs("Full")}
    {costs("Late")}
    <p class="note">g = CAGR; SR = zero-hurdle Sharpe; DD = maximum drawdown. B uses cash. Cash and Sweep are the Mix. Lines connect flat-cost scenarios. Table 6 solves for parity without interpolation.</p>
    <p>At 25 bp the sweep trailed cash on full-period growth and Sharpe. It led under all three ticker models, which charge relatively little for SHY. These are scenarios, not measured fills.</p>""",
    )
    cap = data["capacity"]
    bind = data["binding"]
    caprows = [
        [
            s,
            num(v[0], 1),
            num(v[1], 2),
            num(v[2], 2),
            num(v[3], 2),
            num(v[4]),
            num(v[5]),
            int(v[6]),
        ]
        for s, v in zip(SYMS, cap, strict=True)
    ]
    page(
        "The reserve sets the tightest limit",
        "08     /     Liquidity and sizing",
        f"""
    <p class="lead">SHY was the binding fund, not oil or a sector ETF. Its largest order exceeded half of portfolio value. A fund can be cheap to trade per dollar and still absorb the largest share of available volume.</p>
    {table("Always swept Mix. Dollar amounts in millions; costs in round-trip bp", "ETF|ADV20|Peak %|AUM med.|AUM day|CS|AR|Tier", caprows, "", (SYMS.index(bind[0]) + 1,))}
    <p class="note">ADV20 is the median of trailing 20-session mean adjusted close times volume, lagged one day. Peak is the largest absolute order as a share of opening wealth. CS and AR are means of daily spread proxies, not traded-weight averages. Tier is an assumption, not a quote.</p>
    <h3>Two ways to apply a 1% participation screen</h3>
    <p>Divide 1% of median dollar volume by the peak order fraction. This gives ${cap[10][2]:.2f} million for SHY. Pair each day's order with that day's lagged volume instead, and the tightest limit falls to ${cap[10][3]:.2f} million. The binding trade was initial funding on {bind[1]}: {100 * bind[2]:.0f}% of the account against ${bind[3]:.2f} million in prior daily volume.</p>
    <p>This is a screen on each day's assets, not a starting-capital guarantee. It assumes access to daily volume, not opening-auction volume. Adjusted dollars may differ from actual historical dollars. Neither creation activity nor a primary-market execution route is observed.</p>
    <h3>Costs that vary by ticker</h3>
    <p>CS uses adjacent daily ranges (Corwin and Schultz, 2012). AR compares the first close with both midranges (Abdi and Ranaldo, 2017). We average the latest 20 completed pairs, setting negative estimates to zero. Volatility and censoring can inflate them. Treat these as stress proxies, not literal upper bounds.</p>
    <p>Size adds half the trailing 20-session daily return volatility times the square root of order dollars divided by ADV20 to half the tier spread per side. We hold opening scale at $1 million for this scenario. Neither the coefficient nor the tiers were fitted to trades.</p>""",
    )

    def inference(isgate):
        out = []
        for w in WINDOWS:
            for name, k in (
                [("Mix", "MG-MS"), ("B", "BG-BS")]
                if isgate
                else [("Mix", "MS-M0"), ("B", "BS-B0")]
            ):
                row = [w, name]
                for j, (a, lo, hi, p) in enumerate(boot[w + " " + k]):
                    prec = 3 if j == 1 else 2
                    row.extend(
                        [num(a, prec), f"[{num(lo, prec)}, {num(hi, prec)}]", num(p, 4)]
                    )
                out.append(row)
        # Split into growth/Sharpe and drawdown panels to keep the intervals readable.
        return out

    sweep = inference(False)
    gates = inference(True)
    both = [
        [r[0], r[1] + (" gate" if j >= 6 else " sweep"), *r[2:8]]
        for j, r in enumerate(sweep + gates)
    ]
    dd = [[a[0], a[1], *a[8:], *b[8:]] for a, b in zip(sweep, gates, strict=True)]
    page(
        "What survives resampling?",
        "09     /     Statistical uncertainty",
        f"""
    <p class="lead">The full-sample interval allows a loss or a gain above one point a year. The favorable late window is not an independent experiment.</p>
    {fig(5, "intervals", "Mix sweep minus cash: CAGR difference and paired 95% interval (points)")}
    {table("Paired effects. Sweep minus cash, then gate minus sweep", "Window|Contrast|CAGR pp|95% interval|p|Sharpe|95% interval|p", both, "two tight", (5, 11), (3, 5, 7, 9, 11))}
    {table("Maximum drawdown differences in points. Positive means a shallower loss", "Window|Book|Sweep vs cash|95% interval|p|Gate vs sweep|95% interval|p", dd, "two tight", (5,), (3, 5))}
    <p class="note">For each window, resample net daily returns together in 5,000 circular stationary bootstrap paths with mean block length 20. Each interval uses percentile endpoints. The two-sided p compares the absolute observed difference with absolute centered bootstrap errors, with a plus-one correction. Monte Carlo seed: 20261228.</p>
    <p>Percentile intervals and centered tests need not agree when errors are asymmetric, as with the early gate estimates. No p-value adjusts for multiple comparisons. Drawdown is path dependent: the resampled order can change both the peak and trough. None of the drawdown intervals excludes zero.</p>""",
    )
    ds = []
    for key, v in data["dsr"].items():
        w, n = key.split()
        ds.append([w, n, *[num(x, 4) for row in v for x in row]])
    page(
        "A favorable ratio is not a policy test",
        "10     /     Specification risk",
        f"""
    <p class="lead">A portfolio can have a high probability of clearing a Sharpe hurdle and still provide weak evidence for changing the reserve. The two tests ask different questions.</p>
    <p>The paired test holds the signals constant. The deflated Sharpe ratio (DSR) instead compares the entire portfolio with a selection-adjusted benchmark. Much of the return is shared across policies, so a high DSR for each says little about their difference.</p>
    <h3>Accounting for the search</h3>
    <p>The reference grid crosses two, three or four A slots, 12%, 15% or 18% target volatility, B entry thresholds of three, five or ten, and two reserve choices. The resulting 54 Mix Sharpes have a full-period median of {data["grid_median"][0]:.3f} and sample deviation of {data["grid_std"][0]:.4f}. In the late window those values are {data["grid_median"][1]:.3f} and {data["grid_std"][1]:.4f}.</p>
    {table("Mix DSR by trial count. Left four: grid dispersion. Right four: fixed 0.20", "Window|N|Cash|Sweep|Gate|Band|Cash|Sweep|Gate|Band", ds, "tight", (5, 11), (7,))}
    <p class="note">The same four portfolios are scored at each hypothetical count. N = 55 adds the gate to the grid, 56 adds the band and 62 charges six symbol-cost Mix variants. N = 69 also charges the standalone B gate and six A or B cost runs. N = 100 is a stress case. Prior flat-rate checks were already explored outside the original grid.</p>
    <h3>What the adjustment does not cover</h3>
    <p>The grid is correlated, the split has been inspected, and the original research process was not registered. No count captures every abandoned idea. We retain the original dispersion for comparability and show a wider assumed dispersion alongside it. Neither provides an estimate of the probability of success in a new period.</p>
    <div class="call">For the policy decision, the key comparison is the full-period paired change in Mix Sharpe: {boot["Full MS-M0"][1][0]:.3f}, with a 95% interval of {boot["Full MS-M0"][1][1]:.3f} to {boot["Full MS-M0"][1][2]:.3f}. The portfolio-level DSR cannot remove that uncertainty.</div>""",
    )
    page(
        "What a backtest should disclose",
        "11     /     Interpretation",
        f"""
    <p class="lead">Consider a profitable year. In 2023 the reversal sleeve with a permanent reserve earned {total("BS", "2023")}%. Its equity holdings contributed only {m["BS"]["2023"]["contribution"][3]:.2f} points before the trading bill. A manager evaluating the entry signal needs both numbers.</p>
    <h3>Where this fits</h3>
    <p>Sharpe (1992) distinguishes asset-class exposure from selection. Here the holdings are known, so the accounting can be done directly. The trend rule borrows from time-series momentum and volatility management (Moskowitz, Ooi and Pedersen, 2012; Moreira and Muir, 2017). Wilder's smoothing and the short-horizon pullback design follow Wilder (1978) and Connors and Alvarez (2009). The contribution is not a new entry signal.</p>
    <p>SHY owns short Treasury bonds, not deposits (iShares, fund fact sheet). Its distributions and price changes both enter its adjusted return. Bond prices can fall when yields rise, even if the issuer pays as promised (SEC, Investor Bulletin). This is the duration risk in using a bond fund as the default destination for idle cash. The data cannot separate coupon income from repricing.</p>
    <h3>Three checks for an investment committee</h3>
    <p><b>Measure unused capital, not just days without a trade.</b> In the late period B targeted no equities on {expo["flat"]:.1f}% of sessions. Counting partly occupied slots raised its average idle fraction to {expo["idle"]:.1f}%. The second number describes how much capital the reserve policy controls.</p>
    <p><b>Ask for the same signals with a different reserve.</b> The late B growth gap was {late[0]:.2f} points, or {100 * late[0] / m["BS"]["Late"]["growth"]:.1f}% of the swept CAGR. That ratio is not the fraction of profits earned by SHY. The linked ledger and the change in terminal wealth answer different questions.</p>
    <p><b>Price the round trip into and out of the reserve.</b> Sweeping raised late B turnover from {turn("B0", "Late"):.2f}x to {turn("BS", "Late"):.2f}x. In the Mix, drift accounted for only {100 * m["MS"]["Late"]["turn"][2] / turn("MS", "Late"):.1f}% of swept turnover. A wider tolerance for small trades cannot remove the need to fund a new position.</p>
    <h3>What remains unknown</h3>
    <p>The 12 funds are survivors. There is no dated universe, independent distribution tape, bill series, tax record or auction book. B closed {data["closed"]} trades, and the sample covers one pronounced Treasury selloff. A prospective comparison would freeze the selection and cash rules, credit the account's actual cash rate and measure executable costs.</p>
    <div class="call"><b>Conclusion.</b> Report the reserve as a separate position, with its own return, turnover and funding limit. A better parking spot can improve a backtest without improving the equity signal.</div>""",
    )
    bridge = []
    for w in WINDOWS:
        for k, v, book in (("BS", "B0", "B"), ("MS", "M0", "Mix")):
            delta = [
                x - y
                for x, y in zip(
                    m[k][w]["contribution"], m[v][w]["contribution"], strict=True
                )
            ]
            legs = [delta[0] + delta[3], delta[1], delta[2], delta[4], sum(delta[5:])]
            assert abs(sum(legs) - gap(k, v, w, "total")) < 1e-10
            bridge.append(
                [
                    w,
                    book,
                    *[num(z, 3) for z in legs],
                    num(sum(legs), 3),
                    num(gap(k, v, w), 3),
                ]
            )
    page(
        "From gross returns to the policy effect",
        "12     /     Technical appendix",
        f"""
    {table("Change per $100 when switching from cash to SHY, plus the CAGR change", "Window|Book|Equity|Macro|A SHY|Reserve|Fees|Net|CAGR pp", bridge, "two", (3, 6), (3, 5))}
    <p class="note">Subtract the cash ledger from the swept ledger. Net sums the first five dollar columns. Fee changes enter with their sign. CAGR is the difference of annualized rates, not the sum of these dollar amounts.</p>
    <p>The early B reserve earned money, but the extra fees exceeded its contribution. The nonreserve columns change because account values diverge despite identical equity targets.</p>
    <h3>Data and clock</h3>
    <p>Alpaca SIP daily bars, adjustment = all, span November 1, 2016 to December 24, 2026. The common calendar contains 2,551 sessions, including 293 for warmup. Ratios of adjusted prices proxy total returns. No dividends are added again. The snapshot is not a point-in-time vintage. Month changes use calendar dates only.</p>
    <p>Initialize RSI gains and losses with the means of the positive and negative parts of the first two close changes, each as a magnitude. Thereafter average each prior state with the newest one-day gain or loss. RSI is 100 times smoothed gain divided by their sum; zero loss gives 100, except a subsequent flat pair gives 50. All averages include the signal close. A breaks ties in SPY, QQQ, IWM, TLT, GLD, XLE, XLK, XLF, XLV, XLI, USO order.</p>
    <p>At the open, mark old units, then apply the sum of absolute ETF weight gaps times per-side costs to opening wealth. Allocate what remains to targets. This models fractional, simultaneous fills, not tradable orders conditional on seeing the auction print. CAGR = (ending wealth / starting wealth)^(252 / sessions) - 1.</p>
    <h3>Estimator details</h3>
    <p>For CS, shift day two's range by the smallest additive amount needed to include the first close. Let b be the root sum of squared log ranges and g the joint log range. Set a = max(0, (b - g) / (sqrt(2) - 1)). The spread is 2 tanh(a / 2). For AR, use unshifted log midranges u and v and the first log close x. The spread is 2 sqrt(max(0, (x - u)(x - v))).</p>
    <p>For DSR, let s be daily Sharpe, b the daily hurdle and T the sample size. Apply the normal CDF to (s - b) sqrt((T - 1) / (1 - skew s + (kurtosis - 1) s² / 4)). Use population moments, Pearson kurtosis and the Bailey and López de Prado expected maximum.</p>
    <p class="note">For N trials the annual hurdle is the cross-trial deviation times a weighted average of standard normal quantiles at 1 - 1/N and 1 - 1/(eN). The second weight is Euler's constant and the first is its complement. Divide by the square root of 252 for daily units.</p>""",
    )
    page(
        "Replication and references",
        "13     /     Research record",
        f"""
    <h3>What can be reproduced</h3>
    <p>The companion Python code rebuilds the targets, dollar contributions, costs, uncertainty tables and figures without contacting a broker. It requires the exact Alpaca SIP daily snapshot. The code checks the file digest before computing results. The vendor bars are not redistributed; newly downloaded histories may contain revisions.</p>
    <p>A second ledger marks units and residual cash each day. The tests also change prices and volume on and after selected execution dates. Those changes cannot alter the instructions already set at the preceding close.</p>
    <p class="note"><b>Input fingerprint / SHA-256</b><br><code>{data["digest"]}</code></p>
    <h3>Resampling and study status</h3>
    <p>Stationary bootstrap blocks (Politis and Romano, 1994) start uniformly and continue to the next session with probability 0.95, wrapping at the window end. Resample the return pairs, not the signal histories. This preserves local dependence but not the calendar sequence of regimes.</p>

    <p>The 126-session rule, two-point band, cost specifications and inference procedure were fixed locally before these extensions were run. The earlier results, including 2022, were known. This record is not an external preregistration or a validation sample.</p>
    <h3>References</h3>
    <div class="refs">
    <p>Abdi, F. and A. Ranaldo (2017). A Simple Estimation of Bid-Ask Spreads from Daily Close, High, and Low Prices. <i>Review of Financial Studies</i> 30, 4437-4480.</p>
    <p>Alpaca. <a href="https://docs.alpaca.markets/us/reference/stockbars">Historical stock bars</a>. Market Data API v2, SIP daily bars, all adjustments.</p>
    <p>Bailey, D. H. and M. López de Prado (2014). The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting, and Non-Normality. <i>Journal of Portfolio Management</i> 40, 94-107.</p>
    <p>Connors, L. and C. Alvarez (2009). <i>Short Term Trading Strategies That Work.</i> TradingMarkets.</p>
    <p>Corwin, S. A. and P. Schultz (2012). A Simple Way to Estimate Bid-Ask Spreads from Daily High and Low Prices. <i>Journal of Finance</i> 67, 719-760.</p>
    <p>iShares. <a href="https://www.ishares.com/us/literature/fact-sheet/shy-ishares-1-3-year-treasury-bond-etf-fund-fact-sheet-en-us.pdf">iShares 1-3 Year Treasury Bond ETF</a>. SHY fund fact sheet.</p>
    <p>Moreira, A. and T. Muir (2017). Volatility-Managed Portfolios. <i>Journal of Finance</i> 72, 1611-1644.</p>
    <p>Moskowitz, T. J., Y. H. Ooi and L. H. Pedersen (2012). Time Series Momentum. <i>Journal of Financial Economics</i> 104, 228-250.</p>
    <p>Politis, D. N. and J. P. Romano (1994). The Stationary Bootstrap. <i>JASA</i> 89, 1303-1313.</p>
    <p>Sharpe, W. F. (1992). Asset Allocation: Management Style and Performance Measurement. <i>Journal of Portfolio Management</i> 18, 7-19.</p>
    <p>U.S. Securities and Exchange Commission. <a href="https://www.investor.gov/sites/default/files/ib_interestraterisk.pdf">Interest Rate Risk: When Interest Rates Go Up, Prices of Fixed-Rate Bonds Fall.</a> Investor Bulletin.</p>
    <p>Wilder, J. W. (1978). <i>New Concepts in Technical Trading Systems.</i> Trend Research.</p></div>""",
    )
    style = Path(__file__).with_name("paper.css").read_text()
    doc = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>'
        + TITLE
        + '</title><meta name="author" content="Cody Wong"><meta name="description" content="'
        + escape(abstract)
        + '"><meta name="keywords" content="'
        + KEYWORDS
        + '"><style>'
        + style
        + "</style></head><body>"
        + "".join(pages)
        + "</body></html>"
    )
    (folder / "paper.html").write_text(doc)
    (folder / "tables.json").write_text(json.dumps(tables, indent=2) + "\n")
    print(
        len(tables),
        "tables",
        sum(len(t["cells"]) - 1 for t in tables),
        "rows",
        len(charts),
        "SVG figures",
    )
    if make_pdf:
        from weasyprint import HTML

        pdf = HTML(string=doc).render()
        print("pages", len(pdf.pages))
        pdf.write_pdf(folder / "quantpedia_2027_v2_submission.pdf")


if __name__ == "__main__":
    build(sys.argv[1], "--no-pdf" not in sys.argv)
