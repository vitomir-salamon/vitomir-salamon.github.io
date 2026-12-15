"""Spain's 16 general elections, 1977-2023: the Congress hemicycle recolours election by election,
the prime minister after each election, and vote-share bars below. Story video 1080x1920, ~22.5 s.

    py spain_parliament_history_video.py            -> spain_parliament_history_video_story.mp4 + _story.png
    py spain_parliament_history_video.py --still    -> last frame only
Files next to the script: spain_elections_1977_2023.csv, logos/logo_*.png,
photos/pm_suarez.jpg, pm_gonzalez.jpg, pm_aznar.jpg, pm_zapatero.jpg, pm_rajoy.jpg, pm_sanchez.jpg
(missing photos are drawn as placeholders with initials).
"""
import os, sys, csv, subprocess, functools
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
from matplotlib.patches import Rectangle, Circle
from PIL import Image

p = B.parser(data="spain_elections_1977_2023.csv", fmt="story")
p.add_argument("--logos", default=os.path.join(HERE, "logos"))
p.add_argument("--photos", default=os.path.join(HERE, "photos"))
p.add_argument("--photo_credit", default="Photos: Wikimedia Commons")
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=22.5)
p.add_argument("--still", action="store_true")
a = B.parse(p)
B._grain = functools.lru_cache(maxsize=4)(B._grain)

W, H, SAFE_TOP, m = 1080, 1920, 120, 72
FS, FT = 26, 54
YEAR_FS = 84                     # the election year inside the hemicycle
pt = B.pt

# ---------------- data ----------------
KEYS = ["PSOE", "PP", "UCD", "LEFT", "CS", "VOX", "OTH"]
SEAT_ORDER = ["LEFT", "PSOE", "OTH", "UCD", "CS", "PP", "VOX"]        # left-to-right in the hemicycle
COL = {"PSOE": "#E0394A", "PP": "#1F4FD8", "UCD": "#1FA5A0", "LEFT": "#A23FC8", "CS": "#F08A24", "VOX": "#2E9E4F",
       "OTH": "#B9C2D3"}
E = list(csv.DictReader(open(a.data, encoding="utf-8")))
assert len(E) == 16
for e in E:
    e["pct"] = {k: float(e[k + "_pct"]) if e[k + "_pct"] else 0.0 for k in KEYS[:-1]}
    e["seats"] = {k: int(e[k + "_seats"]) if e[k + "_seats"] else 0 for k in KEYS[:-1]}
    e["pct"]["OTH"] = round(100 - sum(e["pct"].values()), 1)
    e["seats"]["OTH"] = 350 - sum(e["seats"].values())
    assert e["seats"]["OTH"] >= 0 and e["pct"]["OTH"] > 0, e["election"]

def party_name(k, e):
    y = e["election"]
    if k == "PP": return {"1977": "AP", "1979": "CD", "1982": "AP-PDP", "1986": "CP"}.get(y, "PP")
    if k == "LEFT":
        if y in ("1977", "1979", "1982"): return "PCE"
        if y in ("2015", "2016", "Apr 2019", "Nov 2019"): return "Podemos"
        return "Sumar" if y == "2023" else "IU"
    return {"PSOE": "PSOE", "UCD": "UCD", "CS": "Ciudadanos", "VOX": "Vox", "OTH": "All others"}[k]
def absent(k, e): return k != "OTH" and e[k + "_pct"] == ""

# prime minister in office after each election (who governed from that result)
PM = {"1977": "suarez", "1979": "suarez", "1982": "gonzalez", "1986": "gonzalez", "1989": "gonzalez",
      "1993": "gonzalez", "1996": "aznar", "2000": "aznar", "2004": "zapatero", "2008": "zapatero",
      "2011": "rajoy", "2015": "rajoy", "2016": "rajoy", "Apr 2019": "sanchez", "Nov 2019": "sanchez", "2023": "sanchez"}
PM_NAME = {"suarez": "Adolfo Suárez", "gonzalez": "Felipe González", "aznar": "José María Aznar",
           "zapatero": "José Luis Rodríguez Zapatero", "rajoy": "Mariano Rajoy", "sanchez": "Pedro Sánchez"}
PM_YEARS = {"suarez": "UCD · PM 1977-1981", "gonzalez": "PSOE · PM 1982-1996", "aznar": "PP · PM 1996-2004",
            "zapatero": "PSOE · PM 2004-2011", "rajoy": "PP · PM 2011-2018", "sanchez": "PSOE · PM since 2018"}
CROP = {"sanchez": (0.50, 0.40, 0.80), "rajoy": (0.50, 0.36, 0.80), "zapatero": (0.52, 0.50, 0.86),
        "aznar": (0.50, 0.30, 0.80), "gonzalez": (0.47, 0.33, 0.86), "suarez": (0.45, 0.35, 0.86)}          # (cx, cy, size) as fractions of the photo; default centre/upper third
