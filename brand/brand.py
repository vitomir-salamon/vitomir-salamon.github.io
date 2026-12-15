"""
EU Meets Data - shared brand module.
Every chart script can `import brand` and get the same colours, font, logo, background (with grain),
corner frame, yellow details, title block and footer - change something here once, all graphics follow.

Standard layout for EVERY format (logo top-right, title top-left, compact legend):
    import brand as B
    a = B.cli(data="my_data.csv")                         # same options in every script (see below)
    fig, ax = B.canvas(a.fmt)                             # theme is already applied by cli()
    y = B.header(ax, "Headline", "What is measured, 2024")   # title left + logo right
    y = B.legend(ax, [("Organic", B.DATA[0]), ("Estimate", B.DATA[0], "////")])  # side by side; 3rd = hatch
    ...draw your chart from y down (pixel coordinates, y grows downwards)...
    B.country_label(ax, "Croatia", x, yc, 18)            # flag + name (flags are on by default)
    B.row_band(ax, x0, x1, yc, row_h, i, highlight=B.is_highlight(a, name=country))
    B.footer(ax, "Source: Eurostat (xyz)", note="optional small note line")
    B.save(fig, a.out + ".png")                           # -> <script>_ig_post.png / <script>_x_post.png

Titles: ALWAYS through B.header() / B.title_block() (lines placed by hand, TITLE_LEADING) - never your own
ax.text(..., linespacing=...) for a title: that renders with a different gap on Windows.

Standard command line - identical in every script that uses B.cli() / B.parser():
    --fmt        ig_post (default) | x_post | ig_tall | ig_square | story | x_post | fb_link | youtube
                 | fb_cover | x_header | profile
    --theme      light (default) | blue | navy        (default can also be set with: set EUMD_THEME=navy)
    --highlight  none (default) - or a full English name / code (HR, SE, EL/GR ...) to highlight one country
    --data       input CSV (each script sets its own default)
    --out        output path WITHOUT extension (default: <script name>_<fmt>, next to the script)
    py any_script.py --help        lists everything, including the script's own extra options

Script-specific options (e.g. --fps, --logo) are added like this, so the standard ones never change:
    p = B.parser(data="my_data.csv")
    p.add_argument("--fps", type=int, default=30)
    a = B.parse(p)

Font: Titillium Web (SIL Open Font License) - the files live in ./fonts next to this module.
Flags: <iso>.png in ./flags next to this module (unzip flags.zip there).
"""
import os
import sys
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import logging
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)   # silence "light -> 300" font notice
from matplotlib.patches import Polygon, FancyBboxPatch, Rectangle, Circle
from matplotlib.colors import to_rgb

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- Colours (own palette - deliberately NOT the official EU blue #003399 / yellow #FFCC00) ----
NAVY = "#0A1F44"      # ground
BLUE = "#1F4FD8"      # signal blue, secondary
BLUE_LIGHT = "#3B6CF0"
YELLOW = "#F7C948"    # signal yellow - accent, use sparingly
MIST = "#F4F6FB"      # light ground
SLATE = "#9FB0D0"     # secondary text on navy
TEXT_SOFT = "#C9D4F5" # subtitles on navy
LINE = "#2B3F6B"      # frame corners, dividers
WHITE = "#FFFFFF"
DATA = ["#4FD1C5", "#FF6B78", "#F6AD55", "#94B8FF"]   # chart colours only

# ---- Themes: the same layout in different colour moods. Scripts use the semantic names below
# (GROUND, TEXT, TEXT_SOFT, MUTED, LINE, ACCENT, HIGHLIGHT, BAND) so every graphic follows the theme.
THEMES = {
    "light": dict(GROUND="#F5F7FC", TEXT="#0A1F44", TEXT_SOFT="#3D4F73", MUTED="#6B7A99", LINE="#C9D3E6",
                  ACCENT="#F2B705", HIGHLIGHT="#1F4FD8", BAND="#0A1F44", GRAIN=0.045,
                  LOGO_BARS="#0A1F44", LOGO_STARS="#1F4FD8", LOGO_TEXT="#0A1F44", ON_DATA="#0A1F44"),
    "blue":  dict(GROUND="#1F4FD8", TEXT="#FFFFFF", TEXT_SOFT="#DCE6FF", MUTED="#B7C8F5", LINE="#5F86E8",
                  ACCENT="#F7C948", HIGHLIGHT="#F7C948", BAND="#FFFFFF", GRAIN=0.06,
                  LOGO_BARS="#F7C948", LOGO_STARS="#F7C948", LOGO_TEXT="#FFFFFF", ON_DATA="#0A1F44"),
    "navy":  dict(GROUND="#0A1F44", TEXT="#FFFFFF", TEXT_SOFT="#C9D4F5", MUTED="#9FB0D0", LINE="#2B3F6B",
                  ACCENT="#F7C948", HIGHLIGHT="#F7C948", BAND="#FFFFFF", GRAIN=0.07,
                  LOGO_BARS="#F7C948", LOGO_STARS="#F7C948", LOGO_TEXT="#FFFFFF", ON_DATA="#0A1F44"),
}
THEME = os.environ.get("EUMD_THEME", "light")    # default theme; scripts can call set_theme("blue") etc.

def set_theme(name):
    """Switch every colour used by canvas/header/legend/footer (and by scripts using the semantic names)."""
    global THEME
    THEME = name
    globals().update(THEMES[name])
set_theme(THEME)

HANDLE = "@eu_meets_data"                      # Instagram / Facebook
HANDLE_X = "@eu_meets_data"                    # X does not allow dots in handles - change if yours differs
DPI = 120

# ---- Formats per channel (width, height in px) ----
SIZES = {
    "ig_tall":   (1080, 1440),   # Instagram 3:4 - matches the profile grid, no side crop (DEFAULT)
    "ig_post":   (1080, 1350),   # Instagram / Facebook feed, 4:5
    "ig_square": (1080, 1080),   # Instagram / Facebook square
    "story":     (1080, 1920),   # Stories, Reels cover, TikTok, Shorts
    "x_post":    (1600, 900),    # X / Twitter in-feed image, 16:9
    "fb_link":   (1200, 630),    # Facebook / LinkedIn link preview
    "youtube":   (1920, 1080),   # YouTube video / thumbnail, 16:9
    "fb_cover":  (1640, 624),    # Facebook page cover (2x of 820x312)
    "x_header":  (1500, 500),    # X profile header
    "profile":   (1080, 1080),   # profile picture (crop to circle on every platform)
}
DEFAULT_FMT = "ig_post"     # default for every script; x_post is made alongside it
DEFAULT_HIGHLIGHT = "none"

# ---- EU countries: Eurostat codes -> English names (one spelling everywhere) -----------------
COUNTRIES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus",
    "CZ": "Czechia", "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France",
    "DE": "Germany", "EL": "Greece", "HU": "Hungary", "IE": "Ireland", "IT": "Italy",
    "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg", "MT": "Malta", "NL": "Netherlands",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia", "SI": "Slovenia",
    "ES": "Spain", "SE": "Sweden",
}
assert len(COUNTRIES) == 27
_CODE_ALIASES = {"GR": "EL"}                     # ISO uses GR, Eurostat uses EL
_NAME_ALIASES = {"czech republic": "CZ", "the netherlands": "NL", "holland": "NL", "hrvatska": "HR"}
_OFF = ("", "none", "off", "no")

