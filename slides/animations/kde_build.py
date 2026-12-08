"""Density plot (KDE): how it is built.

Table -> each value gets a small bell curve -> the bells are added up -> count vs density on y
-> the bell width (bandwidth) changes the curve.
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
N_SLOW = int(G["slow_rows"])
N_FAST_AFTER = int(G["slow_rows_fast_after"])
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

        # ---------------- axes ----------------
        ax_x0, ax_x1 = 0.9, 6.6
        ax_y0, ax_h = -2.2, 4.7
        xmin, xmax, xstep = float(S["x_min"]), float(S["x_max"]), float(S["x_step"])
        grid_x = np.linspace(xmin, xmax, 500)
        k = ValueTracker(1 / float(S["y_max_build"]))   # y zoom: screen height per count unit = ax_h * k
        mode = {"density": False}

        def px(v):
            return ax_x0 + (ax_x1 - ax_x0) * (v - xmin) / (xmax - xmin)

        def curve_mob(yvals, col, width, opacity=1.0):
            pts = [[px(a), ax_y0 + ax_h * b, 0] for a, b in zip(grid_x, yvals)]
            return VMobject(stroke_color=col, stroke_width=width, stroke_opacity=opacity).set_points_smoothly(pts)

        def make_yaxis():
            g = VGroup()
            top_count = 1 / k.get_value()
            if mode["density"]:
                top = top_count / N_TOTAL
                st = nice_step(top)
                for v in np.arange(0, top + 1e-12, st):
                    y = ax_y0 + ax_h * (v * N_TOTAL) * k.get_value()
                    g.add(Line([ax_x0, y, 0], [ax_x1, y, 0], stroke_color=GRID, stroke_width=1.5))
                    g.add(T(f"{v:g}", G["size_axis"], MUTED).next_to([ax_x0, y, 0], LEFT, buff=0.15))
            else:
                st = nice_step(top_count)
                for v in np.arange(0, top_count + 1e-9, st):
                    y = ax_y0 + ax_h * v * k.get_value()
                    g.add(Line([ax_x0, y, 0], [ax_x1, y, 0], stroke_color=GRID, stroke_width=1.5))
                    g.add(T(f"{v:g}", G["size_axis"], MUTED).next_to([ax_x0, y, 0], LEFT, buff=0.15))
            return g

        yaxis = always_redraw(make_yaxis)
        xaxis = Line([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0], stroke_color=INK, stroke_width=2.5).set_z_index(4)
        xticks = VGroup(*[T(int(v), G["size_axis"], MUTED).move_to([px(v), ax_y0 - 0.28, 0])
                          for v in np.arange(np.ceil(xmin / xstep) * xstep, xmax + 1e-9, xstep)])
        xtitle = T(S["x_label"], G["size_axis_label"], MUTED).move_to([(ax_x0 + ax_x1) / 2, ax_y0 - 0.75, 0])
        ytitle_c = T(S["y_label_count"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to([ax_x0 - 1.0, ax_y0 + ax_h / 2, 0])
        ytitle_d = T(S["y_label_density"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to(ytitle_c)

        def swap_caption(old, text, rt=0.5):
            new = T(text, G["size_caption"]).move_to([0, -3.55, 0]).set_z_index(7)
            self.play(*([FadeOut(old)] if old else []), FadeIn(new), run_time=rt)
            return new

        bw0 = BWS[0]

        def bell(v, bw):
            """One penguin's bell, in count units (area 1), drawn at the current zoom."""
            return np.exp(-0.5 * ((grid_x - v) / bw) ** 2) / (bw * np.sqrt(2 * np.pi))

        def bell_mob(v, bw, opacity=0.9, width=2.5):
            def f():
                return curve_mob(bell(v, bw) * k.get_value(), CURVE, width, opacity).set_z_index(2)
            return always_redraw(f)

        # ---------------- 1. table + axes ----------------
        self.add(mask_top, mask_bot)
        self.play(FadeIn(header), Create(hline), FadeIn(rows[:VISIBLE + 2]), FadeIn(bottom_line), FadeIn(more),
                  run_time=1.0)
        self.add(rows[VISIBLE + 2:])
        self.play(FadeIn(yaxis), FadeIn(xaxis), FadeIn(xticks), FadeIn(xtitle), FadeIn(ytitle_c), run_time=1.0)
        kv = CI[VC]
        vbox = Rectangle(width=COLS[kv][2] - 0.08, height=(win_top - win_bot) + 0.55, stroke_color=INK,
                         stroke_width=3, fill_opacity=0)
        vbox.move_to([xs[kv] + COLS[kv][2] / 2, (win_top + 0.55 + win_bot) / 2, 0]).set_z_index(7)
        caption = swap_caption(None, S["caption_1"].format(col=HEADER_NAMES.get(VC, VC)))
        self.play(Create(vbox), run_time=0.8)
        caption = swap_caption(caption, S["caption_2"].format(bw=f"{bw0:g}"))

        # ---------------- 2. one value at a time: tick on the axis, then its bell ----------------
        band = Rectangle(width=table_right - TABLE_LEFT, height=ROW_H, fill_color=G["row_highlight"],
                         fill_opacity=1, stroke_width=0).set_z_index(-1)
        ticks, bells = [], []
        for i in range(N_SLOW):
            fast = i >= N_FAST_AFTER
            v = VALS[i]
            if i == 0:
                band.move_to([mid, row_y(i), 0])
                self.play(FadeIn(band), run_time=0.25)
            else:
                self.play(band.animate.move_to([mid, row_y(i), 0]), run_time=0.15 if fast else 0.3)
            cp = rows[i][kv].copy().set_z_index(9)
            tick = Line([px(v), ax_y0, 0], [px(v), ax_y0 + 0.18, 0], stroke_color=INK, stroke_width=2.5).set_z_index(5)
            self.play(Transform(cp, tick), run_time=G["step_time_fast"] if fast else G["step_time_slow"])
            self.remove(cp)
            self.add(tick)
            b = bell_mob(v, bw0)
            self.play(Create(b), run_time=0.3 if fast else 0.6)
            ticks.append(tick)
            bells.append(b)
            if i == 0:
                self.wait(0.3)

        # ---------------- 3. the rest, fast; zoom out ----------------
        self.play(FadeOut(band), run_time=0.2)
        caption = swap_caption(caption, S["caption_3"].format(N=N_TOTAL), rt=0.4)
        # the other bells are drawn as one faint bundle (hundreds of curves)
        rest_ticks = VGroup(*[Line([px(v), ax_y0, 0], [px(v), ax_y0 + 0.18, 0], stroke_color=INK, stroke_width=1.5)
                              for v in VALS[N_SLOW:]]).set_z_index(5)
        rest_bells = VGroup(*[curve_mob(bell(v, bw0), CURVE, 1.2, 0.35) for v in VALS[N_SLOW:]])
        rest_bells.set_z_index(1)
        total_count = kde(VALS, grid_x, bw0, "count")
        k_end = 1 / (total_count.max() * 1.15)
        rest_bells.stretch(k_end, dim=1, about_point=[0, ax_y0, 0])
        self.play(rows.animate.shift(UP * ROW_H * (N_SCROLL - VISIBLE - 1)),
                  k.animate.set_value(k_end),
                  LaggedStart(*[FadeIn(t) for t in rest_ticks], lag_ratio=0.01),
                  LaggedStart(*[FadeIn(b) for b in rest_bells], lag_ratio=0.01),
                  run_time=G["fast_forward_time"], rate_func=rate_functions.ease_in_out_sine)
        self.play(FadeOut(vbox), run_time=0.3)

        # ---------------- 4. add them up ----------------
        caption = swap_caption(caption, S["caption_4"])
        sum_curve = curve_mob(total_count * k_end, CURVE, 6).set_z_index(3)
        self.play(Create(sum_curve), rest_bells.animate.set_stroke(opacity=0.12),
                  *[b.animate.set_stroke(opacity=0.12) for b in bells], run_time=2.2)
        self.wait(0.5)

        # ---------------- 5. count vs density ----------------
        caption = swap_caption(caption, S["caption_5"].format(N=N_TOTAL))
        area_c = sum_curve.copy()
        fill_pts = [[px(a), ax_y0 + ax_h * b * k_end, 0] for a, b in zip(grid_x, total_count)]
        area = Polygon(*([[px(xmin), ax_y0, 0]] + fill_pts + [[px(xmax), ax_y0, 0]]), stroke_width=0,
                       fill_color=CURVE, fill_opacity=0.2).set_z_index(1)
        self.play(FadeIn(area), run_time=0.6)
        self.wait(1.5)
        caption = swap_caption(caption, S["caption_6"])
        old_axis = make_yaxis()
        self.remove(yaxis)
        mode["density"] = True
        new_axis = make_yaxis()
        self.add(old_axis)
        self.play(FadeOut(old_axis), FadeIn(new_axis), FadeOut(ytitle_c), FadeIn(ytitle_d), run_time=1.0)
        self.remove(new_axis)
        self.add(yaxis)
        self.wait(1.5)
        self.play(FadeOut(area), FadeOut(rest_bells), *[FadeOut(b) for b in bells], run_time=0.6)

        # ---------------- 6. bandwidth ----------------
        n_ex = int(S["example_points"])
        ex_vals = np.quantile(VALS, np.linspace(0.15, 0.85, n_ex))

        f_ex = 0.85 * min(BWS) * np.sqrt(2 * np.pi)   # enlarge: the narrowest example bell reaches 85% of the plot height

        def examples(bw, kk=None):
            return VGroup(*[curve_mob(bell(v, bw) * f_ex, CURVE, 2.5, 0.9) for v in ex_vals]).set_z_index(2)

        ex_note = T("example bells (enlarged)", G["size_axis"], MUTED).move_to([ax_x1 - 1.3, ax_y0 + ax_h + 0.25, 0])
        ex = examples(BWS[0], k_end)
        self.play(Create(ex), FadeIn(ex_note), run_time=1.0)
        cur = sum_curve
        for j in range(1, len(BWS)):
            bw = BWS[j]
            caption = swap_caption(caption, S["caption_bw"].format(bw=f"{bw:g}", what=NOTES[j] if j < len(NOTES) else ""))
            tc = kde(VALS, grid_x, bw, "count")
            kn = 1 / (tc.max() * 1.15)
            new_sum = curve_mob(tc * kn, CURVE, 6).set_z_index(3)
            self.play(Transform(cur, new_sum), Transform(ex, examples(bw, kn)), k.animate.set_value(kn), run_time=1.8)
            self.wait(2.2 if j < len(BWS) - 1 else G["end_hold"])
