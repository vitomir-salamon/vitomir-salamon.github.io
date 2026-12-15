"""
EU Meets Data - "Lithuania gets the keys to the EU Council" (Reel / Short, 1080x1920, ~57 s, voice: Vito x1.15).

    py pres_video.py --t 5.0        # one frame -> stills\\t5.0.png
    py pres_video.py --part 1       # one part with its audio -> parts\\part1.mp4
    py pres_video.py                # whole video -> presidency_story.mp4

Next to the script: vo.mp3 (voice-over, already sped up 1.15x), words.txt (word timings of the original take,
scaled by SPEED below), flags_hd\\*.png (flag-icons, MIT; 4:3), presidency.csv (written by the script).
Sources: Council of the EU (presidency page, Decision 2009/908/EU as amended by (EU) 2016/1316),
Irish and Lithuanian presidency sites. Needs ffmpeg on PATH. Uses brand.py (import brand as B).
"""
import os, sys, json, argparse, subprocess, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for up in range(1, 5):
    d = os.path.abspath(os.path.join(HERE, *[".."] * up))
    if os.path.isfile(os.path.join(d, "brand.py")):
        sys.path.append(d)
import brand as B
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, Wedge
from matplotlib.transforms import Affine2D

p = argparse.ArgumentParser()
p.add_argument("--theme", default="light")
p.add_argument("--t", type=float)
p.add_argument("--part", type=int)
p.add_argument("--fps", type=int, default=30)
p.add_argument("--out", default=os.path.join(HERE, "presidency_story"))
a = p.parse_args()
B.set_theme(a.theme)

W, H = 1080, 1920
M = 72
SAFE = 120
T_SIZE, S_SIZE, N_SIZE = 74, 44, 22
CAP_SIZE, CAP_Y = 56, 1612
LEAD = 1.12
SPEED = 1.15                                   # the voice-over was sped up by this factor

# ---- data (checked) ---------------------------------------------------------------------------
# one full round of presidencies, Jul 2017 - Dec 2030 (Council Decision 2009/908/EU as amended)
ROUND = ["EE", "BG", "AT", "RO", "FI", "HR", "DE", "PT", "SI", "FR", "CZ", "SE", "ES", "BE", "HU",
         "PL", "DK", "CY", "IE", "LT", "EL", "IT", "LV", "LU", "NL", "SK", "MT"]
assert len(ROUND) == 27 == len(set(ROUND)) and ROUND[-1] == "MT" and ROUND[ROUND.index("IE") + 1] == "LT"
NOW, NEXT = "IE", "LT"                          # Jul-Dec 2026, Jan-Jun 2027
TIMES = {"BE": 13, "IE": 8, "LT": 2}            # presidencies incl. the current / next one
LT_EVENTS, LT_DELEGATES = 350, 30000
YEARS_BETWEEN = 27 * 0.5
assert YEARS_BETWEEN == 13.5
with open(os.path.join(HERE, "presidency.csv"), "w", encoding="utf-8") as f:
    f.write("order,code,half,year\n")
    for i, c in enumerate(ROUND):
        half = 2 if i % 2 == 0 else 1
        year = 2017 + (i + 1) // 2
        f.write(f"{i + 1},{c},{half},{year}\n")

FLAG_DIR = os.path.join(HERE, "flags_hd")
_FL = {}
def flag_img(code):
    c = {"EL": "gr", "UK": "gb"}.get(code, code).lower()
    if c not in _FL:
        import matplotlib.image as mpimg
        _FL[c] = mpimg.imread(os.path.join(FLAG_DIR, c + ".png"))
    return _FL[c]

def flag(ax, code, cx, cy, w, alpha=1.0, z=9, rot=0.0, outline=True):
    """flag centred at (cx, cy), width w (4:3); rot in degrees."""
    if alpha <= 0.01 or w < 2:
        return
    h = w * 0.75
    im = ax.imshow(flag_img(code), extent=[-w / 2, w / 2, h / 2, -h / 2], zorder=z, alpha=alpha,
                   interpolation="bilinear")
    tr = Affine2D().rotate_deg(rot).translate(cx, cy) + ax.transData
    im.set_transform(tr)
    if outline:
        ax.add_patch(Rectangle((-w / 2, -h / 2), w, h, facecolor="none", edgecolor=B.LINE, lw=1.2, alpha=alpha,
                               zorder=z + 0.1, transform=tr))

def key(ax, cx, cy, size, rot=0.0, alpha=1.0, z=12, color=None):
    """the presidency key: a ring bow and a toothed shaft (sharp shapes). size = total length."""
    if alpha <= 0.01:
        return
    color = color or B.ACCENT
    tr = Affine2D().rotate_deg(rot).translate(cx, cy) + ax.transData
    s = size
    ax.add_patch(Circle((-s * 0.32, 0), s * 0.17, facecolor="none", edgecolor=color, lw=s * 0.045, alpha=alpha,
                        zorder=z, transform=tr))
    ax.add_patch(Rectangle((-s * 0.17, -s * 0.035), s * 0.62, s * 0.07, facecolor=color, edgecolor="none",
                           alpha=alpha, zorder=z, transform=tr))
    for tx, th in ((0.28, 0.14), (0.38, 0.10)):
        ax.add_patch(Rectangle((s * tx, s * 0.02), s * 0.06, s * th, facecolor=color, edgecolor="none",
                               alpha=alpha, zorder=z, transform=tr))

# ---- photos (Wikimedia Commons): round, equal size, thin leader line ----------------------------
PHOTO_DIR = os.path.join(HERE, "photos")
_PH = {}
PHOTO_ON = [False]
def photo_img(name):
    if name not in _PH:
        from PIL import Image
        im = Image.open(os.path.join(PHOTO_DIR, name + ".jpg")).convert("RGB")
        w_, h_ = im.size
        s_ = min(w_, h_)
        fx, fy = PHOTO_FOCUS.get(name, (0.5, 0.5))
        x0 = int((w_ - s_) * fx); y0 = int((h_ - s_) * fy)
        _PH[name] = np.asarray(im.crop((x0, y0, x0 + s_, y0 + s_)).resize((420, 420), Image.LANCZOS))
    return _PH[name]
# where the square crop sits in the original (0 = left/top, 1 = right/bottom)
PHOTO_FOCUS = {"dublin": (0.35, 0.5), "brussels": (0.2, 0.3), "valletta": (0.6, 0.5), "bratislava": (0.15, 0.5),
               "london": (0.7, 0.5), "tallinn": (0.45, 0.5), "vilnius_cathedral": (0.4, 0.5), "kaunas": (0.4, 0.5),
               "klaipeda": (0.4, 0.5), "berlin": (0.5, 0.5), "vilnius_aerial": (0.5, 0.5), "council_room": (0.5, 0.5)}

def photo(ax, name, cx, cy, d, k=1.0, anchor=None, z=10, alpha=1.0):
    """round photo with a thin outline; k pops it in (can overshoot), anchor = (x, y) draws a leader line."""
    if k <= 0.02:
        return
    r = d * min(k, 1.15) / 2
    al = min(1.0, k * 2) * alpha
    if al > 0.5:
        PHOTO_ON[0] = True
    if anchor is not None:
        ang = np.arctan2(anchor[1] - cy, anchor[0] - cx)
        ax.plot([cx + r * np.cos(ang), anchor[0]], [cy + r * np.sin(ang), anchor[1]], color=B.MUTED, lw=2,
                alpha=al, zorder=z - 1)
        ax.add_patch(Circle(anchor, 6, facecolor=B.TEXT, edgecolor="none", alpha=al, zorder=z - 1))
    im = ax.imshow(photo_img(name), extent=[cx - r, cx + r, cy + r, cy - r], zorder=z, alpha=al,
                   interpolation="bilinear")
    im.set_gid("photo")
    im.set_clip_path(Circle((cx, cy), r, transform=ax.transData))
    ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=B.GROUND, lw=5, alpha=al, zorder=z + 0.1))
    ax.add_patch(Circle((cx, cy), r + 3, facecolor="none", edgecolor=B.LINE, lw=2, alpha=al, zorder=z + 0.1))

