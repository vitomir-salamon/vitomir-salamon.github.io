"""Vox's rise in Spain: vote share line (2015 -> latest poll, Abascal riding the line) above a 3D map of the
52 Congress constituencies (provinces), coloured by the Vox MPs each elected in Apr 2019, Nov 2019 and 2023.
Story video 1080x1920, 15 s.

    py vox_provinces_video.py            -> vox_provinces_video_story.mp4 + _story.png (last frame)
    py vox_provinces_video.py --still    -> only the last frame
Files next to the script: vox_congress.csv, vox_polls_40db.csv, vox_congress_provinces.csv, es_provinces.geojson,
flag_es.jpg, photos\\vox_logo.png, photos\\abascal.jpg
"""
import os, sys, csv, json, subprocess, functools
from datetime import date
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

p = B.parser(data="vox_congress.csv", fmt="story")
p.add_argument("--polls", default=os.path.join(HERE, "vox_polls_40db.csv"))
p.add_argument("--provinces", default=os.path.join(HERE, "vox_congress_provinces.csv"))
p.add_argument("--photo", default=os.path.join(HERE, "photos", "abascal.jpg"))
p.add_argument("--photo_credit", default="Photo: Wikimedia Commons")
p.add_argument("--geo", default=os.path.join(HERE, "es_provinces.geojson"))
p.add_argument("--logo", default=os.path.join(HERE, "photos", "vox_logo.png"))
p.add_argument("--flag", default=os.path.join(HERE, "flag_es.jpg"))
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=15.0)
p.add_argument("--still", action="store_true")
a = B.parse(p)
B._grain = functools.lru_cache(maxsize=4)(B._grain)

W, H, SAFE_TOP, m = 1080, 1920, 120, 72
FS, FT = 26, 54
pt = B.pt
VOX = "#63BE21"                                          # Vox party green
VOX_MAP = "#8BD15A"                                      # same green, lighter for the map fill
OFF = "#D5DBE7"

# ---------------- data ----------------
def d(s):
    y, mo, dd = map(int, s.split("-")); return date(y, mo, dd)
GEN = [(d(r["date"]), float(r["vote_pct"]), r["label"]) for r in csv.DictReader(open(a.data, encoding="utf-8"))
       if r["kind"] == "result"]
POLLS = [(d(r["fieldwork_end"]), float(r["Vox"])) for r in csv.DictReader(open(a.polls, encoding="utf-8"))]
LINE = sorted([(g[0], g[1]) for g in GEN] + POLLS)       # one continuous line: results, then polls
PROV = {r["province"]: (int(r["apr2019"]), int(r["nov2019"]), int(r["2023"]))
        for r in csv.DictReader(open(a.provinces, encoding="utf-8"))}
assert len(PROV) == 52 and [sum(v[i] for v in PROV.values()) for i in range(3)] == [24, 52, 33]
STAGE_DATES = [date(2019, 4, 28), date(2019, 11, 10), date(2023, 7, 23)]
def prov_state(name, cur):
    """(seats before the latest election, seats now, days since that election)."""
    k = max([i for i, dt in enumerate(STAGE_DATES) if cur >= dt] + [-1])
    if k < 0: return 0, 0, 9999
    prev = PROV[name][k - 1] if k > 0 else 0
    return prev, PROV[name][k], (cur - STAGE_DATES[k]).days
def totals(cur):
    k = max([i for i, dt in enumerate(STAGE_DATES) if cur >= dt] + [-1])
    if k < 0: return 0, 0
    return sum(v[k] for v in PROV.values()), sum(1 for v in PROV.values() if v[k] > 0)
POLL_SEATS = 55                                         # 40dB tracking published 18 Nov 2026 (fieldwork 13-17 Nov)
assert len(POLLS) == 36 and POLLS[-1][1] == 17.0
D0, D_END = date(2014, 1, 1), POLLS[-1][0]
XMAX = date(2026, 12, 31)

# ---------------- clock: quiet years fast, the rise slow ----------------
WARP = [(0.5, date(2014, 1, 1)), (1.3, date(2019, 3, 1)), (9.2, D_END)]   # first map colours at ~1.35 s
def cursor(T):
    if T <= WARP[0][0]: return WARP[0][1]
    for (t0, d0_), (t1, d1_) in zip(WARP, WARP[1:]):
        if T <= t1:
            u = (T - t0) / (t1 - t0)
            return date.fromordinal(d0_.toordinal() + int(round(u * (d1_ - d0_).days)))
    return D_END
def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def back(t):
    t = min(max(t, 0), 1); c = 1.7; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

