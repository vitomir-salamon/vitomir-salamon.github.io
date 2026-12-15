"""Spain 2026: who do voters born abroad back? A flag flies onto the map of Spain, then the party split for
voters born in that country. Morocco, Colombia, Cuba, Venezuela, then voters born in Spain.
Story video 1080x1920, 14.8 s, no camera zoom. Data: El País analysis of CIS survey data, Nov 2026.

    py spain_born_abroad_map_video.py              -> spain_born_abroad_map_video_story.mp4 + _story.png
    py spain_born_abroad_map_video.py --still      -> last frame only
Files next to the script: spain_vote_by_birth_2026.csv, es_provinces.geojson (Natural Earth),
flags/xx.png + xx_sq.png, logos/logo_psoe.png, logo_pp.png, logo_vox.png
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
from PIL import Image

p = B.parser(data="spain_vote_by_birth_2026.csv", fmt="story")
p.add_argument("--geo", default=os.path.join(HERE, "es_provinces.geojson"))
p.add_argument("--flags", default=os.path.join(HERE, "flags"))
p.add_argument("--logos", default=os.path.join(HERE, "logos"))
p.add_argument("--countries", default="ma,co,cu,ve,sb", help="keys from the CSV, in order")
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=14.8)
p.add_argument("--still", action="store_true")
a = B.parse(p)
B._grain = functools.lru_cache(maxsize=4)(B._grain)

W, H, SAFE_TOP, m = 1080, 1920, 120, 72
FS, FT = 26, 54
def pt(px): return px * 72 / B.DPI
def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def ease_out(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3

# ---------------- data ----------------
R = list(csv.DictReader(open(a.data, encoding="utf-8")))
for r in R:
    for k in ("psoe", "pp", "vox"): r[k] = int(r[k])
    r["oth"] = 100 - r["psoe"] - r["pp"] - r["vox"]
    assert r["oth"] >= 0
BY = {r["key"]: r for r in R}
assert sum(int(BY[k]["adults_in_spain"]) for k in ("ma", "co", "oth", "ec", "ar", "cu", "ve")) == int(BY["fb"]["adults_in_spain"])
SEQ = [BY[k] for k in a.countries.split(",")]
ESTIMATED = {("ma", "vox")}               # not labelled in the El País chart, read from the bar width
HEAD = {"sb": "Born in Spain"}
PARTIES = ["psoe", "pp", "vox", "oth"]
COL = {"psoe": "#E0394A", "pp": "#1F4FD8", "vox": "#2E9E4F", "oth": "#AEB6C4"}
NAME = {"psoe": "PSOE", "pp": "PP", "vox": "Vox", "oth": "Other"}
def leader(r): return max(("psoe", "pp", "vox"), key=lambda k: r[k])

def img(path):
    im = Image.open(path).convert("RGBA"); return np.asarray(im) / 255.0
FLAG = {r["key"]: img(os.path.join(a.flags, r["iso2"] + ".png")) for r in SEQ if r["iso2"]}
FLAG_SQ = {r["key"]: img(os.path.join(a.flags, r["iso2"] + "_sq.png")) for r in SEQ if r["iso2"]}
LOGO = {k: img(os.path.join(a.logos, f"logo_{k}.png")) for k in ("psoe", "pp", "vox")}

# ---------------- map geometry (static 3D slab, no camera motion) ----------------
geo_all = json.load(open(a.geo, encoding="utf-8"))["features"]
geo = [f for f in geo_all if not f["properties"].get("neighbour")]
NEIGH = {f["properties"]["region"]: f for f in geo_all if f["properties"].get("neighbour")}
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
MAP_BOX = (110, 470, 990, 1000); CAN_BOX = (72, 930, 262, 990)
main_f = [f for f in geo if not f["properties"]["canary"]]
F_MAIN = fitter(bbox(main_f), MAP_BOX)
F_CAN = fitter(bbox([f for f in geo if f["properties"]["canary"]]), CAN_BOX)
MAP_C = ((MAP_BOX[0] + MAP_BOX[2]) / 2, (MAP_BOX[1] + MAP_BOX[3]) / 2)
CAN_C = ((CAN_BOX[0] + CAN_BOX[2]) / 2, (CAN_BOX[1] + CAN_BOX[3]) / 2)
def project(xy, c, depth=0.0):
    ph = np.radians(34)
    x, y = xy[:, 0] - c[0], xy[:, 1] - c[1]
    s = 1500 / (1500 - y * np.sin(ph))
    return np.column_stack([c[0] + x * s, c[1] + y * np.cos(ph) * s + depth])
SHAPES = []
for f in geo:
    pr = f["properties"]; can = pr["canary"]; F, c = (F_CAN, CAN_C) if can else (F_MAIN, MAP_C)
    if pr["province"] in ("Ceuta", "Melilla"): continue
    for ring in rings_of(f["geometry"]):
        SHAPES.append((pr["province"], project(np.array([F(lo, la) for lo, la in ring]), c), 6 if can else 11))
NEIGH_P = {k: [project(np.array([F_MAIN(lo, la) for lo, la in ring]), MAP_C, 18) for ring in rings_of(f["geometry"])]
           for k, f in NEIGH.items()}
MADRID = np.mean(np.vstack([s for n, s, _ in SHAPES if n == "Madrid"]), axis=0) + [0, -6]
MOROCCO = np.array([MADRID[0] - 110, 1010.0])               # entry point from Morocco (bottom of the map)
ORIGIN = {"ma": MOROCCO, "co": np.array([-80.0, 900.0]), "cu": np.array([-80.0, 760.0]),
          "ve": np.array([-80.0, 1000.0]), "ec": np.array([-80.0, 950.0]), "ar": np.array([-80.0, 1050.0])}

# ---------------- timing ----------------
T_MAP, T_SEG0 = 0.2, 0.9
T_LAST = 3.6                                   # the last group (born in Spain) stays on screen longer
SEG = (a.seconds - T_SEG0 - T_LAST) / (len(SEQ) - 1) if len(SEQ) > 1 else 3
def seg_at(T):
    i = int(np.clip((T - T_SEG0) // SEG, 0, len(SEQ) - 1)); return i, T - T_SEG0 - i * SEG

# ---------------- chart block ----------------
Y_HEAD = 1125
BASE, SCALE, LOGO_H = 1505, 3.3, 52           # column baseline, px per point, logo height
COL_W = 150; COL_GAP = (W - 2 * m - 4 * COL_W) / 3
assert max(r[k] for r in SEQ for k in PARTIES) <= 70

def bezier(p0, p2, t):
    p1 = (p0 + p2) / 2 + np.array([0, -260])
    t = np.atleast_1d(t)[:, None]
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2

def draw(fr):
    T = fr / a.fps
    fig, ax = B.canvas("story")
    lh = 46; lw = B.lockup_width(ax, lh)
    B.draw_lockup(ax, W - m - lw, SAFE_TOP + 10, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    B.title_block(ax, "Spain's election: who do\nvoters born abroad back?",
                  "Voting intention before the 29 Nov vote, % of naturalised\nSpaniards who name a party",
                  y=SAFE_TOP + 70, size=FT)
    i, t = seg_at(T); r = SEQ[i]; prev = SEQ[i - 1] if i > 0 else None
    km = ease((T - T_MAP) / 0.6)

    # ---- map: neighbours, slab, top ----
    for name, rings in NEIGH_P.items():
        hl = ease(t / 0.4) * (1 - ease((t - SEG + 0.35) / 0.3)) if (r["key"] == "ma" and name == "Morocco") else 0
        for ring in rings:
            ax.add_patch(MPoly(ring, closed=True, facecolor=B.LINE if hl == 0 else _mix(B.LINE, B.TEXT_SOFT, 0.7 * hl),
                               edgecolor=B.GROUND, lw=1.0, zorder=4, alpha=0.55 * km))
    for _, top, th in SHAPES:
        ax.add_patch(MPoly(top + [6, th + 12], closed=True, facecolor=B.TEXT, alpha=0.06 * km, edgecolor="none", zorder=5))
        for j in (3, 2, 1):
            ax.add_patch(MPoly(top + [0, th * j / 3], closed=True, facecolor="#B4BED2", edgecolor="none", zorder=6,
                               alpha=km))
    for _, top, th in SHAPES:
        ax.add_patch(MPoly(top, closed=True, facecolor="#E6EAF2", edgecolor="#C3CCDD", lw=0.8, zorder=7, alpha=km))
    ax.plot([CAN_BOX[0] + 70, CAN_BOX[0] - 4, CAN_BOX[0] - 4], [CAN_BOX[1] - 14, CAN_BOX[1] - 14, CAN_BOX[1] + 40],
            color=B.LINE, lw=2, zorder=8, alpha=km)

    # ---- flight: arc + round flag landing in Madrid ----
    if T >= T_SEG0:
        key = r["key"]; RF = 58
        out = ease((t - SEG + 0.35) / 0.3) if i < len(SEQ) - 1 else 0      # leave before the next one arrives
        if key in ORIGIN:
            kf = ease_out(t / 0.9)
            path = bezier(ORIGIN[key], MADRID, np.linspace(0, kf, 40))
            ax.plot(path[:, 0], path[:, 1], color=B.TEXT, lw=2.2, ls=(-(T * 24) % 10, (5, 5)), zorder=9, alpha=0.7 * (1 - out))
            pos = path[-1]; sc = 1.0
        else:                                   # born in Spain: the flag simply appears in place
            pos = MADRID; sc = ease_out(t / 0.5)
        if key in FLAG_SQ and sc > 0.02:
            pos = pos + [0, 5 * np.sin(2 * np.pi * T / 1.6) * ease((t - 0.8) / 0.4)]   # landed flag hovers
            rr = RF * sc
            ax.add_patch(Circle(pos + [5, 8], rr + 6, facecolor=B.TEXT, alpha=0.12 * (1 - out), edgecolor="none", zorder=9))
            ax.add_patch(Circle(pos, rr + 6, facecolor="white", edgecolor="none", zorder=10, alpha=1 - out))
            im = ax.imshow(FLAG_SQ[key], extent=[pos[0] - rr, pos[0] + rr, pos[1] + rr, pos[1] - rr], zorder=11,
                           alpha=1 - out)
            im.set_clip_path(Circle(pos, rr, transform=ax.transData))

    # ---- heading: flag + "Born in X", leader logo on the right ----
    if T >= T_SEG0:
        kh = ease(t / 0.35) * (1 - (ease((t - SEG + 0.25) / 0.25) if i < len(SEQ) - 1 else 0))
        tx = m
        if r["key"] in FLAG:
            fh = 44; fw = fh * 4 / 3
            ax.imshow(FLAG[r["key"]], extent=[m, m + fw, Y_HEAD + fh / 2, Y_HEAD - fh / 2], zorder=8, alpha=kh)
            ax.add_patch(Rectangle((m, Y_HEAD - fh / 2), fw, fh, fill=False, edgecolor=B.LINE, lw=0.8, zorder=9, alpha=kh))
            tx = m + fw + 18
        ax.text(tx, Y_HEAD, HEAD.get(r["key"], "Born in " + r["label"]), fontsize=pt(FT), fontweight="bold",
                color=B.TEXT, va="center", zorder=8, alpha=kh)

    # ---- columns by party, logo under each column, leader in full colour ----
    if T >= T_SEG0:
        kb = ease_out((t - 0.25) / 0.8)
        ld, ld0 = leader(r), (leader(prev) if prev else None)
        ax.plot([m, W - m], [BASE, BASE], color=B.LINE, lw=1.6, zorder=8)
        for j, k in enumerate(PARTIES):
            x = m + j * (COL_W + COL_GAP)
            v0 = prev[k] if prev else 0
            v = v0 + (r[k] - v0) * kb
            emph = 0.32 + 0.68 * min(1, (kb if k == ld else 0) + ((1 - kb) if (prev and k == ld0) else 0))
            hgt = v * SCALE
            est = (r["key"], k) in ESTIMATED and kb > 0.5
            if est:
                ax.add_patch(Rectangle((x, BASE - hgt), COL_W, hgt, facecolor="none", edgecolor=COL[k], hatch="////",
                                       lw=1.2, zorder=8))
            else:
                ax.add_patch(Rectangle((x, BASE - hgt), COL_W, hgt, facecolor=COL[k], edgecolor="none", zorder=8,
                                       alpha=emph if k != "oth" else 1))
            lab = f"{round(v)}%" + (" est." if est else "")
            ax.text(x + COL_W / 2, BASE - hgt - 20, lab, fontsize=pt(FS), color=B.TEXT, ha="center", va="center",
                    zorder=9, fontweight="bold" if (k == ld and kb > 0.5) else "normal")
            # party logo (or name) centred under the column
            cy = BASE + 14 + LOGO_H / 2
            if k in LOGO:
                L = LOGO[k]; lw_ = min(COL_W, LOGO_H * L.shape[1] / L.shape[0]); lh_ = lw_ * L.shape[0] / L.shape[1]
                ax.imshow(L, extent=[x + (COL_W - lw_) / 2, x + (COL_W + lw_) / 2, cy + lh_ / 2, cy - lh_ / 2], zorder=8)
            else:
                ax.text(x + COL_W / 2, cy, NAME[k], fontsize=pt(FS), fontweight="bold", color=B.TEXT_SOFT,
                        ha="center", va="center", zorder=8)

    B.footer(ax, "Source: El País analysis of CIS survey data and INE census, Nov 2026",
             note="Voting intention before the election, not results · Other: Sumar, other left, regional and small "
                  "parties · Morocco: Vox share read from the chart (hatched) · Boundaries: Natural Earth")
    return fig

def _mix(c1, c2, w):
    a_ = np.array(plt.matplotlib.colors.to_rgb(c1)); b_ = np.array(plt.matplotlib.colors.to_rgb(c2))
    return a_ * (1 - w) + b_ * w

def frame_rgb(fig):
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy(); plt.close(fig)
    return buf

if __name__ == "__main__":
    n = int(a.fps * a.seconds); out = a.out + "_story"
    print("segment length", round(SEG, 2), "s; Madrid at", MADRID.round())
    if a.still:
        for tt in (T_SEG0 + 1.3, a.seconds - 0.05):
            f = draw(int(tt * a.fps)); f.savefig(out + f"_{tt:.1f}.png", dpi=B.DPI, facecolor=f.get_facecolor()); plt.close(f)
    last = draw(n - 1); last.savefig(out + ".png", dpi=B.DPI, facecolor=last.get_facecolor()); plt.close(last)
    print("saved", out + ".png")
    if not a.still:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                               "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".mp4"], stdin=subprocess.PIPE)
        for fr in range(n):
            ff.stdin.write(frame_rgb(draw(fr)).tobytes())
        ff.stdin.close(); ff.wait(); print("saved", out + ".mp4")
