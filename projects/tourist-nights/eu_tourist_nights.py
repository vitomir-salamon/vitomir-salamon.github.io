"""Tourist nights per resident - EU isotype with suitcases, EU Meets Data brand.
Each suitcase = UNIT tourist nights per resident. Foreign + domestic nights, sorted by total.

Data: Eurostat tour_occ_nin2 (nights at tourist accommodation, NACE I551-I553) / tps00001 (population 1 Jan)
Run:  py eu_tourist_nights.py                                  -> uses eu_tourist_nights_2025_HR.csv if present
      py eu_tourist_nights.py --download                       -> fresh data from Eurostat
      py eu_tourist_nights.py --highlight SE --unit 2 --fmt ig_post --theme blue
"""
import os, sys, re, io, argparse
import numpy as np
import pandas as pd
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
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.transforms import Affine2D

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--data", default=os.path.join(HERE, "eu_tourist_nights_2025_HR.csv"))
ap.add_argument("--download", action="store_true", help="fetch fresh data from Eurostat instead of --data")
ap.add_argument("--year", type=int, default=None)
ap.add_argument("--highlight", default="HR")          # geo code(s), e.g. SE or SE,DK; "none" = off
ap.add_argument("--unit", type=float, default=1.0)
ap.add_argument("--fmt", default="ig_tall"); ap.add_argument("--theme", default="light")
ap.add_argument("--out", default="eu_tourist_nights")
a = ap.parse_args()
B.set_theme(a.theme)
HL = [] if a.highlight.lower() in ("", "none", "off") else [c.strip().upper().replace("GR", "EL") for c in a.highlight.split(",")]

NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany",
         "DK": "Denmark", "EE": "Estonia", "EL": "Greece", "ES": "Spain", "FI": "Finland", "FR": "France",
         "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg",
         "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania",
         "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia", "EU27_2020": "EU average"}

# ---- 1. Data -------------------------------------------------------------------------------------
def download():
    import requests
    def get(url):
        r = requests.get(url, timeout=180)
        if r.status_code != 200:
            r = requests.get(url.split("/A.")[0].split("?")[0] + "?format=SDMX-CSV", timeout=600)
        r.raise_for_status(); d = pd.read_csv(io.StringIO(r.text)); d.columns = [c.lower() for c in d.columns]; return d
    n = get("https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/tour_occ_nin2/A..NR.I551-I553.?format=SDMX-CSV")
    n = n[n.geo.isin(NAMES) & n.c_resid.isin(["DOM", "FOR", "TOTAL"])]
    for col, val in [("unit", "NR"), ("nace_r2", "I551-I553")]:
        if col in n: n = n[n[col] == val]
    n = n.dropna(subset=["obs_value"]); n["time_period"] = n.time_period.astype(int)
    cover = n[n.c_resid == "TOTAL"].groupby("time_period").geo.nunique()
    year = int(cover[cover >= cover.max() * 0.9].index.max())
    nights = n[n.time_period == year].pivot_table(index="geo", columns="c_resid", values="obs_value", aggfunc="first")
    pop = get("https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/tps00001?format=SDMX-CSV")
    pop["time_period"] = pop.time_period.astype(int)
    pop = pop[pop.geo.isin(NAMES) & (pop.time_period <= year)].sort_values("time_period").groupby("geo").obs_value.last()
    p = pop.reindex(nights.index)
    res = pd.DataFrame({"country": [NAMES[g] for g in nights.index], "total": nights.get("TOTAL") / p,
                        "foreign": nights.get("FOR") / p, "domestic": nights.get("DOM") / p}, index=nights.index)
    return res.dropna(subset=["total"]).round(2), year

if a.download or not os.path.isfile(a.data):
    res, YEAR = download()
else:
    res = pd.read_csv(a.data, encoding="utf-8-sig").set_index("geo")
    m = re.search(r"(20\d\d)", os.path.basename(a.data))
    YEAR = a.year or (int(m.group(1)) if m else None)
    if YEAR is None: sys.exit("year unknown - pass --year")
res = res.sort_values("total", ascending=False)
ok = res.dropna(subset=["foreign", "domestic"])
bad = ok[(ok.foreign + ok.domestic - ok.total).abs() > 0.05]
assert bad.empty, f"foreign + domestic != total for: {list(bad.index)}"
missing = sorted(set(NAMES) - set(res.index))
res.to_csv(f"{a.out}_{YEAR}.csv", encoding="utf-8-sig")

# ---- 2. Suitcase icon (y up, fits ~1x1) ----------------------------------------------------------
def P(*polys):
    v, c = [], []
    for p in polys:
        v += list(p) + [p[0]]; c += [Path.MOVETO] + [Path.LINETO] * (len(p) - 1) + [Path.CLOSEPOLY]
    return Path(v, c)