def country_code(s):
    """'Croatia', 'croatia', 'HR', 'hr' -> 'HR'; 'GR' -> 'EL'; unknown or non-EU -> None."""
    if s is None:
        return None
    k = str(s).strip()
    u = _CODE_ALIASES.get(k.upper(), k.upper())
    if u in COUNTRIES:
        return u
    lk = k.lower()
    for code, name in COUNTRIES.items():
        if name.lower() == lk:
            return code
    return _NAME_ALIASES.get(lk)

def country_name(s):
    """Code or name -> the standard English name ('EL' -> 'Greece'); unknown -> input unchanged."""
    c = country_code(s)
    return COUNTRIES[c] if c else s

# ---- Command line: the same options in every script ----------------------------------------
class _HelpFmt(argparse.ArgumentDefaultsHelpFormatter, argparse.RawDescriptionHelpFormatter):
    pass

def _script_base():
    main = os.path.abspath(sys.argv[0]) if sys.argv and sys.argv[0] else os.path.join(os.getcwd(), "chart")
    return os.path.splitext(main)[0]

def parser(data=None, out=None, fmt=None, highlight=None, description=None):
    """Standard parser (--fmt --theme --highlight --data --out). Add script-specific options to it,
    then call B.parse(p). Arguments set the script's own defaults (e.g. data='x.csv')."""
    doc = description or getattr(sys.modules.get("__main__"), "__doc__", None)
    p = argparse.ArgumentParser(description=doc, formatter_class=_HelpFmt)
    p.add_argument("--fmt", default=fmt or DEFAULT_FMT, choices=list(SIZES), help="output format")
    p.add_argument("--theme", default=THEME, choices=list(THEMES), help="colour theme")
    p.add_argument("--highlight", default=DEFAULT_HIGHLIGHT if highlight is None else highlight,
                   help='country to highlight: English name or code (HR, SE, EL/GR); "none" = off')
    if data is not None and not os.path.isabs(data):
        data = os.path.join(os.path.dirname(_script_base()), data)
    p.add_argument("--data", default=data, help="input CSV")
    p.add_argument("--out", default=out or _script_base(), help="output path without extension")
    return p