assert set(PM) == {e["election"] for e in E}

def load_photo(key, size=200):
    f = None
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        c = os.path.join(a.photos, f"pm_{key}{ext}")
        if os.path.exists(c): f = c; break
    if f is None: return None
    im = Image.open(f).convert("RGB"); iw, ih = im.size
    cx, cy, s = CROP.get(key, (0.5, 0.35, 0.75))
    side = s * min(iw, ih)
    x0 = min(max(cx * iw - side / 2, 0), iw - side); y0 = min(max(cy * ih - side / 2, 0), ih - side)
    return np.asarray(im.crop((x0, y0, x0 + side, y0 + side)).resize((size, size), Image.LANCZOS)) / 255.0
PHOTO = {k: load_photo(k) for k in PM_NAME}
def _logo(name):
    f = os.path.join(a.logos, f"logo_{name}.png")
    return np.asarray(Image.open(f).convert("RGBA")) / 255.0 if os.path.exists(f) else None
LOGO = {"PSOE": _logo("psoe"), "PP": _logo("pp"), "Vox": _logo("vox"), "Podemos": _logo("podemos"),
        "Sumar": _logo("sumar"), "Ciudadanos": _logo("cs")}

two = {e["election"]: e["pct"]["PSOE"] + e["pct"]["PP"] for e in E}
CLOSING = (f"PSOE + PP: {two['2008']:.0f}% of the vote in 2008, "
           f"{two['Nov 2019']:.0f}% in Nov 2019, {two['2023']:.0f}% in 2023")
assert round(two["2008"]) == 84 and round(two["Nov 2019"]) == 49

# ---------------- timeline ----------------
T0, STEP, TR = 0.6, 1.2, 0.6
TE = [T0 + i * STEP for i in range(16)]
T_END = TE[-1] + 0.6
def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def phase(T):
    if T < TE[1]: return 0, 1.0
    i = max(k for k in range(16) if TE[k] <= T)
    return i, ease((T - TE[i]) / TR)

# ---------------- hemicycle ----------------
def hemicycle(n, cx, cy, r_in, r_out, rows_):
    radii = np.linspace(r_in, r_out, rows_)
    per = np.round(n * radii / radii.sum()).astype(int); per[-1] += n - per.sum()
    seats = []
    for r, k in zip(radii, per):
        for ang in np.linspace(np.pi, 0, k):
            seats.append((ang, r, cx + r * np.cos(ang), cy - r * np.sin(ang)))
    seats.sort(key=lambda s_: (-s_[0], s_[1]))
    return np.array([[s_[2], s_[3]] for s_ in seats])
HC = (540, 965); R_IN, R_OUT = 190, 474
SEAT_XY = hemicycle(350, HC[0], HC[1], R_IN, R_OUT, 12)
SEAT_R = (R_OUT - R_IN) / 11 * 0.42
PX2PT = 72 / B.DPI
def seat_colors(e):
    cols = []
    for k in SEAT_ORDER:
        cols += [plt.matplotlib.colors.to_rgb(COL[k])] * e["seats"][k]
    assert len(cols) == 350
    return np.array(cols)
SC = [seat_colors(e) for e in E]

# ---------------- seat change rows ----------------
ROW_ORDER = ["LEFT", "PSOE", "UCD", "CS", "PP", "VOX", "OTH"]
ROW_Y0, ROW = 1292, 64
ZX, DX, BHD = 610, 1.9, 34            # zero line x, px per seat, bar height
DELTA = [None]
for j_ in range(1, 16):
    a_, b_ = E[j_ - 1], E[j_]
    DELTA.append({k: (None if absent(k, a_) and absent(k, b_) else b_["seats"][k] - a_["seats"][k]) for k in KEYS})
assert max(abs(d) for D in DELTA[1:] for d in D.values() if d is not None) * DX < ZX - (m + 230)
# ---------------- bars (unused) ----------------
BAR_TOP, BAR_BOT = 1300, 1700
BX0, BXMAX = m + 214, W - m - 190
def bw(v): return (BXMAX - BX0) * v / 50.0
def layout(n):
    bh = {4: 66, 5: 62, 6: 56}.get(n, 56)
    return min(112, (BAR_BOT - BAR_TOP - bh) / (n - 1)), bh
def ranks(e):
    present = [k for k in KEYS if not absent(k, e)]
    order = sorted(present, key=lambda k: -e["pct"][k]) + [k for k in KEYS if absent(k, e)]
    return {k: r for r, k in enumerate(order)}