# ---------------- chart layout ----------------
PX0, PX1, PY_TOP, PY_BOT = 112, 760, 585, 870
HEAD_X, HEAD_R = 885, 58
YMAX = 20
def X(dt): return PX0 + (dt - D0).days / (XMAX - D0).days * (PX1 - PX0)
def Y(v): return PY_BOT - v / YMAX * (PY_BOT - PY_TOP)
def value_at(dt):
    xs = [(q[0] - D0).days for q in LINE]
    return float(np.interp((dt - D0).days, xs, [q[1] for q in LINE]))

# ---------------- map geometry (same 3D look as the Spain map) ----------------
geo_all = json.load(open(a.geo, encoding="utf-8"))["features"]
geo = [f for f in geo_all if not f["properties"].get("neighbour")]
NEIGH = [f for f in geo_all if f["properties"].get("neighbour")]
assert {f["properties"]["province"] for f in geo} == set(PROV)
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
MAP_BOX = (150, 995, 1010, 1565); CAN_BOX = (78, 1480, 300, 1575)
main_f = [f for f in geo if not f["properties"]["canary"]]
F_MAIN = fitter(bbox(main_f), (MAP_BOX[0], MAP_BOX[1] - 50, MAP_BOX[2], MAP_BOX[3] + 50))
F_CAN = fitter(bbox([f for f in geo if f["properties"]["canary"]]), CAN_BOX)
SHAPES = [(f["properties"]["province"], f["properties"]["canary"], [np.array([(F_CAN if f["properties"]["canary"] else F_MAIN)(lo, la)
           for lo, la in ring]) for ring in rings_of(f["geometry"])]) for f in geo]
BINS = [(0, "#D5DBE7", "0"), (1, "#C4E8A6", "1 MP"), (2, "#8BD15A", "2-3 MPs"), (4, "#4E9A1A", "5 or more")]
def bin_color(v):
    return [c for lo, c, _ in BINS if v >= lo][-1]
NEIGH_SHAPES = [[np.array([F_MAIN(lo, la) for lo, la in ring]) for ring in rings_of(f["geometry"])] for f in NEIGH]
MAP_C = ((MAP_BOX[0] + MAP_BOX[2]) / 2, (MAP_BOX[1] + MAP_BOX[3]) / 2)
CAN_C = ((CAN_BOX[0] + CAN_BOX[2]) / 2, (CAN_BOX[1] + CAN_BOX[3]) / 2)
def project(xy, c, T, depth=0.0):
    th = np.radians(1.2 * np.sin(2 * np.pi * T / 15))
    ph = np.radians(34 + 1.0 * np.sin(2 * np.pi * T / 15))
    z = 1.0 + 0.01 * np.sin(2 * np.pi * T / 15)
    x, y = xy[:, 0] - c[0], xy[:, 1] - c[1]
    xr, yr = x * np.cos(th) - y * np.sin(th), x * np.sin(th) + y * np.cos(th)
    s = 1500 / (1500 - yr * np.sin(ph))
    return np.column_stack([c[0] + xr * s * z, c[1] + yr * np.cos(ph) * s * z + depth])

# ---------------- pictures ----------------
def load_rgba(path):
    if not path or not os.path.exists(path): return None
    from PIL import Image
    return np.asarray(Image.open(path).convert("RGBA")).astype(float) / 255
LOGO = load_rgba(a.logo)
def load_photo(path, crop=(0.48, 0.38, 0.85)):
    if not os.path.exists(path): return None
    from PIL import Image
    im = Image.open(path).convert("RGB"); w, h = im.size
    s_ = crop[2] * min(w, h); x0 = min(max(crop[0] * w - s_ / 2, 0), w - s_); y0 = min(max(crop[1] * h - s_ / 2, 0), h - s_)
    return np.asarray(im.crop((int(x0), int(y0), int(x0 + s_), int(y0 + s_))).resize((260, 260), Image.LANCZOS))
PHOTO = load_photo(a.photo)
FLAG = None
if os.path.exists(a.flag):
    from PIL import Image
    _f = Image.open(a.flag).convert("RGB"); FLAG = np.asarray(_f.resize((60, int(60 * _f.size[1] / _f.size[0])), Image.LANCZOS))

