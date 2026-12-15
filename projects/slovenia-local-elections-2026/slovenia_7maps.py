"""
EU Meets Data - "7 maps that explain Slovenia's local elections" (carousel: cover + 7 maps).

    py slovenia_7maps.py                    # ig_post (1080x1350), slides 1-8
    py slovenia_7maps.py --fmt x_post       # 1600x900
    py slovenia_7maps.py --slides 1,3       # only some slides

Files next to this script: slovenia_1117_full.csv (DVK, 17 Nov 2026 15:00, 99.9 % counted),
slovenia_municipalities.geojson (GURS), flag_si.png, photos/ (cropped portraits + town hall).
Output: slovenia_7maps_<n>_<fmt>.png
"""
import os, sys, csv, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
try:
    import brand as B
except ImportError:
    d = HERE
    while d != os.path.dirname(d):
        d = os.path.dirname(d)
        if os.path.isfile(os.path.join(d, "brand.py")):
            sys.path.insert(0, d); break
    import brand as B
import numpy as np
from matplotlib.patches import Polygon as MPoly, Rectangle, Circle
from matplotlib.colors import to_rgba
from shapely.geometry import shape
from shapely.ops import unary_union

p = B.parser(data="slovenia_1117_full.csv", fmt="ig_post")
p.add_argument("--geo", default=os.path.join(HERE, "slovenia_municipalities.geojson"))
p.add_argument("--slides", default="1,2,3,4,5,6,7,8")
a = B.parse(p)
FMT = a.fmt
W, H = B.SIZES[FMT]
WIDE = W / H > 1.4
m = B.margin(W)
PH = os.path.join(HERE, "photos")
SRC = "Source: DVK, preliminary, 17 Nov 2026 · Maps: GURS"
NSLIDES = 8

# ---- data ---------------------------------------------------------------------------------------------
rows = {int(r["id"]): r for r in csv.DictReader(open(a.data, encoding="utf-8"))}
R = list(rows.values())
el = [r for r in R if r["status"] == "elected"]
ro = [r for r in R if r["status"] == "runoff"]
assert len(R) == 212 and len(el) + len(ro) == 212, "212 municipalities, all decided or in a runoff"
share = lambda r: int(r["share"])

# ---- geometry -------------------------------------------------------------------------------------------
geo = json.load(open(a.geo, encoding="utf-8"))["features"]
K = np.cos(np.radians(46.1))
PITCH = np.cos(np.radians(20))
SLAB = 14 if not WIDE else 11
xy = lambda q: np.column_stack([np.asarray(q.exterior.coords)[:, 0] * K, np.asarray(q.exterior.coords)[:, 1]])
mun = []
for f in geo:
    g = shape(f["geometry"])
    parts = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
    rp = g.representative_point()
    mun.append(dict(id=f["properties"]["id"], name=f["properties"]["name"], rings=[xy(q) for q in parts],
                    c=np.array([rp.x * K, rp.y])))
assert {x["id"] for x in mun} == set(rows), "map ids = data ids"
outline = unary_union([shape(f["geometry"]) for f in geo]).buffer(0)
out_rings = [xy(q) for q in (outline.geoms if outline.geom_type == "MultiPolygon" else [outline]) if q.area > 1e-4]
allp = np.vstack(out_rings)
X0, X1, Y0, Y1 = allp[:, 0].min(), allp[:, 0].max(), allp[:, 1].min(), allp[:, 1].max()
byname = {x["name"]: x for x in mun}

class MapT:
    """World -> pixel transform that fits Slovenia into a box (x0, y0, x1, y1)."""
    def __init__(self, box):
        bx0, by0, bx1, by1 = box
        self.s = min((bx1 - bx0) / (X1 - X0), (by1 - by0 - SLAB) / ((Y1 - Y0) * PITCH))
        self.cx, self.cy = (bx0 + bx1) / 2, (by0 + by1 - SLAB) / 2
        pts = self(allp)
        self.bb = (pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max())
    def __call__(self, c):
        c = np.asarray(c)
        return np.column_stack([self.cx + (c[:, 0] - (X0 + X1) / 2) * self.s,
                                self.cy - (c[:, 1] - (Y0 + Y1) / 2) * self.s * PITCH])
    def pt(self, name):
        return self(byname[name]["c"][None, :])[0]
    def uv(self, u, v):            # position relative to the map's bounding box
        x0, y0, x1, y1 = self.bb
        return np.array([x0 + u * (x1 - x0), y0 + v * (y1 - y0)])