# ---- word timings (scaled to the faster voice) -------------------------------------------------
WORDS = []
for line in open(os.path.join(HERE, "words.txt"), encoding="utf-8"):
    s_, e_, w_ = line.split(maxsplit=2)
    w_ = w_.strip()
    s_, e_ = float(s_) / SPEED, float(e_) / SPEED
    if w_ == "_":
        WORDS[-1][1] = e_
    else:
        WORDS.append([s_, e_, w_])
END = 57.5

def at(word, n=1):
    k = 0
    for s_, e_, w_ in WORDS:
        if w_.strip(".,:?!") == word.strip(".,:?!"):
            k += 1
            if k == n:
                return s_
    raise KeyError(word)

# ---- shared helpers (from the D'Hondt / inflation videos) ----
def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def back(x, s=1.7):
    """ease-out with a small overshoot (for pops)."""
    x = min(max(x, 0.0), 1.0) - 1
    return 1 + x * x * ((s + 1) * x + s)

def ramp(t, t0, dur=0.45):
    return ease((t - t0) / dur)

def mix(c1, c2, k):
    from matplotlib.colors import to_rgb
    a_, b_ = np.array(to_rgb(c1)), np.array(to_rgb(c2))
    return tuple(a_ + (b_ - a_) * k)

def text(ax, x, y, s, size=S_SIZE, weight="normal", color=None, ha="left", va="center", alpha=1.0, z=8):
    if alpha <= 0.01:
        return
    ax.text(x, y, s, fontsize=B.pt(size), fontweight=weight, color=color or B.TEXT, ha=ha, va=va,
            alpha=alpha, zorder=z)

_TW = {}
def _tw(ax, w, size):
    if (w, size) not in _TW:
        _TW[(w, size)] = B._text_w(ax, w, size, "bold")
    return _TW[(w, size)]

def title(ax, lines, t=None, starts=None, y=250, alpha=1.0, hl=(), reveal=None):
    """Kinetic title: words rise in one after another (fixed line leading - never matplotlib linespacing).
    starts = start time per line (default: all at once); hl = words drawn in the highlight colour."""
    n_t, n_p = len(ax.texts), len(ax.patches)
    sp = _tw(ax, " ", T_SIZE)
    first = None
    for i, ln in enumerate(lines):
        x = M
        ly = y + i * T_SIZE * LEAD
        t_line = starts[i] if starts else 0
        for j, w in enumerate(ln.split()):
            if t is None:
                k = reveal[i] if reveal else 1.0
            else:
                k = ease((t - t_line - 0.055 * j) / 0.32)
            if j == 0:
                first = k                                # the underline follows the LAST line, never an empty slot
            if k > 0.01:
                col = B.HIGHLIGHT if w.strip(".,:") in hl else B.TEXT
                text(ax, x, ly + 34 * (1 - k), w, T_SIZE, "bold", col, va="top", alpha=alpha * k)
            x += _tw(ax, w, T_SIZE) + sp
    yb = y + len(lines) * T_SIZE * LEAD + 18
    ua = alpha * (first or 0)
    if ua > 0.01:
        ax.add_patch(Rectangle((M, yb), 96 * ease(ua * 1.4), 6, facecolor=B.ACCENT, edgecolor="none", alpha=ua,
                               zorder=8))
    for art in ax.texts[n_t:] + ax.patches[n_p:]:
        art.set_gid("title")
    return yb + 40

def captions(max_chars=20):
    caps, cur = [], []
    for s, e, w in WORDS:
        joined = len(" ".join(x[2] for x in cur + [[s, e, w]]))
        ends = w[-1] in ".?!:,"                      # never leave the last word of a phrase alone
        if cur and (cur[-1][2][-1] in ".?!:" or (joined > max_chars and not (ends and joined <= max_chars + 9))):
            caps.append(cur); cur = []
        cur.append([s, e, w])
    caps.append(cur)
    out = []
    for i, c in enumerate(caps):
        t1 = caps[i + 1][0][0] if i + 1 < len(caps) else END
        out.append((c[0][0], min(t1, c[-1][1] + 0.6), " ".join(x[2] for x in c)))
    return out
CAPS = captions()

def caption_words():
    out, i = [], 0
    for s_, e_, txt in CAPS:
        n_ = len(txt.split())
        out.append((s_, e_, WORDS[i:i + n_])); i += n_
    return out
CAP_WORDS = caption_words()


CAPS = captions()

def caption_words():
    out, i = [], 0
    for s_, e_, txt in CAPS:
        n_ = len(txt.split())
        out.append((s_, e_, WORDS[i:i + n_])); i += n_
    return out
CAP_WORDS = caption_words()
def square(ax, x, y, c, col, fill=1.0, k=1.0, z=6):
    """one vote square (1,000 votes). fill < 1: outline + partial fill from the bottom (a 'part' square)."""
    if fill >= 0.999:
        ax.add_patch(Rectangle((x, y), c, c, facecolor=col, edgecolor="none", alpha=k, zorder=z))
        return
    ax.add_patch(Rectangle((x + 1.5, y + 1.5), c - 3, c - 3, facecolor="none", edgecolor=col, lw=3,
                           alpha=k * 0.9, zorder=z))
    if fill > 0.001:
        ax.add_patch(Rectangle((x, y + c * (1 - fill)), c, c * fill, facecolor=col, edgecolor="none",
                               alpha=k, zorder=z))


# ---- motion helpers ----------------------------------------------------------------------------
def bounce(x):
    """ease-out bounce (a square landing)."""
    x = min(max(x, 0.0), 1.0)
    n, d = 7.5625, 2.75
    if x < 1 / d:
        return n * x * x
    if x < 2 / d:
        x -= 1.5 / d; return n * x * x + 0.75
    if x < 2.5 / d:
        x -= 2.25 / d; return n * x * x + 0.9375
    x -= 2.625 / d; return n * x * x + 0.984375

BIG = 150                                   # the one big number on screen (odometer)

