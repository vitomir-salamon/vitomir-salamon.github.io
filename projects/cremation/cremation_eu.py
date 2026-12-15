"""EU Meets Data - share of deaths followed by cremation, EU countries (latest available year)."""
import os, sys, csv
HERE = os.path.dirname(os.path.abspath(__file__))
d = HERE
while not os.path.isfile(os.path.join(d, "brand.py")) and os.path.dirname(d) != d:
    d = os.path.dirname(d)
sys.path.insert(0, d)
import brand as B
from matplotlib.patches import Rectangle
import matplotlib.pyplot as plt

a = B.cli(data="cremation_eu.csv")
if "--out" not in " ".join(sys.argv) and a.fmt != B.DEFAULT_FMT:
    a.out += "_" + a.fmt                 # every format gets its own file (cremation_eu_x_post.png ...)
rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
assert len(rows) == 27 and {r["code"] for r in rows} == set(B.COUNTRIES), "need all 27 EU countries"
for r in rows:
    r["pct"] = float(r["pct"]) if r["pct"] else None
    assert r["pct"] is None or 0 <= r["pct"] <= 100
rank = {"counted": 0, "estimate": 0, "no_crematorium": 1, "no_data": 2}
rows.sort(key=lambda r: (rank[r["kind"]], -(r["pct"] or 0)))

fig, ax = B.canvas(a.fmt)
w, h = fig.brand_size
m = B.margin(w)
y = B.header(ax, "How many of the dead\nare cremated in the EU?",
             "Cremations as % of all deaths, latest available year\n"
             "e.g. Denmark 88%: 88 of every 100 people who died were cremated")
FIRE = "#F08A3C"                       # cremated (warm orange, from the warm end of B.DATA)
FIRE_IN = "#FFD9A8"                    # urn decoration
URN_COL = "#C8611F"                    # urn: darker shade of the bar colour
SOIL = "#D8CBB8" if B.THEME == "light" else "#5B6B8C"   # buried / other
plt.rcParams["hatch.linewidth"] = 2.0
def legend_row(items, y0, size=16, gap=34):
    """Swatches side by side (not spread over the width); items: (label, face, hatched)."""
    x, sw = m, size * 1.15
    for lab, face, hatched in items:
        ax.add_patch(FancyBboxPatch((x, y0 - sw / 2), sw, sw, boxstyle="round,pad=0,rounding_size=3",
                                    facecolor=face, edgecolor=FIRE if hatched else "none",
                                    hatch="////" if hatched else None, lw=1.2 if hatched else 0, zorder=6))
        t = ax.text(x + sw + 9, y0, lab, fontsize=B.pt(size), color=B.TEXT, va="center", zorder=6)
        x += sw + 9 + t.get_window_extent(fig.canvas.get_renderer()).width + gap
    return y0 + sw / 2 + 16
from matplotlib.patches import FancyBboxPatch
y = legend_row([("Cremated", FIRE, False), ("Buried or other", SOIL, False), ("Estimate", FIRE + "66", True)], y + 8)

note = ("Years differ (2022-2024 for counted data) · cremations counted where they take place · "
        "Germany: rounded figures · Croatia: own estimate from crematorium totals")