def parse(p, argv=None):
    """Parse, apply the theme, resolve the highlighted country. Adds to the result:
    a.hl_code ('HR' or None), a.hl_name ('Croatia' or None), a.hl (lower-case name or None)."""
    a = p.parse_args(argv)
    set_theme(a.theme)
    raw = (a.highlight or "").strip()
    if raw.lower() in _OFF:
        a.hl_code = a.hl_name = None
    else:
        a.hl_code = country_code(raw)
        a.hl_name = COUNTRIES[a.hl_code] if a.hl_code else raw     # non-EU: compared by name
    a.hl = a.hl_name.lower() if a.hl_name else None
    a.out = os.path.splitext(a.out)[0] if os.path.splitext(a.out)[1].lower() in (".png", ".svg", ".mp4") else a.out
    if a.out == p.get_default("out"):                 # no --out given: every format gets its own file
        a.out = f"{a.out}_{a.fmt}"
    return a

def cli(**kw):
    """Shortcut when a script needs no extra options: a = B.cli(data='x.csv')."""
    return parse(parser(**kw))

def is_highlight(a, name=None, code=None):
    """True if this row is the highlighted country. Works with names or codes: is_highlight(a, name=r['country'])."""
    if a.hl_name is None:
        return False
    c = country_code(code if code is not None else name)
    if c and a.hl_code:
        return c == a.hl_code
    probe = name if name is not None else code
    return probe is not None and str(probe).strip().lower() == a.hl_name.lower()

# ---- Font --------------------------------------------------------------------
FONT = "Titillium Web"
def setup_fonts():
    """Register the bundled Titillium Web files; fall back to Segoe UI / DejaVu if they are missing."""
    folder = os.path.join(HERE, "fonts")
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            if f.lower().endswith(".ttf"):
                font_manager.fontManager.addfont(os.path.join(folder, f))
    names = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.family"] = next((n for n in [FONT, "Segoe UI", "DejaVu Sans"] if n in names), "DejaVu Sans")
    plt.rcParams["svg.fonttype"] = "none"
setup_fonts()
pt = lambda px: px * 72 / DPI          # font sizes are given in pixels throughout

# ---- Logo geometry (drawn from the design file, viewBox 0..120, y downwards) -----
def _star(cx, cy, R, r=None):
    r = r or R * 0.4
    return [(cx + (R if k % 2 == 0 else r) * np.cos(np.radians(-90 + 36 * k)),
             cy + (R if k % 2 == 0 else r) * np.sin(np.radians(-90 + 36 * k))) for k in range(10)]

