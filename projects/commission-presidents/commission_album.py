"""
EU Meets Data - "Collect them all": every President of the European Commission as a sticker
in an album page. Each sticker: photo, number, flag, name, years and a 10-square tenure bar
(1 square = 1 year in office, part-filled square = part of a year; hatched = rest of the current term).

    py commission_album.py                  # ig_post (4x4 page) -> commission_album_ig_post.png
    py commission_album.py --fmt x_post     # x_post  (8x2 page) -> commission_album_x_post.png
    py commission_album.py --today 2027-03-01

Data: commission_presidents.csv. Photos: photos/<slug>.jpg|png (slug = first CSV column, e.g.
photos/delors.jpg) - cropped to the photo window (centre, upper part). Missing photos get initials.
"""
import os, sys, csv, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
try:
    import brand as B
except ImportError:
    d = HERE
    while d != os.path.dirname(d):
        hit = next((c for c in (d, os.path.join(d, "brands", "eumd")) if os.path.isfile(os.path.join(c, "brand.py"))), None)
        if hit:
            sys.path.insert(0, hit); break
        d = os.path.dirname(d)
    import brand as B
import numpy as np
import matplotlib.image as mpimg
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle, Polygon
from matplotlib.transforms import Affine2D

p = B.parser(data="commission_presidents.csv", fmt="ig_post", highlight="none")
p.add_argument("--today", default=dt.date.today().isoformat(), help="date for the current president")
p.add_argument("--term-end", default="2029-11-30", help="end of the current term (hatched squares)")
p.add_argument("--tilt", type=float, default=1.3, help="max sticker rotation in degrees (0 = straight)")
p.set_defaults(theme="blue")
a = B.parse(p)
TODAY, TERM_END = dt.date.fromisoformat(a.today), dt.date.fromisoformat(a.term_end)

rows = list(csv.DictReader(open(a.data, encoding="utf-8")))
k = 0
for r in rows:
    r["s"] = dt.date.fromisoformat(r["start"])
    r["now"] = not r["end"]
    r["e"] = TODAY if r["now"] else dt.date.fromisoformat(r["end"])
    r["acting"] = r["acting"] == "1"
    r["yrs"] = round((r["e"] - r["s"]).days / 365.25, 1)
    r["sched"] = round((TERM_END - r["s"]).days / 365.25, 1) if r["now"] else r["yrs"]
    days = (r["e"] - r["s"]).days
    r["tenure"] = f"{int(days / 30.44)} months" if days < 365 else \
        (f"{r['yrs']:.0f} yrs" if abs(r["yrs"] - round(r["yrs"])) < 0.05 else f"{r['yrs']:.1f} yrs")
    ys, ye = r["s"].year, r["e"].year
    r["years"] = f"{ys}\u2013now" if r["now"] else (str(ys) if ys == ye else f"{ys}\u2013{ye}")
    if not r["acting"]:
        k += 1
    r["no"] = "A" if r["acting"] else f"{k:02d}"
    r["name"] = f"{r['first']} {r['last']}"
# ---- checks ----
assert len(rows) == 14 and k == 13 and sum(r["now"] for r in rows) == 1
assert all(0 <= (rows[i]["s"] - rows[i - 1]["e"]).days <= 2 for i in range(1, len(rows)))
full = [r for r in rows if not r["acting"] and not r["now"]]
assert max(full, key=lambda r: r["yrs"])["slug"] == "delors" and min(full, key=lambda r: r["yrs"])["slug"] == "mansholt"
assert max(r["sched"] for r in rows) <= 10.05                       # the 10-square bar is enough
from collections import Counter
cnt = Counter(r["code"] for r in rows if not r["acting"])
NOTES = {"hallstein": "The first", "mansholt": "Shortest term", "delors": "Longest term",
         "marin": "Acting president", "vonderleyen": "First woman"}

# ---- assets ----
FLAG_DIRS = [os.path.join(HERE, "flags"), os.path.join(os.path.dirname(os.path.abspath(B.__file__)), "flags")]
def _find(dirs, names, exts):
    for d in dirs:
        for n in names:
            for e in exts:
                f = os.path.join(d, n + e)
                if os.path.isfile(f):
                    return f
def flag_file(code):
    return _find(FLAG_DIRS, [code, code.lower(), {"UK": "GB"}.get(code, code), {"UK": "gb"}.get(code, code.lower())], [".png"])
# where the face is in each photo: (x centre, y centre, zoom) - zoom 1 = as wide as possible
FOCUS = {"hallstein": (0.53, 0.27, 0.62), "mansholt": (0.55, 0.30, 0.78), "barroso": (0.50, 0.36, 0.95),
         "delors": (0.47, 0.42, 0.9), "jenkins": (0.50, 0.40, 0.9), "juncker": (0.50, 0.42, 0.95),
         "malfatti": (0.47, 0.45, 0.85), "marin": (0.48, 0.40, 0.9), "ortoli": (0.50, 0.40, 0.9),
         "prodi": (0.50, 0.42, 0.95), "rey": (0.47, 0.38, 0.9), "santer": (0.50, 0.33, 0.95),
         "thorn": (0.50, 0.37, 0.9), "vonderleyen": (0.50, 0.40, 0.9)}

