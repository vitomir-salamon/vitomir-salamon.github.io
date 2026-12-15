"""Spain election 29 Nov 2026 - 40dB vote estimate, Nov 2024 to today, as a 15 s story video (1080x1920).
Lines draw month by month, party leaders ride at the end of each line, then a regional map slides in.

    py spain_polls_video.py                     -> spain_polls_video_story.mp4 + _story.png (last frame)
    py spain_polls_video.py --photos photos     -> uses photos\\feijoo.jpg, sanchez.jpg, abascal.jpg, colau.jpg
    py spain_polls_video.py --still             -> only the last frame as PNG (fast check)
Files next to the script: spain_polls_40db.csv, spain_regions_sigmados.csv, es_regions.geojson
"""
import os, sys, csv, json, subprocess, functools
from datetime import date
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
try:
    import brand as B
except ImportError:                                   # fallback: look in parent folders
    d = HERE
    for _ in range(5):
        d = os.path.dirname(d)
        for sub in ("", os.path.join("brands", "eumd")):
            if os.path.exists(os.path.join(d, sub, "brand.py")):
                sys.path.insert(0, os.path.join(d, sub))
                break
    import brand as B
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon as MPoly

p = B.parser(data="spain_polls_40db.csv", fmt="story")
p.add_argument("--regions", default=os.path.join(HERE, "spain_regions_sigmados.csv"))
p.add_argument("--geo", default=os.path.join(HERE, "es_regions.geojson"))
p.add_argument("--photos", default=os.path.join(HERE, "photos"), help="folder with feijoo/sanchez/abascal/colau .jpg/.png")
p.add_argument("--photo_credit", default="Photos: La Moncloa, PP, Wikimedia Commons", help='e.g. "Photos: Wikimedia Commons" (shown only if photos are used)')
p.add_argument("--flag", default=os.path.join(HERE, "flag_es.jpg"), help="flag picture for the top right")
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=15.0)
p.add_argument("--still", action="store_true", help="render only the last frame as PNG")
a = B.parse(p)
B._grain = functools.lru_cache(maxsize=4)(B._grain)  # same grain every frame, computed once

W, H = 1080, 1920
SAFE_TOP = 120
FS, FT = 26, 54                                        # the two text sizes: body, title
pt = B.pt

# ---------------- data ----------------
def d(s):
    y, m, dd = map(int, s.split("-")); return date(y, m, dd)
rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
PARTIES = [  # key, label, colour, leader, initials, photo file
    ("PP", "PP", "#1F4FD8", "Feijóo", "AF", "feijoo"),
    ("PSOE", "PSOE", "#E0394A", "Sánchez", "PS", "sanchez"),
    ("Vox", "Vox", "#2E9E4F", "Abascal", "SA", "abascal"),
    ("FA", "Sumar / Frente Amplio", "#A23FC8", "Colau", "AC", "colau"),
]
series = {}
for k, *_ in PARTIES:
    pts = [(d(r["fieldwork_end"]), float(r[k])) for r in rows if r[k].strip()]
    series[k] = pts
assert len(rows) == 37, len(rows)
for r in rows:                                         # sanity: shares are plausible and PP+PSOE+Vox < 100
    assert 60 < float(r["PP"]) + float(r["PSOE"]) + float(r["Vox"]) < 85, r
LAST = {k: v[-1][1] for k, v in series.items()}
assert LAST["PP"] == 32.2 and LAST["PSOE"] == 30.7
gap_now = round(LAST["PP"] - LAST["PSOE"], 1)
gaps = [(d(r["fieldwork_end"]), round(float(r["PP"]) - float(r["PSOE"]), 1)) for r in rows]
gmax = max(gaps, key=lambda g: g[1])
assert gmax == (date(2025, 6, 30), 6.3) and gap_now == 1.5