def rrect(x0, y0, x1, y1, r=0.06, n=5):
    pts = []
    for cx, cy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
        for t in np.linspace(np.radians(a0), np.radians(a0 + 90), n):
            pts.append((cx + r * np.cos(t), cy + r * np.sin(t)))
    return pts
SUITCASE = P(rrect(-0.42, -0.40, 0.42, 0.22),
             [(-0.16, 0.22), (-0.10, 0.22), (-0.10, 0.34), (0.10, 0.34), (0.10, 0.22), (0.16, 0.22),
              (0.16, 0.40), (-0.16, 0.40)])
STRAP = Path([(-0.22, -0.40), (-0.22, 0.22), (0.22, -0.40), (0.22, 0.22)],
             [Path.MOVETO, Path.LINETO, Path.MOVETO, Path.LINETO])

FOREIGN = B.HIGHLIGHT if a.theme == "light" else B.DATA[0]
DOMESTIC = B.DATA[0] if a.theme == "light" else B.WHITE

fig, ax = B.canvas(a.fmt)
W, H = fig.brand_size
m = B.margin(W)

def suitcase(cx, cy, size, segments):
    """segments: (start, end, colour) as fractions 0..1 of the icon width, left to right."""
    tr = Affine2D().scale(size, -size).translate(cx, cy) + ax.transData
    if sum(e - s for s, e, _ in segments) < 0.999:          # faint outline = unfilled remainder
        ax.add_patch(PathPatch(SUITCASE, transform=tr, facecolor="none", edgecolor=segments[-1][2], lw=0.9,
                               alpha=0.7, zorder=4))
    for s0, e0, colour in segments:
        p = PathPatch(SUITCASE, transform=tr, facecolor=colour, edgecolor="none", zorder=5); ax.add_patch(p)
        if s0 > 0.001 or e0 < 0.999:
            p.set_clip_path(Rectangle((cx - size / 2 + size * s0, cy - size / 2), size * (e0 - s0), size,
                                      transform=ax.transData))
    ax.add_patch(PathPatch(STRAP, transform=tr, facecolor="none", edgecolor=B.GROUND, lw=0.9, alpha=0.6, zorder=6))

# ---- 3. Layout ----------------------------------------------------------------------------------
top_row = res.iloc[0]
unit_txt = (f"Each suitcase = {a.unit:g} tourist night{'s' if a.unit != 1 else ''} for every person living in the country "
            f"(e.g. {top_row.country}: {top_row.total:.1f} nights per inhabitant) · a partly filled suitcase = less than "
            f"{'one night' if a.unit == 1 else f'{a.unit:g} nights'}")
y = B.header(ax, "Tourist nights per resident",
             f"Nights tourists spent in hotels, campsites and rentals in {YEAR},\nfor every person living in the country")
y = B.legend(ax, [("by foreign tourists", FOREIGN, SUITCASE), ("by domestic tourists", DOMESTIC, SUITCASE)],
             y=y, cols=2, size=18)
foot = "Source: Eurostat (tour_occ_nin2, tps00001), " + str(YEAR)
note = unit_txt + " · accommodation types NACE I55.1-I55.3" + \
       (" · no data: " + ", ".join(NAMES[c] for c in missing) if missing else "")
top, bot = B.content_top(y, gap=8), B.footer_top(ax, note) - 4
ROW = (bot - top) / len(res)
fs = max(12, min(ROW * 0.5, 18))
lab_w = max(B._text_w(ax, c, fs, "bold") for c in res.country) + 16
X0 = m + lab_w
max_icons = (res.total / a.unit).max()
CELL = min(ROW * 1.05, (W - m - 56 - X0) / max(np.ceil(max_icons), 1))

for i, (geo, r) in enumerate(res.iterrows()):
    yc = top + (i + 0.5) * ROW
    is_hl, is_eu = geo in HL, geo == "EU27_2020"
    B.row_band(ax, m - 10, W - m + 10, yc, ROW, i, highlight=is_hl)
    ax.text(X0 - 12, yc, r.country, ha="right", va="center", fontsize=B.pt(fs), color=B.TEXT, zorder=6,
            fontweight="bold" if (is_hl or is_eu) else "normal")
    x = X0
    T = r.total / a.unit
    F = (r.foreign / a.unit) if pd.notna(r.foreign) and pd.notna(r.domestic) else 0.0
    for k in range(int(np.ceil(T - 1e-9))):
        segs = []
        fa, fb = max(k, 0), min(k + 1, F)
        if fb > fa: segs.append((fa - k, fb - k, FOREIGN))
        da, db = max(k, F), min(k + 1, T)
        if db > da: segs.append((da - k, db - k, DOMESTIC))
        suitcase(x + CELL / 2, yc, CELL * 0.88, segs); x += CELL
    ax.text(x + 8, yc, f"{r.total:.1f}", ha="left", va="center", fontsize=B.pt(fs * 0.92), fontweight="bold",
            color=B.TEXT, zorder=6)

B.footer(ax, foot, note=note)
B.save(fig, f"{a.out}_{YEAR}.png")