def draw_map(ax, T, colour_of, hatch_of=None, edge="white", slab="#9AA8C2", shadow=(0.04, 0.12, 0.27, 0.025)):
    for j in range(8):
        for r in out_rings:
            ax.add_patch(MPoly(T(r) + [0, SLAB + 4 + 2.5 * j], closed=True, facecolor=shadow, edgecolor="none", zorder=1))
    for k in range(SLAB, 0, -1):
        for r in out_rings:
            ax.add_patch(MPoly(T(r) + [0, k], closed=True, facecolor=slab, edgecolor="none", zorder=2))
    for x in mun:
        col = colour_of(rows[x["id"]])
        for r in x["rings"]:
            ax.add_patch(MPoly(T(r), closed=True, facecolor=col, edgecolor=edge, lw=0.6, zorder=3))
            hc = hatch_of(rows[x["id"]]) if hatch_of else None
            if hc:
                hp = MPoly(T(r), closed=True, facecolor="none", edgecolor="none", lw=0, hatch="////", zorder=3.1)
                hp.set_hatchcolor(hc); ax.add_patch(hp)
    for r in out_rings:
        ax.add_patch(MPoly(T(r), closed=True, facecolor="none", edgecolor=to_rgba(B.TEXT, 0.55), lw=1.2, zorder=4))

# ---- text helpers ------------------------------------------------------------------------------------------
def wrap(ax, text, size, width, weight="normal"):
    out = []
    for para in text.split("\n"):
        line = ""
        for w_ in para.split():
            t = (line + " " + w_).strip()
            if line and B._text_w(ax, t, size, weight) > width:
                out.append(line); line = w_
            else:
                line = t
        out.append(line)
    return "\n".join(out)

def circ(ax, name, c, r, ring="white"):
    im = B.plt.imread(os.path.join(PH, name + ".jpg"))
    clip = Circle(c, r, transform=ax.transData, facecolor="none")
    ii = ax.imshow(im, extent=[c[0] - r, c[0] + r, c[1] + r, c[1] - r], zorder=7, interpolation="bilinear")
    ii.set_clip_path(clip)
    ax.add_patch(Circle(c, r, facecolor="none", edgecolor=ring, lw=3, zorder=7.5))
    ax.set_xlim(0, W); ax.set_ylim(H, 0)

def anchor(ax, T, mname, to):
    c = T.pt(mname)
    ax.plot([c[0], to[0]], [c[1], to[1]], color=B.TEXT, lw=1.4, zorder=6.8)
    ax.add_patch(Circle(c, 6, facecolor="white", edgecolor=B.TEXT, lw=2, zorder=6.9))

def ptxt(ax, x, y, a_, b_=None, ha="left"):
    ax.text(x, y, a_, fontsize=B.pt(24), fontweight="bold", color=B.TEXT, ha=ha, va="center", zorder=8)
    if b_:
        ax.text(x, y + 30, b_, fontsize=B.pt(20), color=B.TEXT_SOFT, ha=ha, va="center", zorder=8)

def swipe(ax):
    yy = H - m - 52
    ax.annotate("", xy=(W - m, yy), xytext=(W - m - 70, yy), zorder=8,
                arrowprops=dict(arrowstyle="-|>", color=B.ACCENT, lw=4, mutation_scale=30))

def footer(ax, src):
    room = W - 2 * m - B._text_w(ax, B.HANDLE, 21, "semibold") - 30
    fs = 17
    while fs > 12 and B._text_w(ax, src, fs) > room:
        fs -= 0.5
    ax.text(m, H - m + 6, src, fontsize=B.pt(fs), color=B.MUTED, va="center", zorder=6)
    ax.text(W - m, H - m + 6, B.HANDLE, fontsize=B.pt(21), fontweight="semibold", color=B.TEXT, ha="right",
            va="center", zorder=6)

def save(fig, n):
    out = f"{a.out}_{n}_{FMT}.png"
    fig.savefig(out, dpi=B.DPI); B.plt.close(fig); print("saved", out)

