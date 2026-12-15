"""
EU Meets Data - Who drives the oldest cars in the EU? (average age of passenger cars, 2024)
Data: ACEA, Vehicles on European Roads (January 2026), table 'Cars by age' - car_age_eu_2024.csv

    py car_age_eu.py                       # both formats: car_age_eu_ig_post.png + car_age_eu_x_post.png
    py car_age_eu.py --fmt x_post          # one format only
    py car_age_eu.py --theme navy --highlight Greece
"""
import os, sys, csv
HERE = os.path.dirname(os.path.abspath(__file__))
try:
    import brand as B
except ImportError:                                   # fallback: look for brand.py in parent folders
    d = HERE
    while d != os.path.dirname(d):
        if os.path.isfile(os.path.join(d, "brand.py")):
            sys.path.insert(0, d); break
        d = os.path.dirname(d)
    import brand as B
from matplotlib.patches import FancyBboxPatch, Polygon, Circle

EU_AVG = 12.7                                         # ACEA, EU average (Bulgaria not available)
XMAX = 20                                             # scale 0-20 years
TITLE = "Who drives the oldest cars in the EU?"
SUB = "Average age of passenger cars on the road, in years, 2024"
SOURCE = "Source: ACEA, Vehicles on European Roads (January 2026), data for 2024"
NOTE = ("Example: a car on Greek roads is on average 17.8 years old, i.e. built around 2007 · "
        "Older than 10 years = first registered in 2014 or earlier · Bulgaria: no data")

p = B.parser(data="car_age_eu_2024.csv", fmt="ig_post")
a = B.parse(p)
fmts = [a.fmt] if any(x == "--fmt" or x.startswith("--fmt=") for x in sys.argv[1:]) else ["ig_post", "x_post"]

rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
for r in rows:
    r["avg"] = float(r["avg_age_years"]); r["share"] = float(r["share_10y_plus_pct"])
    tot = int(r["cars_total"]); parts = int(r["cars_0_4y"]) + int(r["cars_5_9y"]) + int(r["cars_10y_plus"])
    assert abs(tot - parts) <= 2, (r["country"], tot, parts)          # France differs by 1 in the source
    assert 0 < r["avg"] < XMAX
assert len(rows) == 26 and "BG" not in {r["code"] for r in rows}      # 27 EU countries minus Bulgaria
rows.sort(key=lambda r: (-r["avg"], r["country"]))


def label(ax, name, x, y, size):
    """Country name with flag when brand.py has country_label (flags folder), plain text otherwise."""
    if hasattr(B, "country_label"):
        return B.country_label(ax, name, x, y, size)
    ax.text(x, y, name, fontsize=B.pt(size), color=B.TEXT, va="center", ha="left", zorder=6)


def car(ax, xf, yc, h, color):
    """Side-view car, front bumper at xf, vertical centre yc, height h (pixels, y down)."""
    L = h * 2.25
    x0 = xf - L
    ax.add_patch(FancyBboxPatch((x0, yc - h * 0.08), L, h * 0.42, boxstyle=f"round,pad=0,rounding_size={h * 0.14}",
                                facecolor=color, edgecolor="none", zorder=7))
    cab = [(x0 + L * 0.18, yc - h * 0.06), (x0 + L * 0.32, yc - h * 0.48), (x0 + L * 0.66, yc - h * 0.48),
           (x0 + L * 0.82, yc - h * 0.06)]
    ax.add_patch(Polygon(cab, closed=True, facecolor=color, edgecolor="none", zorder=7, joinstyle="round"))
    for wx0, wx1 in [(0.30, 0.47), (0.51, 0.67)]:                                        # windows
        ax.add_patch(Polygon([(x0 + L * (wx0 - 0.02), yc - h * 0.10), (x0 + L * (wx0 + 0.03), yc - h * 0.38),
                              (x0 + L * wx1, yc - h * 0.38), (x0 + L * (wx1 + 0.05 if wx1 > 0.6 else wx1), yc - h * 0.10)],
                             closed=True, facecolor=B.GROUND, edgecolor="none", zorder=8))
    for wx in (0.24, 0.76):                                                              # wheels
        ax.add_patch(Circle((x0 + L * wx, yc + h * 0.34), h * 0.19, facecolor=B.TEXT, edgecolor="none", zorder=9))
        ax.add_patch(Circle((x0 + L * wx, yc + h * 0.34), h * 0.07, facecolor=B.GROUND, edgecolor="none", zorder=10))
    return L


