"""Deterministic scatter plot with a number key for coincident operating points."""

from __future__ import annotations

import math
from html import escape

from .schema import Row

DISPLAY = {
    "pair": "Pair separation",
    "entropy": "Entropy / price",
    "voi": "One-step value",
    "voi2": "Two-step value",
    "margin": "Expected margin",
    "path": "Path first",
    "regions": "Region pairs",
    "random": "Random",
    "mlp": "MLP ranker",
    "linear": "Linear ranker",
    "read_all": "Read all",
    "cheap": "Cheap only",
    "optimal": "Exact DP",
    "lookahead": "One step",
}


def cost_plot(results: Row, backend: str, seed: int) -> str:
    prefix = f"{seed}/base/"
    points = [
        (name, results[f"{prefix}{name}/decision"])
        for name in DISPLAY
        if f"{prefix}{name}/decision" in results
    ]
    maximum = max(1, math.ceil(max(row["price"] for _, row in points)))
    axis = "#506477"
    ink = "#142d42"
    paper = "#ffffff"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 590" width="1120" height="590" role="img" aria-labelledby="title desc">',
        '<title id="title">Paid acquisition versus answer coverage</title>',
        '<desc id="desc">Each number identifies a policy in the table. Overlapping points have separate numbered callouts. All requests contribute to cost.</desc>',
        f'<rect width="1120" height="590" fill="{paper}"/>',
        '<g font-family="Helvetica Neue, Arial, sans-serif" font-size="15" style="font-variant-numeric:tabular-nums">',
    ]

    def text(
        x: float,
        y: float,
        value: str,
        size: int = 15,
        color: str = ink,
        anchor: str = "start",
        weight: int = 400,
    ) -> None:
        parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" fill="{color}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{escape(value)}</text>'
        )

    def line(
        x: float, y: float, x2: float, y2: float, color: str = "#dce6eb", width: float = 1
    ) -> None:
        parts.append(
            f'<path d="M{x:.1f} {y:.1f} L{x2:.1f} {y2:.1f}" stroke="{color}" stroke-width="{width}" fill="none"/>'
        )

    def dot(x: float, y: float, r: float, color: str) -> None:
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}"/>')

    text(44, 46, "What does an answer cost?", 30, ink, weight=700)
    text(
        45,
        76,
        f"Track N   /   {backend}   /   seed {seed}   /   {points[0][1]['n']} held-out workflows   /   decision rule",
        17,
        axis,
    )
    text(46, 121, "Answer coverage", 15, axis, weight=600)
    for i in range(6):
        y = 488 - i * 68
        line(96, y, 610, y)
        text(82, y + 5, f"{i * 20}%", 14, axis, "end")
    for i in range(0, maximum + 1, max(1, math.ceil(maximum / 6))):
        x = 96 + 514 * i / maximum
        line(x, 148, x, 488)
        text(x, 513, str(i), 14, axis, "middle")
    line(96, 148, 96, 488, axis)
    line(96, 488, 610, 488, axis)
    text(353, 548, "Mean paid price per request", 16, ink, "middle", 600)
    text(672, 120, "Policy", 14, axis, weight=600)
    for x, title in [(932, "Price"), (1013, "Cover"), (1090, "Bad / N")]:
        text(x, 120, title, 14, axis, "end", 600)
    line(665, 133, 1094, 133)
    placed: list[tuple[float, float]] = []
    xy = [(96 + 514 * r["price"] / maximum, 488 - 340 * r["coverage"]) for _, r in points]
    labels = []
    for i, (name, row) in enumerate(points):
        color = {"pair": "#007d70", "entropy": "#b1441d", "read_all": "#3d52ad"}.get(name, axis)
        baseline = 158 + (31 if len(points) > 9 else 40) * i
        dot(683, baseline - 5, 11, color)
        text(683, baseline - 1, str(i + 1), 13, paper, "middle", 600)
        text(703, baseline, DISPLAY[name], 15, ink, weight=600 if i < 2 else 400)
        text(932, baseline, f"{row['price']:.2f}", 15, ink, "end")
        text(1013, baseline, f"{row['coverage']:.1%}", 15, ink, "end")
        text(1090, baseline, f"{row['marginal']:.1%}", 15, ink, "end")
        line(665, baseline + 14, 1094, baseline + 14)
        x, y = xy[i]
        candidates = [
            (x + d * math.cos(k * math.pi / 12), y + d * math.sin(k * math.pi / 12))
            for d in range(24, 270, 10)
            for k in range(24)
        ]
        a, b = next(
            (a, b)
            for a, b in candidates
            if 111 <= a <= 626
            and 142 <= b <= 477
            and all(math.hypot(a - u, b - v) > 26 for u, v in placed)
            and all(math.hypot(a - u, b - v) > 18 for u, v in xy)
        )
        placed.append((a, b))
        line(x, y, a, b, color, 1.25)
        labels.append((a, b, color, str(i + 1)))
    for x, y in xy:
        dot(x, y, 4.2, ink)
    for a, b, color, label in labels:
        dot(a, b, 11, color)
        text(a, b + 4, label, 13, paper, "middle", 600)
    text(668, 535, "A dot may represent several policies.", 14, axis)
    text(668, 557, "Bad / N counts wrong answers over all requests.", 14, axis)
    parts.append("</g></svg>")
    return "\n".join(parts) + "\n"