def _logo_e():
    """Option E - 'Stars into data': half a ring of stars turning into rising bars."""
    cx, cy, rc = 60, 60, 42
    heights = [6, 10, 14, 18, 22, 26]
    stars, bars = [], []
    for h in range(12):
        a = np.radians(-90 + 30 * h)
        x, y = cx + rc * np.cos(a), cy + rc * np.sin(a)
        if 1 <= h <= 6:
            bh = heights[h - 1]
            bars.append((x - 3.5, y - bh / 2, 7, bh))
        else:
            stars.append(_star(x, y, 7))
    return stars, bars

def _logo_c():
    """Option C (fallback) - bar-chart E with a data point."""
    bars = [(14, 14, 16, 82), (14, 14, 70, 16), (14, 47, 50, 16), (14, 80, 90, 16)]
    return bars, (118, 88, 9)

LOGO = "E"   # switch to "C" if you ever need the fallback logo

def draw_symbol(ax, x, y, size, color=YELLOW, accent=None, which=None, zorder=10):
    """Draw the logo symbol with its top-left corner at (x, y), size x size px."""
    which = which or LOGO
    s = size / 120
    if which == "E":
        stars, bars = _logo_e()
        for p in stars:
            ax.add_patch(Polygon([(x + px * s, y + py * s) for px, py in p], closed=True,
                                 facecolor=accent or color, edgecolor="none", zorder=zorder))
        for bx, by, bw, bh in bars:
            ax.add_patch(FancyBboxPatch((x + bx * s, y + by * s), bw * s, bh * s,
                                        boxstyle=f"round,pad=0,rounding_size={3.5 * s}",
                                        facecolor=color, edgecolor="none", zorder=zorder))
    else:
        bars, (dx, dy, dr) = _logo_c()
        s = size / 130
        for bx, by, bw, bh in bars:
            ax.add_patch(FancyBboxPatch((x + bx * s, y + by * s), bw * s, bh * s,
                                        boxstyle=f"round,pad=0,rounding_size={min(bw, bh) / 2 * s}",
                                        facecolor=color, edgecolor="none", zorder=zorder))
        ax.add_patch(Circle((x + dx * s, y + dy * s), dr * s, facecolor=accent or YELLOW, zorder=zorder))

def draw_wordmark(ax, x, y, size, color=WHITE, ha="left", zorder=10):
    """'EU meets Data' - EU and Data bold, meets light. (x, y) = left/centre of the text line, size in px."""
    fig = ax.figure
    r = fig.canvas.get_renderer()
    parts = [("EU", "bold"), (" meets ", "light"), ("Data", "bold")]
    widths = []
    for txt, w in parts:
        t = ax.text(0, 0, txt, fontsize=pt(size), fontweight=w)
        widths.append(t.get_window_extent(r).width)
        t.remove()
    total = sum(widths)
    x0 = x - total / 2 if ha == "center" else (x - total if ha == "right" else x)
    for (txt, w), wd in zip(parts, widths):
        ax.text(x0, y, txt, fontsize=pt(size), fontweight=w, color=color, va="center", ha="left", zorder=zorder)
        x0 += wd
    return total

def draw_lockup(ax, x, y, height, text_color=WHITE, symbol_color=YELLOW, symbol_accent=None, which=None):
    """Symbol + wordmark side by side; (x, y) = top-left, height = symbol height. Returns total width."""
    draw_symbol(ax, x, y, height, symbol_color, symbol_accent, which)
    w = draw_wordmark(ax, x + height * 1.22, y + height / 2, height * 0.52, text_color)
    return height * 1.22 + w

# ---- Canvas -----------------------------------------------------------------
def _grain(w, h, strength, seed=7):
    rng = np.random.default_rng(seed)
    n = rng.normal(0.5, 0.5, (h, w)) * (0.6 if THEME == "light" else 1.0)
    img = np.zeros((h, w, 4)); img[..., :3] = np.clip(n, 0, 1)[..., None]; img[..., 3] = strength
    return img

