"""Spain general election 2026: 3D map of the 52 constituencies, filled from the smallest to the largest,
coloured by the list with the most votes (shade = its share), seat tally growing below. Story reel 1080x1920, 15 s.

    py spain_election_2026_map_reel.py            -> spain_election_2026_map_reel_story.mp4 + _story.png
Data: spain_2026_provinces.csv (Ministry of the Interior provisional results), es_provinces.geojson (Natural Earth).
"""
import os, sys, csv, json, subprocess, functools
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
try:
    import brand as B
except ImportError:
    d = HERE
    for _ in range(5):
        d = os.path.dirname(d)
        for sub in ("", os.path.join("brands", "eumd")):
            if os.path.exists(os.path.join(d, sub, "brand.py")):
                sys.path.insert(0, os.path.join(d, sub)); break
    import brand as B
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon as MPoly

p = B.parser(data="spain_2026_provinces.csv", fmt="story")
p.add_argument("--geo", default=os.path.join(HERE, "es_provinces.geojson"))
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=15.0)
p.add_argument("--still", action="store_true")
a = B.parse(p)
B._grain = functools.lru_cache(maxsize=4)(B._grain)

W, H, SAFE_TOP, m = 1080, 1920, 120, 72
FS, FT = 26, 54
pt = B.pt

# ---------------- data ----------------
P = list(csv.DictReader(open(os.path.join(HERE, a.data) if not os.path.isabs(a.data) else a.data, encoding="utf-8")))
for r in P:
    for k in ("seats", "valid_votes", "PP", "PSOE", "VOX", "FA", "OTHER"): r[k] = int(r[k])
    r["winner_pct"] = float(r["winner_pct"])
assert len(P) == 52 and sum(r["seats"] for r in P) == 350
TALLY = ["PP", "PSOE", "VOX", "FA", "OTHER"]
TOT = {k: sum(r[k] for r in P) for k in TALLY}
assert TOT == {"PP": 132, "PSOE": 116, "VOX": 52, "FA": 10, "OTHER": 40}, TOT
WINS = {w: sum(r["winner"] == w for r in P) for w in {r["winner"] for r in P}}
assert sum(WINS.values()) == 52
BY = {r["geo_name"]: r for r in P}

COL = {"PP": "#1F4FD8", "PSOE": "#E0394A", "VOX": "#2E9E4F", "FA": "#E8743B", "OTHER": "#B9C2D3", "EH BILDU": "#1FA5A0"}
NAME = {"PP": "PP", "PSOE": "PSOE", "EH BILDU": "EH Bildu", "VOX": "Vox", "FA": "Frente Amplio", "OTHER": "Others"}
SHADES = [(0, 0.55, "under 30%"), (30, 0.28, "30-40%"), (40, 0.0, "40% or more")]
def rgb(c): return np.array(plt.matplotlib.colors.to_rgb(c))
def shade(w, pct):
    k = [t for lo, t, _ in SHADES if pct >= lo][-1]
    return rgb(COL[w]) * (1 - k) + k
EMPTY = rgb("#E4E8EF")

# ---------------- timeline: smallest constituency first ----------------
ORDER = sorted(P, key=lambda r: r["valid_votes"])
T0, T1 = 1.0, 9.6
for i, r in enumerate(ORDER): r["t"] = T0 + (T1 - T0) * i / 51
T_END = T1 + 0.9
def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)

# ---------------- map geometry ----------------
geo_all = json.load(open(a.geo, encoding="utf-8"))["features"]
geo = [f for f in geo_all if not f["properties"].get("neighbour")]
NEIGH = [f for f in geo_all if f["properties"].get("neighbour")]
assert {f["properties"]["province"] for f in geo} == set(BY)
def rings_of(g):
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    return [poly[0] for poly in polys]
K = np.cos(np.radians(40))
def bbox(feats):
    xs, ys = [], []
    for f in feats:
        for ring in rings_of(f["geometry"]):
            for lo, la in ring: xs.append(lo * K); ys.append(-la)
    return min(xs), min(ys), max(xs), max(ys)
def fitter(bb, box):
    x0, y0, x1, y1 = bb; bx0, by0, bx1, by1 = box
    s = min((bx1 - bx0) / (x1 - x0), (by1 - by0) / (y1 - y0))
    ox = bx0 + ((bx1 - bx0) - (x1 - x0) * s) / 2; oy = by0 + ((by1 - by0) - (y1 - y0) * s) / 2
    return lambda lo, la: (ox + (lo * K - x0) * s, oy + (-la - y0) * s)
