"""Spain's next Congress according to the latest complete 40dB seat projection, and which blocs reach 176.
Story video 1080x1920, 15 s: the hemicycle fills party by party, then three coalition bars race to the
majority line.

    py spain_congress_coalitions_video.py            -> spain_congress_coalitions_video_story.mp4 + _story.png
    py spain_congress_coalitions_video.py --still    -> only the last frame
Files next to the script: spain_seats_40db.csv, flag_es.jpg, photos\\sanchez.jpg, feijoo.jpg, abascal.jpg, colau.jpg
Update the CSV with a newer projection and re-run: every number on screen comes from it.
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

p = B.parser(data="spain_seats_40db.csv", fmt="story")
p.add_argument("--photos", default=os.path.join(HERE, "photos"))
p.add_argument("--flag", default=os.path.join(HERE, "flag_es.jpg"))
p.add_argument("--building", default=os.path.join(HERE, "photos", "congress_building.jpg"))
p.add_argument("--building_credit", default="Congress photo: supplied")
p.add_argument("--poll", default="40dB for El País / SER, daily tracking, fieldwork 16-20 Nov 2026 (published 20 Nov)")
p.add_argument("--photo_credit", default="Photos: La Moncloa, PP, Wikimedia Commons · Logos: the parties")
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=15.0)
p.add_argument("--still", action="store_true")
a = B.parse(p)
B._grain = functools.lru_cache(maxsize=4)(B._grain)

W, H, SAFE_TOP, m = 1080, 1920, 120, 72
FS, FT = 26, 54
pt = B.pt
MAJ = 176

# ---------------- data: groups seated left to right ----------------
GROUPS = [("Frente Amplio and other left", "Frente Amplio & left lists", "#B04FC8"),
          ("Regional left and nationalist", "ERC, Bildu, BNG, Adelante", "#E8833A"),
          ("PSOE", "PSOE", "#E0394A"),
          ("Regional centre-right", "Junts, PNV, CC", "#2AA9A0"),
          ("PP", "PP (incl. UPN)", "#1F4FD8"),
          ("Vox", "Vox", "#63BE21")]
rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
SEATS = {g: sum(int(r["seats"]) for r in rows if r["group"] == g) for g, _, _ in GROUPS}
assert sum(SEATS.values()) == 350, SEATS
COL = {g: c for g, _, c in GROUPS}
RIGHT = SEATS["PP"] + SEATS["Vox"]
LEFT = SEATS["PSOE"] + SEATS["Frente Amplio and other left"]
ALL_OTHERS = 350 - RIGHT
assert RIGHT >= MAJ > ALL_OTHERS                        # the message on screen depends on this - re-check on new data
LEFT_ALL = SEATS["PSOE"] + SEATS["Frente Amplio and other left"] + SEATS["Regional left and nationalist"]
assert LEFT_ALL < MAJ
BARS = [("PP + Vox", ["PP", "Vox"], ["feijoo", "abascal"], ["pp", "vox"]),
        ("PSOE + all other left", ["PSOE", "Frente Amplio and other left", "Regional left and nationalist"],
         ["sanchez", "colau"], ["psoe", "fa"])]

# ---------------- hemicycle ----------------
def hemicycle(n, cx, cy, r_in, r_out, rows_):
    radii = np.linspace(r_in, r_out, rows_)
    per = np.round(n * radii / radii.sum()).astype(int); per[-1] += n - per.sum()
    seats = []
    for r, k in zip(radii, per):
        for ang in np.linspace(np.pi, 0, k):
            seats.append((ang, r, cx + r * np.cos(ang), cy - r * np.sin(ang)))
    seats.sort(key=lambda s_: (-s_[0], s_[1]))           # left to right, wedge by wedge
    return np.array([[s_[2], s_[3]] for s_ in seats])
HC = (540, 1040); R_IN, R_OUT = 200, 495
SEAT_XY = hemicycle(350, HC[0], HC[1], R_IN, R_OUT, 12)
SEAT_R = (R_OUT - R_IN) / 11 * 0.40
SEAT_GROUP = sum([[g] * SEATS[g] for g, _, _ in GROUPS], [])

# ---------------- pictures ----------------
CROPS = {"sanchez": (0.50, 0.40, 0.80), "feijoo": (0.50, 0.33, 0.82), "abascal": (0.48, 0.38, 0.85), "colau": (0.44, 0.33, 0.50)}
def load_photo(key):
    for ext in (".jpg", ".jpeg", ".png"):
        f = os.path.join(a.photos, key + ext)
        if os.path.exists(f):
            from PIL import Image
            im = Image.open(f).convert("RGB"); w, h = im.size; c = CROPS.get(key, (0.5, 0.4, 0.8))
            s_ = c[2] * w; x0 = min(max(c[0] * w - s_ / 2, 0), w - s_); y0 = min(max(c[1] * h - s_ / 2, 0), h - s_)
            return np.asarray(im.crop((int(x0), int(y0), int(x0 + s_), int(y0 + s_))).resize((160, 160), Image.LANCZOS))
    return None
PHOTOS = {k: load_photo(k) for k in CROPS}
def load_logo(key):
    f = os.path.join(a.photos, f"logo_{key}.png")
    if not os.path.exists(f): return None
    from PIL import Image
    return np.asarray(Image.open(f).convert("RGBA")).astype(float) / 255
LOGOS = {k: load_logo(k) for k in ("pp", "vox", "psoe", "fa")}
def logo(ax, key, x, cy, h, alpha=1.0, z=8):
    """Party logo with its left edge at x, centred on cy, h px tall. Returns its width (0 if missing)."""
    img = LOGOS.get(key)
    if img is None: return 0
    w = h * img.shape[1] / img.shape[0]
    ax.imshow(img, extent=[x, x + w, cy + h / 2, cy - h / 2], alpha=alpha, zorder=z, interpolation="bilinear")
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    return w
BAND = (0, 472, W, 1150)                                 # the final full-width picture of the Congress
BUILDING = None
if os.path.exists(a.building):
    from PIL import Image
    _b = Image.open(a.building).convert("RGB"); bw_, bh_ = _b.size
    tw, th = BAND[2] - BAND[0], BAND[3] - BAND[1]
    k_ = max(tw / bw_, th / bh_); _b = _b.resize((int(bw_ * k_ + 1), int(bh_ * k_ + 1)), Image.LANCZOS)
    ox, oy = (_b.size[0] - tw) // 2, (_b.size[1] - th) // 2
    BUILDING = np.asarray(_b.crop((ox, oy, ox + tw, oy + th))).astype(float) / 255
FLAG = None
if os.path.exists(a.flag):
    from PIL import Image
    _f = Image.open(a.flag).convert("RGB"); FLAG = np.asarray(_f.resize((60, int(60 * _f.size[1] / _f.size[0])), Image.LANCZOS))

def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def pic(ax, key, cx, cy, r, ring):
    img = PHOTOS.get(key)
    if img is not None:
        im = ax.imshow(img, extent=[cx - r, cx + r, cy + r, cy - r], zorder=7)
        im.set_clip_path(Circle((cx, cy), r, transform=ax.transData)); ax.set_xlim(0, W); ax.set_ylim(H, 0)
    else:
        ax.add_patch(Circle((cx, cy), r, facecolor=B.LINE, edgecolor="none", zorder=7))
    ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=ring, lw=3, zorder=8))

# ---------------- one frame ----------------
def draw(f):
    T = f / a.fps
    fig, ax = B.canvas("story")
    lh = 46; lw = B.lockup_width(ax, lh)
    B.draw_lockup(ax, W - m - lw, SAFE_TOP + 10, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    title = "Spain's next Congress:\nPP + Vox clear 176,\nthe left falls short"
    size = FT
    while size > 40 and max(B._text_w(ax, l, size, "bold") for l in title.split("\n")) > W - 2 * m - lw - 30:
        size -= 2
    sub = "Seat projection, 40dB poll, 16-20 November"
    yb = B.title_block(ax, title, sub, y=SAFE_TOP + 70, size=size)
    if FLAG is not None:
        fx0 = m + B._text_w(ax, sub, FS) + 14; fy0 = yb - 76
        ax.imshow(FLAG, extent=[fx0, fx0 + FLAG.shape[1], fy0 + FLAG.shape[0], fy0], zorder=6); ax.set_xlim(0, W); ax.set_ylim(H, 0)

    # ---- hemicycle fills left to right in 4 s; later everything but PP + Vox dims ----
    lit = 350 * ease((T - 0.2) / 4.0)
    dim = ease((T - 8.6) / 0.6)
    for k, (x, y) in enumerate(SEAT_XY):
        g = SEAT_GROUP[k]
        if k < lit:
            al = 1.0 if g in ("PP", "Vox") else 1 - 0.75 * dim
            ax.add_patch(Circle((x, y), SEAT_R, facecolor=COL[g], edgecolor="none", alpha=al, zorder=6))
        else:
            ax.add_patch(Circle((x, y), SEAT_R, facecolor="#D3DAE7", edgecolor="none", zorder=5))
    # majority mark: a thin line through the middle seat column (seat 176 sits at the top centre)
    ax.plot([HC[0], HC[0]], [HC[1] - R_IN + 12, HC[1] - R_OUT - 26], color=B.TEXT, lw=1.6, zorder=7)
    ax.text(HC[0], HC[1] - R_OUT - 44, "176 for a majority", fontsize=pt(FS - 4), fontweight="bold", color=B.TEXT,
            ha="center", va="center", zorder=7)
    ax.text(HC[0], HC[1] - 70, f"{int(round(lit))}", fontsize=pt(FT), fontweight="bold", color=B.TEXT, ha="center",
            va="center", zorder=7)
    ax.text(HC[0], HC[1] - 24, "of 350 seats", fontsize=pt(FS), color=B.TEXT_SOFT, ha="center", va="center", zorder=7)
    # legend: two rows of three, square + name + seats
    for j, (g, lab, c) in enumerate(GROUPS):
        col_, row_ = j % 3, j // 3
        x = m + col_ * 312; y = HC[1] + 48 + row_ * 40
        ax.add_patch(Rectangle((x, y - 11), 22, 22, facecolor=c, edgecolor="none", zorder=6))
        ax.text(x + 30, y, f"{lab} {SEATS[g]}", fontsize=pt(FS - 4), color=B.TEXT, va="center", zorder=6)

    # ---- two coalition bars race to 176 ----
    X0, X1, SMAX = m, 1008, 200
    sx = lambda s_: X0 + s_ / SMAX * (X1 - X0)
    by0, RS, BH = 1265, 240, 72
    ax.plot([sx(MAJ), sx(MAJ)], [by0 - 40, by0 + RS + 56 + BH + 10], color=B.TEXT, lw=1.8, zorder=7)
    ax.text(sx(MAJ), by0 - 58, "176", fontsize=pt(FS), fontweight="bold", color=B.TEXT, ha="center", va="center", zorder=7)
    for i, (lab, parts, faces, logos) in enumerate(BARS):
        y = by0 + i * RS
        ap = ease((T - 4.6 - 1.0 * i) / 1.4)
        x = X0
        for k_, face in enumerate(faces):
            pic(ax, face, x + 42, y, 42, B.GROUND); x += 78
        x += 24
        for lg in logos:
            x += logo(ax, lg, x, y, 54) + 16
        ax.text(x + 8, y, lab, fontsize=pt(FS), fontweight="bold", color=B.TEXT, va="center", zorder=8)
        total = sum(SEATS[g] for g in parts)
        yb_ = y + 60; acc = 0
        ax.add_patch(Rectangle((X0, yb_), sx(SMAX) - X0, BH, facecolor="#E3E8F1", edgecolor="none", zorder=4))
        for g in parts:
            w_ = (sx(SEATS[g]) - X0) * ap
            ax.add_patch(Rectangle((X0 + acc, yb_), w_, BH, facecolor=COL[g], edgecolor="none", zorder=5))
            acc += w_
        if ap > 0:
            if acc > 140:                                 # seat count inside the end of the bar
                ax.text(X0 + acc - 14, yb_ + BH / 2 + 2, f"{int(round(total * ap))}", fontsize=pt(FT), fontweight="bold",
                        color=B.WHITE, ha="right", va="center", zorder=8)
        if ap >= 1:
            ok = total >= MAJ
            ax.text(X1, yb_ + BH + 26, "majority" if ok else f"{MAJ - total} short of a majority", fontsize=pt(FS),
                    fontweight="bold", color=B.TEXT if ok else B.MUTED, ha="right", va="center", zorder=8)

    # ---- finale: the Congress building, full width, and the projected majority ----
    fe = ease((T - 10.0) / 0.6)
    if fe > 0:
        x0 = BAND[0] + (1 - fe) * W * 0.25
        if BUILDING is not None:
            ax.imshow(BUILDING, extent=[x0, x0 + W, BAND[3], BAND[1]], alpha=fe, zorder=20)
            ax.set_xlim(0, W); ax.set_ylim(H, 0)
        ax.add_patch(Rectangle((x0, BAND[1]), W, BAND[3] - BAND[1], facecolor=B.TEXT, alpha=0.62 * fe, edgecolor="none", zorder=21))
        cy = (BAND[1] + BAND[3]) / 2
        xx = x0 + m
        for k_, face in enumerate(["feijoo", "abascal"]):
            cx = xx + 88
            img = PHOTOS.get(face)
            if img is not None:
                im = ax.imshow(img, extent=[cx - 88, cx + 88, cy - 95 + 88, cy - 95 - 88], alpha=fe, zorder=22)
                im.set_clip_path(Circle((cx, cy - 95), 88, transform=ax.transData)); ax.set_xlim(0, W); ax.set_ylim(H, 0)
            ax.add_patch(Circle((cx, cy - 95), 88, facecolor="none", edgecolor=[COL["PP"], COL["Vox"]][k_], lw=6,
                                alpha=fe, zorder=23))
            xx += 196
        xx += 20
        for lg in ("pp", "vox"):                         # logos on a white tile so both read on the dark photo
            img = LOGOS.get(lg)
            if img is None: continue
            h_ = 96; w_ = h_ * img.shape[1] / img.shape[0]
            ax.add_patch(Rectangle((xx - 10, cy - 95 - h_ / 2 - 10), w_ + 20, h_ + 20, facecolor=B.WHITE, alpha=fe,
                                   edgecolor="none", zorder=22))
            logo(ax, lg, xx, cy - 95, h_, alpha=fe, z=23); xx += w_ + 36
        ax.text(x0 + m, cy + 70, "PP + VOX", fontsize=pt(120), fontweight="bold", color=B.WHITE, va="center",
                alpha=fe, zorder=23)
        ax.text(x0 + m, cy + 168, f"PROJECTED MAJORITY: {RIGHT} OF 350 SEATS", fontsize=pt(FS + 6), fontweight="bold",
                color=B.ACCENT, va="center", alpha=fe, zorder=23)
        ax.text(x0 + W - m, BAND[3] - 22, "Congreso de los Diputados, Madrid", fontsize=pt(FS - 6), color=B.WHITE,
                ha="right", va="center", alpha=0.85 * fe, zorder=23)

    src = "Source: " + a.poll
    note = (f"Projection, not a result; polls differ · All other left = Frente Amplio 5, Compromís and other left lists 3, ERC 10, "
            f"EH Bildu 7, Adelante 3, BNG 2 · Junts 3, PNV 3, CC 1 not counted (with them: {ALL_OTHERS}) · "
            + a.photo_credit + " · " + a.building_credit)
    B.footer(ax, src, note=note)
    return fig

def render(fig, T=0.0):
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy(); plt.close(fig)
    z = 1 + 0.02 * T / a.seconds                         # slow push-in: never a still frame
    if z > 1.0005:
        from PIL import Image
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
        for f in range(n):
            ff.stdin.write(render(draw(f), f / a.fps).tobytes())
        ff.stdin.close(); ff.wait(); print("saved", out + ".mp4")
