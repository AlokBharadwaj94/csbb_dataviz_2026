"""Violin plot: how it is built.

Density curve of one group (as in the KDE animation) -> turn it on its side -> mirror it: a violin
-> the next groups get their violins -> the bell width (bandwidth) changes all violins together.
All choices are read from anim_settings.xlsx (sheets 'Violin' and 'Global').
Render:  manim -qh --fps 30 violin_build.py ViolinBuild
"""
import numpy as np
import pandas as pd
from manim import *
from anim_common import (G, settings, cols, color, T, penguins, fmt, HEADER_NAMES, INK, MUTED, GRID,
                         col_width, nums, texts, kde)

S = settings("Violin")
VC, HUE = S["value_column"], S["group_column"]
GROUPS = texts(S["group_order"])
pen = penguins().dropna(subset=[VC]).reset_index(drop=True)
DATA = {g: pen.loc[pen[HUE] == g, VC].values.astype(float) for g in GROUPS}
BWS = nums(S["bandwidths"])
NOTES = texts(S["bw_notes"])
FILL = float(S["fill_opacity"])

COLS = [(c, HEADER_NAMES.get(c, c), col_width(c)) for c in cols(S["table_columns"])]
CI = {c: k for k, (c, _, _) in enumerate(COLS)}
ROW_H = float(G["row_height"])
TABLE_LEFT = -6.75
HEADER_Y = 2.55
VISIBLE = int(G["visible_rows"])

VMIN, VMAX, VSTEP = float(S["v_min"]), float(S["v_max"]), float(S["v_step"])
GRIDV = np.linspace(VMIN, VMAX, 400)
HALF = 0.85                       # widest half-violin (manim units)


def profile(g, bw):
    """Density of one group on GRIDV, cut 2 bandwidths beyond its data (like seaborn's cut=2)."""
    v = DATA[g]
    d = kde(v, GRIDV, bw, "density")
    keep = (GRIDV >= v.min() - 2 * bw) & (GRIDV <= v.max() + 2 * bw)
    return GRIDV[keep], d[keep]


def scale_for(bw):
    return HALF / max(profile(g, bw)[1].max() for g in GROUPS)