def pm_block(ax, key, al):
    cx, cy, r = m + 66, 1118, 66
    img = PHOTO.get(key)
    if img is not None:
        im = ax.imshow(img, extent=[cx - r, cx + r, cy + r, cy - r], zorder=8, alpha=al)
        im.set_clip_path(Circle((cx, cy), r, transform=ax.transData)); ax.set_xlim(0, W); ax.set_ylim(H, 0)
    else:   # placeholder
        ax.add_patch(Circle((cx, cy), r, facecolor="#D3D9E4", edgecolor="none", zorder=8, alpha=al))
        ini = "".join(w[0] for w in PM_NAME[key].split()[:1] + PM_NAME[key].split()[-1:])
        ax.text(cx, cy, ini, fontsize=pt(FT), fontweight="bold", color=B.WHITE, ha="center", va="center",
                zorder=9, alpha=al)
    ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=B.GROUND, lw=3, zorder=9, alpha=al))
    tx = cx + r + 26
    ax.text(tx, cy - 48, "Prime minister after this election", fontsize=pt(FS), color=B.MUTED, va="center",
            zorder=9, alpha=al)
    name = PM_NAME[key]
    size = FT
    while B._text_w(ax, name, size, "bold") > W - m - tx and size > FS: size -= 2
    ax.text(tx, cy + 2, name, fontsize=pt(size), fontweight="bold", color=B.TEXT, va="center", zorder=9, alpha=al)
    ax.text(tx, cy + 50, PM_YEARS[key], fontsize=pt(FS), color=B.TEXT, va="center", zorder=9, alpha=al)

