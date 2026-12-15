"""Spain 29 Nov 2026: the biggest voting divides. Two maps (group A on top, group B below) show the leading party by
region for 7 contrasting pairs: religion, class, age, news source, education, income, young women vs young men.
Estimate from CIS 3584 calibrated to official provisional results (prep_divides_2026.py).
Story video 1080x1920, 23.5 s, no camera zoom.

    py spain_divides_maps_video.py            -> spain_divides_maps_video_story.mp4 + _story.png
    py spain_divides_maps_video.py --still    -> check frame + last frame
Files next to the script: spain_2026_divides_by_region.csv, spain_2026_divides_national.csv, es_provinces.geojson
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
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, Polygon as MPoly
from shapely.geometry import shape
from shapely.ops import unary_union

p = B.parser(data="spain_2026_divides_by_region.csv", fmt="story")
p.add_argument("--national", default="spain_2026_divides_national.csv")
p.add_argument("--geo", default=os.path.join(HERE, "es_provinces.geojson"))
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=23.5)
p.add_argument("--still", action="store_true")
a = B.parse(p)
B._grain = functools.lru_cache(maxsize=4)(B._grain)

W, H, SAFE_TOP, m = 1080, 1920, 120, 72
FS, FT = 26, 54
def pt(px): return px * 72 / B.DPI
def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)

# ---------------- data ----------------
NATR = list(csv.DictReader(open(a.national, encoding="utf-8")))
STEPS = []                                   # (key, heading, label A, label B) in file order
for r in NATR:
    if r["side"] == "A": STEPS.append([r["step"], r["heading"], r["label"], None])
    else: STEPS[-1][3] = r["label"]
NAT = {(r["step"], r["side"]): r for r in NATR}
LEAD = {}
for r in csv.DictReader(open(a.data, encoding="utf-8")):
    lead = r["lead"] if r["small"] == "0" else "SMALL"
    LEAD[(r["step"], r["side"], r["region"])] = "PP" if lead == "UPN-PP" else lead      # Navarre: UPN-PP shown as PP
assert len(LEAD) == len(STEPS) * 2 * 19
COL = {"PP": "#1F4FD8", "PSOE": "#E0394A", "Vox": "#2E9E4F", "ERC": "#F28C28", "EH Bildu": "#1FA5A0",
       "BNG": "#8E5BB5", "Frente Amplio": "#C2378A", "Junts": "#8A6A47", "SMALL": "#D5DAE3"}
assert set(LEAD.values()) <= set(COL), set(LEAD.values()) - set(COL)
LEGEND = [k for k in COL if k != "SMALL" and k in set(LEAD.values())]
TXTCOL = {"PP": "#1F4FD8", "PSOE": "#D0283B", "Vox": "#23843F", "Frente Amplio": "#C2378A"}

# ---------------- geometry: provinces dissolved into communities ----------------
P2C = {"A Coruña": "Galicia", "Lugo": "Galicia", "Ourense": "Galicia", "Pontevedra": "Galicia", "Asturias": "Asturias",
       "Cantabria": "Cantabria", "Biscay": "Basque Country", "Gipuzkoa": "Basque Country", "Álava": "Basque Country",
       "Navarre": "Navarre", "La Rioja": "La Rioja", "Huesca": "Aragon", "Zaragoza": "Aragon", "Teruel": "Aragon",
       "Barcelona": "Catalonia", "Girona": "Catalonia", "Lleida": "Catalonia", "Tarragona": "Catalonia",
       "León": "Castile and León", "Palencia": "Castile and León", "Burgos": "Castile and León", "Zamora": "Castile and León",
       "Valladolid": "Castile and León", "Soria": "Castile and León", "Salamanca": "Castile and León",
       "Ávila": "Castile and León", "Segovia": "Castile and León", "Madrid": "Madrid", "Guadalajara": "Castile-La Mancha",
       "Cuenca": "Castile-La Mancha", "Toledo": "Castile-La Mancha", "Ciudad Real": "Castile-La Mancha",
       "Albacete": "Castile-La Mancha", "Cáceres": "Extremadura", "Badajoz": "Extremadura", "Castellón": "Valencia",
       "Valencia": "Valencia", "Alicante": "Valencia", "Murcia": "Murcia", "Huelva": "Andalusia", "Seville": "Andalusia",
       "Córdoba": "Andalusia", "Jaén": "Andalusia", "Cádiz": "Andalusia", "Málaga": "Andalusia", "Granada": "Andalusia",
       "Almería": "Andalusia", "Balearic Islands": "Balearic Islands", "Las Palmas": "Canary Islands",
       "Santa Cruz de Tenerife": "Canary Islands", "Ceuta": "Ceuta", "Melilla": "Melilla"}
feats = [f for f in json.load(open(a.geo, encoding="utf-8"))["features"] if not f["properties"].get("neighbour")]
assert {f["properties"]["province"] for f in feats} == set(P2C)
COMM = {}
for f in feats:
    COMM.setdefault(P2C[f["properties"]["province"]], []).append(shape(f["geometry"]).buffer(0))
COMM = {c: unary_union(g) for c, g in COMM.items()}
CANARY = {"Canary Islands"}
K = np.cos(np.radians(40))
def bounds(geoms):
    xs, ys = [], []
    for g in geoms:
        x0, y0, x1, y1 = g.bounds; xs += [x0 * K, x1 * K]; ys += [-y0, -y1]
    return min(xs), min(ys), max(xs), max(ys)
def fitter(bb, box):
    x0, y0, x1, y1 = bb; bx0, by0, bx1, by1 = box
    s = min((bx1 - bx0) / (x1 - x0), (by1 - by0) / (y1 - y0))
    ox = bx0 + ((bx1 - bx0) - (x1 - x0) * s) / 2; oy = by0 + ((by1 - by0) - (y1 - y0) * s) / 2
    return lambda lo, la: (ox + (lo * K - x0) * s, oy + (-la - y0) * s)
def project(xy, c):
    ph = np.radians(30); x, y = xy[:, 0] - c[0], xy[:, 1] - c[1]
    s = 1500 / (1500 - y * np.sin(ph))
    return np.column_stack([c[0] + x * s, c[1] + y * np.cos(ph) * s])
def rings(g):
    return [np.array(pg.exterior.coords) for pg in (g.geoms if g.geom_type == "MultiPolygon" else [g])]
MAIN_BB = bounds([g for c, g in COMM.items() if c not in CANARY | {"Ceuta", "Melilla"}])
CAN_BB = bounds([COMM["Canary Islands"]])

def build(box):
    can_box = (box[0] - 18, box[3] - 70, box[0] + 170, box[3] - 8)
    Fm, Fc = fitter(MAIN_BB, box), fitter(CAN_BB, can_box)
    cm = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2); cc = ((can_box[0] + can_box[2]) / 2, (can_box[1] + can_box[3]) / 2)
    shapes = []
    for c, g in COMM.items():
        F, ctr = (Fc, cc) if c in CANARY else (Fm, cm)
        for ring in rings(g):
            if len(ring) < 4: continue
            xy = np.array([F(lo, la) for lo, la in ring]); pr = project(xy, ctr)
            if c in ("Ceuta", "Melilla") or pr.shape[0] < 3: continue
            shapes.append((c, pr))
    return shapes, can_box
BOX_W, BOX_M = (120, 640, 1030, 1105), (120, 1122, 1030, 1584)
SHAPES = {"A": build(BOX_W), "B": build(BOX_M)}

# ---------------- timing ----------------
T0, TG, MORPH = 0.8, 3.2, 0.6
def stage(T):
    i = int(np.clip((T - T0) // TG, 0, len(STEPS) - 1)) if T >= T0 else 0
    return i, T - T0 - i * TG

def colour_at(sex, region, i, t, T):
    c1 = np.array(mcolors.to_rgb(COL[LEAD[(STEPS[i][0], sex, region)]]))
    if i == 0:
        g = np.array(mcolors.to_rgb(COL["SMALL"])); k = ease((T - 0.3) / 0.6)
        return tuple(g * (1 - k) + c1 * k)
    c0 = np.array(mcolors.to_rgb(COL[LEAD[(STEPS[i - 1][0], sex, region)]])); k = ease(t / MORPH)
    return tuple(c0 * (1 - k) + c1 * k)

def draw_map(ax, sex, i, t, T, box):
    shapes, can_box = SHAPES[sex]
    for c, pr in shapes:          # slab + shadow
        ax.add_patch(MPoly(pr + [5, 14], closed=True, facecolor=B.TEXT, alpha=0.06, edgecolor="none", zorder=4))
        ax.add_patch(MPoly(pr + [0, 7], closed=True, facecolor="#9AA7C0", edgecolor="none", zorder=5))
    for c, pr in shapes:
        lead = LEAD[(STEPS[i][0], sex, c)]
        ax.add_patch(MPoly(pr, closed=True, facecolor=colour_at(sex, c, i, t, T), edgecolor=B.GROUND, lw=1.3, zorder=6))
        if lead == "SMALL" and (i > 0 and t > MORPH or i == 0 and T > 0.9):
            ax.add_patch(MPoly(pr, closed=True, facecolor="none", edgecolor="#A9B2C3", hatch="////", lw=0, zorder=7))
    ax.plot([can_box[0] + 196, can_box[2] + 6, can_box[2] + 6], [can_box[1] - 10, can_box[1] - 10, can_box[3] + 4],
            color=B.LINE, lw=1.6, zorder=6)

def nat_line(ax, sex, i, x, y, al):
    r = NAT[(STEPS[i][0], sex)]
    ax.text(x, y, r["label"], fontsize=pt(FS), fontweight="bold", color=B.TEXT,
            ha="right", va="center", zorder=8, alpha=al)
    parts = [(r[f"p{j}"], f" {round(float(r[f'p{j}_pct']))}%") for j in (1, 2, 3)]
    xx = x
    for name, val in reversed(parts):       # right-aligned: write from the right
        wv = B._text_w(ax, val, FS); wn = B._text_w(ax, name, FS, "bold")
        ax.text(xx, y + FS * 1.3, val, fontsize=pt(FS), color=B.TEXT, ha="right", va="center", zorder=8, alpha=al)
        ax.text(xx - wv, y + FS * 1.3, name, fontsize=pt(FS), fontweight="bold", color=TXTCOL.get(name, B.TEXT),
                ha="right", va="center", zorder=8, alpha=al)
        xx -= wv + wn + 20

def draw(fr):
    T = fr / a.fps
    fig, ax = B.canvas("story")
    lh = 46; lw = B.lockup_width(ax, lh)
    B.draw_lockup(ax, W - m - lw, SAFE_TOP + 10, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    yl = B.title_block(ax, "Spain's election: the biggest\nvoting divides, region by region",
                       "Leading party by region for contrasting groups. Estimate from\nthe CIS pre-election survey matched to the 29 Nov results",
                       y=SAFE_TOP + 70, size=FT)
    lx = m
    for k in LEGEND:                       # legend wraps to a second row
        wk = 30 + B._text_w(ax, k, FS) + 26
        if lx + wk > W - m: lx = m; yl += 40
        ax.add_patch(Rectangle((lx, yl - 11), 22, 22, facecolor=COL[k], edgecolor="none", zorder=6))
        ax.text(lx + 30, yl, k, fontsize=pt(FS), color=B.TEXT, va="center", zorder=6)
        lx += wk
    if lx + 30 + B._text_w(ax, "Too few interviews", FS) > W - m: lx = m; yl += 40
    ax.add_patch(Rectangle((lx, yl - 11), 22, 22, facecolor=COL["SMALL"], edgecolor="#A9B2C3", hatch="////", lw=0, zorder=6))
    ax.text(lx + 30, yl, "Too few interviews", fontsize=pt(FS), color=B.TEXT, va="center", zorder=6)
    i, t = stage(T)
    # age band label, crossfading
    ya = yl + 64
    if i > 0 and t < MORPH:
        ax.text(m, ya, STEPS[i - 1][1], fontsize=pt(FT), fontweight="bold", color=B.TEXT, va="center", zorder=6,
                alpha=1 - ease(t / (MORPH * 0.6)))
        ax.text(m, ya, STEPS[i][1], fontsize=pt(FT), fontweight="bold", color=B.TEXT, va="center", zorder=6,
                alpha=ease((t - MORPH * 0.4) / (MORPH * 0.6)))
    else:
        ax.text(m, ya, STEPS[i][1], fontsize=pt(FT), fontweight="bold", color=B.TEXT, va="center", zorder=6,
                alpha=ease((T - 0.3) / 0.5))
    for sex, box in (("A", BOX_W), ("B", BOX_M)):
        draw_map(ax, sex, i, t, T, box)
        al = ease((T - 0.6) / 0.5) if i == 0 else 1
        nat_line(ax, sex, i, W - m, box[3] - 58, al)
    B.footer(ax, "Source: EU Meets Data estimate from CIS survey 3584 and provisional results, Ministry of the Interior",
             note="Estimates, not counted votes · Navarre: UPN-PP shown as PP · "
                  "Line under each label: shares in all of Spain for that group")
    return fig

def frame_rgb(fig):
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy(); plt.close(fig)
    return buf

if __name__ == "__main__":
    n = int(a.fps * a.seconds); out = a.out + "_story"
    if a.still:
        f = draw(int((T0 + TG * 0 + 2.0) * a.fps)); f.savefig(out + "_check.png", dpi=B.DPI, facecolor=f.get_facecolor()); plt.close(f)
    last = draw(n - 1); last.savefig(out + ".png", dpi=B.DPI, facecolor=last.get_facecolor()); plt.close(last)
    print("saved", out + ".png")
    if not a.still:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                               "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".mp4"], stdin=subprocess.PIPE)
        for fr in range(n):
            ff.stdin.write(frame_rgb(draw(fr)).tobytes())
        ff.stdin.close(); ff.wait(); print("saved", out + ".mp4")
