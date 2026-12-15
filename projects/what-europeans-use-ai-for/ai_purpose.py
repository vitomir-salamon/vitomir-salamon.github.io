"""AI: work tool or pastime? - share of generative-AI users by purpose, EU-27, 2025 (Eurostat isoc_ai_iaiu)."""
import argparse, os, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
_d, _cands = HERE, [HERE]
while True:                                   # same folder, then brands/eumd in every parent folder
    _cands.append(os.path.join(_d, "brands", "eumd"))
    if os.path.dirname(_d) == _d: break
    _d = os.path.dirname(_d)
for p in _cands:
    if os.path.exists(os.path.join(p, "brand.py")):
        sys.path.insert(0, p); break
else:
    sys.exit("brand.py not found - put it next to this script or in a brands\\eumd folder above it")
import brand as B

ap = argparse.ArgumentParser()
ap.add_argument("csv", nargs="?", default=os.path.join(HERE, "isoc_ai_iaiu_linear.csv"))
ap.add_argument("--fmt", default="ig_post")
ap.add_argument("--theme", default="light")
ap.add_argument("--highlight", default="")
ap.add_argument("--out", default="ai_purpose")
a = ap.parse_args()
B.set_theme(a.theme)

EU = "European Union - 27 countries (from 2020)"
EU27 = ["Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland",
        "France", "Germany", "Greece", "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg",
        "Malta", "Netherlands", "Poland", "Portugal", "Romania", "Slovakia", "Slovenia", "Spain", "Sweden"]
COLS = {"for private purposes": "private", "for professional (work) purposes": "work", "for formal education": "education"}

d = pd.read_csv(a.csv)
d = d[(d.ind_type == "All individuals") & (d.TIME_PERIOD == 2025) &
      (d.unit == "Percentage of individuals who have used any generative AI tools in the last 3 months")]
d["purpose"] = d.indic_is.str.split(": ").str[1].map(COLS)
p = d.dropna(subset=["purpose"]).pivot_table(index="geo", columns="purpose", values="OBS_VALUE")
p = p.loc[[g for g in EU27 + [EU] if g in p.index], ["private", "work", "education"]]
assert len(p) == 28, f"expected 27 countries + EU, got {len(p)}"
countries = p.drop(EU).sort_values("work", ascending=False)
rows = [EU] + list(countries.index)
p.round(1).loc[rows].to_csv(a.out + ".csv")

CLR = {"private": B.DATA[1], "work": B.DATA[0], "education": B.DATA[2]}
LBL = {"private": "Private use", "work": "Work", "education": "Formal education"}
KEYS = ["private", "work", "education"]
from matplotlib.patches import FancyBboxPatch

fig, ax = B.canvas(a.fmt)
w, h = fig.brand_size
m = B.margin(w)
y = B.header(ax, "What do Europeans use AI for?", "Share of generative AI users who used it for each purpose, 2025")
note = "% of people aged 16–74 who used generative AI in the last 3 months · One person can use AI for several purposes"
bot = B.footer_top(ax, note) - 6

gap = 26
cw = (w - 2 * m - 2 * gap) / 3
ytop = y + 4
top = ytop + 74                                             # rows start below the column headers
n = len(countries)
rh = (bot - top) / n
fs = min(15, rh * 0.5)
name_w = max(B._text_w(ax, g, fs, "bold") for g in countries.index)
eu = p.loc[EU]

for i in range(n):                                          # zebra across all three lists (same rank = same row)
    B.row_band(ax, m - 10, w - m + 10, top + (i + 0.5) * rh, rh, i)

for c, k in enumerate(KEYS):
    px = m + c * (cw + gap)
    # column header = legend
    ax.add_patch(FancyBboxPatch((px, ytop), cw, 6, boxstyle="round,pad=0,rounding_size=3",
                                facecolor=CLR[k], edgecolor="none", zorder=6))
    ax.text(px, ytop + 28, LBL[k], fontsize=B.pt(21), fontweight="bold", color=B.TEXT, va="center", zorder=6)
    ax.text(px, ytop + 54, f"EU average {eu[k]:.0f}%", fontsize=B.pt(14), color=B.MUTED, va="center", zorder=6)
    s_ = countries[k].sort_values(ascending=False)
    bx0 = px + 24 + name_w + 10
    bl = cw - (bx0 - px) - 34                               # bar length for 100 %
    sx = lambda v: bx0 + bl * v / 100
    ax.plot([sx(eu[k])] * 2, [top - 4, bot], color=B.TEXT, lw=1.2, ls=(0, (3, 3)), alpha=0.55, zorder=5)
    for i, (g, v) in enumerate(s_.items()):
        yc = top + (i + 0.5) * rh
        hi = g == a.highlight
        if hi:
            ax.add_patch(FancyBboxPatch((px - 6, yc - rh / 2 + 1), cw + 12, rh - 2, boxstyle="round,pad=0,rounding_size=6",
                                        facecolor=B.ACCENT, alpha=0.25, edgecolor="none", zorder=3))
        ax.text(px + 18, yc, str(i + 1), fontsize=B.pt(fs * 0.85), color=B.MUTED, ha="right", va="center", zorder=6)
        ax.text(px + 24, yc, g, fontsize=B.pt(fs), color=B.TEXT, va="center", zorder=6,
                fontweight="bold" if hi else "normal")
        bh = rh * 0.56
        ax.add_patch(FancyBboxPatch((bx0, yc - bh / 2), sx(v) - bx0, bh, boxstyle=f"round,pad=0,rounding_size={bh / 2}",
                                    facecolor=CLR[k], edgecolor="none", zorder=4))
        ax.text(sx(v) + 5, yc, f"{v:.0f}", fontsize=B.pt(fs * 0.9), color=B.TEXT, va="center", zorder=6,
                fontweight="bold" if hi else "semibold")

B.footer(ax, "Source: Eurostat (isoc_ai_iaiu), ICT usage survey 2025, updated 5 Jun 2026 · dashed line = EU average", note=note)
B.save(fig, a.out + ".png")