def photo(slug, aspect):
    """Crop the photo to the window's aspect ratio around the face (FOCUS)."""
    f = None
    pdir = os.path.join(HERE, "photos")
    if os.path.isdir(pdir):
        norm = lambda t: "".join(ch for ch in t.lower() if ch.isalnum())
        for fn in sorted(os.listdir(pdir)):
            stem, ext = os.path.splitext(fn)
            if ext.lower() in (".png", ".jpg", ".jpeg", ".webp") and norm(stem) == norm(slug):
                f = os.path.join(pdir, fn); break
    if not f:
        print(f"    (no photo for {slug} in {pdir})")
        return None
    from PIL import Image
    im = Image.open(f).convert("RGB")
    fx, fy, z = FOCUS.get(slug, (0.5, 0.4, 1.0))
    W_, H_ = im.size
    if W_ / H_ > aspect:
        bh = H_ * z; bw = bh * aspect
    else:
        bw = W_ * z; bh = bw / aspect
    x0 = min(max(fx * W_ - bw / 2, 0), W_ - bw); y0 = min(max(fy * H_ - bh / 2, 0), H_ - bh)
    im = im.crop((int(x0), int(y0), int(x0 + bw), int(y0 + bh)))
    if im.width > 700:
        im = im.resize((700, int(700 * im.height / im.width)), Image.LANCZOS)
    from PIL import ImageOps, ImageEnhance
    g = ImageOps.autocontrast(im.convert("L"), cutoff=1)            # same black-and-white print for everyone
    g = ImageEnhance.Contrast(g).enhance(1.08)
    return np.asarray(g.convert("RGB"))


# ---- album page ---------------------------------------------------------------------------
PAPER = "#FBFAF7"                                   # sticker paper: warm white, not pure screen white
INK = B.NAVY

def slot(ax, x, y, w, h, no=None):
    """The printed spot on the album page: a slightly darker panel with the number."""
    ax.add_patch(Rectangle((x, y), w, h, facecolor=B.NAVY, alpha=0.20, edgecolor="none", zorder=1))
    ax.add_patch(Rectangle((x, y), w, h, facecolor="none", edgecolor=B.WHITE, alpha=0.25, lw=1, zorder=1.1))
    if no:
        ax.text(x + w / 2, y + h / 2, no, ha="center", va="center", fontsize=B.pt(min(w, h) * 0.34),
                fontweight="light", color=B.WHITE, alpha=0.35, zorder=1.2)

