"""Cartoon dog and cat for EU Meets Data graphics (shared by the cats-vs-dogs bar chart and map).
draw_dog / draw_cat(ax, x, y_bottom, height_px); bubble(ax, x, y, text, tail_dx); place_png for own images."""
import brand as B
CAT, DOG = B.DATA[1], B.DATA[0]
from matplotlib.patches import Ellipse, Circle, Polygon, PathPatch, FancyBboxPatch
from matplotlib.path import Path
import numpy as np

def mix(c, k, to="#0A1F44"):
    c1, c2 = np.array(B.to_rgb(c)), np.array(B.to_rgb(to))
    return tuple(c1 * (1 - k) + c2 * k)

INK = "#0A1F44"
def E(ax, x, y, w, h, c, z, ang=0, **kw):
    ax.add_patch(Ellipse((x, y), w, h, angle=ang, facecolor=c, edgecolor=kw.get("ec", "none"),
                         lw=kw.get("lw", 0), zorder=z))
def curve(ax, pts, c, lw, z, close=False, fill=None):
    codes = [Path.MOVETO] + [Path.CURVE4] * (len(pts) - 1)
    ax.add_patch(PathPatch(Path(pts, codes), facecolor=fill or "none", edgecolor=c, lw=lw,
                           capstyle="round", joinstyle="round", zorder=z))

def bubble(ax, x, y, text, tail_dx, z=9, size=22):
    t = ax.text(x, y, text, ha="center", va="center", fontsize=B.pt(size), fontweight="bold", color=INK, zorder=z + 1)
    r = ax.figure.canvas.get_renderer(); bb = t.get_window_extent(r)
    bw, bh = bb.width + 30, bb.height + 18
    ax.add_patch(FancyBboxPatch((x - bw / 2, y - bh / 2), bw, bh, boxstyle="round,pad=0,rounding_size=14",
                                facecolor="white", edgecolor=INK, lw=2, zorder=z))
    tx = x + tail_dx
    ax.add_patch(Polygon([(tx - 9, y + bh / 2 - 2), (tx + 9, y + bh / 2 - 2), (tx + tail_dx * 0.5, y + bh / 2 + 18)],
                         facecolor="white", edgecolor=INK, lw=2, zorder=z - 0.5))
    ax.plot([tx - 7, tx + 7], [y + bh / 2 - 1, y + bh / 2 - 1], color="white", lw=3, zorder=z + 0.5)

def draw_dog(ax, x, yb, s, z=7):
    """Happy sitting dog, (x, yb) = bottom centre, s = height in px. Looks to the right."""
    body, dark, light = DOG, mix(DOG, 0.35), mix(DOG, 0.55, "#FFFFFF")
    # wagging tail + motion marks
    curve(ax, [(x + .2*s, yb - .18*s), (x + .42*s, yb - .2*s), (x + .45*s, yb - .42*s), (x + .38*s, yb - .52*s)], dark, s*.06, z - .2)
    for k in range(2):
        ax.plot([x + (.47 + .06*k)*s, x + (.53 + .06*k)*s], [yb - (.5 - .04*k)*s, yb - (.56 - .04*k)*s], color=INK, lw=2.2,
                solid_capstyle="round", zorder=z)
    E(ax, x, yb - .27*s, .58*s, .54*s, body, z)                          # body
    E(ax, x, yb - .23*s, .32*s, .36*s, light, z + .1)                    # belly
    for dx in (-.14, .14):                                               # paws
        E(ax, x + dx*s, yb - .03*s, .2*s, .1*s, body, z + .2, ec=dark, lw=1.5)
    hx, hy = x + .02*s, yb - .66*s
    E(ax, hx - .2*s, hy + .03*s, .16*s, .34*s, dark, z + .3, ang=-18)    # floppy ears
    E(ax, hx + .2*s, hy + .03*s, .16*s, .34*s, dark, z + .3, ang=18)
    E(ax, hx, hy, .42*s, .38*s, body, z + .4)                            # head
    E(ax, hx + .02*s, hy + .1*s, .24*s, .17*s, light, z + .5)            # snout
    E(ax, hx + .02*s, hy + .19*s, .07*s, .13*s, B.DATA[1], z + .45)      # tongue
    E(ax, hx + .02*s, hy + .05*s, .09*s, .06*s, INK, z + .6)             # nose
    curve(ax, [(hx - .06*s, hy + .12*s), (hx - .02*s, hy + .16*s), (hx + .06*s, hy + .16*s), (hx + .1*s, hy + .12*s)], INK, 2, z + .6)
    for dx in (-.08, .1):                                                # eyes, looking right
        E(ax, hx + dx*s, hy - .06*s, .09*s, .1*s, "white", z + .6)
        E(ax, hx + (dx + .02)*s, hy - .055*s, .045*s, .055*s, INK, z + .7)
        E(ax, hx + (dx + .03)*s, hy - .07*s, .015*s, .015*s, "white", z + .8)

