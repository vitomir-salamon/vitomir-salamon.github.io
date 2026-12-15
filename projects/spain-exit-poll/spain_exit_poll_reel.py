"""Spain election night: exit poll reel (1080x1920, ~12 s), in the style of the Israel exit-poll reel.
The 350 Congress seats fill like a race: the left bloc from the left edge, PP + Vox from the right edge,
the other parties last in the middle. 176 = the centre line. Four candidate cards with photo, logo and seat range.

    py spain_exit_poll_reel.py --title "Exit poll: Sánchez on the edge,\\nPP + Vox could reach 176" ^
        --source "RTVE / GAD3 exit poll, 20:00, 29 Nov 2026"
Data: exit_poll.csv (party,label,candidate,bloc,seats_low,seats_high,color,photo,logo,crop).
bloc = left | right | other. Card candidates = the 4 rows with a candidate name.
Photos in photos\\, logos in logos\\ (missing photo -> placeholder with initials).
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

p = B.parser(data="exit_poll.csv", fmt="story")
p.add_argument("--title", default="Exit poll: Sánchez on the edge,\nPP + Vox could reach 176")
p.add_argument("--source", default="TEST DATA, NOT A REAL POLL")
p.add_argument("--photo_credit", default="Photos: placeholder")
p.add_argument("--photos", default=os.path.join(HERE, "photos"))
p.add_argument("--logos", default=os.path.join(HERE, "logos"))
p.add_argument("--note_extra", default="")
p.add_argument("--intro", default="Exit poll results are out!")
p.add_argument("--fps", type=int, default=30)
p.add_argument("--seconds", type=float, default=12.0)
p.add_argument("--still", action="store_true")
a = B.parse(p)
B._grain = functools.lru_cache(maxsize=4)(B._grain)

W, H, SAFE_TOP, m = 1080, 1920, 120, 72
FS, FT = 26, 54
pt = B.pt
MAJ = 176
TEST = "TEST" in a.source.upper()

# ---------------- data ----------------
R = list(csv.DictReader(open(a.data, encoding="utf-8")))
for r in R:
    r["lo"], r["hi"] = int(r["seats_low"]), int(r["seats_high"])
    assert 0 <= r["lo"] <= r["hi"] <= 350, r
    r["mid"] = int(round((r["lo"] + r["hi"]) / 2))
    assert r["bloc"] in ("left", "right", "other"), r
LEFT = [r for r in R if r["bloc"] == "left"]
RIGHT = [r for r in R if r["bloc"] == "right"]
OTHER = [r for r in R if r["bloc"] == "other"]
CARDS = [r for r in R if r["candidate"]]
assert len(CARDS) == 4, "exactly 4 rows need a candidate name"
mid_total = sum(r["mid"] for r in R)
assert mid_total <= 350, f"midpoints add up to {mid_total} > 350: check the ranges"
def blo(g): return sum(r["lo"] for r in g), sum(r["hi"] for r in g)
L_LO, L_HI = blo(LEFT); R_LO, R_HI = blo(RIGHT)
R_MID = sum(r["mid"] for r in RIGHT); L_MID = sum(r["mid"] for r in LEFT)
right_names = " + ".join(r["label"] for r in RIGHT)
right_short = right_names

# verdict (literal: built from the ranges)
if R_LO >= MAJ: VERDICT = ("Majority", f"for {right_names}")
elif R_HI >= MAJ: VERDICT = ("176 within reach", f"for {right_names}")
else: VERDICT = ("Short of 176", f"for {right_names}")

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
HC = (540, 1000); R_IN, R_OUT = 190, 470
XY = hemicycle(350, HC[0], HC[1], R_IN, R_OUT, 12)
SEAT_R = (R_OUT - R_IN) / 11 * 0.42
PX2PT = 72 / B.DPI
rgb = lambda c: np.array(plt.matplotlib.colors.to_rgb(c))
EMPTY = rgb("#E4E8EF")
# seat colours: left bloc from seat 0 (left edge) inward, right bloc from seat 349 inward, others in the middle
seat_col = np.tile(EMPTY, (350, 1)); seat_t = np.full(350, 99.0)
T_FILL0, T_FILL = 1.5, 4.4
j = 0
SPEED = T_FILL / max(L_MID, sum(r["mid"] for r in RIGHT), 1)     # same seats-per-second from both sides: a race
left_order = [r for r in LEFT if r["party"] == "FA"] + [r for r in LEFT if r["party"] == "PSOE"] + \
             [r for r in LEFT if r["party"] not in ("FA", "PSOE")]
right_order = [r for r in RIGHT if r["party"] == "VOX"] + [r for r in RIGHT if r["party"] != "VOX"]
for r in left_order:
    for _ in range(r["mid"]):
        seat_col[j] = rgb(r["color"]); seat_t[j] = T_FILL0 + SPEED * j; j += 1
L_END = j
k = 349
for r in right_order:
    for _ in range(r["mid"]):
        seat_col[k] = rgb(r["color"]); seat_t[k] = T_FILL0 + SPEED * (349 - k); k -= 1
R_START = k + 1
mj = L_END
for r in OTHER:
    for _ in range(r["mid"]):
        seat_col[mj] = rgb(r["color"]); seat_t[mj] = T_FILL0 + T_FILL + 0.3 + 0.8 * (mj - L_END) / max(1, R_START - L_END); mj += 1
UNALLOC = R_START - mj        # seats the midpoints leave open (ranges overlap) -> stay empty

def ease(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)

# ---------------- photos / logos ----------------
def load_photo(r, size=200):
    f = os.path.join(a.photos, r["photo"]) if r["photo"] else ""
    if not f or not os.path.exists(f): return None
    im = Image.open(f).convert("RGB"); iw, ih = im.size
    cx, cy, s = (float(x) for x in (r["crop"] or "0.5,0.35,0.8").split(","))
    side = s * min(iw, ih)
    x0 = min(max(cx * iw - side / 2, 0), iw - side); y0 = min(max(cy * ih - side / 2, 0), ih - side)
    return np.asarray(im.crop((x0, y0, x0 + side, y0 + side)).resize((size, size), Image.LANCZOS)) / 255.0
def load_logo(r):
    f = os.path.join(a.logos, r["logo"]) if r["logo"] else ""
    return np.asarray(Image.open(f).convert("RGBA")) / 255.0 if f and os.path.exists(f) else None
for r in CARDS: r["img"] = load_photo(r); r["lg"] = load_logo(r)

# card grid: left bloc cards in the left column, right bloc in the right column, bigger party on top
lc = sorted([r for r in CARDS if r["bloc"] != "right"], key=lambda r: -r["mid"])
rc = sorted([r for r in CARDS if r["bloc"] == "right"], key=lambda r: -r["mid"])
CARD_POS = {}
for col, grp in ((0, lc), (1, rc)):
    for row, r in enumerate(grp):
        CARD_POS[r["party"]] = (m + col * ((W - 2 * m) / 2 + 12), 1146 + row * 214)

def card(ax, r, T):
    x0, y0 = CARD_POS[r["party"]]
    cx, cy, rad = x0 + 70, y0 + 82, 70
    if r["img"] is not None:
        im = ax.imshow(r["img"], extent=[cx - rad, cx + rad, cy + rad, cy - rad], zorder=8)
        im.set_clip_path(Circle((cx, cy), rad, transform=ax.transData)); ax.set_xlim(0, W); ax.set_ylim(H, 0)
    else:
        ax.add_patch(Circle((cx, cy), rad, facecolor="#D3D9E4", edgecolor="none", zorder=8))
        ax.text(cx, cy, "PHOTO", fontsize=pt(FS - 4), fontweight="bold", color=B.WHITE, ha="center", va="center", zorder=9)
    ax.add_patch(Circle((cx, cy), rad, facecolor="none", edgecolor=r["color"], lw=4, zorder=9))
    tx = cx + rad + 20
    # logo + party
    lg = r["lg"]; ly = y0 + 22
    if lg is not None:
        LH = 32; lw_ = LH * lg.shape[1] / lg.shape[0]
        ax.imshow(lg, extent=[tx, tx + lw_, ly + LH / 2, ly - LH / 2], zorder=8, interpolation="bilinear")
        ax.set_xlim(0, W); ax.set_ylim(H, 0)
    else:
        ax.text(tx, ly, r["label"], fontsize=pt(FS), fontweight="bold", color=r["color"], va="center", zorder=8)
    # seats: count up during the fill, then the range
    prog = ease((T - T_FILL0) / T_FILL)
    if prog < 1:
        val = f"{int(round(r['lo'] * prog))}"
    else:
        val = f"{r['lo']}-{r['hi']}" if r["hi"] != r["lo"] else f"{r['lo']}"
    ax.text(tx, y0 + 82, val if T > T_FILL0 - 0.2 else "", fontsize=pt(FT), fontweight="bold", color=B.TEXT, va="center", zorder=8)
    ax.text(tx, y0 + 132, f"{r['candidate']}", fontsize=pt(FS - 4), color=B.TEXT, va="center", zorder=8)
    ax.text(tx, y0 + 160, "seats", fontsize=pt(FS - 4), color=B.MUTED, va="center", zorder=8)

def draw(fr):
    T = fr / a.fps
    fig, ax = B.canvas("story")
    lh = 46; lw = B.lockup_width(ax, lh)
    B.draw_lockup(ax, W - m - lw, SAFE_TOP + 10, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
    title = a.title.replace("\\n", "\n")
    size = FT
    while size > 40 and max(B._text_w(ax, l, size, "bold") for l in title.split("\n")) > W - 2 * m: size -= 2
    B.title_block(ax, title, f"{a.source}, seats in Congress (of 350)", y=SAFE_TOP + 70, size=size)

    # seats
    kk = np.clip((T - seat_t) / 0.25, 0, 1)[:, None]
    cols = EMPTY * (1 - kk) + seat_col * kk
    ax.scatter(XY[:, 0], XY[:, 1], s=(2 * SEAT_R * PX2PT) ** 2, c=cols, linewidths=0, zorder=6)
    ax.plot([HC[0], HC[0]], [HC[1] - R_OUT - 22, HC[1] - R_IN + 10], color=B.TEXT, lw=2, zorder=7)
    ax.text(HC[0], HC[1] - R_OUT - 42, "176 = majority", fontsize=pt(FS - 4), color=B.TEXT, ha="center", va="center", zorder=7)

    # intro over the empty hemicycle (first ~1.6 s)
    ia = ease(T / 0.25) * (1 - ease((T - 1.35) / 0.35))
    if a.intro and ia > 0:
        zi = 0.92 + 0.08 * ease(T / 0.5)
        ax.text(HC[0], HC[1] - 250, a.intro, fontsize=pt(FT * 1.25 * zi), fontweight="bold", color=B.TEXT,
                ha="center", va="center", alpha=ia, zorder=12,
                bbox=dict(facecolor=B.GROUND, edgecolor="none", pad=8, alpha=0.92 * ia))

    # bloc counters under the base corners (count up with the fill)
    prog = ease((T - T_FILL0) / T_FILL)
    ca = ease((T - T_FILL0 + 0.2) / 0.4)                    # counters appear when the fill starts
    ax.text(m, HC[1] + 40, f"{int(round(L_LO * prog))}-{int(round(L_HI * prog))}", fontsize=pt(FT), fontweight="bold",
            color=B.TEXT, va="center", zorder=8, alpha=ca)
    ax.text(m, HC[1] + 88, "PSOE + left", fontsize=pt(FS), color=B.TEXT, va="center", zorder=8, alpha=ca)
    ax.text(W - m, HC[1] + 40, f"{int(round(R_LO * prog))}-{int(round(R_HI * prog))}", fontsize=pt(FT),
            fontweight="bold", color=B.TEXT, ha="right", va="center", zorder=8, alpha=ca)
    ax.text(W - m, HC[1] + 88, right_names, fontsize=pt(FS), color=B.TEXT, ha="right", va="center", zorder=8, alpha=ca)

    # verdict in the middle of the hemicycle
    ve = ease((T - (T_FILL0 + T_FILL + 1.3)) / 0.5)
    if ve > 0:
        ax.text(HC[0], HC[1] - 92, VERDICT[0], fontsize=pt(FS + 6), fontweight="bold", color=B.TEXT,
                ha="center", va="center", alpha=ve, zorder=8)
        ax.text(HC[0], HC[1] - 50, VERDICT[1], fontsize=pt(FS), color=B.TEXT, ha="center", va="center", alpha=ve, zorder=8)

    for r in CARDS: card(ax, r, T)

    # all other parties with seats, small, three columns sorted by seats
    SMALL = sorted([r for r in R if not r["candidate"] and r["hi"] > 0], key=lambda r: (-r["mid"], r["label"]))
    ax.text(m, 1572, "Other parties", fontsize=pt(FS - 4), fontweight="bold", color=B.TEXT, va="center", zorder=8)
    nrow = (len(SMALL) + 2) // 3; colw = (W - 2 * m) / 3
    for n_, r in enumerate(SMALL):
        cx_, cy_ = m + (n_ // nrow) * colw, 1610 + (n_ % nrow) * 36
        ax.add_patch(Rectangle((cx_, cy_ - 10), 20, 20, facecolor=r["color"], edgecolor="none", zorder=8))
        rng = f"{r['lo']}-{r['hi']}" if r["hi"] != r["lo"] else f"{r['lo']}"
        ax.text(cx_ + 30, cy_, r["label"], fontsize=pt(FS - 4), color=B.TEXT, va="center", zorder=8)
        ax.text(cx_ + colw - 20, cy_, rng, fontsize=pt(FS - 4), fontweight="bold", color=B.TEXT, ha="right",
                va="center", zorder=8)

    if TEST:
        ax.text(W / 2, 760, "TEST DATA", fontsize=pt(110), fontweight="bold", color="#E0394A", alpha=0.18,
                ha="center", va="center", rotation=20, zorder=20)
    note = ("Exit poll, not official results · Hemicycle uses the midpoint of each range"
            + (f"; {UNALLOC} seats left open" if UNALLOC > 0 else "")
            + " · PSOE + left: " + ", ".join(r["label"] for r in LEFT)
            + " · Others: " + ", ".join(r["label"] for r in OTHER)
            + (" · " + a.note_extra if a.note_extra else ""))
    B.footer(ax, f"Source: {a.source} · {a.photo_credit}", note=note)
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
    print("saved", out + ".png", "| verdict:", VERDICT, "| unallocated:", UNALLOC)
    if not a.still:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", str(a.fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                               "-pix_fmt", "yuv420p", "-movflags", "+faststart", out + ".mp4"], stdin=subprocess.PIPE)
        for fr in range(n):
            ff.stdin.write(render(draw(fr), fr / a.fps).tobytes())
        ff.stdin.close(); ff.wait(); print("saved", out + ".mp4")
