"""Mean age of women at the birth of their first child, 2003 (or first year available) -> 2024. Dumbbell + pram.
Usage: python eu_mothers_age.py [--data eu_mothers_age_2003_2024.csv] [--fmt ig_tall] [--theme light] [--highlight Croatia]
Data: Eurostat demo_find (AGEMOTH1). CSV columns: geo,country,y0,age0,y1,age1,change
"""
import os, sys, argparse, csv
try:
    import brand as B
except ImportError:
    _d = os.path.dirname(os.path.abspath(__file__)); _c = [os.environ.get("EUMD_BRAND_DIR", ""), "/mnt/project"]
    while True:
        _c += [_d, os.path.join(_d, "brands", "eumd"), os.path.join(_d, "brand")]
        if os.path.dirname(_d) == _d: break
        _d = os.path.dirname(_d)
    _p = next((p for p in _c if p and os.path.isfile(os.path.join(p, "brand.py"))), None)
    if not _p: sys.exit("brand.py not found - run install_brand.py once from the folder that contains brand.py")
    sys.path.insert(0, _p); import brand as B
from matplotlib.patches import Circle, Wedge

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--data", default=os.path.join(HERE, "eu_mothers_age_2003_2024.csv"))
ap.add_argument("--fmt", default="ig_tall")
ap.add_argument("--theme", default="light")
ap.add_argument("--highlight", default="Croatia")      # "none" = no highlighted country
ap.add_argument("--out", default="eu_mothers_age")
a = ap.parse_args()
B.set_theme(a.theme)
if a.fmt not in B.SIZES:
    sys.exit(f"unknown --fmt {a.fmt}; options: {', '.join(B.SIZES)}")

