"""A simple map of the block 3 plots: which question each plot answers, and how they grow from each other.

Same look as the animations: white, Carlito, the penguin colours, real penguin data in every icon.
Writes plot_map.png (for the slide) and plot_map.svg.
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from anim_common import G, color, penguins, nests_table, kde

for f in font_manager.findSystemFonts():
    if "Carlito" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Carlito", "svg.fonttype": "none"})

INK, MUTED, GRID = G["ink"], G["muted"], G["grid"]
CARD_BG = "#F6F7F9"
SP = ["Adelie", "Chinstrap", "Gentoo"]
pen = penguins().dropna(subset=["flipper_length_mm", "body_mass_g"])
FL = pen.flipper_length_mm.values
BAR = "#5A7D9A"

fig = plt.figure(figsize=(16, 7))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 16); ax.set_ylim(0, 7); ax.axis("off")

# column layout: (x centre) — card size
CW, CH = 2.7, 2.05
X = {"bar": 1.65, "scatter": 5.0, "hist": 8.65, "kde": 11.95}
HX, HW = 14.85, 1.9
Y_TOP, Y_BOT = 4.3, 1.3


def header(x0, x1, y, text, sub):
    ax.add_patch(FancyBboxPatch((x0, y - 0.28), x1 - x0, 0.56, boxstyle="round,pad=0,rounding_size=0.28",
                                fc=INK, ec="none"))
    ax.text((x0 + x1) / 2, y + 0.02, text, ha="center", va="center", color="white", fontsize=16, weight="bold")
    ax.text((x0 + x1) / 2, y - 0.52, sub, ha="center", va="center", color=MUTED, fontsize=14, style="italic")


def card(xc, yc, name, draw, w=CW, h=CH):
    ax.add_patch(FancyBboxPatch((xc - w / 2, yc - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.14",
                                fc=CARD_BG, ec=GRID, lw=1.5))
    ax.text(xc, yc - h / 2 + 0.24, name, ha="center", va="center", color=INK, fontsize=17, weight="bold")
    # icon area: an inset axes in figure coordinates
    l, b = (xc - w / 2 + 0.25) / 16, (yc - h / 2 + 0.52) / 7
    iax = fig.add_axes([l, b, (w - 0.5) / 16, (h - 0.78) / 7])
    iax.set_facecolor(CARD_BG)
    for s in ("top", "right"):
        iax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        iax.spines[s].set_color(INK); iax.spines[s].set_linewidth(1.2)
    iax.set_xticks([]); iax.set_yticks([])
    draw(iax)


def arrow(p0, p1, label, side="right", rad=0.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>,head_length=7,head_width=4.5", mutation_scale=1.6,
                                 color=MUTED, lw=2, connectionstyle=f"arc3,rad={rad}", shrinkA=4, shrinkB=4))
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    if side == "right":
        ax.text(mx + 0.12, my, label, ha="left", va="center", color=MUTED, fontsize=13.5, style="italic")
    elif side == "left":
        ax.text(mx - 0.12, my, label, ha="right", va="center", color=MUTED, fontsize=13.5, style="italic")
    else:
        ax.text(mx, my + 0.2, label, ha="center", va="bottom", color=MUTED, fontsize=13.5, style="italic")


# ---------------- icons, all from the penguin data ----------------
def i_bar(a):
    c = pen.species.value_counts().reindex(SP)
    a.bar(range(3), c.values, color=[color(s) for s in SP], width=0.62)
    a.set_xlim(-0.6, 2.6)


def i_scatter(a):
    for s in SP:
        d = pen[pen.species == s]
        a.scatter(d.flipper_length_mm, d.body_mass_g, s=5, color=color(s), lw=0)


def i_line(a):
    t = nests_table(2008)
    for s in SP:
        d = t[t.species == s]
        a.plot(d.day, d.nests, "-o", color=color(s), ms=3, lw=1.6)


def i_hist(a):
    a.hist(FL, bins=np.arange(170, 236, 5), color=BAR, ec=CARD_BG, lw=0.8)


def i_kde(a):
    g = np.linspace(165, 240, 300)
    d = kde(FL, g, 4.4, "density")
    a.fill_between(g, d, color=BAR, alpha=0.25, lw=0)
    a.plot(g, d, color=BAR, lw=2)
    a.set_ylim(0, d.max() * 1.15)


def i_box(a):
    bp = a.boxplot([pen.loc[pen.species == s, "flipper_length_mm"] for s in SP], widths=0.5, patch_artist=True,
                   medianprops=dict(color=INK, lw=1.8), whiskerprops=dict(color=INK), capprops=dict(color=INK),
                   flierprops=dict(marker="o", ms=2.5, mec=INK, mfc="none"))
    for p, s in zip(bp["boxes"], SP):
        p.set(facecolor=matplotlib.colors.to_rgba(color(s), 0.35), edgecolor=INK)
    a.set_xticks([])


def i_violin(a, dots=False):
    g = np.linspace(165, 240, 300)
    for k, s in enumerate(SP):
        v = pen.loc[pen.species == s, "flipper_length_mm"].values
        d = kde(v, g, 3, "density")
        keep = (g >= v.min() - 6) & (g <= v.max() + 6)
        w = d[keep] / 0.075 * 0.42
        a.fill_betweenx(g[keep], k - w, k + w, color=color(s), alpha=0.18 if dots else 0.45, lw=0)
        a.plot(k - w, g[keep], color=color(s), lw=1.3); a.plot(k + w, g[keep], color=color(s), lw=1.3)
        if dots:
            rng = np.random.default_rng(k)
            a.scatter(k + rng.uniform(-0.14, 0.14, len(v)), v, s=2.5, color=color(s), lw=0)
    a.set_xlim(-0.6, 2.6)


# ---------------- layout ----------------
header(0.3, 3.0, 6.35, "How many?", "count each category")
header(3.55, 6.45, 6.35, "How do two numbers relate?", "each row is a point")
header(7.2, 15.8, 6.35, "How are the values spread?", "one number column, possibly split by group")

card(X["bar"], Y_TOP, "Bar chart", i_bar)
card(X["scatter"], Y_TOP, "Scatter plot", i_scatter)
card(X["scatter"], Y_BOT, "Line plot", i_line)
card(X["hist"], Y_TOP, "Histogram", i_hist)
card(X["kde"], Y_TOP, "Density plot (KDE)", i_kde)
card(X["hist"], Y_BOT, "Box plot", i_box)
card(X["kde"], Y_BOT, "Violin plot", i_violin)
card(HX, Y_BOT, "Hybrid", lambda a: i_violin(a, dots=True), w=HW)

# arrows: how one plot grows out of another
arrow((X["scatter"], Y_TOP - CH / 2), (X["scatter"], Y_BOT + CH / 2), "join the points\nin order of x", "right")
arrow((X["hist"] + CW / 2, Y_TOP - 0.15), (X["kde"] - CW / 2, Y_TOP - 0.15), "bells\ninstead\nof bins", "top")
arrow((X["hist"], Y_TOP - CH / 2), (X["hist"], Y_BOT + CH / 2), "5 numbers\nper group", "left")
arrow((X["kde"], Y_TOP - CH / 2), (X["kde"], Y_BOT + CH / 2), "on its side,\nmirrored", "right")
arrow((X["kde"] + CW / 2, Y_BOT - 0.15), (HX - HW / 2, Y_BOT - 0.15), "", "top")
ax.text((X["kde"] + CW / 2 + HX - HW / 2) / 2, Y_BOT + 0.05, "layer\ntwo\nplots", ha="center", va="bottom",
        color=MUTED, fontsize=13.5, style="italic")
# box + violin are compared, not derived: a quiet link
ax.plot([X["hist"] + CW / 2, X["kde"] - CW / 2], [Y_BOT, Y_BOT], color=GRID, lw=2, ls=(0, (3, 3)))
ax.text(X["hist"] / 2 + X["kde"] / 2, Y_BOT + 0.18, "summary\nvs shape", ha="center", va="bottom", color=MUTED,
        fontsize=13, style="italic")

fig.savefig("plot_map.png", dpi=150, facecolor="white")
fig.savefig("plot_map.svg", facecolor="white")
print("written plot_map.png / plot_map.svg")