def panel(ax, data, x0, x1, y0, row_h, start_i, name_w, share_w, show_axis=True):
    """One column of rows. Track runs from xs to xe (0..XMAX years)."""
    xs = x0 + name_w
    xe = x1 - share_w - 60
    sx = lambda v: xs + (xe - xs) * v / XMAX
    fs = max(15, min(19, row_h * 0.46))
    ch = min(row_h * 0.62, 26)
    # axis ticks + EU line
    top = y0 - 8
    for t in range(0, XMAX + 1, 5):
        ax.plot([sx(t)] * 2, [top + 4, y0 + row_h * len(data)], color=B.LINE, lw=1, zorder=1)
        ax.text(sx(t), top - 6, f"{t}", ha="center", va="bottom", fontsize=B.pt(15), color=B.MUTED, zorder=6)
    ax.text(xe + 12, top - 6, "years", ha="left", va="bottom", fontsize=B.pt(15), color=B.MUTED, zorder=6)
    ax.plot([sx(EU_AVG)] * 2, [top + 4, y0 + row_h * len(data)], color=B.TEXT_SOFT, lw=1.6, ls=(0, (4, 3)), zorder=3)
    ax.text(sx(EU_AVG), top - 6, f"EU {EU_AVG}", ha="center", va="bottom", fontsize=B.pt(15), fontweight="bold",
            color=B.TEXT, zorder=7, bbox=dict(boxstyle="round,pad=0.25", facecolor=B.GROUND, edgecolor="none"))
    ax.text(x1, top - 6, "older than\n10 years", ha="right", va="bottom", fontsize=B.pt(15), color=B.MUTED,
            linespacing=0.95, zorder=6)
    col = B.DATA[1]
    for k, r in enumerate(data):
        yc = y0 + row_h * (k + 0.5)
        B.row_band(ax, x0 - 10, x1 + 10, yc, row_h, start_i + k, highlight=B.is_highlight(a, code=r["code"]))
        label(ax, r["country"], x0, yc, fs)
        ax.plot([xs, xe], [yc + ch * 0.34] * 2, color=B.LINE, lw=2, solid_capstyle="round", zorder=4)   # road
        xf = sx(r["avg"])
        L = ch * 2.25
        ax.plot([xs, xf - L * 0.6], [yc + ch * 0.34] * 2, color=col, lw=5, alpha=0.45,
                solid_capstyle="round", zorder=5)                                                     # trail
        car(ax, xf, yc, ch, col)
        ax.text(xf + 8, yc, f"{r['avg']:.1f}", ha="left", va="center", fontsize=B.pt(fs), fontweight="bold",
                color=B.TEXT, zorder=11, bbox=dict(boxstyle="round,pad=0.12", facecolor=B.GROUND, edgecolor="none",
                                                   alpha=0.9))
        ax.text(x1, yc, f"{r['share']:.0f}%", ha="right", va="center", fontsize=B.pt(fs * 0.92), color=B.TEXT_SOFT,
                zorder=6)


for fmt in fmts:
    fig, ax = B.canvas(fmt)
    w, h = fig.brand_size
    m = B.margin(w)
    y = B.header(ax, TITLE, SUB)
    ybot = B.footer_top(ax, NOTE) - 6
    if B.is_wide(ax):
        half = (len(rows) + 1) // 2
        gap = 70
        cw = (w - 2 * m - gap) / 2
        y0 = y + 34
        row_h = (ybot - y0) / half
        panel(ax, rows[:half], m, m + cw, y0, row_h, 0, 150, 60)
        panel(ax, rows[half:], m + cw + gap, w - m, y0, row_h, half, 150, 60)
    else:
        y0 = y + 40
        row_h = (ybot - y0) / len(rows)
        panel(ax, rows, m, w - m, y0, row_h, 0, 175, 70)
    B.footer(ax, SOURCE, note=NOTE)
    B.save(fig, f"{a.out}_{fmt}.png")
