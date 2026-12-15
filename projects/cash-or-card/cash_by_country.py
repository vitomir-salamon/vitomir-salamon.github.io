"""Who still pays cash? Payment instruments at the point of sale by country - ECB SPACE 2024 (Chart 5).
Premium version: pill bars, hairline separators, no zebra."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as B
from matplotlib.patches import Rectangle, FancyBboxPatch

a = B.cli(data="cash_by_country.csv")              # highlight off by default; --highlight HR works
rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
for r in rows:
    for k in list(r)[1:]:
        r[k] = int(r[k])
    r["other_n"] = 100 - r["cash_n"] - r["card_n"] - r["mobile_n"]
    assert 0 <= r["other_n"] <= 8 and r["cash_v"] + r["card_v"] + r["mobile_v"] <= 100, r
    r["name"] = "Euro area" if r["code"] == "EA" else B.country_name(r["code"])
ea = next(r for r in rows if r["code"] == "EA")
ctry = [r for r in rows if r["code"] != "EA"]
assert len(ctry) == 20 and all(B.country_code(r["code"]) for r in ctry)
assert (ea["cash_n"], ea["card_n"]) == (52, 39)
missing = [B.COUNTRIES[c] for c in B.COUNTRIES if c not in {r["code"] for r in ctry}]
assert len(ctry) + len(missing) == 27
order = sorted(rows, key=lambda r: (-r["cash_n"], r["name"]))

SEG = [("cash_n", B.DATA[0], "Cash"), ("card_n", B.DATA[3], "Card"), ("mobile_n", B.DATA[2], "Mobile"),
       ("other_n", B.LINE, "Other")]
fig, ax = B.canvas(a.fmt)
W, H = fig.brand_size
m = B.margin(W)
y = B.header(ax, "Who still pays cash?",
             "How people pay in shops, cafés and other points of sale\nShare of the number of payments, 2024")

# legend with drawn icons: coin, card, phone, dot
from matplotlib.patches import Circle, Arc
def ic_cash(x, yc, s, col):
    ax.add_patch(Circle((x + s / 2, yc), s * 0.48, fc=col, ec=B.ON_DATA, lw=1.4, zorder=6))
    ax.add_patch(Circle((x + s / 2, yc), s * 0.30, fc="none", ec=B.ON_DATA, lw=1, alpha=0.6, zorder=7))
    ax.text(x + s / 2, yc + 0.5, "\u20ac", fontsize=B.pt(s * 0.5), fontweight="bold", color=B.ON_DATA,
            ha="center", va="center", zorder=8)
    return s
def ic_card(x, yc, s, col):
    w, h = s * 1.45, s * 0.95
    ax.add_patch(FancyBboxPatch((x, yc - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={s * 0.14}",
                                fc=col, ec=B.ON_DATA, lw=1.4, zorder=6))
    ax.add_patch(FancyBboxPatch((x + w * 0.14, yc - h * 0.18), w * 0.26, h * 0.32, boxstyle="round,pad=0,rounding_size=2",
                                fc="#E7C77A", ec=B.ON_DATA, lw=0.9, zorder=7))
    for k in range(2):
        d = s * (0.3 + 0.28 * k)
        ax.add_patch(Arc((x + w * 0.58, yc), d, d, theta1=-50, theta2=50, color=B.ON_DATA, lw=1.3, zorder=7))
    return w
def ic_phone(x, yc, s, col):
    w, h = s * 0.62, s * 1.05
    ax.add_patch(FancyBboxPatch((x, yc - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={s * 0.12}",
                                fc=col, ec=B.ON_DATA, lw=1.4, zorder=6))
    ax.add_patch(FancyBboxPatch((x + w * 0.16, yc - h * 0.36), w * 0.68, h * 0.6, boxstyle="round,pad=0,rounding_size=1.5",
                                fc="#FFFFFF", alpha=0.75, ec="none", zorder=7))
    ax.add_patch(Circle((x + w / 2, yc + h * 0.37), s * 0.05, fc=B.ON_DATA, zorder=7))
    return w
def ic_other(x, yc, s, col):
    for k in range(3):
        ax.add_patch(Circle((x + s * 0.18 + k * s * 0.32, yc), s * 0.12, fc=col, ec=B.ON_DATA, lw=1, zorder=6))
    return s
ICON = {"Cash": ic_cash, "Card": ic_card, "Mobile": ic_phone, "Other": ic_other}
lx, isz, lyc = m, 28, y + 8
for _, col, lab in SEG:
    iw = ICON[lab](lx, lyc, isz, col)
    ax.text(lx + iw + 10, lyc, lab, fontsize=B.pt(18), color=B.TEXT, va="center")
    lx += iw + 10 + B._text_w(ax, lab, 18) + 34
y += 12
y += 44

note = ("Other = vouchers, transfers, cheques etc. · Germany and the Netherlands: national central bank surveys;"
        " Germany uses a narrower definition of point of sale")
bottom = B.footer_top(ax, note) - 70
wide = B.is_wide(ax)
ncol = 2 if wide else 1                               # 16:9 formats: two tables side by side
per = -(-len(order) // ncol)
colgap = 56
tw = (W - 2 * m - colgap * (ncol - 1)) / ncol
name_w, val_w = (150, 70) if wide else (176, 86)
head_h = 30
row_h = (bottom - y - head_h) / per
assert row_h >= 24, f"rows too tight ({row_h:.0f} px) for --fmt {a.fmt}"
bh = min(24, row_h * 0.56)
fs = min(17, row_h * 0.5)                             # text shrinks a little if rows get tight

def table(x0t, sub, y):
    x1t = x0t + tw
    bx0, bx1 = x0t + name_w, x1t - val_w
    sc = (bx1 - bx0) / 100
    ax.text(x0t, y, "COUNTRY", fontsize=B.pt(13), fontweight="bold", color=B.MUTED, va="top")
    ax.text(bx0, y, "BY NUMBER OF PAYMENTS", fontsize=B.pt(13), fontweight="bold", color=B.MUTED, va="top")
    ax.text(x1t, y, "CASH BY VALUE", fontsize=B.pt(13), fontweight="bold", color=B.MUTED, va="top", ha="right")
    y += head_h
    ax.plot([x0t, x1t], [y - 6, y - 6], color=B.TEXT, lw=1.2, alpha=0.8, zorder=3)
    for i, r in enumerate(sub):
        yc = y + i * row_h + row_h / 2
        is_ea = r["code"] == "EA"
        hl = (not is_ea) and B.is_highlight(a, code=r["code"])
        if hl:
            B.row_band(ax, x0t - 12, x1t + 12, yc, row_h, 1, highlight=True)
        if is_ea:                                     # soft tinted band for the average
            ax.add_patch(FancyBboxPatch((x0t - 12, yc - row_h / 2 + 2), tw + 24, row_h - 4,
                                        boxstyle="round,pad=0,rounding_size=8", fc=B.BAND, alpha=0.06, ec="none", zorder=2))
        elif i < len(sub) - 1 and sub[i + 1]["code"] != "EA":
            ax.plot([x0t, x1t], [yc + row_h / 2] * 2, color=B.LINE, lw=0.8, alpha=0.7, zorder=2)
        strong = is_ea or hl
        ax.text(x0t, yc, r["name"], fontsize=B.pt(fs), color=B.TEXT if strong else B.TEXT_SOFT, va="center",
                fontweight="bold" if strong else "normal")
        pill = FancyBboxPatch((bx0, yc - bh / 2), 100 * sc, bh, boxstyle=f"round,pad=0,rounding_size={bh / 2}",
                              fc="none", ec="none", zorder=4)
        ax.add_patch(pill)
        x = bx0
        for key, col, _ in SEG:
            v = r[key]
            seg = Rectangle((x, yc - bh / 2), v * sc, bh, fc=col, ec="none", zorder=4)
            ax.add_patch(seg); seg.set_clip_path(pill)
            if x > bx0 and v > 0:
                ax.plot([x, x], [yc - bh / 2, yc + bh / 2], color=B.GROUND, lw=2.2, zorder=5)
            if key in ("cash_n", "card_n"):
                ax.text(x + 10, yc, f"{v}%", fontsize=B.pt(min(15, fs)), fontweight="bold", color=B.ON_DATA, va="center", zorder=6)
            elif key == "mobile_n" and v >= 10:
                ax.text(x + v * sc / 2, yc, f"{v}", fontsize=B.pt(14), fontweight="bold", color=B.ON_DATA, ha="center",
                        va="center", zorder=6)
            x += v * sc
        ax.text(x1t, yc, f"{r['cash_v']}%", fontsize=B.pt(fs), color=B.TEXT if strong else B.TEXT_SOFT,
                fontweight="bold" if strong else "normal", ha="right", va="center")
    yb = y + per * row_h
    ax.plot([x0t, x1t], [yb + 4] * 2, color=B.TEXT, lw=1.2, alpha=0.8, zorder=3)
    ax.plot([bx0 + 50 * sc] * 2, [y - 4, y + len(sub) * row_h + 4], color=B.TEXT, lw=0.8, ls=(0, (2, 3)),
            alpha=0.45, zorder=3)
    ax.text(bx0 + 50 * sc, yb + 10, "50%", fontsize=B.pt(13), color=B.MUTED, ha="center", va="top")
    return yb

for c in range(ncol):
    y_rows = table(m + c * (tw + colgap), order[c * per:(c + 1) * per], y)

yy = y_rows + 34
ax.text(m, yy, "Not in the ECB survey (outside the euro area in 2024): " + ", ".join(missing),
        fontsize=B.pt(14), color=B.MUTED, va="top")
assert yy + 26 < B.footer_top(ax, note)
B.footer(ax, "Source: ECB, SPACE 2024, Chart 5 (survey Sep 2023 - Jun 2024)", note=note)
B.save(fig, a.out + ".png")
