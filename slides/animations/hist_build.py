"""Histogram: how it is built.

Table (species, flipper) -> a new 'bin' column is added and filled -> each row adds one to its bin
(like the bar chart) -> then the bin width changes: the bin column and the bars change with it.

All choices are read from anim_settings.xlsx (sheets 'Histogram' and 'Global').
Render:  manim -qh --fps 30 hist_build.py HistBuild
"""
import numpy as np
import pandas as pd
from manim import *
from anim_common import (G, settings, cols, T, penguins, fmt, HEADER_NAMES, INK, MUTED, GRID,
                         col_width, nums)

S = settings("Histogram")
VC = S["value_column"]
pen = penguins().dropna(subset=[VC]).reset_index(drop=True)
VALS = pen[VC].values.astype(float)
N_TOTAL = len(pen)
N_SLOW = int(G["slow_rows"])
N_FAST_AFTER = int(G["slow_rows_fast_after"])
N_SCROLL = 40
WIDTHS = nums(S["bin_widths"])
STARTS = nums(S["bin_starts"])
YMAXES = nums(S["y_max"])
BAR = S["bar_color"]

COLS = [(c, HEADER_NAMES.get(c, c), col_width(c)) for c in cols(S["table_columns"])] + [("bin", "bin", col_width("bin"))]
CI = {c: k for k, (c, _, _) in enumerate(COLS)}
ROW_H = float(G["row_height"])
TABLE_LEFT = -6.75
HEADER_Y = 2.55
VISIBLE = int(G["visible_rows"])


def bin_index(v, w, start):
    return int(np.floor((v - start) / w))


def bin_label(v, w, start):
    k = bin_index(v, w, start)
    lo = start + k * w
    return f"{lo:g}–{lo + w:g}"


def edges(w, start):
    hi = VALS.max()
    e = np.arange(start, hi + w + 1e-9, w)
    return e[e <= max(hi + w, start + w)]


def counts(w, start):
    e = edges(w, start)
    c, _ = np.histogram(VALS, e)
    return e, c