# ---- one map slide ------------------------------------------------------------------------------------------
EMPTY = "#DCE2EC"
def slide(n, title, sub, colour_of, legend, labels=(), note=None, hatch_of=None, extra=None, photos=False):
    B.set_theme("light")
    fig, ax = B.canvas(FMT)
    y = m + 4
    B.draw_lockup(ax, m, y, 40, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    y += 40 + 48
    tw = (560 if WIDE else W - 2 * m)
    ts = 46 if WIDE else 56
    t = ax.text(m, y, wrap(ax, title, ts, tw, "bold"), fontsize=B.pt(ts), fontweight="bold", color=B.TEXT,
                va="top", linespacing=0.82)
    y += B.text_h(ax, t) + 20
    s_ = ax.text(m, y, wrap(ax, sub, 22 if WIDE else 24, tw), fontsize=B.pt(22 if WIDE else 24),
                 color=B.TEXT_SOFT, va="top", linespacing=1.2)
    y += B.text_h(ax, s_)
    if WIDE:
        T = MapT((650, m + 20, W - 40, H - m - 40))
        lx0, ly, lw_ = m, y + 50, tw
    else:
        T = MapT((40, y + 50, W - 40, H - 270))
        lx0, ly, lw_ = m, H - 215, W - 2 * m
    draw_map(ax, T, colour_of, hatch_of)
    for name, dx, dy, ha in labels:
        c = T.pt(name)
        ax.add_patch(Circle(c, 5, facecolor="white", edgecolor=B.TEXT, lw=1.8, zorder=6))
        ax.plot([c[0], c[0] + dx], [c[1], c[1] + dy], color=B.TEXT, lw=1, zorder=5.5)
        ax.text(c[0] + dx + (6 if ha == "left" else -6), c[1] + dy, name, fontsize=B.pt(21), fontweight="bold",
                color=B.TEXT, ha=ha, va="center", zorder=6,
                bbox=dict(boxstyle="square,pad=0.2", facecolor=(1, 1, 1, 0.85), edgecolor="none"))
    if extra:
        extra(ax, T)
    lx = lx0
    for lab, col, *hatch in legend:
        w_ = 34 + B._text_w(ax, lab, 23, "bold") + 34
        if lx + w_ > lx0 + lw_:
            lx = lx0; ly += 42
        sq = Rectangle((lx, ly - 11), 22, 22, facecolor=col, lw=0.8, zorder=6,
                       edgecolor=B.MUTED if col in ("#FFFFFF", EMPTY) else "none")
        if hatch:
            sq.set_hatch("////"); sq.set_hatchcolor(hatch[0])
        ax.add_patch(sq)
        ax.text(lx + 34, ly, lab, fontsize=B.pt(23), fontweight="bold", color=B.TEXT, va="center", zorder=6)
        lx += w_
    if note:
        ax.text(lx0, ly + 44, wrap(ax, note, 18, lw_), fontsize=B.pt(18), color=B.MUTED, va="top", linespacing=1.3)
    if n < NSLIDES:
        swipe(ax)
    footer(ax, SRC + (" · Photos: Wikimedia Commons, municipalities" if photos else ""))
    save(fig, n)

# ---- slide contents -------------------------------------------------------------------------------------------
CAMP = {"Independent / local list": "I", "SDS": "R", "NSi": "R", "SLS": "R", "Demokrati": "R", "SD": "L",
        "Svoboda": "L", "Levica": "L"}
CC = {"I": "#D3BC8D", "R": "#2F5BB7", "L": "#E5484D"}
ncamp = {k: sum(CAMP.get(r["party"], "I") == k for r in el) for k in "IRL"}
assert sum(ncamp.values()) == len(el)
unop = [r for r in el if share(r) >= 99]
n80 = sum(share(r) >= 80 for r in el)
lo = min(R, key=lambda r: float(r["turnout"])); hi = max(R, key=lambda r: float(r["turnout"]))
up = sum(float(r["turnout"]) > float(r["turnout_2022"]) for r in R)
nw = sum(int(r["female"]) for r in el); nwr = sum(int(r["female"]) for r in ro)
assert nw == 24, "DVK: 24 women elected"

def s2():
    slide(2, f"{ncamp['I']} of {len(el)} mayors elected\nso far are independents",
          "Mayors elected in round 1, by political camp. Independents include local lists.",
          lambda r: CC[CAMP.get(r["party"], "I")] if r["status"] == "elected" else EMPTY,
          [(f"Independents {ncamp['I']}", CC["I"]), (f"Centre-right {ncamp['R']}", CC["R"]),
           (f"Centre-left {ncamp['L']}", CC["L"]), (f"Runoff {len(ro)}", EMPTY)],
          labels=[("Ljubljana", -60, -70, "right"), ("Maribor", 40, -60, "left"), ("Celje", 30, 60, "left")],
          note="Centre-right: SDS, NSi, SLS, Demokrati · Centre-left: Svoboda, SD, Levica. "
               "Joint candidates of several parties are counted under the first-named party.")
def s3():
    slide(3, f"{len(unop)} municipalities had only\none candidate for mayor",
          f"About one in five of Slovenia's {len(R)} municipalities. The mayor was elected unopposed.",
          lambda r: B.HIGHLIGHT if r["status"] == "elected" and share(r) >= 99 else EMPTY,
          [(f"Only one candidate {len(unop)}", B.HIGHLIGHT), (f"Two or more {len(R) - len(unop)}", EMPTY)],
          labels=[("Slovenj Gradec", 40, -60, "left"), ("Tolmin", -40, -50, "right"), ("Ormož", 40, 50, "left")])
def s4():
    def duel(ax, T):
        r = 58 if not WIDE else 48
        c1 = T.uv(0.0, 0.0) + [r + 6, r * 0.6]; c2 = c1 + [2 * r + 34, 0]
        anchor(ax, T, "Ljubljana", c1)
        circ(ax, "jankovic", c1, r); circ(ax, "mesec", c2, r)
        ax.text((c1[0] + c2[0]) / 2, c1[1], "vs", fontsize=B.pt(22), fontweight="bold", color=B.TEXT,
                ha="center", va="center", zorder=8)
        ptxt(ax, c2[0] + r + 18, c1[1] - 14, "Janković vs Mesec", "Ljubljana, 29 November")
    slide(4, f"{len(ro)} municipalities vote\nagain on 29 November",
          "No candidate won more than 50% in round 1, incl. Ljubljana, Maribor, Kranj and Koper",
          lambda r: "#F2B705" if r["status"] == "runoff" else EMPTY,
          [(f"Runoff {len(ro)}", "#F2B705"), (f"Mayor elected in round 1 {len(el)}", EMPTY)],
          labels=[("Maribor", 40, -60, "left"), ("Kranj", -40, -60, "right"), ("Koper", 40, 60, "left")],
          extra=duel, photos=True)
SEQ = ["#C5D3F2", "#8EA9E8", "#4A73D9", "#1A3C9E"]
def s5():
    def win_col(r):
        if r["status"] != "elected":
            return EMPTY
        s = share(r)
        return SEQ[3] if s >= 99 else SEQ[2] if s >= 80 else SEQ[1] if s >= 65 else SEQ[0]
    def cebulj(ax, T):
        c = T.uv(0.10, 0.06)
        anchor(ax, T, "Cerklje na Gorenjskem", c)
        circ(ax, "cebulj", c, 62 if not WIDE else 52)
        ptxt(ax, c[0] + 80, c[1] - 14, "Franc Čebulj", "Cerklje na Gorenjskem: unopposed, 9th term")
    slide(5, f"{n80} mayors won with\n80% or more of the vote",
          f"Winner's share in round 1 (incl. {len(unop)} who ran unopposed)", win_col,
          [("50-65%", SEQ[0]), ("65-80%", SEQ[1]), ("80-99%", SEQ[2]), ("Unopposed", SEQ[3]), ("Runoff", EMPTY)],
          extra=cebulj, photos=True)
TQ = ["#D7EFEC", "#A6DCD5", "#6CC2B8", "#33A397", "#137A70"]
def s6():
    def tq(r):
        v = float(r["turnout"])
        return TQ[0] if v < 45 else TQ[1] if v < 55 else TQ[2] if v < 65 else TQ[3] if v < 75 else TQ[4]
    slide(6, f"Turnout ranged from\n{float(lo['turnout']):.0f}% to {float(hi['turnout']):.0f}%",
          f"54.1% nationally. Lowest in {lo['municipality']} ({float(lo['turnout']):.1f}%), "
          f"highest in {hi['municipality']} ({float(hi['turnout']):.1f}%)",
          tq, [("under 45%", TQ[0]), ("45-55%", TQ[1]), ("55-65%", TQ[2]), ("65-75%", TQ[3]), ("75%+", TQ[4])],
          labels=[(hi["municipality"], 40, -60, "left"), (lo["municipality"], 40, 50, "left"),
                  ("Ljubljana", -60, 60, "right")])
DV = ["#D9661C", "#F5BE92", "#A7DCD4", "#1FA89A"]
def s7():
    def dv(r):
        d = float(r["turnout"]) - float(r["turnout_2022"])
        return DV[0] if d <= -10 else DV[1] if d < 0 else DV[2] if d < 10 else DV[3]
    def bars(ax, T):
        x, y = T.uv(0.82, 0.60); hmax = 150
        for k, (lab, v, col) in enumerate([("2022", 47.6, DV[2]), ("2026", 54.1, DV[3])]):
            h = hmax * v / 60; bx = x + k * 84
            ax.add_patch(Rectangle((bx, y + hmax - h), 60, h, facecolor=col, edgecolor="none", zorder=7.8))
            ax.text(bx + 30, y + hmax - h - 8, f"{v:.1f}%", fontsize=B.pt(24), fontweight="bold", color=B.TEXT,
                    ha="center", va="bottom", zorder=8)
            ax.text(bx + 30, y + hmax + 10, lab, fontsize=B.pt(21), color=B.TEXT_SOFT, ha="center", va="top", zorder=8)
        ax.plot([x - 8, x + 152], [y + hmax, y + hmax], color=B.TEXT, lw=1.6, zorder=8)
        ax.text(x - 8, y - 36, "Turnout, round 1", fontsize=B.pt(20), color=B.TEXT_SOFT, va="center", zorder=8)
    slide(7, f"Turnout went up in {up}\nof {len(R)} municipalities",
          "Change in turnout since the 2022 local elections (round 1)", dv,
          [("down 10+ pts", DV[0]), ("down", DV[1]), ("up", DV[2]), ("up 10+ pts", DV[3])],
          labels=[("Ljubno", 40, -60, "left"), ("Muta", -40, -50, "right")],
          note="The biggest drops (Muta, Dornava, Bistrica ob Sotli) all had a single candidate this year.",
          extra=bars)
WC = "#B8336A"
def s8():
    def women(ax, T):
        r = 54 if not WIDE else 46
        for nm, mn, (u, v), below in [("zupan", "Kranjska Gora", (0.08, 0.06), False),
                                      ("woman3", "Domžale", (0.55, 0.02), False), ("povhe", "Trebnje", (0.92, 0.66), True)]:
            c = T.uv(u, v)
            anchor(ax, T, mn, c); circ(ax, nm, c, r)
            if below:
                ptxt(ax, c[0], c[1] + r + 22, mn, ha="center")
            else:
                ptxt(ax, c[0] + r + 16, c[1], mn)
    slide(8, f"Only {nw} of {len(el)} mayors\nelected so far are women",
          f"{nw / len(el) * 100:.0f}% of mayors elected in round 1. {nwr} more women lead into a runoff.",
          lambda r: WC if r["status"] == "elected" and int(r["female"]) else EMPTY,
          [(f"Woman elected {nw}", WC), (f"Woman leads the runoff {nwr}", "#FFFFFF", WC), ("Man", EMPTY)],
          note="Women elected: DVK statistics. Runoff leaders: by first name.",
          hatch_of=lambda r: WC if r["status"] == "runoff" and int(r["female"]) else None, extra=women, photos=True)

# ---- cover --------------------------------------------------------------------------------------------------
def s1():
    from PIL import Image
    B.set_theme("blue")
    fig, ax = B.canvas(FMT)
    # duotone photo of Ljubljana town hall
    ph_w, ph_h = (W, int(H * 0.50)) if not WIDE else (int(W * 0.50), H)
    im = Image.open(os.path.join(PH, "townhall_full.jpg")).convert("L")
    iw, ih = im.size
    tgt = ph_w / ph_h
    cw, ch = (iw, int(iw / tgt)) if iw / ih < tgt else (int(ih * tgt), ih)
    top = 120 if ch + 120 <= ih else 0
    im = np.asarray(im.crop(((iw - cw) // 2, top, (iw - cw) // 2 + cw, top + ch)).resize((ph_w, ph_h))) / 255.0
    dark, light = np.array(to_rgba(B.NAVY)[:3]), np.array(to_rgba("#9DB6F5")[:3])
    duo = dark * (1 - im[..., None]) + light * im[..., None]
    g = np.array(to_rgba(B.GROUND)[:3])
    if WIDE:
        fade = np.clip((np.arange(ph_w) - (ph_w - 260)) / 260, 0, 1)[None, :, None]
    else:
        fade = np.clip((np.arange(ph_h) - (ph_h - 260)) / 260, 0, 1)[:, None, None]
    duo = duo * (1 - fade) + g * fade
    ax.imshow(duo, extent=[0, ph_w, ph_h, 0], zorder=0.5, interpolation="bilinear")
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    B.frame(ax, W, H)
    B.draw_lockup(ax, m, m + 4, 40, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    # flag (top right)
    # flag: flag_si.png next to the script, otherwise the brand's flags folder (SI / Slovenia), otherwise skipped
    cands = [os.path.join(HERE, "flag_si.png")]
    fdir = os.path.join(os.path.dirname(os.path.abspath(B.__file__)), "flags")
    if os.path.isdir(fdir):
        cands += [os.path.join(fdir, f_) for f_ in os.listdir(fdir)
                  if os.path.splitext(f_)[0].lower() in ("si", "svn", "slovenia") and f_.lower().endswith(".png")]
    fpath = next((c_ for c_ in cands if os.path.isfile(c_)), None)
    if fpath:
        fl = B.plt.imread(fpath)
        fw = 120; fh = fw * fl.shape[0] / fl.shape[1]
        ax.imshow(fl, extent=[W - m - fw, W - m, m + fh, m], zorder=6)
        ax.add_patch(Rectangle((W - m - fw, m), fw, fh, facecolor="none", edgecolor="white", lw=2, zorder=6.1))
    else:
        print("warning: flag_si.png not found - cover rendered without the flag")
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    # big "7" + title
    big = 300 if not WIDE else 260
    ty = (ph_h - 330) if not WIDE else 300
    seven = ax.text(m - 8, ty, "7", fontsize=B.pt(big), fontweight="bold", color=B.HIGHLIGHT, va="top", zorder=6)
    sw_ = seven.get_window_extent(fig.canvas.get_renderer()).width
    tb = ax.text(m + sw_ + 20, ty + big * 0.22, "maps that explain\nSlovenia's local\nelections", fontsize=B.pt(56),
            fontweight="bold", color=B.TEXT, va="top", linespacing=0.82, zorder=6)
    ax.text(m + sw_ + 22, ty + big * 0.22 + B.text_h(ax, tb) + 22,
            "212 municipalities · 614 candidates\nfor mayor · 15 November 2026",
            fontsize=B.pt(22), color=B.TEXT_SOFT, va="top", linespacing=1.2, zorder=6)
    # map with Ljubljana + Janković
    box = (100, ph_h + 60, W - 100, H - 260) if not WIDE else (ph_w + 40, 150, W - 60, H - 250)
    T = MapT(box)
    lj = byname["Ljubljana"]["id"]
    draw_map(ax, T, lambda r: B.ACCENT if int(r["id"]) == lj else "#FFFFFF", edge="#9DB6F5", slab="#163DA8",
             shadow=(0.02, 0.06, 0.2, 0.05))
    c = T.pt("Ljubljana")
    pr = 58
    pc = np.array([m + pr, H - 150]) if not WIDE else np.array([ph_w + 40 + pr, H - 150])
    ax.plot([c[0], c[0], pc[0] + pr + 10], [c[1], pc[1], pc[1]], color="white", lw=1.5, zorder=5.5)
    ax.add_patch(Circle(c, 6, facecolor=B.NAVY, edgecolor="white", lw=2, zorder=6))
    circ(ax, "jankovic", pc, pr)
    ax.text(pc[0] + pr + 22, pc[1] - 18, "Zoran Janković", fontsize=B.pt(28), fontweight="bold", color=B.TEXT,
            va="center", zorder=8, bbox=dict(boxstyle="square,pad=0.1", facecolor=B.GROUND, edgecolor="none"))
    ax.text(pc[0] + pr + 22, pc[1] + 16, "Ljubljana's mayor since 2006 faces his first runoff", fontsize=B.pt(22),
            color=B.TEXT_SOFT, va="center", zorder=8,
            bbox=dict(boxstyle="square,pad=0.1", facecolor=B.GROUND, edgecolor="none"))
    swipe(ax)
    footer(ax, SRC + " · Photos: Wikimedia Commons")
    save(fig, 1)

for n in [int(s) for s in a.slides.split(",")]:
    {1: s1, 2: s2, 3: s3, 4: s4, 5: s5, 6: s6, 7: s7, 8: s8}[n]()
