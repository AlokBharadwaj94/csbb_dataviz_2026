"""Density plot (KDE): how it is built.

Table -> one value: one bell (area 1) -> two values: two bells of area 1/2, added up -> …
-> more and more values: the summed curve settles -> the bell width (bandwidth) changes the curve.
The y-axis is density throughout and does not change.
All choices are read from anim_settings.xlsx (sheets 'KDE' and 'Global').
Render:  manim -qh --fps 30 kde_build.py KDEBuild
"""
import numpy as np
import pandas as pd
from manim import *
from anim_common import (G, settings, cols, T, penguins, fmt, HEADER_NAMES, INK, MUTED, GRID,
                         col_width, nums, texts, kde)

S = settings("KDE")
VC = S["value_column"]
pen = penguins().dropna(subset=[VC]).reset_index(drop=True)
VALS = pen[VC].values.astype(float)
N_TOTAL = len(pen)
N_ONE = int(S["one_by_one"])
N_STEPS = [int(v) for v in nums(S["n_steps"])]
N_SCROLL = 40
BWS = nums(S["bandwidths"])
NOTES = texts(S["bw_notes"])
CURVE = S["curve_color"]

COLS = [(c, HEADER_NAMES.get(c, c), col_width(c)) for c in cols(S["table_columns"])]
CI = {c: k for k, (c, _, _) in enumerate(COLS)}
ROW_H = float(G["row_height"])
TABLE_LEFT = -6.75
HEADER_Y = 2.55
VISIBLE = int(G["visible_rows"])


def nice_step(m):
    for st in (0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20):
        if m / st <= 6:
            return st
    return 50