def odometer(ax, x, y, value, size=BIG, dec=2, prefix="€", color=None, alpha=1.0, slots=3, comma=False, z=12,
             suffix=""):
    """rolling-digit counter (like a mechanical counter). slots = integer digit slots; leading slots that
    are not needed (e.g. the 1 of 1,000 when the value drops below 1,000) roll to 0 and fold away smoothly."""
    if alpha <= 0.01:
        return
    color = color or B.TEXT
    scaled = value * 10 ** dec
    if abs(scaled - round(scaled)) < 1e-3:
        scaled = float(round(scaled))
    dw = _tw(ax, "0", size)
    # slots: [prefix] int digits (with optional thousands comma) [. dec digits]
    items = [("c", prefix, 1.0)]
    for p_ in range(slots + dec - 1, dec - 1, -1):
        pw = p_ - dec                                       # power of ten in the integer part
        vis = 1.0 if (pw == 0 or value >= 10 ** pw) else max(0.0, 1 - (10 ** pw - value) / (0.015 * 10 ** pw))
        items.append(("d", p_, vis))
        if comma and pw == 3:
            items.append(("c", ",", vis))
    if dec:
        items.append(("c", ".", 1.0))
        for p_ in range(dec - 1, -1, -1):
            items.append(("d", p_, 1.0))
    if suffix:
        items.append(("c", suffix, 1.0))
    widths = [(_tw(ax, it[1], size) if it[0] == "c" else dw) * it[2] for it in items]
    total = sum(widths)
    cx = x - total / 2
    h = size * 1.05
    clip = Rectangle((cx - 20, y - size * 0.42), total + 40, size * 0.84, transform=ax.transData)
    for it, w_ in zip(items, widths):
        kind, v_, vis = it
        if vis <= 0.01:
            continue
        if kind == "c":
            ax.text(cx, y, v_, fontsize=B.pt(size), fontweight="bold", color=color, va="center", ha="left",
                    alpha=alpha * vis, zorder=z)
            cx += w_
            continue
        unit = 10 ** v_
        d0 = int(scaled // unit) % 10
        frac = scaled % 1 if v_ == 0 else max(0.0, (scaled % unit) - (unit - 1))   # rolls only on the last step
        frac = ease(frac)
        for d_, off in ((d0, -frac), ((d0 + 1) % 10, 1 - frac)):
            if abs(off) >= 1:
                continue
            tt = ax.text(cx + w_ / 2, y + off * h, str(d_), fontsize=B.pt(size), fontweight="bold", color=color,
                         va="center", ha="center", alpha=alpha * vis, zorder=z)
            tt.set_clip_on(True)
            tt.set_clip_path(clip)
        cx += w_

def eu_flag(ax, x, y, w=72, alpha=1.0, z=9, spin=0.0):
    """the flag of Europe (12 stars in a circle). spin turns the star ring (for an entrance)."""
    if alpha <= 0.01:
        return
    h = w * 2 / 3
    ax.add_patch(Rectangle((x, y), w, h, facecolor="#003399", edgecolor="none", alpha=alpha, zorder=z))
    cx, cy, rr, rs = x + w / 2, y + h / 2, h / 3, h / 18
    for k in range(12):
        ang = np.radians(-90 + 30 * k + spin)
        sx_, sy_ = cx + rr * np.cos(ang), cy + rr * np.sin(ang)
        pts = [(sx_ + (rs if q % 2 == 0 else rs * 0.4) * np.cos(np.radians(-90 + 36 * q)),
                sy_ + (rs if q % 2 == 0 else rs * 0.4) * np.sin(np.radians(-90 + 36 * q))) for q in range(10)]
        ax.add_patch(Polygon(pts, closed=True, facecolor="#FFCC00", edgecolor="none", alpha=alpha, zorder=z + 0.1))
                                 # neutral basket squares (categories come later)

# ---- scene 1: hook - the basket ----------------------------------------------------------------
GRID = dict(n=10, c=58, g=8, y0=760)

def basket_cells():
    n, c, g = GRID["n"], GRID["c"], GRID["g"]
    side = n * c + (n - 1) * g
    x0 = (W - side - (c + g)) / 2                   # leave room for the extra column on the right
    return x0, GRID["y0"], side

def kick(ax, t, times, amp=7.0):
    """a short decaying shake after each impact time (shifts the scene, the title stays readable)."""
    dy = 0.0
    for ts in times:
        u = t - ts - 0.32
        if 0 < u < 0.35:
            dy += amp * np.exp(-u * 12) * np.sin(u * 60)
    return dy



# ---- scene 1: the keys fly from Ireland to Lithuania --------------------------------------------
def sparkle(ax, x, y, t, t0, r=70, n=8, z=13):
    """a short burst of accent strokes when something lands."""
    u = (t - t0) / 0.45
    if not 0 < u < 1:
        return
    for k in range(n):
        ang = 2 * np.pi * k / n + 0.3
        r0, r1 = r * (0.5 + 0.6 * u), r * (0.8 + 0.9 * u)
        ax.plot([x + r0 * np.cos(ang), x + r1 * np.cos(ang)], [y + r0 * np.sin(ang), y + r1 * np.sin(ang)],
                color=B.ACCENT, lw=4, alpha=1 - u, solid_capstyle="butt", zorder=z)

def handover(t, t_fly):
    return ease((t - t_fly) / 0.8)

def sc_hook(ax, t, t0):
    """frame 0 = last frame: Ireland holds the key, Lithuania waits. Then the key flies over."""
    title(ax, ["Lithuania gets", "the keys"], t, [-1.0, -1.0], hl=("keys",))
    t_fly = at("gets") - 0.05
    k = handover(t, t_fly)
    (x1, x2), y = (290, 790), 1010
    bob = lambda ph: 10 * np.sin(2 * np.pi * (t * 0.7 + ph))
    pop = back((t - t_fly - 0.65) / 0.5) if t > t_fly + 0.65 else 0.0
    w_ie = 380 * (1 - 0.18 * k)
    w_lt = 380 * (1 + 0.14 * min(pop, 1.0) + 0.04 * (pop - min(pop, 1)))
    flag(ax, "IE", x1, y + bob(0), w_ie, alpha=1 - 0.55 * k, rot=-3 * k)
    flag(ax, "LT", x2, y + bob(0.5), w_lt, rot=3 * min(1, pop))
    text(ax, x1, y + 210, "Ireland", S_SIZE, "bold", ha="center", alpha=1 - 0.5 * k)
    text(ax, x1, y + 265, "until 31 Dec 2026", S_SIZE, color=B.MUTED, ha="center", alpha=1 - 0.5 * k)
    text(ax, x2, y + 210, "Lithuania", S_SIZE, "bold", ha="center")
    text(ax, x2, y + 265, "from 1 Jan 2027", S_SIZE, color=B.HIGHLIGHT if k > 0.5 else B.MUTED, ha="center")
    # the key: hovers over Ireland, then arcs over to Lithuania with a full spin
    kx = x1 + (x2 - x1) * k
    ky = y - 270 - 230 * np.sin(np.pi * k) + bob(0.25) * 0.6
    key(ax, kx, ky, 170, rot=-20 + 380 * k)
    sparkle(ax, x2, y - 270, t, t_fly + 0.75)
    ka = ramp(t, at("EU") - 0.2, 0.4)
    text(ax, W / 2, 1495, "the chair of the EU Council", T_SIZE * 0.75, "bold", B.HIGHLIGHT, ha="center", alpha=ka)
    photo(ax, "dublin", x1, 1385, 150, back((t - t0 - 0.3) / 0.5) if t > t0 + 0.3 else 0.0, alpha=1 - 0.5 * k)
    photo(ax, "vilnius_aerial", x2, 1385, 160, back((t - t_fly - 0.75) / 0.5) if t > t_fly + 0.75 else 0.0)

# ---- scene 2: 27 flags around one table --------------------------------------------------------
RING = dict(cx=W / 2, cy=1000, r=400, table=315, fw=80)

def ring_rot_to(code):
    """ring rotation (deg) that brings `code` to the top seat."""
    return -360 * ROUND.index(code) / 27

def ring_pos(i, rot):
    ang = np.radians(-90 + 360 * i / 27 + rot)
    return RING["cx"] + RING["r"] * np.cos(ang), RING["cy"] + RING["r"] * np.sin(ang)

def ring(ax, t, rot, appear=None, big=None, big_k=0.0, dim=0.0, alpha=1.0, z=9, member=None):
    """27 flags on a ring. appear(i) -> 0..1 entrance; big = code shown larger at the top."""
    ax.add_patch(Circle((RING["cx"], RING["cy"]), RING["table"], facecolor=B.TEXT, edgecolor="none",
                        alpha=0.04 * alpha, zorder=3))
    ax.add_patch(Circle((RING["cx"], RING["cy"]), RING["table"], facecolor="none", edgecolor=B.LINE, lw=3,
                        alpha=alpha, zorder=4))
    for i, c in enumerate(ROUND):
        k = appear(i) if appear else 1.0
        if k <= 0:
            continue
        x, y = ring_pos(i, rot)
        mk = member(c) if member else 1.0                 # 0 = not a member yet: the flag drops off the table
        if mk <= 0.01:
            continue
        if mk < 1:
            y += 140 * (1 - mk)
            k = min(k, mk)
        # entrance: shoot out from the table's centre
        x = RING["cx"] + (x - RING["cx"]) * back(k) if k < 1 else x
        y = RING["cy"] + (y - RING["cy"]) * back(k) if k < 1 else y
        w = RING["fw"] * min(1, k * 1.2)
        al = alpha * min(1, k * 2)
        if big == c:
            w *= 1 + 0.75 * big_k
        elif dim:
            al *= 1 - 0.55 * dim
        flag(ax, c, x, y + 6 * np.sin(2 * np.pi * (t * 0.6 + i / 27)), w, alpha=al, z=z + (2 if big == c else 0))

def sc_council(ax, t, t0):
    title(ax, ["27 governments,", "one chair"], t, [t0 + 0.1, at("Lithuania", 2) - 0.1], hl=("chair",))
    t_27 = at("27")
    photo(ax, "council_room", RING["cx"], RING["cy"], 2 * RING["table"] - 8, ramp(t, t0 + 0.2, 0.6), alpha=0.2, z=3.5)
    appear = lambda i: ease((t - (t0 + 0.25 + 0.055 * i)) / 0.45)
    t_spin = at("Lithuania", 2) - 0.15
    ks = ease((t - t_spin) / 0.9)
    target = ring_rot_to("LT") % 360
    rot = target * ks
    ring(ax, t, rot, appear=appear, big="LT", big_k=ks, dim=ks)
    # centre of the table
    kc = ramp(t, t0 + 0.4)
    text(ax, RING["cx"], RING["cy"] - 30, "Council", T_SIZE * 0.8, "bold", ha="center", alpha=kc)
    text(ax, RING["cx"], RING["cy"] + 40, "of the EU", S_SIZE, color=B.MUTED, ha="center", alpha=kc)
    kl = ramp(t, at("laws,") - 0.1, 0.4)
    text(ax, RING["cx"], RING["cy"] + 105, "votes on EU laws", S_SIZE, "bold", B.HIGHLIGHT, ha="center", alpha=kl)
    # the key settles on top of Lithuania
    if ks > 0:
        x, y = ring_pos(ROUND.index("LT"), rot)
        key(ax, x, y - 105 - 10 * np.sin(t * 3), 120, rot=-12 * (1 - ks), alpha=ks)
        sparkle(ax, x, y, t, t_spin + 0.85, r=95)
    # except foreign affairs: the EU's top diplomat chairs that one
    kf = ease((t - at("except")) / 0.45)
    if kf > 0:
        yb = 1455 + 30 * (1 - kf)
        eu_flag(ax, M, yb - 30, 80, alpha=kf)
        text(ax, M + 100, yb - 14, "Foreign affairs: chaired by", S_SIZE, alpha=kf)
        text(ax, M + 100, yb + 40, "the EU's top diplomat", S_SIZE, "bold", alpha=kf)

# ---- scene 3: the ring spins back in time to Belgium, 1958 ---------------------------------------
POP = {"DE": 83.6, "MT": 0.6}                      # million people, 1 Jan 2025 (Eurostat)
JOINED = {c: 1958 for c in ("BE", "DE", "FR", "IT", "LU", "NL")}
JOINED.update({"DK": 1973, "IE": 1973, "EL": 1981, "ES": 1986, "PT": 1986, "AT": 1995, "FI": 1995, "SE": 1995,
               "CY": 2004, "CZ": 2004, "EE": 2004, "HU": 2004, "LV": 2004, "LT": 2004, "MT": 2004, "PL": 2004,
               "SK": 2004, "SI": 2004, "BG": 2007, "RO": 2007, "HR": 2013})
assert set(JOINED) == set(ROUND) and sum(v == 1958 for v in JOINED.values()) == 6

def sc_rotate(ax, t, t0):
    title(ax, ["Six months each,", "since 1958"], t, [t0 + 0.1, at("1958.") - 0.05], hl=("1958",))
    t_be = at("Belgium")
    start = ring_rot_to("LT") % 360
    end = ring_rot_to("BE") % 360 - 720                  # two full turns backwards, landing on Belgium
    u = ease((t - t0 - 0.15) / (t_be + 0.2 - t0 - 0.15))
    rot = start + (end - start) * u
    # flags passing the top seat get a little bump
    big = None
    for i, c in enumerate(ROUND):
        ang = (-90 + 360 * i / 27 + rot) % 360
        if abs(((ang + 90 + 180) % 360) - 180) < 6:
            big = c
    yr = 2027 - (2027 - 1958) * u
    member = lambda c: min(1.0, max(0.0, (yr - JOINED[c] + 2.0) / 2.0))     # drops off once the year is before accession
    if big and member(big) < 0.5:
        big = None
    ring(ax, t, rot, big=big, big_k=0.35 if u < 1 else back((t - t_be - 0.2) / 0.5) * 0.75, member=member)
    x, y = ring_pos(ROUND.index(big), rot) if big else (RING["cx"], RING["cy"] - RING["r"])
    key(ax, RING["cx"], RING["cy"] - RING["r"] - 95 - 8 * np.sin(t * 4), 110, rot=8 * np.sin(t * 9) * (1 - u))
    # a year counter rolling back from 2027 to 1958
    odometer(ax, RING["cx"], RING["cy"] - 10, yr, size=130, dec=0, prefix="", slots=4, color=B.HIGHLIGHT)
    n_now = sum(member(c) > 0.5 for c in ROUND)
    text(ax, RING["cx"], RING["cy"] + 85, f"{n_now} of today's 27", S_SIZE, color=B.MUTED, ha="center")
    kf = ramp(t, at("first") - 0.1, 0.4)
    text(ax, RING["cx"], RING["cy"] + 140, "Belgium went first", S_SIZE, "bold", ha="center", alpha=kf)
    if t > t_be + 0.2:
        photo(ax, "brussels", 900, 470, 210, back((t - t_be - 0.2) / 0.5), anchor=(RING["cx"] + 60, RING["cy"] - RING["r"]))

# ---- scene 4: Malta and Germany hold the keys for exactly as long -------------------------------
def month_clock(ax, cx, cy, r, k, color, alpha=1.0):
    ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=B.LINE, lw=4, alpha=alpha, zorder=6))
    if k > 0:
        ax.add_patch(Wedge((cx, cy), r - 8, 90 - 360 * k, 90, facecolor=color, edgecolor="none", alpha=alpha,
                           zorder=5))
    for m in range(6):
        ang = np.radians(90 - 60 * m)
        ax.plot([cx + (r - 2) * np.cos(ang), cx + (r + 16) * np.cos(ang)],
                [cy - (r - 2) * np.sin(ang), cy - (r + 16) * np.sin(ang)], color=B.TEXT, lw=3, alpha=alpha, zorder=7)