def draw_cat(ax, x, yb, s, z=7):
    """Smug sitting cat, (x, yb) = bottom centre, s = height in px. Looks to the left."""
    body, dark, light = CAT, mix(CAT, 0.3), mix(CAT, 0.55, "#FFFFFF")
    curve(ax, [(x + .18*s, yb - .06*s), (x + .5*s, yb - .02*s), (x + .48*s, yb - .4*s), (x + .3*s, yb - .45*s)], dark, s*.07, z - .2)
    E(ax, x, yb - .27*s, .48*s, .56*s, body, z)
    E(ax, x - .02*s, yb - .24*s, .24*s, .34*s, light, z + .1)
    for dx in (-.1, .08):
        E(ax, x + dx*s, yb - .03*s, .15*s, .08*s, body, z + .2, ec=dark, lw=1.5)
    hx, hy = x - .03*s, yb - .66*s
    for side in (-1, 1):                                                 # ears
        ax.add_patch(Polygon([(hx + side*.2*s, hy - .02*s), (hx + side*.2*s, hy - .3*s), (hx + side*.04*s, hy - .14*s)],
                             facecolor=body, edgecolor="none", zorder=z + .3))
        ax.add_patch(Polygon([(hx + side*.17*s, hy - .07*s), (hx + side*.17*s, hy - .22*s), (hx + side*.08*s, hy - .14*s)],
                             facecolor=light, edgecolor="none", zorder=z + .35))
    E(ax, hx, hy, .44*s, .36*s, body, z + .4)
    for dx in (-.09, .09):                                               # half-closed, unimpressed eyes
        E(ax, hx + dx*s, hy - .02*s, .1*s, .08*s, "white", z + .5)
        E(ax, hx + (dx - .015)*s, hy - .005*s, .04*s, .05*s, INK, z + .6)
        ax.add_patch(B.Rectangle((hx + (dx - .06)*s, hy - .075*s), .12*s, .05*s, facecolor=body, zorder=z + .7))
        ax.plot([hx + (dx - .055)*s, hx + (dx + .055)*s], [hy - .025*s, hy - .025*s], color=INK, lw=2.4,
                solid_capstyle="round", zorder=z + .8)
    ax.add_patch(Polygon([(hx - .03*s, hy + .05*s), (hx + .03*s, hy + .05*s), (hx, hy + .085*s)], facecolor=INK, zorder=z + .6))
    curve(ax, [(hx - .07*s, hy + .12*s), (hx - .03*s, hy + .1*s), (hx, hy + .09*s), (hx + .02*s, hy + .1*s)], INK, 2, z + .6)
    for side in (-1, 1):                                                 # whiskers
        for k in (-1, 0, 1):
            ax.plot([hx + side*.1*s, hx + side*.27*s], [hy + .07*s, hy + (.06 + .035*k)*s], color=INK, lw=1.4, zorder=z + .6)

def place_png(ax, path, x, yb, s, z=7):
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    k = s / im.height
    ax.imshow(np.asarray(im), extent=[x - im.width * k / 2, x + im.width * k / 2, yb, yb - s], zorder=z,
              interpolation="lanczos")
