"""
EU Meets Data - Who drives the oldest cars in the EU? - REEL (1080x1920, mp4)
Cars drive from left to right and stop at each country's average car age (ACEA, 2024).

    py car_age_reel.py                          # car_age_reel.mp4 + car_age_reel_last.png (last frame)
    py car_age_reel.py --theme navy --fps 30 --safe-top 120

Layout for Reels: nothing in the top --safe-top px (default 120); the chart uses the
full width by default (--safe-right adds room for the Reels buttons); footer as usual.
Sequence: cars race (exhaust puffs, nose dips when braking) -> EU average line
-> 'older than 10 years' column fades in row by row -> hold.
Needs ffmpeg on PATH. Data: car_age_eu_2024.csv (same file as car_age_eu.py).
"""
import os, sys, csv, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
try:
    import brand as B
except ImportError:
    d = HERE
    while d != os.path.dirname(d):
        if os.path.isfile(os.path.join(d, "brand.py")):
            sys.path.insert(0, d); break
        d = os.path.dirname(d)
    import brand as B
import numpy as np
from matplotlib.patches import FancyBboxPatch, Polygon, Circle
from matplotlib.transforms import Affine2D

EU_AVG = 12.7
XMAX = 20
TITLE = "Who drives the oldest\ncars in the EU?"
SUB = "Average age of passenger cars on the road, in years, 2024"
SOURCE = "Source: ACEA, Vehicles on European Roads (Jan 2026), data for 2024"
NOTE = "Greek cars are on average 17.8 years old, i.e. built around 2007 · Bulgaria: no data"

p = B.parser(data="car_age_eu_2024.csv", fmt="story")
p.set_defaults(theme="light")
p.add_argument("--fps", type=int, default=30)
p.add_argument("--speed", type=float, default=4.0, help="years of the scale per second")
p.add_argument("--hold", type=float, default=3.5, help="seconds to hold the final frame")
p.add_argument("--safe-top", type=int, default=120)
p.add_argument("--safe-right", type=int, default=0, help="extra empty space on the right (e.g. 130 for Reels buttons)")
p.add_argument("--car", default="auto", choices=["auto", "blue", "teal", "pale", "orange", "white", "coral"],
               help="car colour; auto = blue on light, orange on blue/navy")
a = B.parse(p)
CAR_COLORS = dict(blue=B.BLUE, teal=B.DATA[0], pale="#DCE6FF", orange=B.DATA[2], white="#FFFFFF", coral=B.DATA[1])
if shutil.which("ffmpeg") is None:
    sys.exit("ffmpeg not found on PATH")

rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
for r in rows:
    r["avg"] = float(r["avg_age_years"]); r["share"] = float(r["share_10y_plus_pct"])
    tot = int(r["cars_total"]); parts = int(r["cars_0_4y"]) + int(r["cars_5_9y"]) + int(r["cars_10y_plus"])
    assert abs(tot - parts) <= 2, r["country"]
assert len(rows) == 26 and "BG" not in {r["code"] for r in rows}
rows.sort(key=lambda r: (-r["avg"], r["country"]))

# ---- static layer -------------------------------------------------------------------------------
fig, ax = B.canvas(a.fmt, with_frame=False)
w, h = fig.brand_size
m = B.margin(w)
ST, SR = a.safe_top, a.safe_right

# frame: top corners moved below the safe zone, bottom corners as usual
ins, arm = 36, 28
ax.plot([ins, ins, ins + 140], [ST + arm, ST, ST], color=B.ACCENT, lw=3, solid_capstyle="round", zorder=5)
for cx, cy, dx, dy in [(w - ins, ST, -1, 1), (ins, h - ins, 1, -1), (w - ins, h - ins, -1, -1)]:
    ax.plot([cx + dx * arm, cx, cx], [cy, cy, cy + dy * arm], color=B.LINE, lw=2, solid_capstyle="round", zorder=5)