class HistBuild(Scene):
    def construct(self):
        # ---------------- table (left) ----------------
        xs, x = [], TABLE_LEFT
        for _, _, w in COLS:
            xs.append(x)
            x += w
        table_right = x
        table_right_nobin = xs[CI["bin"]]
        mid = (TABLE_LEFT + table_right) / 2

        def row_y(i):
            return HEADER_Y - 0.28 - ROW_H * (i + 0.5)

        def cell_pos(i, key):
            k = CI[key]
            return [xs[k] + COLS[k][2] / 2, row_y(i), 0]

        header = VGroup(*[T(label, G["size_header"], MUTED, BOLD).move_to([x0 + w / 2, HEADER_Y, 0])
                          for (_, label, w), x0 in zip(COLS, xs)]).set_z_index(6)
        bin_header = header[CI["bin"]]
        hline = Line([TABLE_LEFT, HEADER_Y - 0.28, 0], [table_right_nobin, HEADER_Y - 0.28, 0],
                     stroke_color=INK, stroke_width=2).set_z_index(6)
        rows = VGroup()
        for i in range(N_SCROLL):
            r = pen.iloc[i]
            rows.add(VGroup(*[T(fmt(r[key]), G["size_cell"]).move_to(cell_pos(i, key))
                              for key, _, _ in COLS if key != "bin"]))
        win_top = HEADER_Y - 0.28
        win_bot = row_y(VISIBLE - 1) - ROW_H / 2
        mask_top = Rectangle(width=6.6, height=4, fill_color=G["background"], fill_opacity=1,
                             stroke_width=0).next_to([mid, win_top, 0], UP, buff=0).set_z_index(5)
        mask_bot = Rectangle(width=6.6, height=4, fill_color=G["background"], fill_opacity=1,
                             stroke_width=0).next_to([mid, win_bot, 0], DOWN, buff=0).set_z_index(5)
        bottom_line = Line([TABLE_LEFT, win_bot, 0], [table_right_nobin, win_bot, 0],
                           stroke_color=GRID, stroke_width=2).set_z_index(6)
        more = T(f"… {N_TOTAL} rows in total, one row per penguin", G["size_header"], MUTED)
        more.next_to(bottom_line, DOWN, buff=0.22).align_to(bottom_line, LEFT).set_z_index(6)

        # ---------------- axes (right) ----------------
        ax_x0, ax_x1 = 1.3, 6.6
        ax_y0, ax_h = -2.2, 4.7
        xmin, xmax, xstep = float(S["x_min"]), float(S["x_max"]), float(S["x_step"])
        ymax = ValueTracker(float(S["y_max_build"]))

        def px(v):
            return ax_x0 + (ax_x1 - ax_x0) * (v - xmin) / (xmax - xmin)

        def yp(v, top=None):
            return ax_y0 + ax_h * v / (top if top else ymax.get_value())

        def nice_step(m):
            for st in (1, 2, 5, 10, 20, 25, 50, 100):
                if m / st <= 8:
                    return st
            return 100

        def make_yaxis():
            g = VGroup()
            m = ymax.get_value()
            st = nice_step(m)
            for v in np.arange(0, m + 1e-6, st):
                y = yp(v)
                g.add(Line([ax_x0, y, 0], [ax_x1, y, 0], stroke_color=GRID, stroke_width=1.5))
                g.add(T(int(v), G["size_axis"], MUTED).next_to([ax_x0, y, 0], LEFT, buff=0.15))
            return g

        yaxis = always_redraw(make_yaxis)
        xticks = VGroup(*[T(int(v), G["size_axis"], MUTED).move_to([px(v), ax_y0 - 0.28, 0])
                          for v in np.arange(xmin, xmax + 1e-9, xstep)])
        xaxis = Line([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0], stroke_color=INK, stroke_width=2.5).set_z_index(4)
        xtitle = T(S["x_label"], G["size_axis_label"], MUTED).move_to([(ax_x0 + ax_x1) / 2, ax_y0 - 0.75, 0])
        ytitle = T(S["y_label"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to([ax_x0 - 0.95, ax_y0 + ax_h / 2, 0])

        def swap_caption(old, text, rt=0.5):
            new = T(text, G["size_caption"]).move_to([0, -3.55, 0]).set_z_index(7)
            self.play(*([FadeOut(old)] if old else []), FadeIn(new), run_time=rt)
            return new

        def edge_lines(w, start):
            if len(edges(w, start)) > 30:   # very narrow bins: edge lines would just look like hatching
                return VGroup()
            return VGroup(*[DashedLine([px(e), ax_y0, 0], [px(e), ax_y0 + ax_h, 0], stroke_color=MUTED,
                                       stroke_width=1.5, dash_length=0.07) for e in edges(w, start)])

        def static_bars(w, start, top):
            e, c = counts(w, start)
            g = VGroup()
            for k, n in enumerate(c):
                h = max(ax_h * n / top, 0.0001)
                g.add(Rectangle(width=px(e[k + 1]) - px(e[k]), height=h, fill_color=BAR, fill_opacity=1,
                                stroke_color=G["background"], stroke_width=2).move_to([(px(e[k]) + px(e[k + 1])) / 2, ax_y0 + h / 2, 0]))
            return g.set_z_index(2)

        # ---------------- 1. table and empty plot ----------------
        self.add(mask_top, mask_bot)
        hdr_nobin = VGroup(*[h for k, h in enumerate(header) if k != CI["bin"]])
        self.play(FadeIn(hdr_nobin), Create(hline), FadeIn(rows[:VISIBLE + 2]), FadeIn(bottom_line),
                  FadeIn(more), run_time=1.0)
        self.add(rows[VISIBLE + 2:])
        self.play(FadeIn(yaxis), FadeIn(xaxis), FadeIn(xticks), FadeIn(xtitle), FadeIn(ytitle), run_time=1.0)

        # ---------------- 2. choose the column ----------------
        k = CI[VC]
        vbox = Rectangle(width=COLS[k][2] - 0.08, height=(win_top - win_bot) + 0.55, stroke_color=INK,
                         stroke_width=3, fill_opacity=0)
        vbox.move_to([xs[k] + COLS[k][2] / 2, (win_top + 0.55 + win_bot) / 2, 0]).set_z_index(7)
        caption = swap_caption(None, S["caption_1"].format(col=HEADER_NAMES.get(VC, VC)))
        self.play(Create(vbox), run_time=0.8)
        self.wait(0.4)

        # ---------------- 3. add the empty bin column, cut the axis into bins ----------------
        w0, s0 = WIDTHS[0], STARTS[0]
        caption = swap_caption(caption, S["caption_2"].format(w=f"{w0:g}"))
        kb = CI["bin"]
        bin_frame = Rectangle(width=COLS[kb][2] - 0.08, height=(win_top - win_bot) + 0.55, stroke_color=MUTED,
                              stroke_width=2, fill_color=G["row_highlight"], fill_opacity=0.25)
        bin_frame.move_to([xs[kb] + COLS[kb][2] / 2, (win_top + 0.55 + win_bot) / 2, 0]).set_z_index(-2)
        new_rules = VGroup(Line([table_right_nobin, win_top, 0], [table_right, win_top, 0], stroke_color=INK, stroke_width=2),
                           Line([table_right_nobin, win_bot, 0], [table_right, win_bot, 0], stroke_color=GRID, stroke_width=2)).set_z_index(6)
        ed = edge_lines(w0, s0)
        self.play(FadeIn(bin_frame), Create(new_rules), FadeIn(bin_header, shift=DOWN * 0.2), Create(ed), run_time=1.0)

        # fill the bin column: the value slides right and becomes its bin
        bins_txt = VGroup(*[T(bin_label(VALS[i], w0, s0), G["size_cell"]).move_to(cell_pos(i, "bin"))
                            for i in range(N_SCROLL)])
        for i in range(3):
            src = rows[i][CI[VC]].copy()
            self.play(ReplacementTransform(src, bins_txt[i]), run_time=0.7)
        self.play(LaggedStart(*[ReplacementTransform(rows[i][CI[VC]].copy(), bins_txt[i]) for i in range(3, VISIBLE + 1)],
                              lag_ratio=0.15), run_time=1.2)
        self.add(bins_txt[VISIBLE + 1:])
        rows_all = VGroup(rows, bins_txt)   # scroll both together
        self.wait(0.4)

        # ---------------- 4. count rows one by one (like the bar chart) ----------------
        caption = swap_caption(caption, S["caption_3"])
        e0, c0 = counts(w0, s0)
        nb = len(c0)
        cnt = [ValueTracker(0) for _ in range(nb)]

        def make_bar(b):
            def f():
                h = max(ax_h * cnt[b].get_value() / ymax.get_value(), 0.0001)
                return Rectangle(width=px(e0[b + 1]) - px(e0[b]), height=h, fill_color=BAR, fill_opacity=1,
                                 stroke_color=G["background"], stroke_width=2).move_to(
                    [(px(e0[b]) + px(e0[b + 1])) / 2, ax_y0 + h / 2, 0]).set_z_index(2)
            return always_redraw(f)

        live_bars = VGroup(*[make_bar(b) for b in range(nb)])
        self.add(live_bars)
        band = Rectangle(width=table_right - TABLE_LEFT, height=ROW_H, fill_color=G["row_highlight"],
                         fill_opacity=1, stroke_width=0).set_z_index(-1)
        for i in range(N_SLOW):
            fast = i >= N_FAST_AFTER
            b = bin_index(VALS[i], w0, s0)
            if i == 0:
                band.move_to([mid, row_y(i), 0])
                self.play(FadeIn(band), run_time=0.25)
            else:
                self.play(band.animate.move_to([mid, row_y(i), 0]), run_time=0.15 if fast else 0.3)
            chip = RoundedRectangle(corner_radius=0.08, width=COLS[kb][2] - 0.2, height=ROW_H - 0.08,
                                    fill_color=BAR, fill_opacity=1, stroke_width=0).move_to(bins_txt[i])
            token = VGroup(chip, T(bins_txt[i].text, G["size_cell"], G["background"], BOLD).move_to(chip)).set_z_index(8)
            v_new = cnt[b].get_value() + 1
            unit = ax_h / ymax.get_value()
            dest = Rectangle(width=px(e0[b + 1]) - px(e0[b]), height=unit, fill_color=BAR, fill_opacity=1,
                             stroke_width=0).move_to([(px(e0[b]) + px(e0[b + 1])) / 2, yp(v_new) - unit / 2, 0])
            self.play(FadeIn(token, scale=1.1), run_time=0.2 if fast else 0.4)
            self.play(Transform(token, dest, path_arc=-0.5),
                      run_time=G["step_time_fast"] if fast else G["step_time_slow"], rate_func=smooth)
            self.play(cnt[b].animate.set_value(v_new), FadeOut(token, run_time=0.15), run_time=0.2 if fast else 0.35)
            if i == 0:
                self.wait(0.3)

        # ---------------- 5. the rest, fast ----------------
        self.play(FadeOut(band), run_time=0.2)
        caption = swap_caption(caption, S["caption_4"].format(N=N_TOTAL), rt=0.4)
        scroll = ROW_H * (N_SCROLL - VISIBLE - 1)
        self.play(rows_all.animate.shift(UP * scroll), ymax.animate.set_value(YMAXES[0]),
                  *[cnt[b].animate.set_value(int(c0[b])) for b in range(nb)],
                  run_time=G["fast_forward_time"], rate_func=rate_functions.ease_in_out_sine)
        caption = swap_caption(caption, S["caption_5"])
        n_lab = T(f"N = {N_TOTAL} penguins", G["size_cell"], MUTED).move_to([ax_x1 - 0.95, ax_y0 + ax_h + 0.3, 0])
        self.play(FadeIn(n_lab), FadeOut(ed), run_time=0.5)
        self.wait(1.5)

        # ---------------- 6. change the bin width ----------------
        bars = static_bars(w0, s0, YMAXES[0])
        self.remove(live_bars)
        self.add(bars)
        visible_rows = [i for i in range(N_SCROLL) if win_bot - 0.01 <= bins_txt[i].get_center()[1] <= win_top + 0.01]
        for j in range(1, len(WIDTHS)):
            w, st, top = WIDTHS[j], STARTS[j], YMAXES[j]
            caption = swap_caption(caption, S[f"caption_width_{j + 1}"].format(w=f"{w:g}"))
            new_ed = edge_lines(w, st)
            new_bins = VGroup(*[T(bin_label(VALS[i], w, st), G["size_cell"]).move_to(bins_txt[i]) for i in range(N_SCROLL)])
            # the bin column changes first (highlighted), then the bars follow
            self.play(Create(new_ed), *[Transform(bins_txt[i], new_bins[i]) for i in range(N_SCROLL)],
                      bin_frame.animate.set_fill(opacity=0.8), run_time=1.0)
            new_bars = static_bars(w, st, top)
            self.play(Transform(bars, new_bars), ymax.animate.set_value(top), run_time=1.6)
            self.play(FadeOut(new_ed), bin_frame.animate.set_fill(opacity=0.25), run_time=0.4)
            self.wait(2.2 if j < len(WIDTHS) - 1 else G["end_hold"])