def frame(ax, w, h, inset=36, arm=28, yellow_arm=140):
    """Corner marks; the top-left corner is the yellow signature line."""
    lw = 2
    ax.plot([inset, inset, inset + yellow_arm], [inset + arm, inset, inset], color=ACCENT, lw=3,
            solid_capstyle="round", solid_joinstyle="round", zorder=5)
    for cx, cy, dx, dy in [(w - inset, inset, -1, 1), (inset, h - inset, 1, -1), (w - inset, h - inset, -1, -1)]:
        ax.plot([cx + dx * arm, cx, cx], [cy, cy, cy + dy * arm], color=LINE, lw=lw,
                solid_capstyle="round", solid_joinstyle="round", zorder=5)

def canvas(fmt="ig_tall", ground=None, grain=None, with_frame=True, with_logo=False, transparent=False):
    """Return (fig, ax) for a format from SIZES (or a (w, h) tuple). ax uses pixel coordinates, y downwards."""
    if isinstance(fmt, str) and fmt not in SIZES:
        raise SystemExit(f"unknown format '{fmt}' - options: {', '.join(SIZES)}")
    w, h = SIZES[fmt] if isinstance(fmt, str) else fmt
    ground = ground or GROUND
    grain = GRAIN if grain is None else grain
    fig = plt.figure(figsize=(w / DPI, h / DPI), dpi=DPI)
    fig.patch.set_alpha(0) if transparent else fig.patch.set_facecolor(ground)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, w); ax.set_ylim(h, 0)
    ax.set_facecolor("none")
    if not transparent and grain > 0:
        ax.imshow(_grain(w, h, grain), extent=[0, w, h, 0], zorder=0, interpolation="nearest")
        ax.set_xlim(0, w); ax.set_ylim(h, 0)
    if with_frame:
        frame(ax, w, h)
    if with_logo:                      # old top-left logo, kept only for backwards compatibility
        m = margin(w)
        draw_lockup(ax, m, m + 6, 44 if w >= 1000 else 36)
    fig.brand_size = (w, h)
    fig.brand_fmt = fmt
    return fig, ax

def margin(w):
    return 72 if w >= 1000 else 56

TITLE_LEADING = 0.95   # distance between title lines, as a share of the title size

def title_block(ax, headline, subtitle=None, y=None, size=None, width_chars=None):
    """Headline + yellow underline + subtitle. Returns the y below the block (for your chart)."""
    w, h = ax.figure.brand_size
    m = margin(w)
    size = size or (64 if w <= 1100 else 58)
    y = y if y is not None else m + 120
    # each title line is placed by hand: the gap is the same on every matplotlib version
    # (linespacing= renders differently between versions and opened the title up on Windows)
    r = ax.figure.canvas.get_renderer()
    lines = headline.split("\n")
    step = size * TITLE_LEADING
    for k, line in enumerate(lines):
        t = ax.text(m, y + k * step, line, fontsize=pt(size), fontweight="bold", color=TEXT, va="top", zorder=6)
    hh = (len(lines) - 1) * step + t.get_window_extent(r).height
    y2 = y + hh + 22
    ax.add_patch(Rectangle((m, y2), 96, 6, facecolor=ACCENT, edgecolor="none", zorder=6))
    y3 = y2 + 26
    if subtitle:
        s = ax.text(m, y3, subtitle, fontsize=pt(26 if w <= 1100 else 24), color=TEXT_SOFT, va="top",
                    linespacing=0.88, zorder=6)
        y3 += s.get_window_extent(r).height + 10
    return y3 + 24


# ---- Standard layout: header, legend, rows -----------------------------------------
def is_wide(ax):
    w, h = ax.figure.brand_size
    return w / h >= 1.4

def _text_w(ax, txt, size, weight="normal"):
    r = ax.figure.canvas.get_renderer()
    t = ax.text(0, 0, txt, fontsize=pt(size), fontweight=weight)
    wd = t.get_window_extent(r).width; t.remove()
    return wd

def lockup_width(ax, height):
    return height * 1.22 + sum(_text_w(ax, t, height * 0.52, wgt) for t, wgt in
                               [("EU", "bold"), (" meets ", "light"), ("Data", "bold")])