lh = 56
lw_ = B.lockup_width(ax, lh)
B.draw_lockup(ax, w - m - lw_, ST + 34, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
y = B.title_block(ax, TITLE, SUB, y=ST + 34 + lh + 34, size=74)

x0, x1 = m, w - m - SR                   # chart columns
name_w, share_w = 185, 80
xs, xe = x0 + name_w, x1 - share_w - 16
sx = lambda v: xs + (xe - xs) * v / XMAX
ybot = B.footer_top(ax, NOTE) - 10
row_h = (ybot - (y + 86)) / len(rows)       # row height as before ...
y0 = y + 40                                 # ... but the whole table sits higher
fs = 24
ch = min(row_h * 0.62, 34)
top = y0 - 8
tbot = y0 + row_h * len(rows)            # bottom of the table

for t in range(0, XMAX + 1, 5):
    ax.plot([sx(t)] * 2, [top + 4, tbot], color=B.LINE, lw=1, zorder=1)
    ax.text(sx(t), top - 6, f"{t}", ha="center", va="bottom", fontsize=B.pt(19), color=B.TEXT_SOFT, zorder=6)
ax.text(x0, top - 6, "Age in years", ha="left", va="bottom", fontsize=B.pt(19), color=B.TEXT_SOFT, zorder=6)
for k, r in enumerate(rows):
    yc = y0 + row_h * (k + 0.5)
    B.row_band(ax, x0 - 10, x1 + 10, yc, row_h, k, highlight=B.is_highlight(a, code=r["code"]))
    if hasattr(B, "country_label"):
        B.country_label(ax, r["country"], x0, yc, fs)
    else:
        ax.text(x0, yc, r["country"], fontsize=B.pt(fs), color=B.TEXT, va="center", zorder=6)
    ax.plot([xs, xe], [yc + ch * 0.34] * 2, color=B.LINE, lw=2, solid_capstyle="round", zorder=4)

B.footer(ax, SOURCE, note=NOTE)

# ---- moving layer -------------------------------------------------------------------------------
DARK = B.THEME in ("blue", "navy")
col = CAR_COLORS[a.car] if a.car != "auto" else (B.DATA[2] if DARK else B.BLUE)
WIN = B.ON_DATA if DARK else B.GROUND           # windows
L = ch * 2.25
PUFF_EVERY, PUFF_LIFE, NPUFF = 0.10, 0.55, 6       # exhaust: one puff every 0.1 s, each lives 0.55 s


def car_patches(xf, yc):
    """Body parts first (they tilt when braking), wheels last (they stay on the road)."""
    x0_ = xf - L
    body = [FancyBboxPatch((x0_, yc - ch * 0.08), L, ch * 0.42, boxstyle=f"round,pad=0,rounding_size={ch * 0.14}",
                           facecolor=col, edgecolor="none", zorder=7),
            Polygon([(x0_ + L * 0.18, yc - ch * 0.06), (x0_ + L * 0.32, yc - ch * 0.48), (x0_ + L * 0.66, yc - ch * 0.48),
                     (x0_ + L * 0.82, yc - ch * 0.06)], closed=True, facecolor=col, edgecolor="none", zorder=7)]
    for wx0, wx1, k in [(0.30, 0.47, 0), (0.51, 0.67, 0.05)]:
        body.append(Polygon([(x0_ + L * (wx0 - 0.02), yc - ch * 0.10), (x0_ + L * (wx0 + 0.03), yc - ch * 0.38),
                             (x0_ + L * wx1, yc - ch * 0.38), (x0_ + L * (wx1 + k), yc - ch * 0.10)],
                            closed=True, facecolor=WIN, edgecolor="none", zorder=8))
    wheels = []
    for wx in (0.24, 0.76):
        wheels.append(Circle((x0_ + L * wx, yc + ch * 0.34), ch * 0.19, facecolor=B.ON_DATA, edgecolor="none", zorder=9))
        wheels.append(Circle((x0_ + L * wx, yc + ch * 0.34), ch * 0.07, facecolor=B.GROUND, edgecolor="none", zorder=10))
    return body, wheels


# ---- motion: constant speed, short braking, small nose dip + rebound -----------------------------
V, D, START = a.speed, 1.0, 0.8                  # years/s, braking distance (years), delay before start


def times(value):
    t1 = START + (value - D) / V                  # braking starts
    return t1, t1 + 2 * D / V                      # stop


def pos(value, t):
    t1, t2 = times(value)
    if t <= START:
        return 0.0
    if t <= t1:
        return V * (t - START)
    if t >= t2:
        return value
    tau = t - t1
    return value - D + V * tau - 0.5 * (V * V / (2 * D)) * tau * tau


def tilt(value, t):
    """Degrees: positive = nose down. Dips while braking, small rebound after the stop."""
    t1, t2 = times(value)
    if t1 < t < t2:
        return 3.0 * np.sin(np.pi * (t - t1) / (t2 - t1))
    if t2 <= t < t2 + 0.45:
        return -1.2 * np.sin(np.pi * (t - t2) / 0.45)
    return 0.0


movers = []
for k, r in enumerate(rows):
    yc = y0 + row_h * (k + 0.5)
    body, wheels = car_patches(sx(0), yc)
    for pch in body + wheels:
        ax.add_patch(pch)
    trail, = ax.plot([xs, xs], [yc + ch * 0.34] * 2, color=col, lw=6, alpha=0.5, solid_capstyle="round", zorder=5)
    puffs = [Circle((0, 0), 1, facecolor=B.TEXT_SOFT, edgecolor="none", alpha=0, zorder=6) for _ in range(NPUFF)]
    for pf in puffs:
        ax.add_patch(pf)
    val = ax.text(sx(0) + 8, yc, "", ha="left", va="center", fontsize=B.pt(fs), fontweight="bold", color=B.TEXT,
                  zorder=11, bbox=dict(boxstyle="round,pad=0.12", facecolor=B.GROUND, edgecolor="none", alpha=0.9))
    shr = ax.text(x1, yc, f"{r['share']:.0f}%", ha="right", va="center", fontsize=B.pt(21), color=B.TEXT,
                  zorder=6, alpha=0)
    movers.append(dict(r=r, yc=yc, body=body, wheels=wheels, trail=trail, puffs=puffs, val=val, shr=shr))

# reveals after the race: EU line -> "older than 10 years" column (row by row)
eu_line, = ax.plot([sx(EU_AVG)] * 2, [top + 4, tbot], color=B.TEXT, lw=2.2, ls=(0, (4, 3)), zorder=3, alpha=0)
eu_txt = ax.text(sx(EU_AVG), top - 6, f"EU {EU_AVG}", ha="center", va="bottom", fontsize=B.pt(19), fontweight="bold",
                 color=B.TEXT, zorder=7, alpha=0,
                 bbox=dict(boxstyle="round,pad=0.25", facecolor=B.GROUND, edgecolor="none", alpha=0))
shr_head = ax.text(x1, top - 6, "older than\n10 years", ha="right", va="bottom", fontsize=B.pt(17), color=B.TEXT_SOFT,
                   linespacing=0.95, zorder=6, alpha=0)

t_race = max(times(r["avg"])[1] for r in rows)
T_EU, T_SHARE = t_race + 0.35, t_race + 1.1
fade = lambda t, t0, d=0.5: float(np.clip((t - t0) / d, 0, 1))
T = T_SHARE + 0.06 * len(rows) + 0.5 + a.hold
n = int(round(T * a.fps))
base = a.out

fig.canvas.draw()
assert fig.canvas.get_width_height() == (w, h)
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}",
                       "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                       "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", base + ".mp4"],
                      stdin=subprocess.PIPE)
