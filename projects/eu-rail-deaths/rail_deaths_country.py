"""EU Meets Data - people killed in railway accidents by EU country, 2015-2024, split by who was killed.
Data: Eurostat tran_sf_railvi (source ERA), Excel download 'tran_sf_railvi_defaultview_spreadsheet.xlsx'."""
import os, sys, csv, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import brand as B                                  # registered by install_brand.py
except ImportError:                                    # fallback: look for brands/eumd in parent folders
    d = os.path.dirname(os.path.abspath(__file__))
    while d != os.path.dirname(d):
        if os.path.isfile(os.path.join(d, "brands", "eumd", "brand.py")):
            sys.path.insert(0, os.path.join(d, "brands", "eumd")); break
        d = os.path.dirname(d)
    import brand as B
import openpyxl
from matplotlib.patches import Rectangle, FancyBboxPatch

p = B.parser(data="tran_sf_railvi_defaultview_spreadsheet.xlsx", highlight="none")
p.set_defaults(theme="blue")                               # this chart is blue by default
a = B.parse(p)

SHEETS = {"Sheet 1": "total", "Sheet 2": "Passengers", "Sheet 3": "Railway staff",
          "Sheet 4": "Level crossing users", "Sheet 5": "Unauthorised persons", "Sheet 6": "Others"}
CATS = ["Passengers", "Unauthorised persons", "Level crossing users", "Railway staff", "Others"]   # passengers first, along the axis
COL = {"Unauthorised persons": B.DATA[0], "Level crossing users": B.DATA[2], "Passengers": B.DATA[1],
       "Railway staff": B.DATA[3], "Others": "#5E6E8F"}   # slate: distinct from staff blue in every theme
LABEL = {"Unauthorised persons": "Trespassers on tracks",
         "Level crossing users": "Level crossings", "Passengers": "Passengers",
         "Railway staff": "Railway staff", "Others": "Others"}

wb = openpyxl.load_workbook(a.data, data_only=True)
data, years = {}, None
for sh, cat in SHEETS.items():
    rows = list(wb[sh].iter_rows(values_only=True))
    hdr = next(r for r in rows if r[0] == "TIME")
    years = [int(v) for v in hdr[1::2] if v]
    for r in rows:
        name = r[0]
        if B.country_code(name) or (name and name.startswith("European Union")):
            vals = [v for v in r[1::2][:len(years)]]
            data.setdefault(name, {})[cat] = sum(float(v) for v in vals if isinstance(v, (int, float)))
            assert all(isinstance(v, (int, float)) for v in vals), (sh, name)   # no gaps for EU countries
assert years == list(range(2015, 2025)), years
EU = next(k for k in data if k.startswith("European Union"))
countries = [k for k in data if k != EU]
assert len(countries) == 25            # Cyprus and Malta have no railways
for k, d in data.items():
    diff = d["total"] - sum(d[c] for c in CATS)
    if diff: print("category gap", k, diff)
    assert abs(diff) <= 1, (k, d)
assert abs(sum(data[c]["total"] for c in countries) - data[EU]["total"]) < 0.5
eu_tot, eu_pas = data[EU]["total"], data[EU]["Passengers"]

with open(os.path.join(os.path.dirname(a.out), "rail_deaths_country_2015_2024.csv"), "w", newline="", encoding="utf-8") as f:
    wr = csv.writer(f); wr.writerow(["country", "total"] + CATS)
    for k in sorted(data, key=lambda k: -data[k]["total"]):
        wr.writerow([k] + [int(data[k][c]) for c in ["total"] + CATS])

countries.sort(key=lambda k: -data[k]["total"])
from matplotlib.colors import to_rgb
PAS_TXT = tuple(0.78 * c for c in to_rgb(B.DATA[1])) if B.THEME == "light" else B.TEXT   # white on dark grounds
fig, ax = B.canvas(a.fmt)
w, h = fig.brand_size
m = B.margin(w)
y = B.header(ax, "Who dies on the EU's railways",
             f"People killed in railway accidents, 2015-2024 total.\nOnly {int(eu_pas)} of {int(eu_tot):,} were train passengers ({eu_pas / eu_tot:.0%})")