top, bot = y + 14, B.footer_top(ax, note) - 8
NCOL = 2 if B.is_wide(ax) else 1      # wide formats (X, YouTube...): two columns, otherwise rows are too small
PER = -(-len(rows) // NCOL)
GAP = 50
colw = (w - 2 * m - GAP * (NCOL - 1)) / NCOL
rh = min((bot - top) / PER, 44)
fs = min(19, rh * 0.56)
NAME_W, VAL_W = 190, 150

URN = [(0.30, 0.00), (0.30, 0.06), (0.17, 0.11), (0.19, 0.15), (0.40, 0.29), (0.50, 0.44), (0.47, 0.58),
       (0.32, 0.70), (0.19, 0.75), (0.19, 0.79), (0.33, 0.81), (0.33, 0.86), (0.20, 0.91), (0.08, 0.93),
       (0.08, 0.97), (0.00, 1.00)]      # right half of the urn profile, y = 0 bottom .. 1 top

def urn(cx, base, hgt, col, ring, z):
    """Urn standing on (cx, base), hgt tall (y grows downwards)."""
    half = [(cx + px * hgt * 0.68, base - py * hgt) for px, py in URN]   # 0.68 = slimmer urn
    pts = half + [(2 * cx - x_, y_) for x_, y_ in reversed(half[:-1])]
    ax.add_patch(Polygon(pts, closed=True, facecolor=col, edgecolor="none", zorder=z))
    ax.add_patch(Rectangle((cx - 0.27 * hgt, base - 0.50 * hgt), 0.54 * hgt, 0.07 * hgt, facecolor=ring,
                           edgecolor="none", zorder=z + 1, clip_on=True))
    ax.add_patch(Rectangle((cx - 0.22 * hgt, base - 0.835 * hgt), 0.44 * hgt, 0.025 * hgt, facecolor=ring,
                           edgecolor="none", zorder=z + 1))

def find_flags():
    """Find <iso>.png flags anywhere under the script folder (also flags\\flags\\ after 'Extract All')."""
    found = {}
    for root, _, files in os.walk(HERE):
        for f in files:
            n, ext = os.path.splitext(f)
            if ext.lower() == ".png" and len(n) == 2 and "flags" in root.lower():
                found.setdefault(n.lower(), os.path.join(root, f))
    if len(found) < 27:
        print(f"WARNING: found {len(found)} of 27 flags - unzip flags.zip next to this script ({HERE})")
    return found
FLAGS = find_flags()

def flag(code, x, yc, fw):
    """National flag (flags/<iso>.png next to the script), fw px wide, 4:3, thin outline."""
    p = FLAGS.get({"EL": "gr"}.get(code, code).lower())
    if not p:
        return
    fh = fw * 0.75
    ax.imshow(plt.imread(p), extent=[x, x + fw, yc + fh / 2, yc - fh / 2], zorder=5, interpolation="lanczos",
              aspect="auto")
    ax.add_patch(Rectangle((x, yc - fh / 2), fw, fh, facecolor="none", edgecolor=B.LINE, lw=0.8, zorder=6))
    ax.set_xlim(0, w); ax.set_ylim(h, 0)

from matplotlib.patches import FancyBboxPatch, Polygon
from matplotlib.colors import to_rgb
ROUNDED = {"DE"}                       # source gives only round numbers -> no decimal
FL, NAME_END, X0 = [], [], []
for i, r in enumerate(rows):
    col, j = divmod(i, PER)
    cx0 = m + col * (colw + GAP)
    x_name, x0, x1 = cx0, cx0 + NAME_W, cx0 + colw - VAL_W
    sc = (x1 - x0) / 100
    yc = top + (j + 0.5) * rh
    B.row_band(ax, cx0 - 10, cx0 + colw + 10, yc, rh, j, highlight=B.is_highlight(a, code=r["code"]))
    FW = rh * 0.80
    flag(r["code"], x_name, yc, FW)
    nt = ax.text(x_name + FW + 9, yc, r["country"], va="center", fontsize=B.pt(fs), color=B.TEXT, zorder=4)
    NAME_END.append(nt.get_window_extent(fig.canvas.get_renderer()).x1 - x0)
    bh = rh * 0.42
    rnd = dict(boxstyle=f"round,pad=0,rounding_size={bh / 2}")
    if r["kind"] == "no_data":
        ax.text(x0, yc, "no recent data", va="center", fontsize=B.pt(fs * 0.85), style="italic",
                color=B.MUTED, zorder=5)
        continue
    ax.add_patch(FancyBboxPatch((x0, yc - bh / 2), x1 - x0, bh, facecolor=SOIL, edgecolor="none", zorder=3, **rnd))
    if r["kind"] == "no_crematorium":
        ax.text(x0 + 14, yc, "no crematorium in the country (cremations take place abroad)", va="center",
                fontsize=B.pt(fs * 0.8), style="italic", color=B.TEXT_SOFT, zorder=5)
        ax.text(x1 + 14, yc, "n/a", va="center", fontsize=B.pt(fs), fontweight="bold", color=B.MUTED, zorder=5)
        continue
    est = r["kind"] == "estimate"
    bw = max(r["pct"] * sc, bh)
    ax.add_patch(FancyBboxPatch((x0, yc - bh / 2), bw, bh, facecolor=(FIRE + "66") if est else FIRE,
                                edgecolor=FIRE if est else "none", hatch="////" if est else None,
                                lw=1.4 if est else 0, zorder=4, **rnd))
    fx = x0 + bw - bh * 0.5
    FL.append((r["code"], fx, x1))
    urn(fx, yc + bh * 0.5 + 1, rh * 0.95, URN_COL, FIRE_IN, 6)
    val = "<1%" if r["pct"] < 1 else (f"{r['pct']:.0f}%" if (est or r["code"] in ROUNDED) else f"{r['pct']:.1f}%")
    t = ax.text(x1 + 14, yc, val, va="center", fontsize=B.pt(fs), fontweight="bold", color=B.TEXT, zorder=5)
    tw = t.get_window_extent(fig.canvas.get_renderer()).width
    yr = ("est. " + r["year"]) if (est and r["year"]) else ("est." if est else r["year"])
    ax.text(x1 + 14 + tw + 6, yc + 1, yr, va="center", fontsize=B.pt(fs * 0.72), color=B.MUTED, zorder=5)

B.footer(ax, "Source: The Cremation Society (Intl. Statistics 2024); INSEE (FR); national funeral-sector estimates",
         note=note)
# numeric checks: urns stay left of the value column, labels stay inside the canvas
r_ = fig.canvas.get_renderer()
assert all(fx + rh * 0.45 < x1_ + 10 for _, fx, x1_ in FL)
assert max(NAME_END) < -6, "country name runs into the bars"
assert max(t.get_window_extent(r_).x1 for t in ax.texts) <= w - m + 2, "label runs past the margin"
B.save(fig, a.out + ".png")