for f in range(n):
    t = f / a.fps
    for mv in movers:
        r, yc = mv["r"], mv["yc"]
        v = pos(r["avg"], t)
        dx = sx(v) - sx(0)
        rear = (sx(0) - L + L * 0.24 + dx, yc + ch * 0.34)                  # rear wheel = tilt pivot
        tb = Affine2D().translate(dx, 0).rotate_deg_around(rear[0], rear[1], tilt(r["avg"], t)) + ax.transData
        tw = Affine2D().translate(dx, 0) + ax.transData
        for pch in mv["body"]:
            pch.set_transform(tb)
        for pch in mv["wheels"]:
            pch.set_transform(tw)
        mv["trail"].set_xdata([xs, max(xs, sx(v) - L * 0.6)])
        mv["val"].set_position((sx(v) + 8, yc))
        mv["val"].set_text(f"{v:.1f}" if v > 0 else "")
        # exhaust puffs: emitted on a fixed time grid while the car is moving, drift back and up, fade out
        t_stop = times(r["avg"])[1]
        k0 = int(np.floor((t - START) / PUFF_EVERY))
        for j, pf in enumerate(mv["puffs"]):
            te = START + (k0 - j) * PUFF_EVERY
            age = t - te
            if te < START or te > t_stop - 0.1 or not (0 <= age < PUFF_LIFE):
                pf.set_alpha(0); continue
            u = age / PUFF_LIFE
            px = sx(pos(r["avg"], te)) - L - 4 - 26 * u
            pf.center = (px, yc + ch * 0.18 - 10 * u)
            pf.set_radius(ch * (0.10 + 0.22 * u))
            pf.set_alpha(0.45 * (1 - u))
    al = fade(t, T_EU)
    eu_line.set_alpha(al); eu_txt.set_alpha(al); eu_txt.get_bbox_patch().set_alpha(al)
    shr_head.set_alpha(fade(t, T_SHARE, 0.3))
    for k, mv in enumerate(movers):
        mv["shr"].set_alpha(fade(t, T_SHARE + 0.06 * k, 0.25))
    fig.canvas.draw()
    ff.stdin.write(bytes(fig.canvas.buffer_rgba()))
ff.stdin.close(); ff.wait()
r_ = fig.canvas.get_renderer()
bbs = [(t_.get_text(), t_.get_window_extent(r_)) for t_ in ax.texts if t_.get_text().strip() and t_.get_alpha() != 0]
for i in range(len(bbs)):
    for j in range(i + 1, len(bbs)):
        if bbs[i][1].overlaps(bbs[j][1]) and {bbs[i][0], bbs[j][0]} & {"20", "Age in years", "0", "older than\n10 years"}:
            print("WARNING overlap:", repr(bbs[i][0]), repr(bbs[j][0]))
fig.savefig(base + "_last.png", dpi=B.DPI, facecolor=fig.get_facecolor())
print(f"saved {base}.mp4 ({T:.1f} s, {n} frames) + {base}_last.png")
