"""Self-contained SVG charts from unrounded ledger results."""

from html import escape

INK = "#112d43"
TEAL = "#087069"
OCHRE = "#b34b29"
MUTED = "#506778"
RULE = "#cdd9df"
BLUE = "#4978a6"


class Plot:
    def __init__(self, height, title):
        self.h = height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="680" height="{height}" viewBox="0 0 680 {height}"><title>{escape(title)}</title>'
        ]

    def text(self, x, y, value, size=12, fill=MUTED, anchor="middle", bold=False):
        self.parts.append(
            f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{600 if bold else 400}" font-family="Inter,Arial,sans-serif" fill="{fill}">{escape(str(value))}</text>'
        )

    def line(self, x, y, x2, y2, color=RULE, width=1):
        self.parts.append(
            f'<path d="M{x},{y} L{x2},{y2}" stroke="{color}" stroke-width="{width}" fill="none"/>'
        )

    def rect(self, x, y, w, h, fill):
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'
        )

    def dot(self, x, y, r, color=INK):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>')

    def legend(self, x, y, color, s):
        self.rect(x, y - 10, 11, 11, color)
        self.text(x + 17, y, s, 12, INK, "start", True)

    def svg(self):
        return "".join(self.parts) + "</svg>"


def graphics(data):
    m = data["metrics"]
    years = [str(i) for i in range(2018, 2027)]

    def x(j):
        return 71 + j * 70.5

    p = Plot(
        198,
        "Reversal sleeve: net annual return change from sweeping idle cash into SHY",
    )
    for v in (-4, -2, 0, 2, 4):
        y = 87 - 16 * v
        p.text(28, y + 4, v, 12, MUTED, "end")
        p.line(37, y, 665, y, INK if v == 0 else RULE)
    for j, yr in enumerate(years):
        v = m["BS"][yr]["total"] - m["B0"][yr]["total"]
        y = 87 - 16 * v
        color = TEAL if v >= 0 else OCHRE
        p.rect(x(j) - 18, min(y, 87), 36, abs(y - 87), color)
        baseline = y + (-6 if v > 0 else 15)
        p.rect(x(j) - 23, baseline - 11, 46, 13, "#ffffff")
        p.text(x(j), baseline, f"{v:+.2f}", 13, color, bold=True)
        p.text(x(j), 190, yr, 13, INK)
    gain = p.svg()
    p = Plot(257, "B sweep: equity, reserve and fee contributions with net return dots")
    p.legend(40, 15, BLUE, "Equities")
    p.legend(180, 15, TEAL, "SHY reserve")
    p.legend(355, 15, OCHRE, "Fees")
    p.dot(507, 11, 4.7)
    p.text(520, 15, "Net return", 12, INK, "start", True)
    for v in (-5, 0, 5, 10):
        y = 165 - v * 10
        p.line(37, y, 665, y, INK if v == 0 else RULE)
        p.text(28, y + 4, v, 12, MUTED, "end")
    for j, yr in enumerate(years):
        row = m["BS"][yr]
        a = row["contribution"]
        up = down = 0.0
        for val, color in zip(
            (a[3], a[4], sum(a[5:])), (BLUE, TEAL, OCHRE), strict=True
        ):
            if val >= 0:
                up += val
                top = up
            else:
                top = down
                down += val
            p.rect(x(j) - 19, 165 - top * 10, 38, abs(val) * 10, color)
        y = 165 - row["total"] * 10
        p.dot(x(j), y, 6.2, "white")
        p.dot(x(j), y, 4.4)
        p.text(x(j), 251, yr, 13, INK)
    stack = p.svg()
    p = Plot(157, "Percent of sessions with a positive prior 126-session SHY return")
    for v in (0, 50, 100):
        y = 119 - v * 0.9
        p.line(39, y, 665, y)
        p.text(31, y + 4, v, 12, MUTED, "end")
    for j, yr in enumerate(years):
        v = data["exposure"][yr]["gate"]
        p.rect(x(j) - 18, 119 - v * 0.9, 36, v * 0.9, TEAL)
        p.text(x(j), 112 - v * 0.9, f"{v:.1f}", 13, INK, bold=True)
        p.text(x(j), 146, yr, 13, INK)
    timing = p.svg()
    p = Plot(204, "Change in Mix CAGR at the same round-trip cost for both books")
    p.legend(53, 15, OCHRE, "Early")
    p.legend(188, 15, TEAL, "Late")
    p.legend(320, 15, INK, "Full")
    for n in (-1, 0, 1, 2):
        y = 121 - n * 40
        p.line(44, y, 655, y, INK if n == 0 else RULE)
        p.text(32, y + 4, n, 12, MUTED, "end")
    for bp in (0, 5, 8, 10, 15, 20, 25):
        p.text(51 + bp * 23.8, 189, bp, 12, INK)
    for window, color in zip(
        ("Early", "Late", "Full"), (OCHRE, TEAL, INK), strict=True
    ):
        prev = None
        for bp in (0, 5, 8, 10, 15, 25):
            costs = data["costs"][window]
            v = costs["MS"][str(bp)][0] - costs["M0"][str(bp)][0]
            u, y = 51 + bp * 23.8, 121 - v * 40
            if prev:
                p.line(*prev, u, y, color, 2.6)
            p.dot(u, y, 4, color)
            prev = u, y
    cost = p.svg()
    p = Plot(184, "Sweep minus cash: percentile interval for annual growth of the Mix")

    def xp(v):
        return 251 + v * 154

    for t in (-1, -0.5, 0, 0.5, 1, 1.5, 2, 2.5):
        p.line(xp(t), 11, xp(t), 151, INK if t == 0 else RULE)
        p.text(xp(t), 174, f"{t:g}", 12)
    for j, w in enumerate(("Early", "Late", "Full")):
        a, lo, hi, _ = data["bootstrap"][w + " MS-M0"][0]
        y = 33 + j * 48
        p.text(6, y + 4, w, 14, INK, "start", True)
        p.line(xp(lo), y, xp(hi), y, TEAL, 3)
        for v in (lo, hi):
            p.line(xp(v), y - 6, xp(v), y + 6, TEAL, 2)
        p.dot(xp(a), y, 6)
        p.text(xp(a), y - 11, f"{a:+.2f}", 13, INK, bold=True)
    return {
        "annual": gain,
        "attribution": stack,
        "gate": timing,
        "costs": cost,
        "intervals": p.svg(),
    }
