"""One day in the EU: people aged 15-34 who die on an average day, by cause (dot donut).
Each dot = 1 death per day (year total / 365, rounded). Data: Eurostat hlth_cd_aro + demo_magec."""
import os, sys
import numpy as np
import pandas as pd
from matplotlib.patches import Circle, Polygon, FancyBboxPatch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brand as B

HERE = os.path.dirname(os.path.abspath(__file__))
p = B.parser(data="estat_hlth_cd_aro_filtered_en.csv", highlight="none")
p.set_defaults(theme="blue")
p.add_argument("--deaths", default=os.path.join(HERE, "estat_demo_magec_mf.csv"), help="demo_magec CSV with sex M and F")
p.add_argument("--year", type=int, default=2023)
p.add_argument("--geo", default="EU27_2020")
a = B.parse(p)
Y, G = a.year, a.geo

# ---- data ---------------------------------------------------------------------------
c = pd.read_csv(a.data)
c = c[(c.resid == "TOT_RESID") & (c.geo == G) & (c.TIME_PERIOD == Y)]
assert c.age.nunique() == 4, "causes for 15-34 incomplete"
d = pd.read_csv(a.deaths)
d = d[(d.geo == G) & (d.TIME_PERIOD == Y) & d.age.isin([f"Y{k}" for k in range(15, 35)])]
assert {"M", "F"} <= set(d.sex) and d[d.sex == "M"].age.nunique() == 20 and d[d.sex == "F"].age.nunique() == 20
DAYS = 366 if Y % 4 == 0 else 365

def by_cause(sex):
    cs = c[c.sex == sex].groupby("icd10").OBS_VALUE.sum()
    tot = d[d.sex.isin(["M", "F"] if sex == "T" else [sex])].OBS_VALUE.sum()
    out = [("Suicide", cs["X60-X84_Y870"]), ("Road and transport", cs["V_Y85"]),
           ("Poisoning & overdoses", cs["X40-X49"]), ("Homicide", cs["X85-Y09_Y871"]),
           ("Falls", cs["W00-W19"]), ("Drowning", cs["W65-W74"])]
    out.append(("Other injuries", cs["V01-Y89"] - sum(v for _, v in out)))
    out += [("Cancer", cs["C00-D48"]), ("Other illnesses", tot - cs["V01-Y89"] - cs["C00-D48"])]
    assert all(v >= 0 for _, v in out) and abs(sum(v for _, v in out) - tot) < 1e-6
    return dict(out), int(tot)

cT, total = by_cause("T"); cM, totM = by_cause("M"); cF, totF = by_cause("F")
assert totM + totF == total
for k in cT:                                     # causes: men + women = total (Eurostat T row)
    assert abs(cM[k] + cF[k] - cT[k]) <= 2, (k, cM[k], cF[k], cT[k])
names = list(cT)
per_day = [cT[k] / DAYS for k in names]
N = round(total / DAYS)
n = [int(x) for x in per_day]                   # largest remainder -> figures add up to N exactly
for i in sorted(range(len(n)), key=lambda i: per_day[i] - n[i], reverse=True)[:N - sum(n)]:
    n[i] += 1
assert sum(n) == N
men = [int(np.floor(k * cM[nm] / (cM[nm] + cF[nm]) + 0.5)) for k, nm in zip(n, names)]
df = pd.DataFrame(dict(cause=names, deaths=[int(cT[k]) for k in names], men=[int(cM[k]) for k in names],
                       women=[int(cF[k]) for k in names], per_day=np.round(per_day, 2), figures=n,
                       figures_men=men, figures_women=[a_ - b_ for a_, b_ in zip(n, men)]))
df["dots"] = df.figures
df.to_csv(a.out + ".csv", index=False)
NM, NF = int(df.figures_men.sum()), int(df.figures_women.sum())
print("men/day", round(totM / DAYS, 1), "->", NM, " women/day", round(totF / DAYS, 1), "->", NF)