def sc_equal(ax, t, t0):
    title(ax, ["Tiny or huge,", "same six months"], t, [t0 + 0.1, at("exactly") - 0.1], hl=("same",))
    cols = [("MT", "Malta", 300), ("DE", "Germany", 780)]
    t_de = at("Germany")
    kc = ease((t - at("exactly")) / (t_de + 0.6 - at("exactly")))
    for j, (code, name, x) in enumerate(cols):
        kj = back((t - t0 - 0.15 - 0.2 * j) / 0.55) if t > t0 + 0.15 + 0.2 * j else 0
        if kj <= 0:
            continue
        flag(ax, code, x, 660 - 40 * (1 - min(kj, 1)), 230 * min(kj, 1.15), rot=(-4 if j == 0 else 4) * (1 - min(kj, 1)))
        text(ax, x, 840, name, S_SIZE, "bold", ha="center", alpha=min(1, kj))
        text(ax, x, 895, f"{POP[code]:.1f} million people", S_SIZE, color=B.MUTED, ha="center", alpha=min(1, kj))
        px_ = 100 if j == 0 else W - 100
        photo(ax, "valletta" if j == 0 else "berlin", px_, 660, 140, kj * 0.999,
              anchor=(x + (-1 if j == 0 else 1) * 118, 660))
        month_clock(ax, x, 1180, 150, kc, B.HIGHLIGHT, alpha=min(1, kj))
        text(ax, x, 1180, "6", T_SIZE * 1.2, "bold", ha="center", alpha=min(1, kj))
        text(ax, x, 1385, "months", S_SIZE, "bold", ha="center", alpha=min(1, kj))
    ke = back((t - t_de - 0.4) / 0.45) if t > t_de + 0.4 else 0
    if ke > 0:                                           # an equals sign drawn between the clocks
        for dy in (-22, 22):
            ax.add_patch(Rectangle((W / 2 - 45 * ke, 1180 + dy - 8), 90 * ke, 16, facecolor=B.ACCENT,
                                   edgecolor="none", zorder=8))