def draw(fr):
    T = fr / a.fps
    fig, ax = B.canvas("story")
    lh = 46; lw = B.lockup_width(ax, lh)
    B.draw_lockup(ax, W - m - lw, SAFE_TOP + 10, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    B.title_block(ax, "Spain's 16 elections since 1977:\nwho rose, who fell, who ruled",
                  "Seats in Congress (of 350), prime minister and share of the vote", y=SAFE_TOP + 70, size=FT)
    i, k_ = phase(T)
    e1, e0 = E[i], E[max(i - 1, 0)]

    # ---- hemicycle (seats recolour with a left-to-right wave) ----
    j = np.arange(350)
    kk = np.clip((T - TE[i] - 0.25 * j / 349) / 0.35, 0, 1) if i > 0 else np.ones(350)
    kk = kk * kk * (3 - 2 * kk)
    cols = SC[max(i - 1, 0)] * (1 - kk[:, None]) + SC[i] * kk[:, None]
    ax.scatter(SEAT_XY[:, 0], SEAT_XY[:, 1], s=(2 * SEAT_R * PX2PT) ** 2, c=cols, linewidths=0, zorder=6)
    # majority mark at the top centre
    ax.plot([HC[0], HC[0]], [HC[1] - R_OUT - 22, HC[1] - R_IN + 10], color=B.TEXT, lw=1.6, zorder=7)
    ax.text(HC[0], HC[1] - R_OUT - 42, "176 = majority", fontsize=pt(FS - 4), color=B.TEXT, ha="center",
            va="center", zorder=7)
    yr_ = e1["election"].split()[-1]
    mon = {"Apr": "April", "Nov": "November"}.get(e1["election"].split()[0], "") if " " in e1["election"] else ""
    ax.text(HC[0], HC[1] - 74, yr_, fontsize=pt(YEAR_FS), fontweight="bold", color=B.TEXT, ha="center",
            va="center", zorder=7)
    if mon:
        ax.text(HC[0], HC[1] - 18, mon, fontsize=pt(FS), fontweight="bold", color=B.TEXT, ha="center", va="center", zorder=7)
    # winner line under the year
    win = max(KEYS[:-1], key=lambda k: e1["seats"][k])
    ax.text(HC[0], HC[1] + 22, f"{party_name(win, e1)} {e1['seats'][win]} seats", fontsize=pt(FS), fontweight="bold",
            color=COL[win], ha="center", va="center", zorder=7, alpha=0.3 + 0.7 * k_)

    # ---- prime minister ----
    p0, p1 = PM[e0["election"]], PM[e1["election"]]
    if p0 == p1:
        pm_block(ax, p1, 1.0)
    else:
        if k_ < 0.5: pm_block(ax, p0, 1 - 2 * k_)
        else: pm_block(ax, p1, 2 * k_ - 1)

    # ---- share of the vote: re-ranking bars; seats and seat change at the end ----
    ax.text(m, BAR_TOP - 50, "Share of the vote", fontsize=pt(FS), fontweight="bold", color=B.TEXT, va="center", zorder=7)
    SX = W - m - 118                                       # seats column (right edge); change starts at SX + 18
    ax.text(SX, BAR_TOP - 50, "Seats", fontsize=pt(FS - 4), color=B.MUTED, ha="right", va="center", zorder=7)
    ax.text(SX + 18, BAR_TOP - 50, "Change", fontsize=pt(FS - 4), color=B.MUTED, ha="left", va="center", zorder=7)
    r0, r1 = ranks(e0), ranks(e1)
    n0 = sum(not absent(k, e0) for k in KEYS); n1 = sum(not absent(k, e1) for k in KEYS)
    s0, b0 = layout(n0); s1, b1 = layout(n1)
    SLOT = s0 * (1 - k_) + s1 * k_; BH = b0 * (1 - k_) + b1 * k_
    for k in KEYS:
        y = BAR_TOP + (r0[k] * (1 - k_) + r1[k] * k_) * SLOT
        v_ = e0["pct"][k] * (1 - k_) + e1["pct"][k] * k_
        s_ = e0["seats"][k] * (1 - k_) + e1["seats"][k] * k_
        al = (0.0 if absent(k, e0) else 1.0) * (1 - k_) + (0.0 if absent(k, e1) else 1.0) * k_
        if al < 0.02: continue
        e_lab = e1 if k_ > 0.5 or absent(k, e0) else e0
        nm = party_name(k, e_lab)
        # name (+ logo) right-aligned against the bar
        nx = BX0 - 14
        ax.text(nx, y + BH / 2 + 1, nm, fontsize=pt(FS), fontweight="bold", color=B.TEXT, ha="right", va="center",
                alpha=al, zorder=7)
        lg = LOGO.get(nm)
        if lg is not None:
            LH = 30; lw_ = LH * lg.shape[1] / lg.shape[0]; x1 = nx - B._text_w(ax, nm, FS, "bold") - 10
            ax.imshow(lg, extent=[x1 - lw_, x1, y + BH / 2 + LH / 2, y + BH / 2 - LH / 2], alpha=al, zorder=7,
                      interpolation="bilinear"); ax.set_xlim(0, W); ax.set_ylim(H, 0)
        # bar, vote share inside its end (outside if the bar is short)
        w_ = max(bw(v_), 3)
        ax.add_patch(Rectangle((BX0, y), w_, BH, facecolor=COL[k], edgecolor="none", alpha=al, zorder=6))
        lab = f"{v_:.1f}%"; tw = B._text_w(ax, lab, FS, "bold")
        if w_ > tw + 24:
            ax.text(BX0 + w_ - 12, y + BH / 2 + 1, lab, fontsize=pt(FS), fontweight="bold",
                    color=B.TEXT if k == "OTH" else B.WHITE, ha="right", va="center", alpha=al, zorder=7)
        else:
            ax.text(BX0 + w_ + 10, y + BH / 2 + 1, lab, fontsize=pt(FS), fontweight="bold", color=B.TEXT,
                    va="center", alpha=al, zorder=7)
        # seats + change (triangle up / down), fixed column on the right
        sx = SX
        ax.text(sx, y + BH / 2 + 1, f"{int(round(s_))}", fontsize=pt(FS), fontweight="bold", color=B.TEXT,
                ha="right", va="center", alpha=al, zorder=7)
        d = DELTA[i][k] if i > 0 and k_ > 0.5 else (DELTA[i - 1][k] if i > 1 else None)
        if d is not None and not absent(k, e_lab):
            cy_ = y + BH / 2; tx = sx + 18
            if d != 0:
                up = d > 0
                tri = [(tx, cy_ + (7 if up else -7)), (tx + 16, cy_ + (7 if up else -7)), (tx + 8, cy_ + (-8 if up else 8))]
                ax.add_patch(plt.Polygon(tri, closed=True, facecolor=B.TEXT, edgecolor="none", alpha=al, zorder=7))
            ax.text(tx + 24, cy_ + 1, f"{abs(d)}" if d else "0", fontsize=pt(FS - 4), color=B.TEXT, va="center",
                    alpha=al, zorder=7)

    ce = ease((T - T_END) / 0.6)
    if ce > 0:
        ax.text(m, 1752, CLOSING, fontsize=pt(FS), fontweight="bold", color=B.TEXT, va="center", alpha=ce, zorder=9)

    src = "Source: Ministry of the Interior via Wikipedia (Congress results); seats checked against politpro.eu"
    if a.photo_credit: src += " · " + a.photo_credit
    note = ("Party lines: AP / CD / AP-PDP / CP / PP; PCE / IU / Podemos (with allies) / Sumar · All others: regional "
            "parties, CDS, UPyD, smaller lists and blank votes · Calvo-Sotelo (UCD) was PM 1981-82; Sánchez became PM "
            "in 2018 through a no-confidence vote")
    B.footer(ax, src, note=note)
    return fig

def render(fig, T):
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy(); plt.close(fig)
    z = 1 + 0.035 * T / a.seconds
    if z > 1.0005:
        cw, ch = W / z, H / z; x0, y0 = (W - cw) / 2, (H - ch) / 2
        buf = np.asarray(Image.fromarray(buf).crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS))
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