def sticker(ax, r, x, y, w, h, ang, dx, dy):
    """Photo print with a white border and a deeper bottom edge carrying the number."""
    T = Affine2D().rotate_deg_around(x + w / 2, y + h / 2, ang).translate(dx, dy) + ax.transData
    def add(pt):
        pt.set_transform(T); ax.add_patch(pt); return pt
    add(FancyBboxPatch((x + 2, y + 3), w, h, boxstyle="round,pad=0,rounding_size=3", facecolor="#06132B",
                       alpha=0.30, edgecolor="none", zorder=4))
    add(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=3", facecolor=PAPER, edgecolor="none", zorder=5))
    b, bb = 6, 22
    pw, ph = w - 2 * b, h - b - bb
    clip = add(Rectangle((x + b, y + b), pw, ph, facecolor="#C9CED8", edgecolor="none", zorder=6))
    img = photo(r["slug"], pw / ph)
    if img is not None:
        im = ax.imshow(img, extent=[x + b, x + b + pw, y + b + ph, y + b], zorder=7, interpolation="lanczos")
        im.set_transform(T); im.set_clip_path(clip)
    kw = dict(transform=T, rotation=-ang, rotation_mode="anchor", zorder=8)
    ax.text(x + b, y + h - bb / 2, r["no"], ha="left", va="center", fontsize=B.pt(14), fontweight="bold", color=INK, **kw)
    ax.text(x + w - b, y + h - bb / 2, "EU", ha="right", va="center", fontsize=B.pt(12), fontweight="light",
            color="#8A93A6", **kw)

def tenure_bar(ax, x, y, w, r, hgt=7):
    """Full width = 10 years. White = served, hatched = rest of the current term."""
    ax.add_patch(Rectangle((x, y), w, hgt, facecolor=B.WHITE, alpha=0.18, edgecolor="none", zorder=3))
    f = w * min(r["yrs"], 10) / 10
    if r["now"]:
        e = w * min(r["sched"], 10) / 10
        ax.add_patch(Rectangle((x + f, y), e - f, hgt, facecolor="none", edgecolor=B.WHITE, hatch="////", lw=0,
                               alpha=0.8, zorder=3.2))
    ax.add_patch(Rectangle((x, y), f, hgt, facecolor=B.WHITE, edgecolor="none", zorder=3.4))

def caption(ax, r, x, y, w):
    """Text printed on the page under the sticker."""
    note = NOTES.get(r["slug"])
    nw = 0
    if note:                                          # note on the first-name line, right-aligned: clearly this sticker's
        ns = fit(ax, note, 14, w * 0.62, "semibold")
        ax.text(x + w, y + 1, note, va="top", ha="right", fontsize=B.pt(ns), fontweight="semibold", color=B.ACCENT, zorder=3)
        nw = B._text_w(ax, note, ns, "semibold") + 8
    ax.text(x, y, r["first"], va="top", fontsize=B.pt(fit(ax, r["first"], 15, w - nw, "light")), fontweight="light",
            color=B.TEXT_SOFT, zorder=3)
    last = r["last"].upper()
    ax.text(x, y + 18, last, va="top", fontsize=B.pt(fit(ax, last, 19, w)), fontweight="bold", color=B.TEXT, zorder=3)
    yy = y + 47
    flag_file_ = flag_file(r["code"])
    if flag_file_:
        ax.imshow(mpimg.imread(flag_file_), extent=[x, x + 20, yy + 15, yy], zorder=3, interpolation="lanczos")
    ax.text(x + 26, yy + 7.5, r["country"], va="center", fontsize=B.pt(fit(ax, r["country"], 15, w - 26, "normal")),
            color=B.TEXT_SOFT, zorder=3)
    yy += 24
    ax.text(x, yy, r["years"], va="top", fontsize=B.pt(15), color=B.TEXT_SOFT, zorder=3)
    ax.text(x + w, yy, r["tenure"], va="top", ha="right", fontsize=B.pt(15), fontweight="bold", color=B.TEXT, zorder=3)
    tenure_bar(ax, x, yy + 24, w, r)

CAP_H = 112                                          # height of the printed caption block

def fit(ax, s, size, maxw, weight="bold", minsize=12):
    while size > minsize and B._text_w(ax, s, size, weight) > maxw:
        size -= 0.5
    return size

TITLE = "Collect them all: every\nEuropean Commission president"
SOURCE = "Source: European Commission (Presidents of the Commission); dates of taking and leaving office"
NOTE = (f"Bar: full width = 10 years, hatched = rest of the current term (to 2029) \u00b7 Marín was acting president after "
        f"the Santer Commission resigned (1999) \u00b7 Photos: Wikimedia Commons (cropped, black and white), credits in "
        f"caption \u00b7 As of {TODAY:%d %b %Y}")
fig, ax = B.canvas(a.fmt)
W, H = fig.brand_size
m = B.margin(W)
wide = B.is_wide(ax)
y0 = B.header(ax, TITLE.replace("\n", " ") if wide else TITLE,
              "13 presidents since 1958, plus one acting, and how long each of them stayed in office")
y1 = B.footer_top(ax, NOTE) - 4
cols, nrows = (8, 2) if wide else (5, 3)
gx, gy = (16, 14) if wide else (18, 18)
cw = (W - 2 * m - gx * (cols - 1)) / cols
ch = (y1 - y0 - gy * (nrows - 1)) / nrows
sh = ch - CAP_H                                       # slot (sticker spot) height
rng = np.random.default_rng(3)
items = rows + ["next"] + (["key"] if wide else [])
assert len(items) == cols * nrows
for i, it in enumerate(items):
    x = m + (i % cols) * (cw + gx)
    y = y0 + (i // cols) * (ch + gy)
    if it == "next":
        slot(ax, x, y, cw, sh, "14")
        ax.text(x, y + sh + 12, "Next president", va="top", fontsize=B.pt(15), color=B.TEXT_SOFT, zorder=3)
        ax.text(x, y + sh + 32, "Sticker not yet issued", va="top", fontsize=B.pt(14), fontweight="light",
                color=B.MUTED, zorder=3)
        continue
    if it == "key":
        ax.text(x, y + 4, "HOW TO READ", va="top", fontsize=B.pt(14), fontweight="semibold", color=B.MUTED, zorder=3)
        demo = dict(yrs=6.9, sched=10, now=True)
        tenure_bar(ax, x, y + 34, cw, demo)
        for t, yy in [("Bar = time in office", 52), ("Full bar = 10 years", 72), ("Hatched = rest of the", 92),
                      ("current term", 110)]:
            ax.text(x, y + yy, t, va="top", fontsize=B.pt(15), color=B.TEXT_SOFT, zorder=3)
        continue
    slot(ax, x, y, cw, sh)
    sw = cw - 14
    sh_ = sh - 10
    if sw / sh_ > 0.86:                                # keep stickers portrait-ish
        sw = sh_ * 0.86
    ang = float(rng.uniform(-a.tilt, a.tilt)) if rng.random() > 0.25 else 0.0
    dx, dy = rng.uniform(-3, 3), rng.uniform(-2, 2)
    sticker(ax, it, x + (cw - sw) / 2, y + (sh - sh_) / 2, sw, sh_, ang, dx, dy)
    caption(ax, it, x, y + sh + 10, cw)
ax.set_xlim(0, W); ax.set_ylim(H, 0)
B.footer(ax, SOURCE, note=NOTE)
base = a.out if a.out.endswith("_" + a.fmt) else a.out + "_" + a.fmt
B.save(fig, base + ("" if a.theme == "light" else "_" + a.theme) + ".png")