# ---- scene 5: Belgium 13 keys, Ireland 8 ----------------------------------------------------------
def key_row(ax, t, code, n, y, t_in, now_last=False):
    flag(ax, code, M + 80, y, 150, alpha=ramp(t, t_in - 0.6, 0.4))
    x0, dx, dy = M + 210, 102, 125
    for i in range(n):
        ts = t_in + 0.075 * i
        if t < ts:
            continue
        k = back((t - ts) / 0.4)
        col, row = i % 7, i // 7
        kx, ky = x0 + col * dx + 30, y - 40 + row * dy
        glow = now_last and i == n - 1
        key(ax, kx, ky - 30 * (1 - min(k, 1)), 96 * min(k, 1.2), rot=-90, alpha=min(1, (t - ts) / 0.15),
            color=B.HIGHLIGHT if glow else B.ACCENT)
        if glow:
            u = (t - ts) % 1.0
            ax.add_patch(Circle((kx, ky), 30 + 40 * u, facecolor="none", edgecolor=B.HIGHLIGHT, lw=3,
                                alpha=0.7 * (1 - u), zorder=11))
    nn = int(min(n, max(0, (t - t_in) / 0.075 + 1)))
    if nn > 0:
        text(ax, W - M, y + (125 if n > 7 else 0) + 85, f"{nn}×", T_SIZE, "bold", B.HIGHLIGHT, ha="right")

def sc_count(ax, t, t0):
    title(ax, ["Belgium: 13 times.", "Ireland: 8 so far"], t, [t0 + 0.1, at("Ireland") - 0.1], hl=("13", "8"))
    key_row(ax, t, "BE", TIMES["BE"], 640, at("13"))
    key_row(ax, t, "IE", TIMES["IE"], 1100, at("eighth"), now_last=True)
    kn = ramp(t, at("now.") - 0.1, 0.4)
    text(ax, M + 210, 1380, "the 8th is happening right now", S_SIZE, color=B.MUTED, alpha=kn)