# ---- chart ----------------------------------------------------------------------------
fig, ax = B.canvas(a.fmt)
w, h = fig.brand_size
m = B.margin(w)
y = B.header(ax, f"One day, {N} young lives",
             f"People aged 15\u201334 who die on an average day in the EU, by cause, {Y}")
note = (f"Each figure = 1 death a day: {total:,} deaths in {Y} / {DAYS} days, rounded. "
        "\u00b7 Causes: deaths of residents, ICD-10. 'Other illnesses' = all deaths minus the causes shown.")
y_bot = B.footer_top(ax, note) - 4

# one clearly different colour per cause (9 causes: 8 fills + hollow rings for "Other injuries")
COL = {"Suicide": B.DATA[1], "Road and transport": B.DATA[0], "Poisoning & overdoses": "#B5E853",
       "Homicide": "#C59BFF", "Falls": B.DATA[2], "Drowning": B.NAVY, "Other injuries": None,
       "Cancer": B.WHITE, "Other illnesses": B.MUTED}
df["group"] = ["inj"] * 7 + ["ill"] * 2
K = 4                                    # rings of dots
GAPA = np.radians(3)                     # gap between causes
GAPG = np.radians(14)                    # bigger gap between injuries and illnesses
gaps = [GAPA if df.group[i] == df.group[(i + 1) % len(df)] else GAPG for i in range(len(df))]

def person(x_, y_, col, rr, female=False, hollow=False):
    """Little figure centred at (x_, y_), height 2*rr. Men: straight body, women: dress (wider at the bottom)."""
    H = 2 * rr
    hr = H * 0.2
    kw = dict(facecolor="none", edgecolor=col, lw=2.4) if hollow else dict(facecolor=col, edgecolor="none")
    ax.add_patch(Circle((x_, y_ - H / 2 + hr), hr - (1.2 if hollow else 0), zorder=5, **kw))
    top, bot = y_ - H / 2 + 2 * hr + H * 0.05, y_ + H / 2
    if female:
        tw, bw = H * 0.15, H * 0.8
        pts = [(x_ - tw, top), (x_ + tw, top), (x_ + bw / 2, bot), (x_ - bw / 2, bot)]
        ax.add_patch(Polygon(pts, closed=True, joinstyle="round", zorder=5, **kw))
    else:
        bw = H * 0.56
        ax.add_patch(FancyBboxPatch((x_ - bw / 2, top), bw, bot - top, zorder=5,
                                    boxstyle=f"round,pad=0,rounding_size={bw * 0.32}", **kw))

def dot(x_, y_, cause, rr, female=False):
    c_ = COL[cause]
    person(x_, y_, B.WHITE if c_ is None else c_, rr, female, hollow=c_ is None)

def layout(r1, S, SP):
    rk = r1 + S * np.arange(K)
    out = []
    for k in df.dots:
        raw = k * rk / rk.sum()
        cnt = np.floor(raw).astype(int)
        for i in np.argsort(-(raw - cnt))[:k - cnt.sum()]:
            cnt[i] += 1
        out.append((cnt, max(cnt[i] * SP / rk[i] for i in range(K))))
    return rk, out, sum(sp for _, sp in out) + sum(gaps)

# vertical budget: group headers, circle, legend
GH, LEG_ROWS, LROW = 70, 4, 44
legend_h = 34 + LEG_ROWS * LROW
WIDE = B.is_wide(ax)                     # x_post etc.: circle left, legend right
if WIDE:
    GH, LROW = 0, 50                      # group totals go into the legend headers -> bigger circle
    ROUT = (y_bot - y - GH - 24) / 2
else:
    ROUT = min((w - 2 * m) / 2, (y_bot - y - GH - legend_h - 40) / 2)
