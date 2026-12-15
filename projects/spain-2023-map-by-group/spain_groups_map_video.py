"""Spain 2023 general election: the regional map if only one group of voters had voted.
3D map of the 17 communities (+ Ceuta, Melilla); a wheel of voter groups turns below and the regions recolour.
Story video 1080x1920, 15 s.

    py spain_groups_map_video.py            -> spain_groups_map_video_story.mp4 + _story.png
    py spain_groups_map_video.py --still    -> last frame only
Files next to the script: spain_2023_groups_by_region.csv, spain_2023_groups_national.csv (from prep_spain_groups.py),
es_regions.geojson, flag_es.jpg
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

p = B.parser(data="spain_2023_groups_by_region.csv", fmt="story")
p.add_argument("--national", default=os.path.join(HERE, "spain_2023_groups_national.csv"))
p.add_argument("--geo", default=os.path.join(HERE, "es_regions.geojson"))
p.add_argument("--flag", default=os.path.join(HERE, "flag_es.jpg"))
p.add_argument("--logos", default=os.path.join(HERE, "logos"))
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=18.5)
p.add_argument("--still", action="store_true")
a = B.parse(p)
B._grain = functools.lru_cache(maxsize=4)(B._grain)

W, H, SAFE_TOP, m = 1080, 1920, 120, 72
FS, FT = 26, 54
pt = B.pt
plt.rcParams["hatch.linewidth"] = 3.0

# ---------------- data ----------------
ORDER = ["all", "men", "women", "cath", "norelig", "u35", "35_54", "55p", "retired", "work", "uni", "workcl", "small"]
rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
STATE, LABEL = {}, {}
for r in rows:
    STATE.setdefault(r["group"], {})[r["region"]] = r
    LABEL[r["group"]] = r["label"]
assert set(ORDER) == set(STATE) and all(len(STATE[g]) == 19 for g in ORDER)
NAT = {r["group"]: {k: float(r[k]) for k in ("PP", "PSOE", "VOX", "Sumar")} for r in csv.DictReader(open(a.national, encoding="utf-8"))}
NAT["all"] = {"PP": 33.1, "PSOE": 31.7, "VOX": 12.4, "Sumar": 12.3}       # official national result, 23 Jul 2023
assert abs(NAT["all"]["PP"] - float(next(r for r in csv.DictReader(open(a.national)) if r["group"] == "all")["PP"])) < 0.5
# closing sentence is built from the data
w_, m_ = NAT["women"], NAT["men"]
assert w_["PSOE"] > w_["PP"] and m_["PP"] > m_["PSOE"]
CLOSING = (f"Women put PSOE first ({w_['PSOE']:.0f}% to {w_['PP']:.0f}%), "
           f"men put PP first ({m_['PP']:.0f}% to {m_['PSOE']:.0f}%)")

PCOL = {"PP": "#1F4FD8", "PSOE": "#E0394A", "VOX": "#2E9E4F", "Sumar": "#A23FC8", "REG": "#E08A1E", "OTH": "#B9C2D3"}
REGIONAL = {"EH Bildu": "Bildu", "EAJ-PNV": "PNV", "ERC": "ERC", "Junts": "Junts", "BNG": "BNG", "CCa": "CC", "UPN": "UPN"}
FEW = "#DCE1EA"
def tint(c, k=0.18): return np.array(plt.matplotlib.colors.to_rgb(c)) * (1 - k) + k
def fill_of(st):
    if st["too_few"] == "1": return np.array(plt.matplotlib.colors.to_rgb(FEW)), True, None
    lead = st["lead"]
    if lead in REGIONAL: return tint(PCOL["REG"]), False, REGIONAL[lead]
    return tint(PCOL[lead]), False, None

# ---------------- timeline ----------------
T_FIRST, T_STEP, T_TR = 1.5, 1.3, 0.35
STARTS = [0.0] + [T_FIRST + i * T_STEP for i in range(len(ORDER) - 1)]
T_END = STARTS[-1] + 0.8
def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def state_at(T):
    """index of current state and blend (0..1) from the previous one"""
    i = max(k for k, s in enumerate(STARTS) if T >= s)
    return i, (1.0 if i == 0 else ease((T - STARTS[i]) / T_TR))

# ---------------- map geometry (same 3D slab style as the polls video) ----------------
geo_all = json.load(open(a.geo, encoding="utf-8"))["features"]
geo = [f for f in geo_all if not f["properties"].get("neighbour")]
NEIGH = [f for f in geo_all if f["properties"].get("neighbour")]
assert {f["properties"]["region"] for f in geo} == set(STATE["all"])
MAP_BOX = (60, 812, 1050, 1482)
CAN_BOX = (60, 1404, 280, 1499)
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
F_MAIN = fitter(bbox(main_f), (MAP_BOX[0], MAP_BOX[1] - 40, MAP_BOX[2], MAP_BOX[3] + 40))
F_CAN = fitter(bbox(can_f), CAN_BOX)
SHAPES = []
for f in geo:
    r = f["properties"]["region"]; fit = F_CAN if r == "Canarias" else F_MAIN
    SHAPES.append((r, [np.array([fit(lo, la) for lo, la in ring]) for ring in lonlat_rings(f["geometry"])]))
NEIGH_SHAPES = [[np.array([F_MAIN(lo, la) for lo, la in ring]) for ring in lonlat_rings(f["geometry"])] for f in NEIGH]
MAP_C = ((MAP_BOX[0] + MAP_BOX[2]) / 2, (MAP_BOX[1] + MAP_BOX[3]) / 2)
CAN_C = ((CAN_BOX[0] + CAN_BOX[2]) / 2, (CAN_BOX[1] + CAN_BOX[3]) / 2)
SWAY = a.seconds / 2                                    # sway period: ends mid-swing, never at a standstill
def project(xy, c, T, depth=0.0):
    th = np.radians(1.2 * np.sin(2 * np.pi * T / SWAY))
    ph = np.radians(34 + 1.0 * np.sin(2 * np.pi * T / SWAY))
    z = 1.02 + 0.008 * np.sin(2 * np.pi * T / SWAY)
    x, y = xy[:, 0] - c[0], xy[:, 1] - c[1]
    xr, yr = x * np.cos(th) - y * np.sin(th), x * np.sin(th) + y * np.cos(th)
    s = 1500 / (1500 - yr * np.sin(ph))
    return np.column_stack([c[0] + xr * s * z, c[1] + yr * np.cos(ph) * s * z + depth])
def biggest(rings): return max(rings, key=lambda r_: np.ptp(r_[:, 0]) * np.ptp(r_[:, 1]))

FLAG = plt.imread(a.flag) if os.path.exists(a.flag) else None
from PIL import Image
def load_logo(key):
    f = os.path.join(a.logos, f"logo_{key}.png")
    if not os.path.exists(f): return None
    return np.asarray(Image.open(f).convert("RGBA")) / 255.0
LOGOS = {k: load_logo(k) for k in ("pp", "psoe", "vox", "sumar")}   # logo_sumar.png is optional
TITLE = "Spain's 2023 election map,\nif only these voters had voted:"
SUB = "Party with the most votes in each region"

# ---------------- frame ----------------
def draw(f):
    T = f / a.fps
    i, k = state_at(T)
    cur, prev = ORDER[i], ORDER[max(i - 1, 0)]
    fig, ax = B.canvas("story")
    lh = 46; lw = B.lockup_width(ax, lh)
    B.draw_lockup(ax, W - m - lw, SAFE_TOP + 10, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    yb = B.title_block(ax, TITLE, SUB, y=SAFE_TOP + 70, size=FT)
    if FLAG is not None:                                 # centre the flag on the subtitle's real bounding box
        st = next(t for t in ax.texts if t.get_text() == SUB)
        bb = st.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transData.inverted())
        fh = 26; fw = fh * FLAG.shape[1] / FLAG.shape[0]
        x0 = bb.x1 + 16; ys = (bb.y0 + bb.y1) / 2
        ax.imshow(FLAG, extent=[x0, x0 + fw, ys + fh / 2, ys - fh / 2], zorder=6); ax.set_xlim(0, W); ax.set_ylim(H, 0)

    # ---- map ----
    polys, labels = [], []
    for r, rings in SHAPES:
        c1, few1, lab1 = fill_of(STATE[cur][r]); c0, few0, _ = fill_of(STATE[prev][r])
        col = c0 * (1 - k) + c1 * k
        hat = (k if few1 else 0) + ((1 - k) if few0 else 0)
        c = CAN_C if r == "Canarias" else MAP_C
        thick = 9 if r == "Canarias" else 18
        if r in ("Ceuta", "Melilla"):
            c0_ = project(biggest(rings), c, T, depth=18).mean(axis=0)
            ax.add_patch(Circle(c0_, 9, facecolor=col, edgecolor=B.MUTED, lw=1.2, zorder=9))
            if hat > 0.01:
                ax.add_patch(Circle(c0_, 9, facecolor="none", edgecolor=B.MUTED, hatch="///", lw=0, alpha=hat, zorder=9.1))
            left = False                                  # labels to the right: clear of the Canarias bracket
            ax.text(c0_[0] + (-16 if left else 16), c0_[1] + 2, r, fontsize=pt(FS - 4), color=B.TEXT,
                    ha="right" if left else "left", va="center", zorder=9)
            continue
        tops = [project(ring, c, T) for ring in rings]
        for top in tops: polys.append((top, col, hat, thick))
        if lab1 and k > 0.3:
            labels.append((project(biggest(rings), c, T).mean(axis=0), lab1, k))
    for rings in NEIGH_SHAPES:
        for ring in rings:
            ax.add_patch(MPoly(project(ring, MAP_C, T, depth=18), closed=True, facecolor="#E3E7EF",
                               edgecolor=B.GROUND, lw=1.0, zorder=5.2))
    for top, col, hat, thick in polys:
        ax.add_patch(MPoly(top + [6, thick + 14], closed=True, facecolor=B.TEXT, alpha=0.06, edgecolor="none", zorder=5.5))
    for top, col, hat, thick in polys:
        for j in range(4, 0, -1):
            ax.add_patch(MPoly(top + [0, thick * j / 4], closed=True, facecolor="#9AA7C0", edgecolor="none", zorder=6))
    for top, col, hat, thick in polys:
        ax.add_patch(MPoly(top, closed=True, facecolor=col, edgecolor=B.GROUND, lw=1.4, zorder=7))
        if hat > 0.01:
            ax.add_patch(MPoly(top, closed=True, facecolor="none", edgecolor="#A9B3C6", hatch="///", lw=0, alpha=hat, zorder=7.2))
            ax.add_patch(MPoly(top, closed=True, facecolor="none", edgecolor=B.GROUND, lw=1.4, zorder=7.5))
    for (x, y), lab, al in labels:
        ax.text(x, y, lab, fontsize=pt(FS - 4), fontweight="bold", color=B.TEXT, ha="center", va="center",
                alpha=ease((al - 0.3) / 0.7), zorder=8, bbox=dict(facecolor=B.GROUND, edgecolor="none", pad=2))
    ax.plot([CAN_BOX[2] + 8, CAN_BOX[2] + 8, CAN_BOX[2] - 40], [CAN_BOX[3] + 6, CAN_BOX[1] - 12, CAN_BOX[1] - 12],
            color=B.LINE, lw=2, zorder=8)

    # ---- wheel of voter groups ----
    WY, GAP = 512, 58
    pos = (i - 1 + k) if i > 0 else 0.0
    for j, g in enumerate(ORDER):
        dpos = j - pos
        if abs(dpos) > 1.15: continue
        y = WY + dpos * GAP
        near = max(0.0, 1 - abs(dpos))
        size = FS + (FT - FS) * near
        al = (0.30 + 0.70 * near) * min(1, (1.15 - abs(dpos)) / 0.3)
        ax.text(W / 2, y, LABEL[g], fontsize=pt(size), fontweight="bold" if near > 0.5 else "normal",
                color=B.TEXT, ha="center", va="center", alpha=al, zorder=8)

    # ---- legend (from the first frame) ----
    items = [("Regional party", PCOL["REG"]), ("Too few respondents", None)]
    lx, ly = m, 1592
    for lab, c in items:
        wtxt = B._text_w(ax, lab, FS)
        if lx + 36 + wtxt > W - m: lx, ly = m, ly + 44
        if c: ax.add_patch(Rectangle((lx, ly - 12), 24, 24, facecolor=tint(c), edgecolor="none", zorder=8))
        else: ax.add_patch(Rectangle((lx, ly - 12), 24, 24, facecolor=FEW, edgecolor="#A9B3C6", hatch="///", lw=0, zorder=8))
        ax.text(lx + 34, ly, lab, fontsize=pt(FS), color=B.TEXT, va="center", zorder=8)
        lx += 34 + wtxt + 30

    # ---- Spain overall, for the same group ----
    sh = {p_: NAT[prev][p_] * (1 - k) + NAT[cur][p_] * k for p_ in ("PP", "PSOE", "VOX", "Sumar")}
    by, bh = 748, 58
    # party key with logos, right above the bar (colour square = map colour)
    kx, ky, LH = m, by - 36, 38
    for key, name, pc in (("pp", "PP", "PP"), ("psoe", "PSOE", "PSOE"), ("vox", "Vox", "VOX"), ("sumar", "Sumar", "Sumar")):
        ax.add_patch(Rectangle((kx, ky - 12), 24, 24, facecolor=tint(PCOL[pc]), edgecolor="none", zorder=8))
        kx += 34
        lg = LOGOS[key]
        if lg is not None:
            lw_ = LH * lg.shape[1] / lg.shape[0]
            ax.imshow(lg, extent=[kx, kx + lw_, ky + LH / 2, ky - LH / 2], zorder=8, interpolation="bilinear")
            ax.set_xlim(0, W); ax.set_ylim(H, 0)
            kx += lw_ + 10
        ax.text(kx, ky, name, fontsize=pt(FS), fontweight="bold", color=B.TEXT, va="center", zorder=8)
        kx += B._text_w(ax, name, FS, "bold") + 38
    ax.text(m, by - 96, "Whole of Spain, same group", fontsize=pt(FS), fontweight="bold", color=B.TEXT, va="center", zorder=8)
    bx, BW = m, W - 2 * m
    for p_ in ("PP", "PSOE", "VOX", "Sumar"):
        wseg = BW * sh[p_] / 100
        ax.add_patch(Rectangle((bx, by), wseg, bh, facecolor=PCOL[p_], edgecolor=B.GROUND, lw=1.5, zorder=8))
        if wseg > 70:
            ax.text(bx + wseg / 2, by + bh / 2 + 1, f"{sh[p_]:.0f}%", fontsize=pt(FS), fontweight="bold", color=B.WHITE,
                    ha="center", va="center", zorder=9)
        bx += wseg
    ax.add_patch(Rectangle((bx, by), m + BW - bx, bh, facecolor=PCOL["OTH"], edgecolor=B.GROUND, lw=1.5, zorder=8))
    if m + BW - bx > B._text_w(ax, "Others", FS - 4) + 20:
        ax.text(m + BW - 12, by + bh / 2 + 1, "Others", fontsize=pt(FS - 4), color=B.TEXT, ha="right", va="center", zorder=9)

    # ---- closing sentence ----
    ce = ease((T - T_END) / 0.6)
    if ce > 0:
        ax.text(m, 1690, CLOSING, fontsize=pt(FS), fontweight="bold", color=B.TEXT, va="center", alpha=ce, zorder=9)
        ax.add_patch(Rectangle((m, 1712), 96 * ce, 5, facecolor=B.ACCENT, edgecolor="none", zorder=9))

    src = "Source: CIS study 3420 (post-election survey, Sept 2023, n = 10,104); official results 23 Jul 2023 (Ministry of the Interior via Wikipedia)"
    note = ("Groups: recalled 2023 vote, re-weighted in each region to match the official result · "
            "Region hatched under 40 respondents · Working class: self-described · Estimates with sampling error, not official results")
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
        for f in range(n):
            ff.stdin.write(render(draw(f), f / a.fps).tobytes())
        ff.stdin.close(); ff.wait(); print("saved", out + ".mp4")