regions = {r["region"]: r for r in csv.DictReader(open(a.regions, encoding="utf-8"))}
assert len(regions) == 19
geo_all = json.load(open(a.geo, encoding="utf-8"))["features"]
geo = [f for f in geo_all if not f["properties"].get("neighbour")]
NEIGH = [f for f in geo_all if f["properties"].get("neighbour")]        # faint context: Portugal, France, N. Africa
assert {f["properties"]["region"] for f in geo} == set(regions)

EVENTS = [(date(2026, 7, 30), "Ceuta border crisis", 0),
          (date(2024, 5, 30), "Amnesty law passed", -2), (date(2024, 10, 29), "DANA floods", -1)]   # row; <0 = bottom rows, label to the right
D0, D1 = date(2023, 7, 23), date(2026, 11, 29)         # 2023 election .. 2026 election
FA_SPLIT = date(2024, 3, 20)                            # Podemos counted apart from Sumar from here

# ---------------- layout ----------------
m = 72
PX0, PX1 = 112, 700                                    # plot area
PY_TOP, PY_BOT = 575, 1110
HEAD_X, HEAD_R = 790, 52
MAP_BOX = (300, 1242, 1008, 1668)
CAN_BOX = (78, 1575, 290, 1690)
NODATA = "#D5DBE7"
MAPTINT = 0.32                                         # map fills lighter than the lines
def tint(c, k=MAPTINT): return tuple(np.array(plt.matplotlib.colors.to_rgb(c)) * (1 - k) + k)
COLORS = {"PP": tint("#1F4FD8"), "PSOE": tint("#E0394A")}
plt.rcParams["hatch.linewidth"] = 3.5
ZOOM_FROM = date(2025, 5, 1)                           # second half: zoom on the last 18 months, 24-36 %

def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def lerp(a_, b_, t): return a_ + (b_ - a_) * t

# ---- map geometry (flat px), drawn in 3D with a slow sway ----
def lonlat_rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [poly[0] for poly in polys]
K = np.cos(np.radians(40))
def bbox(feats):
    xs, ys = [], []
    for f in feats:
        for ring in lonlat_rings(f["geometry"]):
            for lo, la in ring: xs.append(lo * K); ys.append(-la)
    return min(xs), min(ys), max(xs), max(ys)
def fitter(bb, box):
    x0, y0, x1, y1 = bb; bx0, by0, bx1, by1 = box
    s = min((bx1 - bx0) / (x1 - x0), (by1 - by0) / (y1 - y0))
    ox = bx0 + ((bx1 - bx0) - (x1 - x0) * s) / 2; oy = by0 + ((by1 - by0) - (y1 - y0) * s) / 2
    return lambda lo, la: (ox + (lo * K - x0) * s, oy + (-la - y0) * s)
main_f = [f for f in geo if f["properties"]["region"] != "Canarias"]
can_f = [f for f in geo if f["properties"]["region"] == "Canarias"]
F_MAIN = fitter(bbox(main_f), (MAP_BOX[0], MAP_BOX[1] - 40, MAP_BOX[2], MAP_BOX[3] + 40))   # tilt squashes it back
F_CAN = fitter(bbox(can_f), CAN_BOX)
SHAPES = []
for f in geo:
    r = f["properties"]["region"]; fit = F_CAN if r == "Canarias" else F_MAIN
    SHAPES.append((r, [np.array([fit(lo, la) for lo, la in ring]) for ring in lonlat_rings(f["geometry"])]))
NEIGH_SHAPES = [[np.array([F_MAIN(lo, la) for lo, la in ring]) for ring in lonlat_rings(f["geometry"])] for f in NEIGH]
MAP_C = ((MAP_BOX[0] + MAP_BOX[2]) / 2, (MAP_BOX[1] + MAP_BOX[3]) / 2)
CAN_C = ((CAN_BOX[0] + CAN_BOX[2]) / 2, (CAN_BOX[1] + CAN_BOX[3]) / 2)

