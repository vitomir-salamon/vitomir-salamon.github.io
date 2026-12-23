"""Cat countries vs dog countries - map: pet cats per pet dog in the EU-27, 2024 (FEDIAF Facts & Figures 2026).
Needs brand.py, pets.py, cats_dogs_2024.csv and europe_50m.geojson (Natural Earth 1:50m) in the same folder."""
import csv, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as B
from matplotlib.patches import Polygon, Rectangle, FancyBboxPatch, Circle as plt_circle

p = B.parser(data="cats_dogs_2024.csv")
p.add_argument("--geo", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "europe_50m.geojson"))
p.add_argument("--dog-png", default="", help="own PNG instead of the drawn dog")
p.add_argument("--cat-png", default="", help="own PNG instead of the drawn cat")
p.add_argument("--no-pets", action="store_true")
a = B.parse(p)
import pets   # after parse, so pets picks up the chosen theme's colours

rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
for r in rows:
    r["dogs"], r["cats"], r["est"] = int(r["dogs"]), int(r["cats"]), r["estimate"] == "1"
    r["ratio"] = r["cats"] / r["dogs"]
assert len(rows) == 27 and {r["code"] for r in rows} == set(B.COUNTRIES)
data = {r["code"]: r for r in rows}

# ---- classes: 3 dog shades, 3 cat shades (darker = stronger) ----
CAT, DOG = B.DATA[1], B.DATA[0]
DOG_C = [pets.mix(DOG, .45, "#FFFFFF"), DOG, pets.mix(DOG, .38)]
CAT_C = [pets.mix(CAT, .45, "#FFFFFF"), CAT, pets.mix(CAT, .30)]
EDGES = [1.5, 2.0]
def colour(ratio):
    v, cols = (ratio, CAT_C) if ratio >= 1 else (1 / ratio, DOG_C)
    return cols[sum(v >= e for e in EDGES)]

# ---- projection: Lambert azimuthal equal-area (EPSG:3035, spherical) ----
R0, P0, L0 = 6371007.2, math.radians(52), math.radians(10)
def proj(lon, lat):
    ph, la = math.radians(lat), math.radians(lon) - L0
    k = math.sqrt(2 / (1 + math.sin(P0) * math.sin(ph) + math.cos(P0) * math.cos(ph) * math.cos(la)))
    return 4321000 + R0 * k * math.cos(ph) * math.sin(la), 3210000 + R0 * k * (math.cos(P0) * math.sin(ph) - math.sin(P0) * math.cos(ph) * math.cos(la))
X0, X1, Y0, Y1 = 2.60e6, 6.58e6, 1.40e6, 5.32e6   # Portugal .. Cyprus, Malta .. Lapland

fig, ax = B.canvas(a.fmt)
w, h = fig.brand_size
m = B.margin(w)
top, bot = rows and max(rows, key=lambda r: r["ratio"]), min(rows, key=lambda r: r["ratio"])
y = B.header(ax, "Cat countries vs\ndog countries",
             f"Pet cats per pet dog in EU countries, 2024\n{top['country']} has {top['ratio']:.1f} cats for every dog; "
             f"{bot['country']} has {1 / bot['ratio']:.1f} dogs for every cat")

# ---- legend: diverging scale ----
labels = ["2+", "1.5\u20132", "1\u20131.5"]
bw, bh, gap = 92, 22, 4
WIDE = B.is_wide(ax)
lx = m
ax.text(lx, y + 4, "MORE DOGS  (dogs per cat)", fontsize=B.pt(15), fontweight="bold", color=B.TEXT_SOFT, va="center")
ax.text(lx + 6 * (bw + gap) - gap, y + 4, "MORE CATS  (cats per dog)", fontsize=B.pt(15), fontweight="bold",
        color=B.TEXT_SOFT, va="center", ha="right")
for k, (col, lab) in enumerate(zip(DOG_C[::-1] + CAT_C, labels + labels[::-1])):
    x = lx + k * (bw + gap)
    ax.add_patch(Rectangle((x, y + 22), bw, bh, facecolor=col, edgecolor="none", zorder=6))
    ax.text(x + bw / 2, y + 22 + bh + 16, lab, ha="center", va="center", fontsize=B.pt(16), color=B.TEXT, zorder=6)
mid = lx + 3 * (bw + gap) - gap / 2
ax.plot([mid, mid], [y + 16, y + 22 + bh + 6], color=B.TEXT, lw=2, zorder=7)
ax.add_patch(Rectangle((lx + 6 * (bw + gap) + 24, y + 22), 34, bh, facecolor=B.LINE, edgecolor="none", zorder=6))
ax.text(lx + 6 * (bw + gap) + 66, y + 22 + bh / 2, "not in the EU", va="center", fontsize=B.pt(16), color=B.TEXT, zorder=6)
y += 22 + bh + 40

# ---- map frame in pixels ----
note = "* estimate: no national data, figures by FEDIAF/Soulor Consulting (aligned with EMA data) · Hatched: disputed (Kosovo, Northern Cyprus)"
yb = B.footer_top(ax, note) - 6
if WIDE:                                   # wide formats (X, YouTube): text + pets left, map right, full height
    legend_bottom, y = y, getattr(fig, "brand_logo_bottom", m + 60) + 16
    s = min((w * 0.52 - m) / (X1 - X0), (yb - y) / (Y1 - Y0))
    ox = w - m - (X1 - X0) * s
else:
    s = min((w - 2 * m) / (X1 - X0), (yb - y) / (Y1 - Y0))
    ox = (w - (X1 - X0) * s) / 2                    # EU centred horizontally ...
    box = (m, y, w - 2 * m, yb - y)                 # ... land fills the whole content width (no empty strip)
    y = y + ((yb - y) - (Y1 - Y0) * s) / 2          # ... and vertically