def header(ax, title, subtitle=None, logo_h=None):
    """Title (+ yellow line + subtitle) top-left, logo top-right. Title shrinks if it would hit the logo.
    Returns the y where content can start (below the title block)."""
    w, h = ax.figure.brand_size
    m = margin(w)
    logo_h = logo_h or (58 if w >= 1000 else 48)            # bigger logo
    lw = lockup_width(ax, logo_h)
    draw_lockup(ax, w - m - lw, m + 4, logo_h, LOGO_TEXT, LOGO_BARS, LOGO_STARS)
    ax.figure.brand_logo_bottom = m + 4 + logo_h
    size = 54 if is_wide(ax) else (68 if h / w > 1.5 else 62)   # bigger title
    room = w - 2 * m - lw - 30
    widest = lambda s_: max(_text_w(ax, line, s_, "bold") for line in title.split("\n"))
    while size > 28 and widest(size) > room:
        size -= 2
    return title_block(ax, title, subtitle, y=m + 6, size=size)

def legend(ax, items, icon=None, y=None, size=None, x=None, width=None, gap=34, cols=None):
    """Compact legend: swatches side by side (not spread over the width), wrapping to a new line if needed.
    items: (label, colour) | (label, colour, "////") for a hatched swatch | (label, colour, path) for an icon.
    Wide formats: under the logo on the right; tall/square formats: under the title. Returns the y below.
    (cols is ignored - kept so older scripts still run.)"""
    from matplotlib.path import Path as _Path
    w, h = ax.figure.brand_size
    m = margin(w)
    wide = is_wide(ax)
    size = size or 16
    x0 = x if x is not None else (w * 0.53 if wide and y is None else m)   # y given -> under the title
    if wide and x is None and y is None:
        y0 = getattr(ax.figure, "brand_logo_bottom", m + 44) + 34
    else:
        y0 = y if y is not None else m + 200
    right = x0 + (width if width is not None else (w - m - x0))
    sw, line = size * 1.15, size * 2.0
    cx, cy = x0, y0 + sw / 2
    for it in items:
        lab, col = it[0], it[1]
        extra = it[2] if len(it) > 2 else icon
        tw = _text_w(ax, lab, size)
        if cx > x0 and cx + sw + 9 + tw > right:       # wrap
            cx, cy = x0, cy + line
        if isinstance(extra, _Path):
            from matplotlib.transforms import Affine2D
            from matplotlib.patches import PathPatch
            ax.add_patch(PathPatch(extra, transform=Affine2D().scale(size * 1.6, -size * 1.6).translate(cx, cy)
                                   + ax.transData, facecolor=col, edgecolor="none", zorder=6))
        else:
            hatch = extra if isinstance(extra, str) else None
            plt.rcParams["hatch.linewidth"] = max(plt.rcParams["hatch.linewidth"], 1.6)
            ax.add_patch(FancyBboxPatch((cx, cy - sw / 2), sw, sw, boxstyle="square,pad=0",
                                        facecolor=(col if not hatch else to_rgb(col) + (0.4,)),
                                        edgecolor=col if hatch else "none", hatch=hatch,
                                        lw=1.2 if hatch else 0, zorder=6))
        ax.text(cx + sw + 9, cy, lab, fontsize=pt(size), color=TEXT, va="center", zorder=6)
        cx += sw + 9 + tw + gap
    return cy + sw / 2 + 16

def content_top(*ys, gap=14):
    return max(ys) + gap

def row_band(ax, x0, x1, yc, row_h, i, highlight=False):
    """Zebra band behind a data row (every other row), stronger yellow tint for a highlighted row."""
    if i % 2 == 0 or highlight:
        ax.add_patch(Rectangle((x0, yc - row_h / 2), x1 - x0, row_h, facecolor=ACCENT if highlight else BAND,
                               alpha=(0.22 if THEME == "light" else 0.12) if highlight else (0.045 if THEME == "light" else 0.04),
                               edgecolor="none", zorder=2))