MAP_BOX = (60, 600, 1050, 1290); CAN_BOX = (60, 1262, 280, 1350)
main_f = [f for f in geo if not f["properties"]["canary"]]
F_MAIN = fitter(bbox(main_f), (MAP_BOX[0], MAP_BOX[1] - 40, MAP_BOX[2], MAP_BOX[3] + 40))
F_CAN = fitter(bbox([f for f in geo if f["properties"]["canary"]]), CAN_BOX)
SHAPES = [(f["properties"]["province"], f["properties"]["canary"],
           [np.array([(F_CAN if f["properties"]["canary"] else F_MAIN)(lo, la) for lo, la in ring])
            for ring in rings_of(f["geometry"])]) for f in geo]
NEIGH_SHAPES = [[np.array([F_MAIN(lo, la) for lo, la in ring]) for ring in rings_of(f["geometry"])] for f in NEIGH]
MAP_C = ((MAP_BOX[0] + MAP_BOX[2]) / 2, (MAP_BOX[1] + MAP_BOX[3]) / 2)
CAN_C = ((CAN_BOX[0] + CAN_BOX[2]) / 2, (CAN_BOX[1] + CAN_BOX[3]) / 2)
def project(xy, c, T, depth=0.0):
    th = np.radians(1.4 * np.sin(2 * np.pi * T / 30))
    ph = np.radians(34 + 1.2 * np.sin(2 * np.pi * T / 30))
    z = 1.0 + 0.015 * np.sin(2 * np.pi * T / 30)
    x, y = xy[:, 0] - c[0], xy[:, 1] - c[1]
    xr, yr = x * np.cos(th) - y * np.sin(th), x * np.sin(th) + y * np.cos(th)
    s = 1500 / (1500 - yr * np.sin(ph))
    return np.column_stack([c[0] + xr * s * z, c[1] + yr * np.cos(ph) * s * z + depth])

TITLE = f"Spain election: PP and Vox\nwin a majority, {TOT['PP'] + TOT['VOX']} of 350 seats"
assert TOT["PP"] + TOT["VOX"] >= 176
SUB = "List with the most votes in each of the 52 constituencies"
lead = max(WINS, key=WINS.get)
CLOSING = (f"{NAME[lead]} first in {WINS[lead]} of 52 constituencies, "
           + ", ".join(f"{NAME[w]} in {n}" for w, n in sorted(WINS.items(), key=lambda kv: -kv[1]) if w != lead))