# legend: one row, items packed by their own width, same order as the bar segments
LS, GAP = 18, 30
total_w = sum(LS * 1.1 + 10 + B._text_w(ax, LABEL[c], LS) for c in CATS) + GAP * (len(CATS) - 1)
assert total_w <= w - 2 * m, "legend too wide for one row"
lx, ly = m, y + 20
for c in CATS:
    ax.add_patch(FancyBboxPatch((lx, ly - LS * 0.55), LS * 1.1, LS * 1.1, boxstyle="round,pad=0,rounding_size=3",
                                facecolor=COL[c], edgecolor="none", zorder=6))
    ax.text(lx + LS * 1.1 + 10, ly, LABEL[c], fontsize=B.pt(LS), color=B.TEXT, va="center", zorder=6)
    lx += LS * 1.1 + 10 + B._text_w(ax, LABEL[c], LS) + GAP
y = ly + LS + 14
NOTE = "Suicides are counted separately and not included \u00b7 Cyprus and Malta have no railways"
top, bot = y + 16, B.footer_top(ax, NOTE) - 6
# wide formats (X, YouTube): two columns of countries side by side, same bar scale; tall formats: one column
ncol = 2 if B.is_wide(ax) else 1
per = -(-len(countries) // ncol)
gap_c = 40
colw_ = (w - 2 * m - gap_c * (ncol - 1)) / ncol
rh = (bot - top) / per
mx = max(data[c]["total"] for c in countries)
sc = (colw_ - 175 - 190) / mx                            # 175 = flag + name, 190 = 'total \u00b7 n passengers'
assert rh >= 28, f"rows too tight ({rh:.0f}px) for this format"
for i, k in enumerate(countries):
    cl, row = i // per, i % per
    cx0 = m + cl * (colw_ + gap_c)
    x0 = cx0 + 175
    yc = top + (row + 0.5) * rh
    B.row_band(ax, cx0 - 10, cx0 + colw_ + 10, yc, rh, row, highlight=B.is_highlight(a, name=k))
    B.country_label(ax, k, cx0, yc, size=17, weight="bold" if B.is_highlight(a, name=k) else "normal")
    xx = x0
    for c in CATS:
        v = data[k][c]
        if v > 0:
            ax.add_patch(Rectangle((xx, yc - rh * 0.33), v * sc, rh * 0.66, facecolor=COL[c], edgecolor="none", zorder=5))
            xx += v * sc
    tot = f"{int(data[k]['total']):,}"
    ax.text(xx + 8, yc, tot, fontsize=B.pt(16), fontweight="bold", color=B.TEXT, va="center", zorder=6)
    pas = int(data[k]["Passengers"])                      # passengers called out next to the total
    # number and word drawn separately with a fixed gap, so the space can't collapse with any font/renderer
    px_ = xx + 8 + B._text_w(ax, tot, 16, "bold") + 10
    ax.text(px_, yc, "\u00b7", fontsize=B.pt(15), fontweight="semibold", color=PAS_TXT, va="center", zorder=6)
    px_ += 14
    ax.text(px_, yc, str(pas), fontsize=B.pt(15), fontweight="semibold", color=PAS_TXT, va="center", zorder=6)
    px_ += B._text_w(ax, str(pas), 15, "semibold") + 6
    ax.text(px_, yc, "passenger" + ("" if pas == 1 else "s"), fontsize=B.pt(15), fontweight="semibold",
            color=PAS_TXT, va="center", zorder=6)

B.footer(ax, "Source: Eurostat (tran_sf_railvi), data from ERA, updated 13 Jan 2026", note=NOTE)
B.save(fig, a.out + ".png")
