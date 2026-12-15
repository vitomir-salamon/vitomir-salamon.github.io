"""
Israel's Knesset election (27 October 2026) - can Netanyahu's coalition bloc reach 61 of 120 seats?
One bar per recent poll: seats for the coalition bloc, the opposition bloc, the Arab parties and others,
with the 61-seat majority line. EU Meets Data branding.

Data: seat projections as reported by i24NEWS (8 Oct 2026), Haaretz on Kan 11 (11 Oct 2026) and on
      Channel 12 (12 Oct 2026), and The Jerusalem Post on Channel 14 (late Sept 2026).
      Outlets define the blocs slightly differently - see the footnote.
Run:  py israel_polls.py                 -> Instagram 4:5
      py israel_polls.py --fmt youtube   -> 1920x1080 (also: story, ig_square, x_post)
"""
import argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in [HERE, os.path.join(HERE, "..", "..", "brands", "eumd"), os.path.join(HERE, "brands", "eumd")]:
    if os.path.exists(os.path.join(p, "brand.py")):
        sys.path.insert(0, p); break
import brand as B
import pandas as pd
from matplotlib.patches import FancyBboxPatch

ap = argparse.ArgumentParser(); ap.add_argument("--fmt", default="ig_post")
ap.add_argument("--theme", choices=list(B.THEMES), help="light / blue / navy")
args = ap.parse_args()
if args.theme:
    B.set_theme(args.theme)
os.chdir(HERE)

# ---- Data (seats out of 120). None = not reported by the outlet ----------------------------
POLLS = [  # pollster / channel, date, coalition, opposition, arab, other
    ("i24NEWS",    "8 Oct",       60, 48, 12, 0),
    ("Kan 11",     "11 Oct",      53, 50, 13, 4),
    ("Channel 12", "12 Oct",      49, 54, 13, 4),
    ("Channel 14", "late Sept",   63, None, None, None),
]
OTHER = "#C9D3E6" if B.THEME == "light" else "#3A4F7A"
SEGMENTS = [("Netanyahu's coalition bloc", "#7FA8FF"), ("Opposition bloc (Eisenkot, Bennett & co.)", "#4FD1C5"),
            ("Arab parties", "#F6AD55"), ("Others / not reported", OTHER)]
MAJORITY = 61

# ---- Canvas ---------------------------------------------------------------------------------
W, H = (1920, 1080) if args.fmt == "youtube" else B.SIZES[args.fmt]
fig, ax = B.canvas((W, H))
m = B.margin(W)
wide = W / H >= 1.4
y = B.header(ax, "Can Netanyahu's bloc\nreach 61 seats?",
             "Knesset seat projections in recent polls · election on 27 October 2026")
y = B.legend(ax, [(l, c) for l, c in SEGMENTS], y=y - 6, cols=2)
NOTE = ("Bloc definitions differ slightly between outlets; Channel 14 only reported the coalition bloc · "
        "61 of 120 seats = majority")
TOP, BOT = B.content_top(y, gap=40), B.footer_top(ax, note=NOTE)

# ---- Bars -----------------------------------------------------------------------------------
LABEL_W = 230 if wide else 200
X0, X1 = m + LABEL_W, W - m
per_seat = (X1 - X0) / 120
ROW = (BOT - TOP) / len(POLLS)
bar_h = min(84, ROW * 0.5)
xs61 = X0 + MAJORITY * per_seat
for i, (name, date, *vals) in enumerate(POLLS):
    yc = TOP + (i + 0.5) * ROW
    ax.text(X0 - 24, yc - 12, name, ha="right", va="center", fontsize=B.pt(24), fontweight="bold", color=B.TEXT)
    ax.text(X0 - 24, yc + 18, date, ha="right", va="center", fontsize=B.pt(17), color=B.MUTED)
    filled = sum(v for v in vals if v)
    vals = [v if v is not None else 0 for v in vals]
    if filled < 120:                                    # anything not reported goes into 'others'
        vals[3] += 120 - filled
    x = X0
    for (lab, col), v in zip(SEGMENTS, vals):
        if v <= 0:
            continue
        w_ = v * per_seat
        ax.add_patch(FancyBboxPatch((x + 1.5, yc - bar_h / 2), w_ - 3, bar_h, boxstyle="round,pad=0,rounding_size=6",
                                    facecolor=col, edgecolor="none", zorder=4))
        if w_ > 46:
            ax.text(x + w_ / 2, yc, f"{v}", ha="center", va="center", fontsize=B.pt(22), fontweight="bold",
                    color=B.ON_DATA if col != OTHER else B.TEXT_SOFT, zorder=5)
        x += w_
    coal = vals[0]
    verdict = "majority" if coal >= MAJORITY else f"{MAJORITY - coal} short"
    ax.text(X0, yc - bar_h / 2 - 10, verdict, ha="left", va="bottom", fontsize=B.pt(15),
            color=B.HIGHLIGHT if coal >= MAJORITY else B.MUTED, fontweight="semibold")

# majority line
ax.plot([xs61, xs61], [TOP - 24, BOT - 6], color=B.ACCENT, lw=2.5, ls=(0, (5, 4)), zorder=6)
ax.text(xs61, TOP - 30, "61 = majority", ha="center", va="bottom", fontsize=B.pt(17), fontweight="bold", color=B.HIGHLIGHT)

B.footer(ax, "Sources: i24NEWS, Kan 11 and Channel 12 via Haaretz, Channel 14 via Jerusalem Post · Oct 2026",
         note=NOTE)
out = f"israel_polls_2026_{W}x{H}"
B.save(fig, out + ".png")
pd.DataFrame(POLLS, columns=["poll", "date", "coalition", "opposition", "arab_parties", "other"]).to_csv(
    out + ".csv", index=False, encoding="utf-8-sig")
