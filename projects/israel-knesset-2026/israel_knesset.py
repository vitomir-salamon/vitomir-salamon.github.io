"""
What the Knesset would look like - one dot per seat (120), coloured by party, parties grouped into blocs
with labelled arcs around the hemicycle. EU Meets Data branding.

Polls (full party breakdown, 120 seats):
  kan   - Kan 11 (Kantar), published 11 Oct 2026  (as reported by Haaretz)
  ch12  - Channel 12 (Midgam), published 12 Oct 2026 (as reported by Haaretz)
Run:  py israel_knesset.py                       -> Kan 11, Instagram 4:5
      py israel_knesset.py --poll ch12
      py israel_knesset.py --fmt youtube --theme navy
"""
import argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in [HERE, os.path.join(HERE, "..", "..", "brands", "eumd"), os.path.join(HERE, "brands", "eumd")]:
    if os.path.exists(os.path.join(p, "brand.py")):
        sys.path.insert(0, p); break
import brand as B
import numpy as np
import pandas as pd
from matplotlib.patches import Circle, Arc

ap = argparse.ArgumentParser()
ap.add_argument("--poll", choices=["kan", "ch12"], default="kan")
ap.add_argument("--fmt", default="ig_post"); ap.add_argument("--theme", choices=list(B.THEMES))
args = ap.parse_args()
if args.theme:
    B.set_theme(args.theme)
os.chdir(HERE)

# ---- Data ------------------------------------------------------------------------------------
POLLS = {
    "kan":  ("Kan 11 poll, 11 October 2026",
             {"Likud": 20, "Otzma Yehudit": 9, "United Torah Judaism": 8, "Shas": 7, "Religious Zionism": 5,
              "Amcha Yisrael": 4, "Reservists": 4, "Yisrael Beiteinu": 8, "Together": 12, "Yashar": 22,
              "The Democrats": 8, "Ra'am": 5, "Joint List": 8}),
    "ch12": ("Channel 12 poll, 12 October 2026",
             {"Likud": 20, "Otzma Yehudit": 8, "United Torah Judaism": 7, "Shas": 8, "Religious Zionism": 6,
              "Amcha Yisrael": 0, "Reservists": 4, "Yisrael Beiteinu": 9, "Together": 13, "Yashar": 23,
              "The Democrats": 9, "Ra'am": 5, "Joint List": 8}),
}
# blocs in seating order (right of the chamber -> left), party colours within each bloc's family
BLOCS = [
    ("Netanyahu's coalition", ["Likud", "Shas", "United Torah Judaism", "Otzma Yehudit", "Religious Zionism", "Amcha Yisrael"],
     ["#0B2E8A", "#1F4FD8", "#3B6CF0", "#5B86F5", "#7FA2F8", "#A3BEFB"]),
    ("Not aligned", ["Reservists"], ["#9AA6BD"]),
    ("Eisenkot-led opposition", ["Yisrael Beiteinu", "Together", "Yashar", "The Democrats"],
     ["#0B7A6E", "#0E9E8E", "#2CC2B0", "#6FD9CC"]),
    ("Arab parties", ["Ra'am", "Joint List"], ["#E8892B", "#F6AD55"]),
]
TITLE, SEATS = POLLS[args.poll]
assert sum(SEATS.values()) == 120, f"seats add up to {sum(SEATS.values())}, not 120"

# ---- Seat positions (classic parliament hemicycle) --------------------------------------------
def hemicycle(n=120, rows=7, r_in=0.42):
    radii = np.linspace(r_in, 1.0, rows)
    per = radii / radii.sum() * n
    counts = np.floor(per).astype(int)
    for i in np.argsort(-(per - counts))[: n - counts.sum()]:
        counts[i] += 1
    pts = []
    for r, c in zip(radii, counts):
        for a in np.linspace(np.pi, 0, c):       # left -> right
            pts.append((a, r))
    pts.sort(key=lambda p: (-p[0], p[1]))        # sweep left -> right, inner -> outer
    return pts, (1.0 - r_in) / (rows - 1)

# ---- Canvas ------------------------------------------------------------------------------------
W, H = (1920, 1080) if args.fmt == "youtube" else B.SIZES[args.fmt]
fig, ax = B.canvas((W, H))
m = B.margin(W)
wide = W / H >= 1.4
coal = sum(SEATS[p] for p in BLOCS[0][1])
y = B.header(ax, "What the next Knesset\ncould look like",
             f"Seat projection, one dot = one seat · {TITLE}")