def px(lon, lat):
    X, Y = proj(lon, lat)
    return ox + (X - X0) * s, y + (Y1 - Y) * s
if WIDE:
    box = (ox, y, (X1 - X0) * s, (Y1 - Y0) * s)
clip = Rectangle(box[:2], box[2], box[3], transform=ax.transData)

feats = json.load(open(a.geo, encoding="utf-8"))["features"]
cent = {}
for f in feats:
    code = B.country_code(f["properties"]["iso"])
    name = f["properties"]["name"]
    r = data.get(code)
    disputed = name in ("Kosovo", "N. Cyprus")
    fc = colour(r["ratio"]) if r else B.LINE
    best = None
    for poly in f["geometry"]["coordinates"]:
        for i, ring in enumerate(poly):
            pts = [px(lo, la) for lo, la in ring]
            pg = Polygon(pts, closed=True, facecolor=fc if i == 0 else B.GROUND, edgecolor=B.GROUND, lw=0.8,
                         zorder=3 if r else 2, hatch="////" if disputed else None)
            ax.add_patch(pg); pg.set_clip_path(clip)
            if r and i == 0:
                xs, ys = zip(*pts)
                area = 0.5 * abs(sum(xs[j] * ys[j - 1] - xs[j - 1] * ys[j] for j in range(len(xs))))
                if best is None or area > best[0]:
                    best = (area, sum(xs) / len(xs), sum(ys) / len(ys))
            if r and B.is_highlight(a, code=code) and i == 0:
                hl = Polygon(pts, closed=True, facecolor="none", edgecolor=B.ACCENT, lw=3, zorder=4)
                ax.add_patch(hl); hl.set_clip_path(clip)
    if r:
        cent[code] = best[1:]
assert set(cent) == set(B.COUNTRIES), set(B.COUNTRIES) - set(cent)

# ---- value labels (white box so borders never cross the numbers) ----
POS = {"FR": (2.6, 46.8), "HR": (17.7, 45.45), "SE": (15.2, 61.8), "FI": (26.0, 62.6), "EL": (22.0, 39.6),
       "DK": (9.2, 56.1), "PT": (-8.0, 39.9), "IT": (12.6, 42.9), "NL": (5.7, 52.4), "BE": (4.6, 50.7),
       "DE": (10.3, 51.0), "ES": (-3.6, 40.0), "IE": (-7.9, 53.2), "SI": (14.5, 46.25), "LV": (25.5, 56.9),
       "EE": (25.8, 58.7), "LT": (23.9, 55.3), "HU": (19.3, 47.1), "SK": (19.6, 48.7), "CZ": (15.4, 49.8),
       "AT": (14.3, 47.6), "RO": (24.9, 45.8), "BG": (25.2, 42.7), "PL": (19.2, 52.1)}
CALLOUT = {"LU": (3.0, 49.0), "MT": (14.4, 34.9), "CY": (33.0, 33.9)}   # label position for tiny countries
fs = 15
for code, r in data.items():
    v = r["ratio"] if r["ratio"] >= 1 else 1 / r["ratio"]
    txt = f"{v:.1f}" + ("*" if r["est"] else "")
    if code in CALLOUT:
        tx, ty = px(*CALLOUT[code]); cx_, cy_ = cent[code]
        ax.plot([tx, cx_], [ty, cy_], color=B.TEXT, lw=1.2, zorder=7)
        ax.add_patch(plt_circle((cx_, cy_), 6, facecolor=colour(r["ratio"]), edgecolor=B.TEXT, lw=1, zorder=8))
        txt = code + " " + txt
    else:
        tx, ty = px(*POS[code]) if code in POS else cent[code]
    ax.text(tx, ty, txt, ha="center", va="center", fontsize=B.pt(fs), fontweight="bold", color="#0A1F44", zorder=9,
            bbox=dict(boxstyle="round,pad=0.22,rounding_size=0.5", facecolor="white", edgecolor="none", alpha=0.88))

# ---- pets: cat in the Atlantic (west = cat side), dog over Turkey next to the dog-loving south-east ----
if not a.no_pets:
    if WIDE:
        cs = ds = min(220, yb - legend_bottom - 60)
        cx_, cy_ = m + 110, yb
        dx_, dy_ = m + 400, yb
    else:
        cs = 180                                          # open Atlantic between Iceland and Ireland
        cx_, cy_ = box[0] + 40, box[1] + 0.37 * box[3]
        dx_, dy_ = px(32.5, 39.8); ds = 200
    (pets.place_png(ax, a.cat_png, cx_, cy_, cs) if a.cat_png else pets.draw_cat(ax, cx_, cy_, cs))
    pets.bubble(ax, cx_ + 20, cy_ - cs - 26, "Meh.", -25, size=20)
    (pets.place_png(ax, a.dog_png, dx_, dy_, ds) if a.dog_png else pets.draw_dog(ax, dx_, dy_, ds))
    pets.bubble(ax, dx_ - 10, dy_ - ds - 26, "Woof!", 25, size=20)
    print("cat at", round(cx_), round(cy_), "| dog at", round(dx_), round(dy_))

B.footer(ax, "Source: FEDIAF, Facts & Figures 2026 (pet population, data for 2024) · Map: Natural Earth", note=note)
B.save(fig, a.out + ".png")
print("clip box px:", [round(v) for v in box], "| map", round(ox), round(y), round(ox + (X1 - X0) * s), round(y + (Y1 - Y0) * s))