def draw(fr):
    T = fr / a.fps
    fig, ax = B.canvas("story")
    lh = 46; lw = B.lockup_width(ax, lh)
    B.draw_lockup(ax, W - m - lw, SAFE_TOP + 10, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    yb = B.title_block(ax, TITLE, SUB, y=SAFE_TOP + 70, size=FT)

    # legend (from the first frame): winner x share
    lx, ly = m, yb + 10
    ax.text(lx, ly, "Most votes:", fontsize=pt(FS - 4), color=B.TEXT, va="center", zorder=8)
    xs0 = lx + 150
    for j, (_, _, lab) in enumerate(SHADES):
        ax.text(xs0 + j * 96 + 44, ly, lab.replace(" or more", "+"), fontsize=pt(FS - 6), color=B.MUTED, ha="center",
                va="center", zorder=8)
    for i_, w in enumerate(sorted(WINS, key=lambda w: -WINS[w])):
        yy = ly + 34 + i_ * 32
        for j, (lo, _, _) in enumerate(SHADES):
            ax.add_patch(Rectangle((xs0 + j * 96, yy - 12), 88, 24, facecolor=shade(w, lo + 1e-6), edgecolor="none", zorder=8))
        ax.text(lx, yy, NAME[w], fontsize=pt(FS - 4), fontweight="bold", color=B.TEXT, va="center", zorder=8)

    # map
    for rings in NEIGH_SHAPES:
        for ring in rings:
            ax.add_patch(MPoly(project(ring, MAP_C, T, depth=18), closed=True, facecolor="#E3E7EF", edgecolor=B.GROUND,
                               lw=1.0, zorder=5.2))
    polys, dots = [], []
    for name, canary, rings in SHAPES:
        r = BY[name]
        u = ease((T - r["t"]) / 0.3)
        col = EMPTY * (1 - u) + shade(r["winner"], r["winner_pct"]) * u
        lift = 14 * np.sin(np.pi * min(max((T - r["t"]) / 0.45, 0), 1))      # each constituency hops when it lands
        c = CAN_C if canary else MAP_C
        if name in ("Ceuta", "Melilla"):
            dots.append((project(rings[0], MAP_C, T, depth=18 - lift).mean(axis=0), col)); continue
        for ring in rings:
            polys.append((project(ring, c, T, depth=-lift), col, (9 if canary else 18) + lift))
    for top, col, th in polys:
        ax.add_patch(MPoly(top + [6, th + 12], closed=True, facecolor=B.TEXT, alpha=0.06, edgecolor="none", zorder=5.5))
    for top, col, th in polys:
        for j in range(4, 0, -1):
            ax.add_patch(MPoly(top + [0, th * j / 4], closed=True, facecolor="#9AA7C0", edgecolor="none", zorder=6))
    for top, col, th in polys:
        ax.add_patch(MPoly(top, closed=True, facecolor=col, edgecolor=B.GROUND, lw=1.0, zorder=7))
    for c0, col in dots:
        ax.add_patch(Circle(c0, 9, facecolor=col, edgecolor=B.MUTED, lw=1.2, zorder=9))
    ax.plot([CAN_BOX[0] + 70, CAN_BOX[0] - 4, CAN_BOX[0] - 4], [CAN_BOX[1] - 14, CAN_BOX[1] - 14, CAN_BOX[1] + 40],
            color=B.LINE, lw=2, zorder=8)                      # corner mark for the Canary Islands inset

    # seat tally (grows as constituencies land) + 176 mark
    done = [r for r in P if T >= r["t"] + 0.15]
    cnt = {k: sum(r[k] for r in done) for k in TALLY}; nseat = sum(r["seats"] for r in done)
    by_, bh = 1452, 58
    ax.text(m, by_ - 34, f"Seats counted: {nseat} of 350", fontsize=pt(FS), fontweight="bold", color=B.TEXT,
            va="center", zorder=8)
    bx, BWD = m, W - 2 * m
    for k in TALLY:
        wseg = BWD * cnt[k] / 350
        if wseg <= 0: continue
        ax.add_patch(Rectangle((bx, by_), wseg, bh, facecolor=COL[k], edgecolor=B.GROUND, lw=1.5, zorder=8))
        if wseg > 64:
            ax.text(bx + wseg / 2, by_ + bh / 2 + 1, str(cnt[k]), fontsize=pt(FS), fontweight="bold",
                    color=B.TEXT if k == "OTHER" else B.WHITE, ha="center", va="center", zorder=9)
        bx += wseg
    ax.add_patch(Rectangle((bx, by_), m + BWD - bx, bh, facecolor="none", edgecolor=B.LINE, lw=1.5, zorder=7))
    xm = m + BWD * 176 / 350
    for y0_, y1_ in ((by_ - 14, by_), (by_ + bh, by_ + bh + 14)):   # ticks only: never across the numbers
        ax.plot([xm, xm], [y0_, y1_], color=B.TEXT, lw=2.5, zorder=10)
    ax.text(xm, by_ + bh + 30, "176 = majority", fontsize=pt(FS - 4), color=B.TEXT, ha="center", va="center", zorder=10)
    kx = m
    for k in TALLY:                                    # key under the bar
        lab = NAME[k]
        ax.add_patch(Rectangle((kx, by_ + bh + 62), 20, 20, facecolor=COL[k], edgecolor="none", zorder=8))
        ax.text(kx + 28, by_ + bh + 72, lab, fontsize=pt(FS - 4), color=B.TEXT, va="center", zorder=8)
        kx += 28 + B._text_w(ax, lab, FS - 4) + 26

    ce = ease((T - T_END) / 0.6)
    if ce > 0:
        ax.text(m, 1668, CLOSING, fontsize=pt(FS - 2), fontweight="bold", color=B.TEXT, va="center", alpha=ce, zorder=9)

    src = "Source: Ministry of the Interior, provisional results (99.99% counted), report of 30 Nov 2026, 04:23"
    note = ("Shade = share of the vote of the winning list · PSOE incl. PSC, PSdeG, PSE-EE, PSIB, PSN · Others incl. "
            "UPN-PP (2 seats) · Ceuta and Melilla as dots · Boundaries: Natural Earth")
    B.footer(ax, src, note=note)
    return fig

def render(fig, T):
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy(); plt.close(fig)
    return buf

if __name__ == "__main__":
    n = int(a.fps * a.seconds); out = a.out + "_story"
    last = draw(n - 1); last.savefig(out + ".png", dpi=B.DPI, facecolor=last.get_facecolor()); plt.close(last)
    print("saved", out + ".png")
    if not a.still:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                               "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".mp4"], stdin=subprocess.PIPE)
        for fr in range(n):
            ff.stdin.write(render(draw(fr), fr / a.fps).tobytes())
        ff.stdin.close(); ff.wait(); print("saved", out + ".mp4")
