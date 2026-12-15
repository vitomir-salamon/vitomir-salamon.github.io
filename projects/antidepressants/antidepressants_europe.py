"""Antidepressant consumption in Europe (OECD, ATC N06A, DDD per 1,000 inhabitants per day)."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as B
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

# Flags: the same PNG set as the brand (flag-icons, 4:3) in brands\eumd\flags\, named by ISO code.
# B.flag() only knows EU countries, so this also covers Iceland, Norway and the UK (is.png, no.png, gb.png).
FLAG_DIRS = [getattr(B, "FLAG_DIR", ""), os.path.join(B.HERE, "flags"),
             os.path.join(os.path.dirname(os.path.abspath(__file__)), "flags")]
ISO = {"EL": "gr", "UK": "gb"}
_cache = {}

def draw_flag(code, x, yc, h):
    """4:3 flag, left edge x, vertical centre yc, h px high. Returns the width (0 if the PNG is missing)."""
    iso = ISO.get(code, code.lower())
    if iso not in _cache:
        path = next((os.path.join(d, iso + ".png") for d in FLAG_DIRS
                     if d and os.path.isfile(os.path.join(d, iso + ".png"))), None)
        _cache[iso] = plt.imread(path) if path else None
        if path is None:
            print(f"  (flag missing: {iso}.png)")
    img = _cache[iso]
    if img is None:
        return 0
    w = h * 4 / 3
    xl, yl = ax.get_xlim(), ax.get_ylim()
    ax.imshow(img, extent=[x, x + w, yc + h / 2, yc - h / 2], zorder=7, interpolation="antialiased")
    ax.add_patch(Rectangle((x, yc - h / 2), w, h, facecolor="none", edgecolor=B.LINE, lw=0.8, zorder=7.1))
    ax.set_xlim(*xl); ax.set_ylim(*yl)
    return w

a = B.cli(data="antidepressants_europe.csv", fmt="ig_post")
rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
for r in rows:
    r["ddd"] = float(r["ddd"]); r["year"] = int(r["year"])
    r["eu"] = r["eu"] == "True"; r["dd"] = r["definition_differs"] == "True"
rows.sort(key=lambda r: -r["ddd"])

# ---- checks
assert len(rows) == 25 and sum(r["eu"] for r in rows) == 22
assert {r["year"] for r in rows} == {2023, 2024}
MISSING_EU = sorted(set(B.COUNTRIES.values()) - {r["country"] for r in rows if r["eu"]})
assert MISSING_EU == ["Bulgaria", "Cyprus", "Ireland", "Malta", "Romania"], MISSING_EU
top = rows[0]

fig, ax = B.canvas(a.fmt)
W, H = fig.brand_size
m = B.margin(W)
WIDE = B.is_wide(ax)
COLS = 2 if WIDE else 1                    # wide formats: two columns, text stays >= 15 px
PER = 20 if WIDE else 10                   # doses per capsule (bigger in the narrower columns)
y = B.header(ax, "Antidepressant use in Europe",
             f"Daily doses per 1,000 people per day, 2024\n"
             f"One capsule = {PER} doses, a part-filled capsule = the remainder")

note = ("* OECD flags a different definition (e.g. narrower coverage)  \u00b7  ** 2023 data  \u00b7  "
        "No data: " + ", ".join(MISSING_EU))
y0, y1 = y + 4, B.footer_top(ax, note) - 6
per_col = -(-len(rows) // COLS)
rh = (y1 - y0) / per_col
GAP = 56                                   # space between the columns
colw = (W - 2 * m - GAP * (COLS - 1)) / COLS
FW = 36 if rh >= 34 else 30                # flag width
fs = 19 if rh >= 34 else 17
names = [r["country"] + (" *" if r["dd"] else "") + (" **" if r["year"] == 2023 else "") for r in rows]
name_w = max(B._text_w(ax, t, fs) for t in names)
n_caps = int(-(-top["ddd"] // PER))        # capsules in the longest row
step = (colw - name_w - FW - 34 - 52) / n_caps
cw, ch = step - 5, min(rh * 0.56, 24)
assert cw >= 25, cw                        # icons readable on a phone
A = B.DATA[0]
SEAM = B.GROUND

def capsule(x, yc, frac):
    """Capsule; frac < 1 = outline + partial fill (from the left)."""
    from matplotlib.patches import FancyBboxPatch, Rectangle
    rs = ch / 2
    shape = lambda **k: FancyBboxPatch((x, yc - ch / 2), cw, ch, boxstyle=f"round,pad=0,rounding_size={rs}", **k)
    p = shape(facecolor=A, edgecolor="none", zorder=4); ax.add_patch(p)
    p.set_clip_path(Rectangle((x, yc - ch), cw * frac, 2 * ch, transform=ax.transData))
    ax.add_patch(shape(facecolor="none", edgecolor=A, lw=1.6, zorder=5))
    xm = x + cw / 2                                      # capsule seam
    ax.plot([xm, xm], [yc - ch / 2 + 1.5, yc + ch / 2 - 1.5], color=SEAM if frac > 0.5 else A, lw=1.6, zorder=6)

for i, (r, label) in enumerate(zip(rows, names)):
    c, j = divmod(i, per_col)
    x0 = m + c * (colw + GAP)
    lab_x = x0 + name_w + FW + 34          # capsules start here
    yc = y0 + rh * (j + 0.5)
    hl = B.is_highlight(a, name=r["country"])
    B.row_band(ax, x0 - 10, x0 + colw + 10, yc, rh, j, highlight=hl)
    ax.text(lab_x - FW - 22, yc, label, ha="right", va="center",
            fontsize=B.pt(fs), color=B.TEXT, fontweight="bold" if hl else "normal", zorder=6)
    draw_flag(r["code"], lab_x - FW - 12, yc, FW * 3 / 4)
    full, part = divmod(r["ddd"], PER)
    for k in range(int(full)):
        capsule(lab_x + k * step, yc, 1)
    xe = lab_x + full * step
    if part >= 1:                                        # skip slivers under 1 dose
        capsule(xe, yc, part / PER); xe += step
    ax.text(xe + 4, yc, f"{r['ddd']:.0f}", ha="left", va="center",
            fontsize=B.pt(fs), fontweight="bold", color=B.TEXT, zorder=6)
    assert xe + 4 + B._text_w(ax, f"{r['ddd']:.0f}", fs, "bold") <= x0 + colw + 2, r["country"]

B.footer(ax, "Source: OECD Health Statistics 2026, Pharmaceutical consumption (N06A antidepressants)", note=note)
B.save(fig, f"{a.out}_{a.fmt}.png")