def project(xy, c, T, depth=0.0):
    """Flat map px -> tilted 3D view. Slow sway (rotation), breathing tilt; depth lifts the slab bottom."""
    th = np.radians(1.2 * np.sin(2 * np.pi * T / 15))
    ph = np.radians(34 + 1.0 * np.sin(2 * np.pi * T / 15))
    z = 1.02 + 0.008 * np.sin(2 * np.pi * T / 15)
    x, y = xy[:, 0] - c[0], xy[:, 1] - c[1]
    xr, yr = x * np.cos(th) - y * np.sin(th), x * np.sin(th) + y * np.cos(th)
    s = 1500 / (1500 - yr * np.sin(ph))                  # far edge (north) slightly smaller
    return np.column_stack([c[0] + xr * s * z, c[1] + yr * np.cos(ph) * s * z + depth])

# ---- flag with a gentle wave ----
def load_flag(path, w=300):
    if not os.path.exists(path): return None
    from PIL import Image
    im = Image.open(path).convert("RGB"); h = int(round(im.size[1] * w / im.size[0]))
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(float) / 255
FLAG = load_flag(a.flag)
def waved(img, T, amp=5.0):
    h, w, _ = img.shape
    xs = np.arange(w); ph = 2 * np.pi * (xs / 210.0) - 2 * np.pi * T / 2.2
    dy = amp * np.sin(ph) * (0.3 + 0.7 * xs / w)          # pole side moves less
    shade = 1 + 0.07 * np.cos(ph)
    H2 = h + int(2 * amp) + 2
    out = np.zeros((H2, w, 4))
    yy = np.arange(H2)[:, None] - amp - 1 - dy[None, :]
    y0 = np.floor(yy).astype(int); fr = yy - y0
    ok0 = (y0 >= 0) & (y0 < h); ok1 = (y0 + 1 >= 0) & (y0 + 1 < h)
    c0 = np.where(ok0[..., None], img[np.clip(y0, 0, h - 1), xs[None, :]], 0)
    c1 = np.where(ok1[..., None], img[np.clip(y0 + 1, 0, h - 1), xs[None, :]], 0)
    a0, a1 = ok0 * (1 - fr), ok1 * fr
    al = a0 + a1
    out[..., :3] = np.clip((c0 * a0[..., None] + c1 * a1[..., None]) / np.maximum(al, 1e-6)[..., None]
                           * shade[None, :, None], 0, 1)
    out[..., 3] = np.clip(al, 0, 1)
    return out

PHOTO_CROP = {"sanchez": (0.50, 0.40, 0.80), "feijoo": (0.50, 0.33, 0.82),
              "abascal": (0.48, 0.38, 0.85), "colau": (0.44, 0.33, 0.50)}
def photo(key):
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        f = os.path.join(a.photos, key + ext)
        if os.path.exists(f):
            from PIL import Image
            im = Image.open(f).convert("RGB"); w, h = im.size
            cx, cy, sz = PHOTO_CROP.get(key, (0.5, 0.4, 0.8))          # face centre + square size (share of width)
            s = sz * w; x0, y0 = cx * w - s / 2, cy * h - s / 2
            im = im.crop((int(x0), int(y0), int(x0 + s), int(y0 + s))).resize((240, 240), Image.LANCZOS)
            return np.asarray(im)
    return None
PHOTOS = {k[0]: photo(k[5]) for k in PARTIES}
USED_PHOTOS = any(v is not None for v in PHOTOS.values())

def interp(pts, dt):
    xs = [(p_[0] - D0).days for p_ in pts]; t = (dt - D0).days
    if t >= xs[-1]: return pts[-1][1], pts[-1][0]
    return float(np.interp(t, xs, [p_[1] for p_ in pts])), dt

def dodge(ys, gap, lo, hi):
    if not ys: return np.array([])
    idx = np.argsort(ys); srt = np.array(ys, float)[idx]
    for i in range(1, len(srt)): srt[i] = max(srt[i], srt[i - 1] + gap)
    if srt[-1] > hi: srt[-1] = hi
    for i in range(len(srt) - 2, -1, -1): srt[i] = min(srt[i], srt[i + 1] - gap)
    if srt[0] < lo:
        srt[0] = lo
        for i in range(1, len(srt)): srt[i] = max(srt[i], srt[i - 1] + gap)
    out = np.empty_like(srt); out[idx] = srt
    return out