def footer(ax, source, handle=None, note=None):
    w, h = ax.figure.brand_size
    handle = handle or (HANDLE_X if getattr(ax.figure, "brand_fmt", "") in ("x_post", "x_header") else HANDLE)
    m = margin(w)
    hs = 22 if w <= 1100 else 20
    room = w - 2 * m - _text_w(ax, handle, hs, "semibold") - 30
    ss = 18 if w <= 1100 else 17
    while ss > 11 and _text_w(ax, source, ss) > room:
        ss -= 0.5                                     # long source lines shrink instead of hitting the handle
    ax.text(m, h - m + 6, source, fontsize=pt(ss), color=MUTED, va="center", zorder=6)
    ax.text(w - m, h - m + 6, handle, fontsize=pt(hs), fontweight="semibold", color=TEXT,
            ha="right", va="center", zorder=6)
    if note:
        txt, ns = _fit_note(ax, note)
        ax.text(m, h - m - 18, txt, fontsize=pt(ns), color=MUTED, va="bottom", linespacing=1.4, zorder=6)

def _fit_note(ax, note):
    """Shrink a note to fit one line; if it still doesn't fit, break it into two lines at a ' · '."""
    w, h = ax.figure.brand_size
    room = w - 2 * margin(w)
    ns = 14
    while ns > 11 and _text_w(ax, note, ns) > room:
        ns -= 0.5
    if _text_w(ax, note, ns) <= room:
        return note, ns
    seps = [i for i in range(len(note)) if note.startswith(" · ", i)]
    cut = min(seps, key=lambda i: abs(i - len(note) / 2)) if seps else len(note) // 2
    return note[:cut].rstrip() + "\n" + note[cut:].lstrip(" ·"), ns

def footer_top(ax, note=None):
    """y where the footer starts - keep your content above this. Pass the same note you give footer()."""
    w, h = ax.figure.brand_size
    if not note:
        return h - margin(w) - 40
    lines = _fit_note(ax, note)[0].count("\n") + 1 if isinstance(note, str) else 1
    return h - margin(w) - 46 - 22 * lines

def save(fig, path, transparent=False, tight=False, svg=True):
    """Save the PNG and (by default) an SVG next to it for Illustrator."""
    kw = dict(bbox_inches="tight", pad_inches=0.6) if tight else {}
    fc = "none" if transparent else fig.get_facecolor()
    fig.savefig(path, dpi=DPI, transparent=transparent, facecolor=fc, **kw)
    if svg and path.lower().endswith(".png"):
        fig.savefig(path[:-4] + ".svg", transparent=transparent, facecolor=fc, **kw)
    plt.close(fig)
    print("saved", path, "+ .svg" if svg and path.lower().endswith(".png") else "")


# ---- Carousel cover (slide 1) ------------------------------------------------------------------
def swipe_hint(ax, text="", y=None):
    """A drawn arrow to the right (no arrow glyph - Titillium has none), bottom right, above the handle.
    Arrow only by default; pass text="Swipe ..." to add words in front of it."""
    w, h = ax.figure.brand_size
    m = margin(w)
    y = y if y is not None else h - m - 46
    ax.annotate("", xy=(w - m, y), xytext=(w - m - 70, y),
                arrowprops=dict(arrowstyle="-|>", color=ACCENT, lw=4, mutation_scale=30), zorder=7)
    if text:
        ax.text(w - m - 84, y, text, ha="right", va="center", fontsize=pt(24), fontweight="bold", color=TEXT,
                zorder=7)