# ---------------- one frame ----------------
def draw(f):
    T = f / a.fps
    cur = cursor(T)
    fig, ax = B.canvas("story")
    lh = 46; lw = B.lockup_width(ax, lh)
    B.draw_lockup(ax, W - m - lw, SAFE_TOP + 10, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    LW_, LH_ = 360, 240
    # opening: the logo fills the screen centre for 0.5 s, then shrinks into its corner while the chart starts
    hp = ease((T - 0.5) / 0.45)
    end_c = (W - m - LW_ / 2, SAFE_TOP + 78 + LH_ / 2); big_c, big_w = (W / 2, 1000), 860
    cx_, cy_ = big_c[0] + (end_c[0] - big_c[0]) * hp, big_c[1] + (end_c[1] - big_c[1]) * hp
    if LOGO is not None:
        lh_, lw_ = LOGO.shape[:2]
        k = (big_w / lw_) * (1 - hp) + min(LW_ / lw_, LH_ / lh_) * hp
        ax.imshow(LOGO, extent=[cx_ - lw_ * k / 2, cx_ + lw_ * k / 2, cy_ + lh_ * k / 2, cy_ - lh_ * k / 2], zorder=20,
                  interpolation="bilinear"); ax.set_xlim(0, W); ax.set_ylim(H, 0)
    else:
        ww = big_w * (1 - hp) + LW_ * hp; hh = ww / 1.5
        ax.add_patch(Rectangle((cx_ - ww / 2, cy_ - hh / 2), ww, hh, facecolor="none", edgecolor=VOX, lw=2.5, zorder=20))
        ax.text(cx_, cy_, "VOX LOGO", fontsize=pt(FS), fontweight="bold", color=VOX, ha="center", va="center", zorder=20)
    title = "From 0.2% to\nkingmaker:\nVox's rise in Spain"
    size = FT
    while size > 40 and max(B._text_w(ax, l, size, "bold") for l in title.split("\n")) > W - m - LW_ - 28 - m:
        size -= 2
    sub = "Vote share in Spain-wide elections and polls"
    yb = B.title_block(ax, title, sub, y=SAFE_TOP + 70, size=size)
    if FLAG is not None:
        fx0 = m + B._text_w(ax, sub, FS) + 16; fy0 = yb - 76
        ax.imshow(FLAG, extent=[fx0, fx0 + FLAG.shape[1], fy0 + FLAG.shape[0], fy0], zorder=6); ax.set_xlim(0, W); ax.set_ylim(H, 0)

    # ---- vote share line ----
    for v in (0, 10, 20):
        ax.plot([PX0, PX1], [Y(v), Y(v)], color=B.LINE, lw=1.6 if v == 0 else 1, zorder=2)
        ax.text(PX0 - 12, Y(v), f"{v}%", fontsize=pt(FS - 4), color=B.MUTED, ha="right", va="center", zorder=3)
    for yr in range(2014, 2027, 2):
        xx = X(date(yr, 1, 1))
        ax.plot([xx, xx], [PY_BOT, PY_BOT + 8], color=B.MUTED, lw=1.2, zorder=2)
        ax.text(xx, PY_BOT + 14, str(yr), fontsize=pt(FS - 4), color=B.MUTED, ha="center", va="top", zorder=3)
    if cur >= LINE[0][0]:
        pts = [q for q in LINE if q[0] <= cur]
        v_now = value_at(cur)
        xs = [X(q[0]) for q in pts] + [X(cur)]; ys = [Y(q[1]) for q in pts] + [Y(v_now)]
        ax.plot(xs, ys, color=VOX, lw=5.5, solid_capstyle="round", solid_joinstyle="round", zorder=5)
        ax.add_patch(Circle((xs[-1], ys[-1]), 9 + 3 * abs(np.sin(T * 5)) * (cur < D_END), facecolor=VOX,
                            edgecolor=B.GROUND, lw=2.5, zorder=7))
        last = pts[-1]                                  # value = last real data point, never an in-between value
        hy = min(max(ys[-1], PY_TOP + 10), PY_BOT - HEAD_R - 40)
        ax.plot([xs[-1] + 12, HEAD_X - HEAD_R - 4], [ys[-1], hy], color=B.MUTED, lw=1.1, zorder=4)
        if PHOTO is not None:
            im = ax.imshow(PHOTO, extent=[HEAD_X - HEAD_R, HEAD_X + HEAD_R, hy + HEAD_R, hy - HEAD_R], zorder=7)
            im.set_clip_path(Circle((HEAD_X, hy), HEAD_R, transform=ax.transData)); ax.set_xlim(0, W); ax.set_ylim(H, 0)
        else:
            ax.add_patch(Circle((HEAD_X, hy), HEAD_R, facecolor=B.LINE, edgecolor="none", zorder=7))
        ax.add_patch(Circle((HEAD_X, hy), HEAD_R, facecolor="none", edgecolor=VOX, lw=4, zorder=8))
        ax.text(HEAD_X, hy + HEAD_R + 22, "Abascal", fontsize=pt(FS), fontweight="bold", color=B.TEXT, ha="center",
                va="center", zorder=8)
        ax.text(HEAD_X, hy + HEAD_R + 52, f"{last[1]:.1f}%", fontsize=pt(FS), fontweight="bold", color=VOX,
                ha="center", va="center", zorder=8)
        for dt, v, lab in GEN:
            if dt > cur or lab == "2015": continue
            ax.add_patch(Circle((X(dt), Y(v)), 8, facecolor=VOX, edgecolor=B.GROUND, lw=2, zorder=6))
            if dt < pts[-1][0] or cur > dt:
                txt = "0.2%" if lab == "2016" else f"{v:.1f}%"
                ax.text(X(dt), Y(v) - 24, txt, fontsize=pt(FS - 4), fontweight="bold", color=B.TEXT, ha="center",
                        va="center", alpha=ease((cur - dt).days / 40), zorder=6,
                        bbox=dict(facecolor=B.GROUND, edgecolor="none", pad=1))
    ax.text(PX0 + 12, PY_TOP + 8, str(cur.year), fontsize=pt(FT), fontweight="bold", color=B.LINE, ha="left", va="top",
            zorder=3)

    # ---- map: the 52 Congress constituencies, coloured by Vox MPs at the latest election ----
    tot, nprov = totals(cur)
    head = f"Vox MPs in Congress: {tot}" + (f", from {nprov} of 52 provinces" if tot else "")
    ax.text(m, 945, head, fontsize=pt(FS), fontweight="bold", color=B.TEXT, va="center", zorder=8)
    x = m
    for lo_, c_, lab in BINS:                          # legend: squares side by side
        ax.add_patch(Rectangle((x, 984 - 11), 22, 22, facecolor=c_, edgecolor="none", zorder=8))
        ax.text(x + 30, 984, lab, fontsize=pt(FS - 4), color=B.TEXT, va="center", zorder=8)
        x += 30 + B._text_w(ax, lab, FS - 4) + 26
    for rings in NEIGH_SHAPES:
        for ring in rings:
            ax.add_patch(MPoly(project(ring, MAP_C, T, depth=18), closed=True, facecolor="#E3E7EF", edgecolor=B.GROUND,
                               lw=1.0, zorder=5.2))
    polys = []
    for r, canary, rings in SHAPES:
        prev, now, dd_ = prov_state(r, cur)
        u = ease(dd_ / 70)
        col = tuple(np.array(plt.matplotlib.colors.to_rgb(bin_color(prev))) * (1 - u) +
                    np.array(plt.matplotlib.colors.to_rgb(bin_color(now))) * u)
        lift = 10 * (1 - abs(1 - 2 * min(dd_ / 110, 1))) if now > prev else 0     # gainers hop up, then settle
        c = CAN_C if canary else MAP_C
        for ring in rings:
            if r in ("Ceuta", "Melilla"):
                c0 = project(ring, MAP_C, T, depth=18).mean(axis=0)
                ax.add_patch(Circle(c0, 7, facecolor=col, edgecolor=B.MUTED, lw=1, zorder=9))
                continue
            polys.append((project(ring, c, T, depth=-lift), col, (9 if canary else 18) + lift))
    for top, col, th in polys:
        ax.add_patch(MPoly(top + [6, th + 12], closed=True, facecolor=B.TEXT, alpha=0.06, edgecolor="none", zorder=5.5))
    for top, col, th in polys:
        for j in range(4, 0, -1):
            ax.add_patch(MPoly(top + [0, th * j / 4], closed=True, facecolor="#9AA7C0", edgecolor="none", zorder=6))
    for top, col, th in polys:
        ax.add_patch(MPoly(top, closed=True, facecolor=col, edgecolor=B.GROUND, lw=1.1, zorder=7))
    ax.plot([CAN_BOX[0] - 6, CAN_BOX[0] - 6, CAN_BOX[0] + 40], [CAN_BOX[1] - 6, CAN_BOX[1] - 30, CAN_BOX[1] - 30],
            color=B.LINE, lw=2, zorder=8)

    # ---- closing lines ----
    for i, (t0, parts) in enumerate([(9.6, [("Peak, Nov 2019: ", B.TEXT), ("52 MPs", VOX), (" from 33 provinces", B.TEXT)]),
                                     (10.6, [("Polls now: ", B.TEXT), (f"{POLLS[-1][1]:.0f}%", VOX), (f", about {POLL_SEATS} seats on 29 November", B.TEXT)])]):
        al = ease((T - t0) / 0.7)
        if al <= 0: continue
        x = m; yy = 1688 + i * 40
        for txt, colr in parts:
            ax.text(x, yy, txt, fontsize=pt(FS), fontweight="bold", color=colr, va="center", alpha=al, zorder=9)
            x += B._text_w(ax, txt, FS, "bold")

    src = ("Sources: Ministry of the Interior (results by constituency) · 40dB for El País / SER (polls Aug 2023 - "
           "17 Nov 2026; seat projection 18 Nov)")
    note = ("Line: general-election results 2015-2023, then 40dB polls (estimates) · Map: Vox MPs per province at the "
            "latest general election · Ceuta and Melilla as dots · " + a.photo_credit)
    B.footer(ax, src, note=note)
    return fig

def render(fig, T=0.0):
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
        for f in range(n):
            ff.stdin.write(render(draw(f), f / a.fps).tobytes())
        ff.stdin.close(); ff.wait(); print("saved", out + ".mp4")