# ---------------- one frame ----------------
def draw(f, nframes):
    T = f / a.fps
    fig, ax = B.canvas("story")
    # header below the 120 px safe zone: logo + big flag right, title left
    lh = 46; lw = B.lockup_width(ax, lh)
    B.draw_lockup(ax, W - m - lw, SAFE_TOP + 10, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    fx1, fy0 = W - m, SAFE_TOP + 78
    if FLAG is not None:
        fl = waved(FLAG, T); fh, fw = fl.shape[:2]
        ax.imshow(fl, extent=[fx1 - fw, fx1, fy0 + fh, fy0], zorder=6, interpolation="bilinear")
        ax.set_xlim(0, W); ax.set_ylim(H, 0)
    else:
        fw = 300
        for y0, hh, c in [(0, 45, "#AA151B"), (45, 90, "#F1BF00"), (135, 45, "#AA151B")]:
            ax.add_patch(Rectangle((fx1 - fw, fy0 + y0), fw, hh, facecolor=c, edgecolor="none", zorder=6))
    title = "Spain votes on\n29 November:\nPP leads, but PSOE\nis closing in"
    room = fx1 - fw - 28 - m
    size = FT
    while size > 40 and max(B._text_w(ax, l, size, "bold") for l in title.split("\n")) > room:
        size -= 2
    yb = B.title_block(ax, title, "Vote estimate by 40dB for El País / SER since the 2023 election", y=SAFE_TOP + 70, size=size)
    x = m; ly = yb - 6
    for k, lab, col, *_ in PARTIES:                    # legend - visible from the first frame
        ax.add_patch(Rectangle((x, ly - 11), 22, 22, facecolor=col, edgecolor="none", zorder=6))
        ax.text(x + 32, ly, lab, fontsize=pt(FS), color=B.TEXT, va="center", zorder=6)
        x += 32 + B._text_w(ax, lab, FS) + 34

    # ---- chart: lines draw, then the view zooms on the last 18 months ----
    pr = ease((T - 0.2) / 6.6)
    cur = date.fromordinal(D0.toordinal() + int(round(pr * (series["PP"][-1][0] - D0).days)))
    z = ease((T - 7.0) / 1.8)
    xa = lerp(D0.toordinal(), ZOOM_FROM.toordinal(), z); xb = D1.toordinal()
    ya, yb_ = lerp(0, 24, z), lerp(40, 36, z)
    X = lambda dt: PX0 + (dt.toordinal() - xa) / (xb - xa) * (PX1 - PX0)
    Y = lambda v: PY_BOT - (v - ya) / (yb_ - ya) * (PY_BOT - PY_TOP)
    clip = Rectangle((PX0 - 2, PY_TOP - 6), PX1 - PX0 + 14, PY_BOT - PY_TOP + 8, transform=ax.transData)
    for ticks, al in (((0, 10, 20, 30, 40), 1 - z), ((25, 30, 35), z)):
        for v in ticks:
            if al < 0.02 or not (ya - 0.01 <= v <= yb_ + 0.01): continue
            ax.plot([PX0, PX1], [Y(v), Y(v)], color=B.LINE, lw=1, alpha=al, zorder=2)
            ax.text(PX0 - 12, Y(v), f"{v}%", fontsize=pt(FS - 4), color=B.MUTED, ha="right", va="center", alpha=al, zorder=3)
    ax.plot([PX0, PX1], [PY_BOT, PY_BOT], color=B.LINE, lw=1.6, zorder=2)
    for dt, lab in [(D0, "Jul 2023"), (date(2024, 1, 1), "2024"), (date(2025, 1, 1), "2025"), (date(2025, 7, 1), "Jul 2025"),
                    (date(2026, 1, 1), "2026"), (date(2026, 7, 1), "Jul"), (D1, "29 Nov")]:
        xx = X(dt)
        if (xx < PX0 + 30 and dt != D0) or xx < PX0 - 1 or (lab == "Jul 2025" and z < 0.6) or (lab == "2025" and z > 0.4): continue
        ax.plot([xx, xx], [PY_BOT, PY_BOT + 8], color=B.MUTED, lw=1.2, zorder=2)
        ax.text(xx, PY_BOT + 14, lab, fontsize=pt(FS - 4), color=B.MUTED if dt != D1 else B.TEXT,
                fontweight="bold" if dt == D1 else "normal", ha="center", va="top", zorder=3)
    for dt, lab, row in EVENTS:                          # events pop in when the line reaches them
        xx = X(dt)
        if cur < dt or xx < PX0: continue
        al = ease((cur - dt).days / 14)
        if row >= 0:
            ey = PY_TOP + 2 + row * 30
            ax.plot([xx, xx], [ey, PY_BOT], color=B.MUTED, lw=1.3, alpha=al, zorder=2.5)
            ax.text(xx - 8, ey, lab, fontsize=pt(FS - 4), color=B.TEXT_SOFT, ha="right", va="center", alpha=al,
                    zorder=4, bbox=dict(facecolor=B.GROUND, edgecolor="none", pad=1.5))
        else:
            ey = PY_BOT - 16 + (row + 1) * 27
            ax.plot([xx, xx], [PY_TOP, PY_BOT], color=B.MUTED, lw=1.3, alpha=al, zorder=2.5)
            ax.text(xx + 8, ey, lab, fontsize=pt(FS - 4), color=B.TEXT_SOFT, ha="left", va="center", alpha=al,
                    zorder=4, bbox=dict(facecolor=B.GROUND, edgecolor="none", pad=1.5))
    ends = []
    for k, lab, col, leader, ini, _ in PARTIES:
        pts = series[k]
        v_end, d_end = interp(pts, cur)
        xs = [X(p_[0]) for p_ in pts if p_[0] <= cur] + [X(d_end)]
        ys = [Y(p_[1]) for p_ in pts if p_[0] <= cur] + [Y(v_end)]
        segs = [(xs, ys)]
        if k == "FA":
            dts = [p_[0] for p_ in pts if p_[0] <= cur] + [d_end]
            cut = next((i for i, dd in enumerate(dts) if dd >= FA_SPLIT), None)
            if cut is not None:
                segs = [(xs[:cut], ys[:cut]), (xs[cut:], ys[cut:])]
        for sx, sy in segs:
            if not sx: continue
            ln, = ax.plot(sx, sy, color=col, lw=5, solid_capstyle="round", solid_joinstyle="round", zorder=5)
            ln.set_clip_path(clip)
        if X(pts[0][0]) >= PX0 - 1:                       # first point = 2023 election result
            ax.add_patch(Circle((X(pts[0][0]), Y(pts[0][1])), 7, facecolor=B.GROUND, edgecolor=col, lw=2.5, zorder=6))
        vis = min(1, max(0, min(v_end - ya, yb_ - v_end) / 1.0 + 0.5))       # fades out when off the zoomed scale
        if vis > 0.02:
            ax.add_patch(Circle((xs[-1], ys[-1]), 7 + 3 * (pr < 1) * abs(np.sin(T * 6)), facecolor=col,
                                edgecolor=B.GROUND, lw=2, alpha=vis, zorder=6))
        ends.append((k, col, leader, ini, xs[-1], ys[-1], v_end, vis))
    shown = [e for e in ends if e[7] > 0.02]
    hy = dodge([min(max(e[5], PY_TOP), PY_BOT) for e in shown], 2 * HEAD_R + 22, PY_TOP + HEAD_R, PY_BOT - HEAD_R)
    for (k, col, leader, ini, ex, ey, v, vis), y_ in zip(shown, hy):
        ax.plot([ex + 9, HEAD_X - HEAD_R - 4], [ey, y_], color=col, lw=1.6, alpha=vis, zorder=4)
        img = PHOTOS[k]
        if img is not None:
            im = ax.imshow(img, extent=[HEAD_X - HEAD_R, HEAD_X + HEAD_R, y_ + HEAD_R, y_ - HEAD_R], alpha=vis, zorder=7)
            im.set_clip_path(Circle((HEAD_X, y_), HEAD_R, transform=ax.transData))
            ax.set_xlim(0, W); ax.set_ylim(H, 0)
        else:   # placeholder: initials until a photo is dropped into --photos
            ax.add_patch(Circle((HEAD_X, y_), HEAD_R, facecolor=B.LINE, edgecolor="none", alpha=vis, zorder=7))
            ax.text(HEAD_X, y_, ini, fontsize=pt(FS), fontweight="bold", color=B.MUTED, ha="center", va="center",
                    alpha=vis, zorder=8)
        ax.add_patch(Circle((HEAD_X, y_), HEAD_R, facecolor="none", edgecolor=col, lw=4, alpha=vis, zorder=8))
        ax.text(HEAD_X + HEAD_R + 12, y_ - 15, leader, fontsize=pt(FS), fontweight="bold", color=B.TEXT, va="center",
                alpha=vis, zorder=8)
        ax.text(HEAD_X + HEAD_R + 12, y_ + 17, f"{v:.1f}%", fontsize=pt(FS), color=col, fontweight="semibold",
                va="center", alpha=vis, zorder=8)
    # the gap, then and now
    bq = ease((T - 9.0) / 0.9)
    if bq > 0:
        for dt, top, bot in [(gmax[0], 33.3, 27.0), (series["PP"][-1][0], LAST["PP"], LAST["PSOE"])]:
            xx = X(dt) + (0 if dt == gmax[0] else -14)
            y1_, y2_ = Y(top), lerp(Y(top), Y(bot), bq)
            ax.plot([xx, xx], [y1_ + 8, y2_ - 8], color=B.TEXT, lw=2.2, zorder=6.5)
            for yy in (y1_ + 8, y2_ - 8):
                ax.plot([xx - 7, xx + 7], [yy, yy], color=B.TEXT, lw=2.2, zorder=6.5)
            ax.text(xx, y1_ - (26 if dt == gmax[0] else 58), f"{top - bot:.1f} pts", fontsize=pt(FS), fontweight="bold", color=B.TEXT,
                    ha="center" if dt == gmax[0] else "right", va="center", alpha=bq, zorder=6.6,
                    bbox=dict(facecolor=B.GROUND, edgecolor="none", pad=1.5))

    # ---- map: on screen from the first frame, 3D slab with a slow sway ----
    ax.text(m, 1212, "Most projected seats, by region", fontsize=pt(FS), fontweight="bold", color=B.TEXT,
            va="center", zorder=8)
    items = [("PP ahead", COLORS["PP"], None), ("PSOE ahead", COLORS["PSOE"], None),
             ("Tie", COLORS["PP"], COLORS["PSOE"]), ("No data", NODATA, None)]
    for i, (lab, c, hc) in enumerate(items):
        yy = 1280 + i * 44
        ax.add_patch(Rectangle((m, yy - 12), 24, 24, facecolor=c, edgecolor=hc or "none", hatch="///" if hc else None,
                               lw=0, zorder=8))
        ax.text(m + 36, yy, lab, fontsize=pt(FS), color=B.TEXT, va="center", zorder=8)
    polys = []
    for r, rings in SHAPES:
        lead = regions[r]["leader"]
        fc, hc = {"PP": (COLORS["PP"], None), "PSOE": (COLORS["PSOE"], None),
                  "tie": (COLORS["PP"], COLORS["PSOE"])}.get(lead, (NODATA, None))
        c = CAN_C if r == "Canarias" else MAP_C
        thick = 9 if r == "Canarias" else 18
        for ring in rings:
            top = project(ring, c, T, depth=18 if r in ("Ceuta", "Melilla") else 0)   # enclaves: same level as Morocco
            if r in ("Ceuta", "Melilla"):
                c0 = top.mean(axis=0)
                ax.add_patch(Circle(c0, 7, facecolor=NODATA, edgecolor=B.MUTED, lw=1.2, zorder=9))
                left = r == "Ceuta"
                ax.text(c0[0] + (-14 if left else 14), c0[1] + 2, r, fontsize=pt(FS - 4), color=B.TEXT,
                        ha="right" if left else "left", va="center", zorder=9)
                continue
            polys.append((top, fc, hc, thick))
    for rings in NEIGH_SHAPES:                         # neighbours lie flat on the ground, below the slab
        for ring in rings:
            ax.add_patch(MPoly(project(ring, MAP_C, T, depth=18), closed=True, facecolor="#E3E7EF",
                               edgecolor=B.GROUND, lw=1.0, zorder=5.2))
    for top, fc, hc, thick in polys:                   # soft ground shadow, then the slab side
        ax.add_patch(MPoly(top + [6, thick + 14], closed=True, facecolor=B.TEXT, alpha=0.06, edgecolor="none", zorder=5.5))
    for top, fc, hc, thick in polys:
        for j in range(4, 0, -1):
            ax.add_patch(MPoly(top + [0, thick * j / 4], closed=True, facecolor="#9AA7C0", edgecolor="none", zorder=6))
    for top, fc, hc, thick in polys:
        ax.add_patch(MPoly(top, closed=True, facecolor=fc, edgecolor=hc or B.GROUND, lw=1.4 if not hc else 0,
                           hatch="///" if hc else None, zorder=7))
        if hc:
            ax.add_patch(MPoly(top, closed=True, facecolor="none", edgecolor=B.GROUND, lw=1.4, zorder=7.5))
    ax.plot([CAN_BOX[0] - 6, CAN_BOX[0] - 6, CAN_BOX[0] + 40], [CAN_BOX[1] - 6, CAN_BOX[1] - 30, CAN_BOX[1] - 30],
            color=B.LINE, lw=2, zorder=8)

    # one closing sentence
    ce = ease((T - 11.0) / 0.8)
    if ce > 0:
        ax.text(m, 1748, f"PP's lead over PSOE: {gmax[1]:.1f} points in June 2025, {gap_now:.1f} now",
                fontsize=pt(FS), fontweight="bold", color=B.TEXT, va="center", alpha=ce, zorder=9)
        ax.add_patch(Rectangle((m, 1768), 96 * ce, 5, facecolor=B.ACCENT, edgecolor="none", zorder=9))

    src = ("Source: 40dB for El País / Cadena SER, Aug 2023 - 17 Nov 2026 (last point: daily tracking 13-17 Nov) "
           "· Map: Sigma Dos / El Mundo, 1-8 Oct 2026")
    note = ("Estimates, not results; polls differ (CIS puts PSOE first) · Open dots: 2023 result · No barometer in Jul-Aug "
            "· Sumar line breaks when Podemos is counted apart (Mar 2024) · Sumar/FA not in tracking")
    if USED_PHOTOS and a.photo_credit:
        note += " · " + a.photo_credit
    B.footer(ax, src, note=note)
    return fig

def render(fig):
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()
    plt.close(fig)
    return buf

if __name__ == "__main__":
    n = int(a.fps * a.seconds)
    out = a.out + "_story"
    last = draw(n - 1, n)
    last.savefig(out + ".png", dpi=B.DPI, facecolor=last.get_facecolor()); plt.close(last)
    print("saved", out + ".png")
    if not a.still:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                               "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".mp4"],
                              stdin=subprocess.PIPE)
        for f in range(n):
            ff.stdin.write(render(draw(f, n)).tobytes())
            if f % 60 == 0: print("frame", f, "/", n)
        ff.stdin.close(); ff.wait()
        print("saved", out + ".mp4")