# ---- scene 6: Lithuania, 2nd turn: 350 events, 30,000 delegates, the budget ------------------------
GEO = json.load(open(os.path.join(HERE, "europe.geojson"), encoding="utf-8"))
def country_rings(a3):
    out = []
    for f_ in GEO["features"]:
        if f_["properties"]["A3"] == a3:
            g = f_["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            out += [np.array(pl[0]) for pl in polys]
    return out
LTU = country_rings("LTU")
_lon0, _lat0 = 23.9, 55.2
def ltu_xy(lonlat, cx, cy, sc):
    lon, lat = lonlat[:, 0], lonlat[:, 1]
    return np.column_stack([cx + (lon - _lon0) * np.cos(np.radians(_lat0)) * sc, cy - (lat - _lat0) * sc])
CITIES = [("Vilnius", 25.28, 54.69, 0.55), ("Kaunas", 23.90, 54.90, 0.25), ("Klaipėda", 21.14, 55.71, 0.20)]

def sc_lithuania(ax, t, t0):
    title(ax, ["Lithuania's", "2nd turn ever"], t, [t0 + 0.05, at("second") - 0.1], hl=("2nd",))
    cx, cy, sc = W / 2 + 20, 860, 185
    # 3D slab map of Lithuania, sliding up in
    km = back((t - t0) / 0.6) if t - t0 < 0.6 else 1.0
    lift = 80 * (1 - min(km, 1))
    for r in LTU:
        xy = ltu_xy(r, cx, cy + lift, sc * (0.9 + 0.1 * min(km, 1)))
        ax.add_patch(Polygon(xy + [10, 24], closed=True, facecolor=B.TEXT, alpha=0.07, edgecolor="none", zorder=3))
        ax.add_patch(Polygon(xy + [0, 12], closed=True, facecolor=mix(COL_LT, B.TEXT, 0.35), edgecolor="none",
                             zorder=4))
        ax.add_patch(Polygon(xy, closed=True, facecolor=COL_LT, edgecolor="#FFFFFF", lw=1.5, zorder=5))
    # 350 events rain onto the map (mostly Vilnius, Kaunas, Klaipeda)
    t_ev = at("350")
    rng = np.random.default_rng(21)
    n_ev = 0
    for i in range(LT_EVENTS):
        c = rng.choice(len(CITIES), p=[c_[3] / 1.0 for c_ in CITIES])
        name, lon, lat, w_ = CITIES[c]
        lon_ = lon + (abs(rng.normal(0, 0.18)) if c == 2 else rng.normal(0, 0.35 if c == 0 else 0.25))   # Klaipeda: inland only
        lat_ = lat + rng.normal(0, 0.18)
        x, y = ltu_xy(np.array([[lon_, lat_]]), cx, cy, sc)[0]
        ts = t_ev + 0.8 * i / LT_EVENTS
        if t < ts:
            continue
        n_ev += 1
        k = bounce((t - ts) / 0.4)
        ax.add_patch(Circle((x, y - 120 * (1 - k)), 8, facecolor=B.ACCENT, edgecolor=B.TEXT, lw=0.6, zorder=7,
                            alpha=min(1, (t - ts) / 0.1)))
    for name, lon, lat, w_ in CITIES:
        x, y = ltu_xy(np.array([[lon, lat]]), cx, cy, sc)[0]
        kk = ramp(t, t_ev + 0.6, 0.4)
        if kk > 0.01:
            import matplotlib.patheffects as pe
            ax.text(x, y + 42, name, fontsize=B.pt(S_SIZE * 0.8), fontweight="bold", color=B.TEXT, ha="center",
                    va="center", alpha=kk, zorder=9, path_effects=[pe.withStroke(linewidth=6, foreground="#FFFFFF")])
    # photos of the three host cities, each on a leader line to its place on the map
    for j, (name, lon, lat, w_) in enumerate(CITIES):
        vx_, vy_ = ltu_xy(np.array([[lon, lat]]), cx, cy, sc)[0]
        pos = [(930, 700, "vilnius_cathedral"), (505, 1215, "kaunas"), (150, 640, "klaipeda")][j]
        tj = t_ev + 0.7 + 0.25 * j
        if t > tj:
            photo(ax, pos[2], pos[0], pos[1], 170, back((t - tj) / 0.45), anchor=(vx_, vy_), z=10)
    # counters
    ke = ramp(t, t_ev - 0.1, 0.3)
    odometer(ax, M + 150, 1215, LT_EVENTS * ease((t - t_ev) / 0.8), size=T_SIZE, dec=0, prefix="", slots=3,
             color=B.HIGHLIGHT, alpha=ke)
    text(ax, M + 150, 1285, "events", S_SIZE, "bold", ha="center", alpha=ke)
    t_d = at("30,000")
    kd = ramp(t, t_d - 0.1, 0.3)
    odometer(ax, W - M - 220, 1215, LT_DELEGATES * ease((t - t_d) / 0.9), size=T_SIZE, dec=0, prefix="", slots=5,
             comma=True, color=B.HIGHLIGHT, alpha=kd)
    text(ax, W - M - 220, 1285, "delegates", S_SIZE, "bold", ha="center", alpha=kd)
    # delegates fly in from every side of the frame
    if kd > 0:
        rng2 = np.random.default_rng(8)
        vx, vy = ltu_xy(np.array([[25.28, 54.69]]), cx, cy, sc)[0]
        for j in range(60):
            ang = rng2.uniform(0, 2 * np.pi)
            ts = t_d + rng2.uniform(0, 1.2)
            u = (t - ts) / 0.9
            if not 0 < u < 1:
                continue
            sx, sy = vx + 900 * np.cos(ang), vy + 900 * np.sin(ang)
            e = ease(u)
            ax.add_patch(Circle((sx + (vx - sx) * e, sy + (vy - sy) * e), 7, facecolor=B.HIGHLIGHT,
                                edgecolor="none", alpha=0.8 * (1 - e * 0.6), zorder=8))
    # the next seven-year budget: 2028 ... 2034
    t_b = at("seven-year")
    kb = ease((t - t_b) / 0.7)
    if kb > 0:
        y0, segw = 1500, (W - 2 * M) / 7
        for i in range(7):
            ki = ease((t - t_b - 0.07 * i) / 0.3)
            if ki <= 0:
                continue
            ax.add_patch(Rectangle((M + i * segw + 3, y0 - 26 * ki), segw - 6, 52 * ki, facecolor=B.HIGHLIGHT,
                                   edgecolor="none", alpha=0.25 + 0.75 * ki, zorder=7))
            text(ax, M + i * segw + segw / 2, y0, str(2028 + i), S_SIZE * 0.7, "bold", "#FFFFFF", ha="center",
                 alpha=ki, z=8)
        text(ax, M, y0 - 64, "next EU budget", S_SIZE, "bold", alpha=kb)

COL_LT = "#2E8B57"

# ---- scene 7: the key holder must stay neutral --------------------------------------------------
def sc_neutral(ax, t, t0):
    title(ax, ["The chair", "can't take sides"], t, [t0 + 0.1, t0 + 0.3], hl=("can't",))
    cx, cy = W / 2, 980
    t_own = at("own")
    # a balance: the key is the pivot, the beam wobbles but always comes back level
    wob = 14 * np.exp(-max(0, t - t0 - 0.3) * 1.6) * np.sin((t - t0) * 7)
    if t > t_own:
        wob += 10 * np.exp(-(t - t_own) * 2.2) * np.sin((t - t_own) * 9)
    ang = np.radians(wob)
    L = 360
    dx, dy = L * np.cos(ang), L * np.sin(ang)
    ax.plot([cx - dx, cx + dx], [cy - dy, cy + dy], color=B.TEXT, lw=8, solid_capstyle="butt", zorder=6)
    ax.add_patch(Polygon([(cx, cy), (cx - 60, cy + 300), (cx + 60, cy + 300)], closed=True, facecolor=B.LINE,
                         edgecolor="none", zorder=5))
    ax.add_patch(Rectangle((cx - 180, cy + 300), 360, 18, facecolor=B.TEXT, edgecolor="none", zorder=6))
    key(ax, cx, cy - 70, 150, rot=-90)
    flag(ax, "LT", cx, cy - 190, 110, rot=wob * 0.3)
    for sgn, lab in ((-1, "yes"), (1, "no")):
        px, py = cx + sgn * dx, cy + sgn * dy
        ax.plot([px - 70, px, px + 70], [py + 130, py, py + 130], color=B.TEXT, lw=2.5, zorder=6)
        ax.add_patch(Rectangle((px - 110, py + 130), 220, 22, facecolor=B.TEXT, edgecolor="none", zorder=6))
        text(ax, px, py + 100, lab, S_SIZE, "bold", B.MUTED, ha="center")
    kn = ramp(t, at("neutral,") - 0.1, 0.4)
    text(ax, cx, cy + 400, "stays neutral", T_SIZE * 0.8, "bold", B.HIGHLIGHT, ha="center", alpha=kn)
    ko = ramp(t, t_own - 0.1, 0.4)
    text(ax, cx, cy + 470, "even on its own interests", S_SIZE, color=B.MUTED, ha="center", alpha=ko)

# ---- scene 8: Brexit - the UK card falls out, Estonia slides into 2017 ---------------------------
def card(ax, code, x, y, w, label, alpha=1.0, rot=0.0, z=9, label2=None, k2=0.0):
    flag(ax, code, x, y, w, alpha=alpha, rot=rot, z=z)
    if label:
        text(ax, x, y + w * 0.375 + 46, label, S_SIZE, "bold", ha="center", alpha=alpha * (1 - k2), z=z)
    if label2 and k2 > 0:
        text(ax, x, y + w * 0.375 + 46, label2, S_SIZE, "bold", B.HIGHLIGHT, ha="center", alpha=alpha * k2, z=z)

def sc_brexit(ax, t, t0):
    title(ax, ["Brexit jumped", "the queue"], t, [t0 + 0.1, t0 + 0.3], hl=("Brexit",))
    xa, xb, y, w = 300, 790, 960, 360
    t_uk, t_vote, t_back, t_ee, t_early = at("UK.") + 0.0, at("Brexit"), at("handed"), at("Estonia"), at("early.")
    # slot labels on a timeline
    ax.plot([M, W - M], [y + 230, y + 230], color=B.LINE, lw=3, zorder=4)
    for x, lab in ((xa, "Jul-Dec 2017"), (xb, "Jan-Jun 2018")):
        ax.plot([x, x], [y + 220, y + 240], color=B.TEXT, lw=3, zorder=5)
        text(ax, x, y + 285, lab, S_SIZE, color=B.MUTED, ha="center", alpha=ramp(t, t0 + 0.2))
    # UK card: gets the key, shakes at the vote, falls out of the line
    ku = back((t - t0 - 0.1) / 0.5) if t > t0 + 0.1 else 0
    shake = 7 * np.sin((t - t_vote) * 45) * np.exp(-max(0, t - t_vote) * 2.5) if t > t_vote else 0
    fall = ease((t - t_back - 0.35) / 1.1)
    if ku > 0 and fall < 1:
        card(ax, "GB", xa + shake + 120 * fall, y + 330 * fall ** 1.6, w * min(ku, 1), "United Kingdom",
             alpha=max(0.0, 1 - 1.5 * fall), rot=35 * fall + shake * 0.3)
    # Estonia: waits in 2018, then slides into the 2017 slot
    ke = back((t - t0 - 0.35) / 0.5) if t > t0 + 0.35 else 0
    sl = ease((t - t_ee) / 0.8)
    if ke > 0:
        xe = xb + (xa - xb) * sl
        for gh in (1, 2, 3):                                 # motion trail while it slides
            if 0.05 < sl < 0.95:
                flag(ax, "EE", xe + gh * 55, y, w * 0.95, alpha=0.18 / gh, outline=False, z=8)
        card(ax, "EE", xe, y - 25 * np.sin(np.pi * sl), w * min(ke, 1), "Estonia", rot=-4 * np.sin(np.pi * sl))
    # the key: on the UK card, handed back up, then caught by Estonia
    if t > t_uk - 0.3:
        kk = ease((t - t_uk + 0.3) / 0.4)
        up = ease((t - t_back) / 0.6)
        land = ease((t - t_early + 0.2) / 0.6)
        kx = xa + shake + (xa - xa) * up
        ky = y - 260 - 140 * up + 140 * land
        key(ax, kx, ky, 140, rot=-20 + 200 * up + 160 * land, alpha=kk)
        sparkle(ax, xa, y - 260, t, t_early + 0.35)
    # photos follow their cards: London drops out with the UK, Tallinn slides into 2017 with Estonia
    if ku > 0:
        photo(ax, "london", xa + 60 * fall, 1395 + 110 * fall ** 1.6, 180, min(ku, 1), alpha=max(0.0, 1 - 1.6 * fall))
    if ke > 0:
        photo(ax, "tallinn", xb + (xa - xb) * sl, 1395, 180, min(ke, 1))

# ---- scene 9: the queue until 2030, then nobody knows --------------------------------------------
QUEUE = [("LT", "H1 2027"), ("EL", "H2 2027"), ("IT", "H1 2028"), ("LV", "H2 2028"), ("LU", "H1 2029"),
         ("NL", "H2 2029"), ("SK", "H1 2030"), ("MT", "H2 2030")]
assert [c for c, _ in QUEUE] == ROUND[ROUND.index("LT"):]

def sc_order(ax, t, t0):
    title(ax, ["Fixed until 2030.", "Then: open"], t, [t0 + 0.1, at("next", 2) - 0.1], hl=("2030.", "open"))
    gap, w, y = 330, 270, 800
    t_mt = at("Malta", 2)
    u = ease((t - t0 - 0.1) / (t_mt + 0.3 - t0 - 0.1))
    off = W / 2 - (len(QUEUE) - 1) * gap * u                 # conveyor slides until Malta is in the middle
    for i, (c, lab) in enumerate(QUEUE):
        x = off + i * gap
        if x < -200 or x > W + 200:
            continue
        mid = max(0.0, 1 - abs(x - W / 2) / gap)
        bob = 8 * np.sin(2 * np.pi * (t * 0.8 + i * 0.13))
        flag(ax, c, x, y + bob - 30 * mid, w * (0.8 + 0.35 * mid), alpha=0.45 + 0.55 * mid, rot=(x - W / 2) * -0.012)
        text(ax, x, y + 175, lab.replace("H1", "Jan-Jun").replace("H2", "Jul-Dec"), S_SIZE * (0.8 + 0.2 * mid),
             "bold" if mid > 0.5 else "normal", B.TEXT if mid > 0.5 else B.MUTED, ha="center", alpha=0.5 + 0.5 * mid)
        ph_ = {"SK": "bratislava", "MT": "valletta"}.get(c)
        if ph_ and mid > 0.3:
            photo(ax, ph_, x, 1070, 120, ease((mid - 0.3) / 0.7))
    # after Malta: an open slot with a question mark
    xq = off + len(QUEUE) * gap
    if xq < W + 200:
        kq = ramp(t, t_mt + 0.6, 0.4)
        hq = w * 0.75
        ax.add_patch(Rectangle((xq - w / 2, y - hq / 2), w, hq, facecolor="none", edgecolor=B.MUTED, lw=3,
                               alpha=kq, zorder=8))
        text(ax, xq, y, "?", T_SIZE * 1.3, "bold", B.MUTED, ha="center", alpha=kq)
        text(ax, xq, y + 175, "2031+", S_SIZE, color=B.MUTED, ha="center", alpha=kq)
    # deadline for the next order
    t_ag = at("agreed")
    kd = ramp(t, t_ag - 0.2, 0.4)
    yr = 2027 + 2 * ease((t - t_ag) / 0.8)
    text(ax, W / 2, 1180, "next order due by the end of", S_SIZE, color=B.MUTED, ha="center", alpha=kd)
    odometer(ax, W / 2, 1300, yr, size=T_SIZE * 1.6, dec=0, prefix="", slots=4, color=B.HIGHLIGHT, alpha=kd)

# ---- scene 10: 13.5 years on a departures board, then the question --------------------------------
def flap(ax, x, y, ch, prev, k, w=124, h=176, z=10):
    """one split-flap tile switching from prev to ch (k: 0..1)."""
    ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, facecolor=B.TEXT, edgecolor="none", zorder=z))
    ax.plot([x - w / 2, x + w / 2], [y, y], color=B.GROUND, lw=2, zorder=z + 2)
    show = ch if k >= 0.5 else prev
    sq = abs(1 - 2 * k)                                     # the flap squashes to a line at k = 0.5
    tt = ax.text(x, y, show, fontsize=B.pt(h * 0.72), fontweight="bold", color="#FFFFFF", ha="center", va="center",
                 zorder=z + 1)
    tt.set_transform(Affine2D().scale(1, max(sq, 0.02)).translate(0, y * (1 - max(sq, 0.02))) + ax.transData)