best = None                              # biggest figures that fit; try 3-6 rings (fonts differ per PC)
for K in (4, 5, 3, 6):                   # 4 rings first (the approved look), then the others
    for DR in range(28, 7, -1):
        S, SP = 2 * DR + 8, 2 * DR + 7
        r1 = ROUT - (K - 1) * S - DR
        if r1 < max(60, 0.4 * ROUT):          # keep a big enough hole for the number
            continue
        rk, lay, need = layout(r1, S, SP)
        if need <= 2 * np.pi:
            best = (DR, K, S, SP, r1)
            break
    if best:
        break
if best is None:
    raise SystemExit(f"figures do not fit in this format ({a.fmt}); try another --fmt")
DR, K, S, SP, r1 = best
rk, lay, need = layout(r1, S, SP)
stretch = (2 * np.pi - sum(gaps)) / (need - sum(gaps))
rout = rk[-1] + DR
F1, F2 = (22, 19) if WIDE else (19, 17)
cx, cy = w / 2, y + GH + rout
if WIDE:                                  # centre circle + legend as one block
    _inj = df[df.group == "inj"]
    _wc = lambda rows: max(46 + B._text_w(ax, c_, F1, "bold") + B._text_w(ax, f"{n_} a day", F2)
                           for c_, n_ in zip(rows.cause, rows.dots))
    block = 2 * rout + 90 + _wc(_inj[:LEG_ROWS]) + 60 + _wc(_inj[LEG_ROWS:])
    assert block <= w - 2 * m + 2, block
    cx = m + (w - 2 * m - block) / 2 + rout
    cy = y + (y_bot - y) / 2
pos = lambda r, t: (cx + r * np.sin(t), cy - r * np.cos(t))   # t = angle from 12 o'clock, clockwise

th = GAPG / 2
gspan, mids = {}, []
for i, ((_, r), (cnt, span)) in enumerate(zip(df.iterrows(), lay)):
    span *= stretch
    spots = sorted([(th + span / 2 + (j - (cnt[ri] - 1) / 2) * SP / rk[ri], rk[ri])
                    for ri in range(K) for j in range(cnt[ri])])          # clockwise: men first, then women
    for q, (t_, rad_) in enumerate(spots):
        dot(*pos(rad_, t_), r.cause, DR * 1.12)
    g0, _ = gspan.get(r.group, (th, th))
    gspan[r.group] = (min(g0, th), th + span)
    mids.append(th + span / 2)
    th += span + gaps[i]
assert abs(th - GAPG / 2 - 2 * np.pi) < 1e-6

for g, (t0, t1) in gspan.items():         # soft band behind each group
    ts = np.linspace(t0 - np.radians(1.5), t1 + np.radians(1.5), 160)
    ri_, ro_ = r1 - DR - 14, rout + 14
    ax.add_patch(Polygon([pos(ro_, t) for t in ts] + [pos(ri_, t) for t in ts[::-1]], closed=True,
                         facecolor=B.WHITE, alpha=0.07, edgecolor="none", zorder=2))
inj = int(df.dots[df.group == "inj"].sum()); ill = int(df.dots[df.group == "ill"].sum())
assert inj + ill == N
hy = cy - rout - 30
for txt, n_, ha, dx in ([] if WIDE else [("INJURIES", inj, "left", 24), ("ILLNESSES", ill, "right", -24)]):
    ax.text(cx + dx, hy - 4, f"{txt}  {n_} a day", fontsize=B.pt(22), fontweight="bold", color=B.TEXT,
            ha=ha, va="bottom", zorder=6)
assert WIDE or hy - 34 > y, (hy, y)

# centre: the daily number
sc = min(1.0, (r1 - DR) / 192)            # scale the centre text with the hole
ax.text(cx, cy - 30 * sc, str(N), fontsize=B.pt(150 * sc), fontweight="bold", color=B.TEXT, ha="center", va="center", zorder=6)
ax.text(cx, cy + 72 * sc, "young Europeans\ndie every day", fontsize=B.pt(max(17, 26 * sc)), color=B.TEXT_SOFT,
        ha="center", va="center", linespacing=1.0, zorder=6)
assert B._text_w(ax, str(N), 150 * sc, "bold") < 2 * (r1 - DR) - 30 * sc