# ---- Data + checks ---------------------------------------------------------------------------
rows = []
with open(a.data, encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        rows.append(dict(geo=r["geo"], name=r["country"], y0=int(r["y0"]), a0=float(r["age0"]),
                         y1=int(r["y1"]), a1=float(r["age1"]), ch=float(r["change"])))
for r in rows:   # change must match the two values (tolerance: source series is unrounded)
    assert abs((r["a1"] - r["a0"]) - r["ch"]) <= 0.11, (r["name"], r["a1"] - r["a0"], r["ch"])
countries = [r for r in rows if r["geo"] != "EU27_2020"]
assert len(countries) == 27, len(countries)
END = max(r["y1"] for r in rows)
BASE = min(r["y0"] for r in rows)
rows.sort(key=lambda r: (-r["a1"], r["geo"] != "EU27_2020"))      # EU row above countries with the same value
hl = None if a.highlight.lower() in ("", "none", "off") else a.highlight.lower()

with open(a.out + ".csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["geo", "country", "first_year", "age_first_year", "year", "age", "change"])
    for r in rows: w.writerow([r["geo"], r["name"], r["y0"], r["a0"], r["y1"], r["a1"], r["ch"]])

# ---- Layout ------------------------------------------------------------------------------------
fig, ax = B.canvas(a.fmt)
W, H = fig.brand_size
m = B.margin(W)
y = B.header(ax, "First-time mothers\nare getting older",
             f"Mean age of women at the birth of their first child in the EU,\n{BASE} (or first year available) to {END}")

def pram(x, yc, r, col, z=6):
    """Small pram: bowl, hood, handle, two wheels. (x, yc) = centre of the bowl."""
    ax.add_patch(Wedge((x, yc), r, 0, 180, facecolor=col, edgecolor="none", zorder=z))           # bowl (lower half)
    ax.add_patch(Wedge((x - r * 0.08, yc - r * 0.08), r * 0.92, 180, 270, facecolor=col,
                       edgecolor="none", zorder=z))                                              # hood
    ax.plot([x + r * 0.95, x + r * 1.35], [yc, yc - r * 0.7], color=col, lw=max(1.5, r * 0.18),
            solid_capstyle="round", zorder=z)                                                    # handle
    for dx in (-0.5, 0.5):
        ax.add_patch(Circle((x + dx * r, yc + r * 1.2), r * 0.24, facecolor=col, edgecolor="none", zorder=z))

def ring(x, yc, r, col, z=6):
    ax.add_patch(Circle((x, yc), r, facecolor=B.GROUND, edgecolor=col, lw=2, zorder=z))

# mini legend: o first year  ->  pram 2024
ly = y + 6
ring(m + 8, ly, 7, B.TEXT_SOFT)
t1 = f"first year ({BASE} or later)"
ax.text(m + 24, ly, t1, fontsize=B.pt(17), color=B.TEXT, va="center", zorder=6)
x2 = m + 24 + B._text_w(ax, t1, 17) + 22
ax.annotate("", xy=(x2 + 40, ly), xytext=(x2, ly), arrowprops=dict(arrowstyle="-|>", color=B.MUTED, lw=1.6))
pram(x2 + 66, ly - 3, 11, B.HIGHLIGHT)
ax.text(x2 + 90, ly, str(END), fontsize=B.pt(17), color=B.TEXT, va="center", zorder=6)
y = ly + 30

note = (f"Year in brackets = first year with data · change since that year; bold = +3 years or more since {BASE} · "
        "dashed line = EU average " + str(END))
top, bot = B.content_top(y, gap=4) + 26, B.footer_top(ax, note) - 6      # +26: room for the age axis labels
n = len(rows)
rh = (bot - top) / n
fs = max(11, min(rh * 0.5, 17))
lab_w = max(B._text_w(ax, f'{r["name"]} ({r["y0"]})' if r["y0"] != BASE else r["name"], fs, "bold") for r in rows) + 16
ch_w = B._text_w(ax, "change", fs) + 10
x0, x1 = m + lab_w, W - m - ch_w - 64          # 64 px: room for the 2024 value label
lo, hi = 24.0, 32.5
sx = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)

# axis: ticks + labels at the top
for t in range(24, 33):
    ax.plot([sx(t), sx(t)], [top - 4, bot], color=B.LINE, lw=0.8, zorder=1)
    ax.text(sx(t), top - 12, str(t), ha="center", va="bottom", fontsize=B.pt(fs * 0.9), color=B.MUTED, zorder=6)
ax.text(x0 - 24, top - 12, "age", ha="right", va="bottom", fontsize=B.pt(fs * 0.9), color=B.MUTED, zorder=6)
ax.text(W - m, top - 12, "change", ha="right", va="bottom", fontsize=B.pt(fs * 0.9), color=B.MUTED, zorder=6)

# EU reference line
eu = next(r for r in rows if r["geo"] == "EU27_2020")
ax.plot([sx(eu["a1"])] * 2, [top - 4, bot], color=B.TEXT_SOFT, lw=1.2, ls=(0, (3, 3)), zorder=2)

pr = rh * 0.26
for i, r in enumerate(rows):
    yc = top + (i + 0.5) * rh
    is_eu, is_hl = r["geo"] == "EU27_2020", hl is not None and r["name"].lower() == hl
    B.row_band(ax, m - 10, W - m + 10, yc, rh, i, highlight=is_hl)
    lab = r["name"] if r["y0"] == BASE else f'{r["name"]} ({r["y0"]})'
    ax.text(x0 - 12, yc, lab, ha="right", va="center", fontsize=B.pt(fs),
            fontweight="bold" if (is_eu or is_hl) else "normal", color=B.TEXT, zorder=6)
    col = B.TEXT if is_eu else B.HIGHLIGHT
    xa, xb = sx(r["a0"]), sx(r["a1"])
    ax.plot([xa + pr * 0.7, xb - pr * 1.2], [yc, yc], color=B.MUTED, lw=1.6, solid_capstyle="round", zorder=3)
    ring(xa, yc, pr * 0.62, B.TEXT_SOFT)
    pram(xb, yc - pr * 0.25, pr, col)
    ax.text(xb + pr * 1.6, yc, f'{r["a1"]:.1f}', ha="left", va="center", fontsize=B.pt(fs * 0.92),
            fontweight="bold", color=B.TEXT, zorder=6)
    strong = r["y0"] == BASE and r["ch"] >= 3.0
    ax.text(W - m, yc, f'+{r["ch"]:.1f}', ha="right", va="center", fontsize=B.pt(fs * 0.92),
            fontweight="bold" if strong else "normal",
            color=B.TEXT if strong else (B.MUTED if r["y0"] != BASE else B.TEXT_SOFT), zorder=6)

B.footer(ax, f"Source: Eurostat (demo_find), data for {END}", note=note)
B.save(fig, a.out + ".png")