def sc_ask(ax, t, t0):
    title(ax, ["Your turn comes", "every 13.5 years"], t, [t0 + 0.1, at("13.5") - 0.1], hl=("13.5",))
    target = "13.5"
    rng = np.random.default_rng(4)
    xs = W / 2 - 1.5 * 140
    t_13 = at("13.5")
    for i, ch in enumerate(target):
        x = xs + i * 140
        # tiles shuffle through random characters before landing
        steps = 6 + 2 * i
        u = (t - (t_13 - 0.6)) / 0.09
        if u < 0:
            flap(ax, x, 700, " ", " ", 1)
            continue
        n = int(u)
        k = u - n
        seq = [str(rng.integers(0, 10)) for _ in range(steps)] + [ch]
        if n >= len(seq) - 1:
            flap(ax, x, 700, ch, ch, 1)
        else:
            flap(ax, x, 700, seq[n + 1], seq[n], k)
    text(ax, W / 2, 850, "years between turns", S_SIZE, "bold", ha="center", alpha=ramp(t, t_13 + 0.3))
    # the question
    t_q = at("When")
    kq = ramp(t, t_q - 0.1, 0.4)
    lines = ["When was your country", "last in charge?"]
    for j, ln in enumerate(lines):
        kj = ease((t - t_q - 0.12 * j) / 0.35)
        text(ax, W / 2, 1010 + j * 82 + 30 * (1 - kj), ln, T_SIZE * 0.82, "bold", B.HIGHLIGHT if j else B.TEXT,
             ha="center", alpha=kj)
    # comment bubbles with flags float up from the bottom
    t_c = at("comments.") - 0.4
    if t > t_c:
        rng2 = np.random.default_rng(12)
        for j in range(14):
            ts = t_c + rng2.uniform(0, 1.6)
            u = (t - ts) / 1.8
            if not 0 < u < 1:
                continue
            c = ROUND[rng2.integers(0, 27)]
            bx = rng2.uniform(M + 60, W - M - 60)
            by = 1470 - 400 * ease(u)                          # stays above the live caption
            al = min(1, u * 5) * (1 - max(0, u - 0.7) / 0.3)
            ax.add_patch(Rectangle((bx - 62, by - 42), 124, 84, facecolor="#FFFFFF", edgecolor=B.LINE, lw=2,
                                   alpha=al, zorder=11))
            ax.add_patch(Polygon([(bx - 30, by + 42), (bx - 10, by + 42), (bx - 34, by + 62)], closed=True,
                                 facecolor="#FFFFFF", edgecolor=B.LINE, lw=2, alpha=al, zorder=11))
            flag(ax, c, bx, by, 80, alpha=al, z=12)

def _todo(name):
    def f(ax, t, t0):
        title(ax, [name], t, [t0 + 0.1])
    return f

SC = [("hook", 0.0), ("council", at("That's")), ("rotate", at("The")), ("equal", at("Malta")),
      ("count", at("Belgium", 2)), ("lithuania", at("Lithuania", 3)),
      ("neutral", at("Whoever")), ("brexit", at("In")), ("order", at("The", 2)), ("ask", at("Each")),
      ("loop", at("Until"))]
PARTS = {1: (0.0, at("The")), 2: (at("The"), at("Lithuania", 3)), 3: (at("Lithuania", 3), at("In")),
         4: (at("In"), END)}

def scene_at(t):
    name, t0 = SC[0]
    for n, s in SC:
        if t >= s:
            name, t0 = n, s
    nxt = next((s for n, s in SC if s > t), END)
    return name, t0, nxt

def sc_loop(ax, t, t0):
    """the last scene fades out, then the hook's first frame fades in, so the end matches frame 0."""
    k = (t - t0) / (END - t0 - 1 / 30)
    ko, kh = 1 - ease(k * 2), ease(k * 2 - 1)
    prev = [n_ for n_, s_ in SC if s_ < t0][-1]
    if ko > 0:
        sub = ax.figure.add_axes([0, 0, 1, 1], label="fade"); sub.axis("off"); set_view(sub, t)
        SCENES[prev](sub, t, dict(SC)[prev])
        kc = back((t - at("mark")) / 0.4) if t > at("mark") else 0
        if kc > 0:                                         # a calendar page drops in: 1 January
            cx, cy, cw, ch = W / 2, 1180, 300 * min(kc, 1.1), 320 * min(kc, 1.1)
            sub.add_patch(Rectangle((cx - cw / 2, cy - ch / 2), cw, ch, facecolor="#FFFFFF", edgecolor=B.TEXT,
                                    lw=3, zorder=14))
            sub.add_patch(Rectangle((cx - cw / 2, cy - ch / 2), cw, ch * 0.28, facecolor=B.HIGHLIGHT,
                                    edgecolor="none", zorder=15))
            text(sub, cx, cy - ch / 2 + ch * 0.14, "JAN", S_SIZE * min(kc, 1), "bold", "#FFFFFF", ha="center", z=16)
            text(sub, cx, cy + ch * 0.12, "1", T_SIZE * 1.8 * min(kc, 1), "bold", ha="center", z=16)
            flag(sub, "LT", cx + cw / 2 - 10, cy - ch / 2 + 10, 90 * min(kc, 1), z=17, rot=12)
        fade_axes(sub, ko)
    if kh > 0:
        hook = ax.figure.add_axes([0, 0, 1, 1], label="hook"); hook.axis("off"); set_view(hook, t)
        sc_hook(hook, 0.0, 0.0)
        fade_axes(hook, kh)