class KDEBuild(Scene):
    def construct(self):
        # ---------------- table ----------------
        xs, x = [], TABLE_LEFT
        for _, _, w in COLS:
            xs.append(x)
            x += w
        table_right = x
        mid = (TABLE_LEFT + table_right) / 2

        def row_y(i):
            return HEADER_Y - 0.28 - ROW_H * (i + 0.5)

        header = VGroup(*[T(label, G["size_header"], MUTED, BOLD).move_to([x0 + w / 2, HEADER_Y, 0])
                          for (_, label, w), x0 in zip(COLS, xs)]).set_z_index(6)
        hline = Line([TABLE_LEFT, HEADER_Y - 0.28, 0], [table_right, HEADER_Y - 0.28, 0], stroke_color=INK,
                     stroke_width=2).set_z_index(6)
        rows = VGroup(*[VGroup(*[T(fmt(pen.iloc[i][key]), G["size_cell"]).move_to([x0 + w / 2, row_y(i), 0])
                                 for (key, _, w), x0 in zip(COLS, xs)]) for i in range(N_SCROLL)])
        win_top = HEADER_Y - 0.28
        win_bot = row_y(VISIBLE - 1) - ROW_H / 2
        mask_top = Rectangle(width=6.0, height=4, fill_color=G["background"], fill_opacity=1,
                             stroke_width=0).next_to([mid, win_top, 0], UP, buff=0).set_z_index(5)
        mask_bot = Rectangle(width=6.0, height=4, fill_color=G["background"], fill_opacity=1,
                             stroke_width=0).next_to([mid, win_bot, 0], DOWN, buff=0).set_z_index(5)
        bottom_line = Line([TABLE_LEFT, win_bot, 0], [table_right, win_bot, 0], stroke_color=GRID,
                           stroke_width=2).set_z_index(6)
        more = T(f"… {N_TOTAL} rows in total, one row per penguin", G["size_header"], MUTED)
        more.next_to(bottom_line, DOWN, buff=0.22).align_to(bottom_line, LEFT).set_z_index(6)

        # ---------------- axes: density, fixed ----------------
        ax_x0, ax_x1 = 0.9, 6.6
        ax_y0, ax_h = -2.2, 4.7
        xmin, xmax, xstep = float(S["x_min"]), float(S["x_max"]), float(S["x_step"])
        ymax, ystep = float(S["y_max"]), float(S["y_step"])
        grid_x = np.linspace(xmin, xmax, 500)

        def px(v):
            return ax_x0 + (ax_x1 - ax_x0) * (v - xmin) / (xmax - xmin)

        def py(d):
            return ax_y0 + ax_h * d / ymax

        def curve_mob(yvals, col, width, opacity=1.0):
            pts = [[px(a), py(b), 0] for a, b in zip(grid_x, yvals)]
            return VMobject(stroke_color=col, stroke_width=width, stroke_opacity=opacity).set_points_smoothly(pts)

        def area_mob(yvals):
            pts = [[px(a), py(b), 0] for a, b in zip(grid_x, yvals)]
            return Polygon(*([[px(xmin), ax_y0, 0]] + pts + [[px(xmax), ax_y0, 0]]), stroke_width=0,
                           fill_color=CURVE, fill_opacity=0.18).set_z_index(1)

        yaxis = VGroup()
        for v in np.arange(0, ymax + 1e-12, ystep):
            yaxis.add(Line([ax_x0, py(v), 0], [ax_x1, py(v), 0], stroke_color=GRID, stroke_width=1.5))
            yaxis.add(T(f"{v:g}", G["size_axis"], MUTED).next_to([ax_x0, py(v), 0], LEFT, buff=0.15))
        xaxis = Line([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0], stroke_color=INK, stroke_width=2.5).set_z_index(4)
        xticks = VGroup(*[T(int(v), G["size_axis"], MUTED).move_to([px(v), ax_y0 - 0.28, 0])
                          for v in np.arange(np.ceil(xmin / xstep) * xstep, xmax + 1e-9, xstep)])
        xtitle = T(S["x_label"], G["size_axis_label"], MUTED).move_to([(ax_x0 + ax_x1) / 2, ax_y0 - 0.75, 0])
        ytitle = T(S["y_label"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to([ax_x0 - 0.95, ax_y0 + ax_h / 2, 0])

        def swap_caption(old, text, rt=0.5):
            new = T(text, G["size_caption"]).move_to([0, -3.55, 0]).set_z_index(7)
            self.play(*([FadeOut(old)] if old else []), FadeIn(new), run_time=rt)
            return new

        bw0 = BWS[0]

        def bell(v, bw):
            return np.exp(-0.5 * ((grid_x - v) / bw) ** 2) / (bw * np.sqrt(2 * np.pi))

        # ---------------- 1. table + axes ----------------
        self.add(mask_top, mask_bot)
        self.play(FadeIn(header), Create(hline), FadeIn(rows[:VISIBLE + 2]), FadeIn(bottom_line), FadeIn(more),
                  run_time=1.0)
        self.add(rows[VISIBLE + 2:])
        self.play(FadeIn(yaxis), FadeIn(xaxis), FadeIn(xticks), FadeIn(xtitle), FadeIn(ytitle), run_time=1.0)
        kv = CI[VC]
        vbox = Rectangle(width=COLS[kv][2] - 0.08, height=(win_top - win_bot) + 0.55, stroke_color=INK,
                         stroke_width=3, fill_opacity=0)
        vbox.move_to([xs[kv] + COLS[kv][2] / 2, (win_top + 0.55 + win_bot) / 2, 0]).set_z_index(7)
        caption = swap_caption(None, S["caption_1"].format(col=HEADER_NAMES.get(VC, VC)))
        self.play(Create(vbox), run_time=0.8)

        # ---------------- 2. one value at a time: bells of area 1/n, added up ----------------
        band = Rectangle(width=table_right - TABLE_LEFT, height=ROW_H, fill_color=G["row_highlight"],
                         fill_opacity=1, stroke_width=0).set_z_index(-1)
        n_lab_pos = [ax_x1 - 0.8, py(ymax) + 0.3, 0]
        n_label = None
        bells, ticks = [], []
        sum_curve, area = None, None
        for i in range(N_ONE):
            n = i + 1
            v = VALS[i]
            band.move_to([mid, row_y(i), 0])
            if i == 0:
                self.play(FadeIn(band), run_time=0.25)
            else:
                self.play(band.animate.move_to([mid, row_y(i), 0]), run_time=0.3)
            caption = swap_caption(caption, S["caption_2"] if n == 1 else S["caption_n"].format(n=n), rt=0.4)
            cp = rows[i][kv].copy().set_z_index(9)
            tick = Line([px(v), ax_y0, 0], [px(v), ax_y0 + 0.18, 0], stroke_color=INK, stroke_width=2.5).set_z_index(5)
            self.play(Transform(cp, tick), run_time=G["step_time_slow"])
            self.remove(cp)
            self.add(tick)
            ticks.append(tick)
            # earlier bells shrink to area 1/n, the new one appears with area 1/n
            new_b = curve_mob(bell(v, bw0) / n, CURVE, 2.5, 0.9).set_z_index(2)
            shrink = [Transform(b, curve_mob(bell(VALS[k], bw0) / n, CURVE, 2.5, 0.9).set_z_index(2))
                      for k, b in enumerate(bells)]
            self.play(*shrink, Create(new_b), *( [FadeOut(sum_curve), FadeOut(area)] if sum_curve else []), run_time=1.0)
            bells.append(new_b)
            total = sum(bell(VALS[k], bw0) for k in range(n)) / n
            sum_curve = curve_mob(total, CURVE, 6).set_z_index(3)
            area = area_mob(total)
            self.play(Create(sum_curve), FadeIn(area), run_time=0.6 if n == 1 else 1.2)
            area_lab = T("area = 1", G["size_axis_label"], CURVE, BOLD).move_to(
                [px(np.mean(VALS[:n])), py(total.max()) + 0.3, 0])
            self.play(FadeIn(area_lab), run_time=0.4)
            self.wait(1.0)
            self.play(FadeOut(area_lab), run_time=0.3)
        self.play(FadeOut(band), run_time=0.2)

        # ---------------- 3. more and more values ----------------
        caption = swap_caption(caption, S["caption_more"])
        faint = VGroup(*bells)
        prev_n = N_ONE
        for n in N_STEPS:
            new_ticks = VGroup(*[Line([px(v), ax_y0, 0], [px(v), ax_y0 + 0.18, 0], stroke_color=INK, stroke_width=1.5)
                                 for v in VALS[prev_n:n]]).set_z_index(5)
            new_faint = VGroup(*[curve_mob(bell(v, bw0) / n, CURVE, 1.2, 0.45) for v in VALS[:n]]).set_z_index(2)
            total = kde(VALS[:n], grid_x, bw0, "density")
            lab = T(f"n = {n}", G["size_axis_label"] + 4, INK, BOLD).move_to(n_lab_pos)
            shift = ROW_H * max(0, min(n, N_SCROLL) - VISIBLE)
            cur_shift = rows[0].get_center()[1] - row_y(0)
            self.play(FadeIn(new_ticks, lag_ratio=0.05), ReplacementTransform(faint, new_faint),
                      Transform(sum_curve, curve_mob(total, CURVE, 6).set_z_index(3)),
                      Transform(area, area_mob(total)),
                      rows.animate.shift(UP * (shift - cur_shift)),
                      *( [Transform(n_label, lab)] if n_label else [FadeIn(lab)] ),
                      run_time=1.4)
            if n_label is None:
                n_label = lab
            faint = new_faint
            prev_n = n
            self.wait(0.8)
        self.play(FadeOut(faint), FadeOut(vbox), run_time=0.6)
        self.wait(0.6)

        # ---------------- 4. bandwidth ----------------
        n_ex = int(S["example_points"])
        ex_vals = np.quantile(VALS, np.linspace(0.15, 0.85, n_ex))
        f_ex = 0.85 * ymax * min(BWS) * np.sqrt(2 * np.pi)   # enlarged: the narrowest example bell reaches 85% of the axis

        def examples(bw):
            return VGroup(*[curve_mob(bell(v, bw) * f_ex, CURVE, 2.5, 0.9) for v in ex_vals]).set_z_index(2)

        ex_note = T("example bells (enlarged)", G["size_axis"], MUTED).move_to([ax_x1 - 1.3, py(ymax) - 0.25, 0])
        ex = examples(bw0)
        self.play(Create(ex), FadeIn(ex_note), run_time=1.0)
        for j in range(1, len(BWS)):
            bw = BWS[j]
            caption = swap_caption(caption, S["caption_bw"].format(bw=f"{bw:g}", what=NOTES[j] if j < len(NOTES) else ""))
            tc = kde(VALS, grid_x, bw, "density")
            self.play(Transform(sum_curve, curve_mob(tc, CURVE, 6).set_z_index(3)), Transform(area, area_mob(tc)),
                      Transform(ex, examples(bw)), run_time=1.8)
            self.wait(2.2 if j < len(BWS) - 1 else G["end_hold"])