# legend: illnesses on the left (1 column), injuries on the right (2 columns)
def leg(x_, y_, cause, n_):
    dot(x_ + 13, y_, cause, 17 if not WIDE else 19)
    ax.text(x_ + 38, y_, cause, fontsize=B.pt(F1), fontweight="bold", color=B.TEXT, va="center", zorder=6)
    ax.text(x_ + 46 + B._text_w(ax, cause, F1, "bold"), y_, f"{n_} a day", fontsize=B.pt(F2),
            color=B.TEXT_SOFT, va="center", zorder=6)
    return x_ + 46 + B._text_w(ax, cause, F1, "bold") + B._text_w(ax, f"{n_} a day", F2)
ill_rows = df[df.group == "ill"]; inj_rows = df[df.group == "inj"]
if WIDE:   # legend to the right of the circle: illnesses block, then injuries in two columns
    wcol = lambda rows: max(46 + B._text_w(ax, c_, F1, "bold") + B._text_w(ax, f"{n_} a day", F2)
                            for c_, n_ in zip(rows.cause, rows.dots))
    w0, w1 = wcol(inj_rows[:LEG_ROWS]), wcol(inj_rows[LEG_ROWS:])
    x0 = cx + rout + 90
    colx = [x0, x0 + w0 + 60]
    ly0 = cy - (34 + 2 * LROW + 34 + 34 + LEG_ROWS * LROW) / 2 + 18
    ax.text(colx[0], ly0, f"ILLNESSES  {ill} a day", fontsize=B.pt(19), fontweight="bold", color=B.TEXT_SOFT, va="center")
    for k, (_, r) in enumerate(ill_rows.iterrows()):
        leg(colx[0], ly0 + 40 + k * LROW, r.cause, r.dots)
    ly1 = ly0 + 40 + 2 * LROW + 34
    ax.text(colx[0], ly1, f"INJURIES  {inj} a day", fontsize=B.pt(19), fontweight="bold", color=B.TEXT_SOFT, va="center")
    for k, (_, r) in enumerate(inj_rows.iterrows()):
        c_, rw = divmod(k, LEG_ROWS)
        e = leg(colx[c_], ly1 + 40 + rw * LROW, r.cause, r.dots)
        assert e < (colx[1] - 10 if c_ == 0 else w - m + 2), (r.cause, e)
    assert ly1 + 40 + (LEG_ROWS - 1) * LROW + 18 < y_bot and ly0 - 12 > y
else:
    ly0 = cy + rout + 46
    ax.plot([m, w - m], [ly0 - 14, ly0 - 14], color=B.LINE, lw=1, zorder=3)
    colx = [m, m + 0.31 * (w - 2 * m), m + 0.655 * (w - 2 * m)]
    ax.text(colx[0], ly0 + 6, "ILLNESSES", fontsize=B.pt(15), fontweight="bold", color=B.MUTED, va="center")
    ax.text(colx[1], ly0 + 6, "INJURIES", fontsize=B.pt(15), fontweight="bold", color=B.MUTED, va="center")
    for k, (_, r) in enumerate(ill_rows.iterrows()):
        e = leg(colx[0], ly0 + 34 + 12 + k * LROW, r.cause, r.dots); assert e < colx[1] - 10, r.cause
    for k, (_, r) in enumerate(inj_rows.iterrows()):
        c_, rw = divmod(k, LEG_ROWS)
        e = leg(colx[1 + c_], ly0 + 34 + 12 + rw * LROW, r.cause, r.dots)
        assert e < (colx[2] - 10 if c_ == 0 else w - m + 2), (r.cause, e)
    assert ly0 + 34 + 12 + (LEG_ROWS - 1) * LROW + 18 < y_bot

B.footer(ax, f"Source: Eurostat (hlth_cd_aro, demo_magec), data {Y}", note=note)
B.save(fig, a.out + ".png")
print(df.to_string()); print("K", K, "DR", DR, "r1", round(r1), "rout", round(rout))