SCENES = dict(hook=sc_hook, council=sc_council, rotate=sc_rotate, equal=sc_equal, count=sc_count, lithuania=sc_lithuania,
              neutral=sc_neutral, brexit=sc_brexit, order=sc_order, ask=sc_ask,
              loop=sc_loop)

# ---- frame --------------------------------------------------------------------------------------
def corner_marks(ax, side=36, top=SAFE + 36, arm=28, yellow_arm=140):
    """brand frame (as B.frame), but the top marks sit below the video's top safe zone."""
    ax.plot([side, side, side + yellow_arm], [top + arm, top, top], color=B.ACCENT, lw=3,
            solid_capstyle="round", solid_joinstyle="round", zorder=5)
    for cx, cy, dx, dy in [(W - side, top, -1, 1), (side, H - side, 1, -1), (W - side, H - side, -1, -1)]:
        ax.plot([cx + dx * arm, cx, cx], [cy, cy, cy + dy * arm], color=B.LINE, lw=2,
                solid_capstyle="round", solid_joinstyle="round", zorder=5)

_BG = None
def background():
    """grain + logo, rendered once."""
    global _BG
    if _BG is None:
        fig = plt.figure(figsize=(W / B.DPI, H / B.DPI), dpi=B.DPI)
        fig.patch.set_facecolor(B.GROUND)
        ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, W); ax.set_ylim(H, 0)
        ax.imshow(B._grain(W, H, B.GRAIN), extent=[0, W, H, 0], zorder=0, interpolation="nearest")
        ax.set_xlim(0, W); ax.set_ylim(H, 0)
        corner_marks(ax)
        lh = 54
        lw = B.lockup_width(ax, lh)
        B.draw_lockup(ax, W - M - lw, SAFE + 26, lh, B.LOGO_TEXT, B.LOGO_BARS, B.LOGO_STARS)
        fig.canvas.draw()
        _BG = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
        plt.close(fig)
    return _BG

_CW = {}
def ax_cap(fig):
    c = fig.add_axes([0, 0, 1, 1], label="cap"); c.axis("off"); c.set_xlim(0, W); c.set_ylim(H, 0)
    return c

def live_caption(ax, t):
    """the current line, word by word: each word slides up as it is spoken, the spoken word in blue."""
    cur = next(((s_, e_, c) for s_, e_, c in CAP_WORDS if s_ <= t < e_), None)
    if not cur:
        return
    words = cur[2]
    key = tuple(w for _, _, w in words)
    if key not in _CW:
        sp = B._text_w(ax, " ", CAP_SIZE, "bold")
        ws = [B._text_w(ax, w, CAP_SIZE, "bold") for _, _, w in words]
        _CW[key] = (ws, sp)
    ws, sp = _CW[key]
    x = W / 2 - (sum(ws) + sp * (len(ws) - 1)) / 2
    for (s_, e_, w), wd in zip(words, ws):
        k = ease((t - s_ + 0.08) / 0.18)
        if k > 0:
            col = B.HIGHLIGHT if s_ - 0.02 <= t < e_ + 0.05 else B.TEXT
            text(ax, x, CAP_Y + 22 * (1 - k), w, CAP_SIZE, "bold", col, alpha=k, z=20)
        x += wd + sp

def caption_at(t):
    for s, e, txt in CAPS:
        if s <= t < e:
            return txt
    return None

XFADE = 0.4
SAME = {("setup", "seats"), ("seats", "last")}           # same picture, only the title changes

def zoom(t):
    """slow, continuous camera breath (6 cycles over the video; 1.0 at the first and the last frame)."""
    return 1 - 0.0125 * (1 - np.cos(2 * np.pi * 6 * t / END))

def set_view(ax_, t, lift=0.0):
    z = zoom(t)
    ax_.set_xlim(W / 2 - W / 2 * z, W / 2 + W / 2 * z)
    ax_.set_ylim(H / 2 + H / 2 * z + lift, H / 2 - H / 2 * z + lift)

def fade_axes(ax_, k):
    for ch in ax_.patches + ax_.texts + ax_.lines:
        ch.set_alpha((ch.get_alpha() if ch.get_alpha() is not None else 1.0) * k)
    for ch in ax_.images:                                   # flags and photos fade with the scene too
        ch.set_alpha((ch.get_alpha() if ch.get_alpha() is not None else 1.0) * k)

def render(t):
    fig = plt.figure(figsize=(W / B.DPI, H / B.DPI), dpi=B.DPI)
    bg = fig.add_axes([0, 0, 1, 1]); bg.axis("off")
    bg.imshow(background(), extent=[0, W, H, 0], interpolation="nearest")
    bg.set_xlim(0, W); bg.set_ylim(H, 0)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, W); ax.set_ylim(H, 0)
    name, t0, t1 = scene_at(t)
    set_view(ax, t)
    SCENES[name](ax, t, t0)
    k = ease((t - t0) / XFADE)
    prev = [n_ for n_, s_ in SC if s_ < t0]
    k_in = ease(((t - t0) / XFADE) * 2 - 1)               # the new scene only appears once the old one is gone:
    k_out = 1 - ease(((t - t0) / XFADE) * 2)              # no ghost titles on top of each other
    if k < 1 and prev and name != "loop":
        pn = prev[-1]; pt0 = dict(SC)[pn]
        px = fig.add_axes([0, 0, 1, 1], label="prev"); px.axis("off")
        same = (pn, name) in SAME
        set_view(px, t, lift=40 * k)                     # the old scene drifts up while it fades
        SCENES[pn](px, t, pt0)
        if same:                                          # keep only the old title, content is identical
            for art in list(px.texts) + list(px.patches) + list(px.lines):
                if art.get_gid() != "title":
                    art.remove()
        fade_axes(px, k_out)
        if not same:                                      # the new scene rises in from slightly below
            set_view(ax, t, lift=-40 * (1 - k))
            fade_axes(ax, k_in)
    cap_ax = ax_cap(fig)
    live_caption(cap_ax, t)
    if PHOTO_ON[0]:                                           # credit only while a photo is on screen
        text(cap_ax, M, 1790, "Photos: Wikimedia Commons", 26, color=B.MUTED, z=20)
    PHOTO_ON[0] = False
    fig.canvas.draw()
    img = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()
    plt.close(fig)
    return img

def save_png(img, path):
    from PIL import Image
    Image.fromarray(img).save(path)

def encode(t_a, t_b, path):
    n = int(round((t_b - t_a) * a.fps))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(a.fps), "-i", "-", "-ss", f"{t_a:.3f}", "-t", f"{t_b - t_a:.3f}",
           *(["-i", os.path.join(HERE, "mix.wav" if os.path.isfile(os.path.join(HERE, "mix.wav")) else "vo.mp3")]
             if os.path.isfile(os.path.join(HERE, "vo.mp3"))
             else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        pr.stdin.write(render(t_a + i / a.fps).tobytes())
        if i % 60 == 0:
            print(f"  {path}: {i}/{n}", flush=True)
    pr.stdin.close(); pr.wait()
    print("saved", path)



SAME = set()

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "stills"), exist_ok=True)
    if a.t is not None:
        save_png(render(a.t), os.path.join(HERE, "stills", f"t{a.t:.1f}.png"))
    elif a.part:
        os.makedirs(os.path.join(HERE, "parts"), exist_ok=True)
        encode(*PARTS[a.part], os.path.join(HERE, "parts", f"part{a.part}.mp4"))
    else:
        encode(0.0, END, a.out + ".mp4")