def cover(fmt, kicker, stat, unit, label, sub=None, swipe=True):
    """Slide 1 of a carousel: kicker + logo on top, an art box for a big illustration, a huge stat, label, sub,
    handle bottom-left and a swipe arrow bottom-right. kicker may be "" (none); it is written as given,
    not in capitals. swipe=True -> arrow only, a string -> that text + arrow, False -> nothing.
    Returns (fig, ax, art_box) - draw your picture in art_box = (x0, y0, x1, y1) in pixels (y downwards)."""
    fig, ax = canvas(fmt)
    w, h = fig.brand_size
    m = margin(w)
    lh = 52 if w >= 1000 else 44
    lw = lockup_width(ax, lh)
    draw_lockup(ax, w - m - lw, m + 4, lh, LOGO_TEXT, LOGO_BARS, LOGO_STARS)
    if kicker:
        ax.text(m, m + 4 + lh / 2, kicker, fontsize=pt(24), color=TEXT_SOFT, va="center", zorder=6)
    # text block from the bottom up
    yb = h - m - 70
    if sub:
        t = ax.text(m, yb, sub, fontsize=pt(30), color=TEXT_SOFT, va="bottom", linespacing=1.1, zorder=6)
        yb -= text_h(ax, t) + 24
    t = ax.text(m, yb, label, fontsize=pt(44), fontweight="bold", color=TEXT, va="bottom", linespacing=0.95, zorder=6)
    yb -= text_h(ax, t) + 18
    ss = 230 if h / w > 1.2 else 170
    s = ax.text(m - 6, yb, stat, fontsize=pt(ss), fontweight="bold", color=HIGHLIGHT, va="bottom", zorder=6)
    r = fig.canvas.get_renderer()
    bb = s.get_window_extent(r)
    ax.text(m - 6 + bb.width + 18, yb - ss * 0.12, unit, fontsize=pt(44), fontweight="bold", color=TEXT,
            va="bottom", zorder=6)
    ax.add_patch(Rectangle((m, yb - bb.height - 30), 96, 6, facecolor=ACCENT, edgecolor="none", zorder=6))
    art = (m, m + lh + 40, w - m, yb - bb.height - 60)
    ax.text(m, h - m + 6, HANDLE, fontsize=pt(22), fontweight="semibold", color=TEXT, va="center", zorder=6)
    if swipe:
        swipe_hint(ax, swipe if isinstance(swipe, str) else "")
    return fig, ax, art


# ---- Country flags: on by default next to country names --------------------------------------
# PNG files <iso>.png (at.png, gr.png ...) in a "flags" folder next to brand.py (any sub-folder works).
_FLAGS = None
def _find_flags():
    global _FLAGS
    if _FLAGS is None:
        _FLAGS = {}
        for root, _, files in os.walk(os.path.join(HERE, "flags")):
            for f in files:
                n, ext = os.path.splitext(f)
                if ext.lower() == ".png" and len(n) == 2:
                    _FLAGS.setdefault(n.lower(), os.path.join(root, f))
        if len(_FLAGS) < 27:
            print(f"WARNING: {len(_FLAGS)} of 27 flags found - unzip flags.zip into {os.path.join(HERE, 'flags')}")
    return _FLAGS

def flag(ax, country, x, yc, width):
    """Draw a 4:3 flag with its left edge at x, vertically centred on yc. Accepts names or codes
    ('Greece', 'EL', 'GR'). Returns the width used (0 if no flag) so the label can start after it."""
    c = country_code(country)
    if not c:
        return 0
    p = _find_flags().get({"EL": "gr"}.get(c, c).lower())
    if not p:
        return 0
    w, h = ax.figure.brand_size
    fh = width * 0.75
    ax.imshow(plt.imread(p), extent=[x, x + width, yc + fh / 2, yc - fh / 2], zorder=5,
              interpolation="lanczos", aspect="auto")
    ax.add_patch(Rectangle((x, yc - fh / 2), width, fh, facecolor="none", edgecolor=LINE, lw=0.8, zorder=6))
    ax.set_xlim(0, w); ax.set_ylim(h, 0)
    return width

def country_label(ax, country, x, yc, size, color=None, flag_w=None, gap=9, **kw):
    """Flag + country name (the standard way to write a country in a row). Returns the text object."""
    fw = flag(ax, country, x, yc, flag_w or size * 1.45)
    return ax.text(x + (fw + gap if fw else 0), yc, country_name(country), va="center", fontsize=pt(size),
                   color=color or TEXT, zorder=6, **kw)

def text_h(ax, t):
    return t.get_window_extent(ax.figure.canvas.get_renderer()).height