class ViolinBuild(Scene):
    def construct(self):
        # ---------------- table ----------------
        xs, x = [], TABLE_LEFT
        for _, _, w in COLS:
            xs.append(x)
            x += w
        table_right = x

        def row_y(i):
            return HEADER_Y - 0.28 - ROW_H * (i + 0.5)

        header = VGroup(*[T(label, G["size_header"], MUTED, BOLD).move_to([x0 + w / 2, HEADER_Y, 0])
                          for (_, label, w), x0 in zip(COLS, xs)])
        hline = Line([TABLE_LEFT, HEADER_Y - 0.28, 0], [table_right, HEADER_Y - 0.28, 0], stroke_color=INK, stroke_width=2)
        rows = VGroup(*[VGroup(*[T(fmt(pen.iloc[i][key]), G["size_cell"]).move_to([x0 + w / 2, row_y(i), 0])
                                 for (key, _, w), x0 in zip(COLS, xs)]) for i in range(VISIBLE)])
        win_bot = row_y(VISIBLE - 1) - ROW_H / 2
        bottom_line = Line([TABLE_LEFT, win_bot, 0], [table_right, win_bot, 0], stroke_color=GRID, stroke_width=2)
        more = T(f"… {len(pen)} rows in total, one row per penguin", G["size_header"], MUTED)
        more.next_to(bottom_line, DOWN, buff=0.22).align_to(bottom_line, LEFT)

        def tint(g):
            k = CI[HUE]
            return [rows[i][k].animate.set_color(color(g)) for i in range(VISIBLE) if pen[HUE].iloc[i] == g]

        # ---------------- final layout: vertical value axis, one slot per group ----------------
        ax_x0, ax_x1 = 0.7, 6.6
        ax_y0, ax_y1 = -2.2, 2.5
        L = ax_y1 - ax_y0
        slot_w = (ax_x1 - ax_x0) / len(GROUPS)
        cx = {g: ax_x0 + slot_w * (k + 0.5) for k, g in enumerate(GROUPS)}

        def vy(v):
            return ax_y0 + L * (v - VMIN) / (VMAX - VMIN)

        def violin(g, bw, sc, side="both"):
            vv, d = profile(g, bw)
            w = d * sc
            right = [[cx[g] + a, vy(b), 0] for a, b in zip(w, vv)]
            left = [[cx[g] - a, vy(b), 0] for a, b in zip(w, vv)]
            if side == "left":
                pts = [[cx[g], vy(vv[0]), 0]] + left + [[cx[g], vy(vv[-1]), 0]]
            else:
                pts = left + right[::-1]
            return Polygon(*pts, stroke_color=color(g), stroke_width=3, fill_color=color(g), fill_opacity=FILL)

        vgrid = VGroup(*[Line([ax_x0, vy(v), 0], [ax_x1, vy(v), 0], stroke_color=GRID, stroke_width=1.5)
                         for v in np.arange(np.ceil(VMIN / VSTEP) * VSTEP, VMAX + 1e-9, VSTEP)])
        vticks = VGroup(*[T(int(v), G["size_axis"], MUTED).next_to([ax_x0, vy(v), 0], LEFT, buff=0.15)
                          for v in np.arange(np.ceil(VMIN / VSTEP) * VSTEP, VMAX + 1e-9, VSTEP)])
        vaxis = Line([ax_x0, ax_y0, 0], [ax_x0, ax_y1, 0], stroke_color=INK, stroke_width=2.5)
        vtitle = T(S["value_label"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to([ax_x0 - 0.85, (ax_y0 + ax_y1) / 2, 0])
        glabels = {g: T(g, G["size_axis_label"], color(g), BOLD).move_to([cx[g], ax_y0 - 0.35, 0]) for g in GROUPS}

        # ---------------- start layout: horizontal axis, same length, so the curve fits after turning ----------------
        h_y = -1.4
        h_x0 = 1.4
        h_mid = np.array([h_x0 + L / 2, h_y, 0])

        def hx(v):
            return h_x0 + L * (v - VMIN) / (VMAX - VMIN)

        haxis = Line([h_x0, h_y, 0], [h_x0 + L, h_y, 0], stroke_color=INK, stroke_width=2.5)
        hticks = VGroup(*[T(int(v), G["size_axis"], MUTED).move_to([hx(v), h_y - 0.28, 0])
                          for v in np.arange(np.ceil(VMIN / VSTEP) * VSTEP, VMAX + 1e-9, VSTEP)])
        htitle = T(S["value_label"], G["size_axis_label"], MUTED).move_to([h_mid[0], h_y - 0.75, 0])

        def swap_caption(old, text, rt=0.5):
            new = T(text, G["size_caption"]).move_to([0, -3.55, 0])
            self.play(*([FadeOut(old)] if old else []), FadeIn(new), run_time=rt)
            return new

        bw0 = BWS[0]
        sc0 = scale_for(bw0)
        g0 = GROUPS[0]

        # ---------------- 1. the first group's density curve ----------------
        self.play(FadeIn(header), Create(hline), FadeIn(rows), FadeIn(bottom_line), FadeIn(more), run_time=1.0)
        caption = swap_caption(None, S["caption_1"].format(g=g0))
        self.play(*tint(g0), FadeIn(haxis), FadeIn(hticks), FadeIn(htitle), run_time=0.8)
        vv, d = profile(g0, bw0)
        rug = VGroup(*[Line([hx(v), h_y, 0], [hx(v), h_y + 0.15, 0], stroke_color=color(g0), stroke_width=1.5)
                       for v in DATA[g0]])
        half = Polygon(*([[hx(vv[0]), h_y, 0]] + [[hx(a), h_y + b * sc0, 0] for a, b in zip(vv, d)] + [[hx(vv[-1]), h_y, 0]]),
                       stroke_color=color(g0), stroke_width=3, fill_color=color(g0), fill_opacity=FILL)
        self.play(LaggedStart(*[FadeIn(t) for t in rug], lag_ratio=0.01), run_time=1.0)
        self.play(Create(half), run_time=1.5)
        self.wait(0.8)

        # ---------------- 2. turn it on its side ----------------
        caption = swap_caption(caption, S["caption_2"])
        self.play(FadeOut(rug), FadeOut(hticks), FadeOut(htitle), run_time=0.4)
        grp = VGroup(half, haxis)
        self.play(Rotate(grp, PI / 2, about_point=h_mid), run_time=1.4)
        # the curve goes to its slot; the axis becomes the value axis
        target_half = violin(g0, bw0, sc0, side="left")
        self.play(Transform(half, target_half), Transform(haxis, vaxis), FadeIn(vgrid), FadeIn(vticks),
                  FadeIn(vtitle), FadeIn(glabels[g0]), run_time=1.4)

        # ---------------- 3. mirror it ----------------
        caption = swap_caption(caption, S["caption_3"])
        mirror = half.copy()
        self.play(mirror.animate.flip(UP, about_point=[cx[g0], 0, 0]), run_time=1.2)
        full = violin(g0, bw0, sc0)
        self.remove(half, mirror)
        self.add(full)
        violins = {g0: full}
        self.wait(0.8)

        # ---------------- 4. the other groups ----------------
        for g in GROUPS[1:]:
            caption = swap_caption(caption, S["caption_4"].format(g=g))
            h = violin(g, bw0, sc0, side="left")
            self.play(*tint(g), FadeIn(glabels[g]), Create(h), run_time=1.2)
            m = h.copy()
            self.play(m.animate.flip(UP, about_point=[cx[g], 0, 0]), run_time=0.9)
            f = violin(g, bw0, sc0)
            self.remove(h, m)
            self.add(f)
            violins[g] = f
            self.wait(0.4)
        n_lab = T(f"N = {len(pen)} penguins", G["size_cell"], MUTED).move_to([ax_x1 - 0.95, ax_y1 + 0.3, 0])
        self.play(FadeIn(n_lab), run_time=0.4)
        self.wait(0.8)

        # ---------------- 5. bandwidth, all violins together ----------------
        for j in range(1, len(BWS)):
            bw = BWS[j]
            caption = swap_caption(caption, S["caption_bw"].format(bw=f"{bw:g}", what=NOTES[j] if j < len(NOTES) else ""))
            sc = scale_for(bw)
            self.play(*[Transform(violins[g], violin(g, bw, sc)) for g in GROUPS], run_time=1.8)
            self.wait(2.2 if j < len(BWS) - 1 else G["end_hold"])