TOP = y + 70
legend_h = 230 if not wide else 0
BOT = B.footer_top(ax, note=True) - legend_h

# hemicycle size: as large as the free box allows
if wide:
    cx, R = W * 0.36, min((W * 0.62 - m) / 2 - 120, BOT - TOP - 60)
    base = BOT - 40
else:
    ly_leg = B.footer_top(ax, note=True) - 215           # legend sits just above the footer
    base = ly_leg - 75
    R = min((W - 2 * m) / 2 - 120, base - TOP - 70)      # leave room for the bloc labels at the sides
    cx = W / 2
    spare = base - (TOP + R + 70)                        # width-limited: split the spare height evenly
    base -= spare * 0.55; ly_leg -= spare * 0.45
pts, step = hemicycle()
dot = step * R * 0.42

seq = [(party, col, bi) for bi, (_, parties, cols) in enumerate(BLOCS[::-1]) for party, col in zip(parties[::-1], cols[::-1])]
# order across the chamber, left -> right: Arab parties, opposition, not aligned, coalition
seq = [(p, c, bi) for (bname, parties, cols) in BLOCS[::-1] for p, c, bi in
       [(pp, cc, bname) for pp, cc in zip(parties[::-1], cols[::-1])]]
seat_party = [s for s in seq for _ in range(SEATS[s[0]])]
bloc_angles = {}
for (a, r), (party, col, bname) in zip(pts, seat_party):
    x, yy = cx + np.cos(a) * r * R, base - np.sin(a) * r * R
    ax.add_patch(Circle((x, yy), dot, facecolor=col, edgecolor="none", zorder=5))
    bloc_angles.setdefault(bname, []).append(a)

# bloc arcs with labels around the outside
for bname, angs in bloc_angles.items():
    a0, a1 = np.degrees(min(angs)), np.degrees(max(angs))
    rr = R + dot + 22
    ax.add_patch(Arc((cx, base), 2 * rr, 2 * rr, theta1=-a1, theta2=-a0, color=B.TEXT_SOFT, lw=2, zorder=4))
    amid = np.radians((a0 + a1) / 2)
    n = sum(SEATS[p] for p in next(b[1] for b in BLOCS if b[0] == bname))
    lx, ly = cx + np.cos(amid) * (rr + 30), base - np.sin(amid) * (rr + 30)
    ha = "center" if abs(np.cos(amid)) < 0.35 else ("left" if np.cos(amid) > 0 else "right")
    ax.text(lx, ly, f"{bname}\n{n}", ha=ha, va="center", fontsize=B.pt(17 if not wide else 18), fontweight="bold",
            color=B.TEXT, linespacing=1.15, zorder=6)

# centre: majority line
ax.text(cx, base - 4, f"{coal}", ha="center", va="bottom", fontsize=B.pt(64), fontweight="bold", color=B.TEXT)
ax.text(cx, base + 6, f"coalition seats · 61 needed", ha="center", va="top", fontsize=B.pt(17), color=B.MUTED)

# party legend: one column per bloc, header = bloc name and total
lx0 = W * 0.66 if wide else m
lw = (W - m - lx0) / (1 if wide else len(BLOCS))
ly = TOP + 10 if wide else ly_leg
for k, (bname, parties, cols) in enumerate(BLOCS):
    x = lx0 if wide else lx0 + k * lw
    y0 = ly if not wide else ly + sum(34 + 30 * sum(SEATS[p] > 0 for p in b[1]) + 18 for b in BLOCS[:k])
    n = sum(SEATS[p] for p in parties)
    ax.text(x, y0, f"{bname}  {n}", fontsize=B.pt(17), fontweight="bold", color=B.TEXT, va="center")
    yy = y0 + 32
    for p_, c_ in zip(parties, cols):
        if SEATS[p_] == 0:
            continue
        ax.add_patch(Circle((x + 8, yy), 8, facecolor=c_, edgecolor="none"))
        ax.text(x + 24, yy, f"{p_}  {SEATS[p_]}", fontsize=B.pt(15), color=B.TEXT_SOFT, va="center")
        yy += 28

B.footer(ax, f"Source: {TITLE.split(',')[0]} via Haaretz · Israel votes on 27 October 2026",
         note="Bloc grouping as reported by the publisher; polls differ - other polls show different seat counts")
out = f"israel_knesset_{args.poll}_{W}x{H}"
B.save(fig, out + ".png")
pd.Series(SEATS, name="seats").to_csv(out + ".csv", encoding="utf-8-sig")
