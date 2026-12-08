"""Scatter plot: how it is built. Split screen: penguin table (left) -> scatter plot (right).

All choices (colours, fonts, timing, captions, columns) are read from anim_settings.xlsx.
Render:  manim -qh --fps 30 scatter_build.py ScatterBuild
"""
import numpy as np
import pandas as pd
from manim import *
from anim_common import G, settings, cols, color, T, penguins, fmt, HEADER_NAMES, INK, MUTED, GRID, col_width

S = settings("Scatter")
XC, YC = S["x_column"], S["y_column"]
HUES = [S["hue_1"], S["hue_2"]]
pen = penguins().dropna(subset=[XC, YC]).reset_index(drop=True)
N_TOTAL = len(pen)
N_SLOW = int(G["slow_rows"])
N_FAST_AFTER = int(G["slow_rows_fast_after"])
N_SCROLL = 40

COLS = [(c, HEADER_NAMES.get(c, c), col_width(c)) for c in cols(S["table_columns"])]
CI = {c: k for k, (c, _, _) in enumerate(COLS)}
ROW_H = float(G["row_height"])
TABLE_LEFT = -6.75
HEADER_Y = 2.55
VISIBLE = int(G["visible_rows"])
R = float(S["point_radius"])
OPA = float(S["point_opacity"])


class ScatterBuild(Scene):
    def construct(self):
        # ---------------- table (left) ----------------
        xs, x = [], TABLE_LEFT
        for _, _, w in COLS:
            xs.append(x)
            x += w
        table_right = x
        header = VGroup(*[T(label, G["size_header"], MUTED, BOLD).move_to([x0 + w / 2, HEADER_Y, 0])
                          for (_, label, w), x0 in zip(COLS, xs)])
        hline = Line([TABLE_LEFT, HEADER_Y - 0.28, 0], [table_right, HEADER_Y - 0.28, 0],
                     stroke_color=INK, stroke_width=2)

        def row_y(i):
            return HEADER_Y - 0.28 - ROW_H * (i + 0.5)

        rows = VGroup()
        for i in range(N_SCROLL):
            r = pen.iloc[i]
            rows.add(VGroup(*[T(fmt(r[key]), G["size_cell"]).move_to([x0 + w / 2, row_y(i), 0])
                              for (key, _, w), x0 in zip(COLS, xs)]))
        win_top = HEADER_Y - 0.28
        win_bot = row_y(VISIBLE - 1) - ROW_H / 2
        mid = (TABLE_LEFT + table_right) / 2
        mask_top = Rectangle(width=6.6, height=4, fill_color=G["background"], fill_opacity=1,
                             stroke_width=0).next_to([mid, win_top, 0], UP, buff=0).set_z_index(5)
        mask_bot = Rectangle(width=6.6, height=4, fill_color=G["background"], fill_opacity=1,
                             stroke_width=0).next_to([mid, win_bot, 0], DOWN, buff=0).set_z_index(5)
        header.set_z_index(6); hline.set_z_index(6)
        bottom_line = Line([TABLE_LEFT, win_bot, 0], [table_right, win_bot, 0],
                           stroke_color=GRID, stroke_width=2).set_z_index(6)
        more = T(f"… {N_TOTAL} rows in total, one row per penguin", G["size_header"], MUTED)
        more.next_to(bottom_line, DOWN, buff=0.22).align_to(bottom_line, LEFT).set_z_index(6)

        # ---------------- scatter axes (right) ----------------
        ax_x0, ax_x1 = 1.3, 6.6
        ax_y0, ax_y1 = -2.2, 2.5
        xmin, xmax, xstep = float(S["x_min"]), float(S["x_max"]), float(S["x_step"])
        ymin, ymax, ystep = float(S["y_min"]), float(S["y_max"]), float(S["y_step"])

        def px(v):
            return ax_x0 + (ax_x1 - ax_x0) * (v - xmin) / (xmax - xmin)

        def py(v):
            return ax_y0 + (ax_y1 - ax_y0) * (v - ymin) / (ymax - ymin)

        grid = VGroup()
        ticks = VGroup()
        for v in np.arange(np.ceil(xmin / xstep) * xstep, xmax + 1e-9, xstep):
            grid.add(Line([px(v), ax_y0, 0], [px(v), ax_y1, 0], stroke_color=GRID, stroke_width=1.5))
            ticks.add(T(int(v), G["size_axis"], MUTED).move_to([px(v), ax_y0 - 0.28, 0]))
        for v in np.arange(np.ceil(ymin / ystep) * ystep, ymax + 1e-9, ystep):
            grid.add(Line([ax_x0, py(v), 0], [ax_x1, py(v), 0], stroke_color=GRID, stroke_width=1.5))
            ticks.add(T(int(v), G["size_axis"], MUTED).next_to([ax_x0, py(v), 0], LEFT, buff=0.15))
        axes = VGroup(Line([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0], stroke_color=INK, stroke_width=2.5),
                      Line([ax_x0, ax_y0, 0], [ax_x0, ax_y1, 0], stroke_color=INK, stroke_width=2.5))
        xlab_pos = [(ax_x0 + ax_x1) / 2, ax_y0 - 0.75, 0]
        ylab_pos = [ax_x0 - 1.15, (ax_y0 + ax_y1) / 2, 0]

        caption = T(S["caption_1"], G["size_caption"]).move_to([0, -3.55, 0]).set_z_index(7)

        def swap_caption(old, text, rt=0.5):
            new = T(text, G["size_caption"]).move_to([0, -3.55, 0]).set_z_index(7)
            self.play(FadeOut(old), FadeIn(new), run_time=rt)
            return new

        # ---------------- 1. table and empty plot ----------------
        self.add(mask_top, mask_bot)
        self.play(FadeIn(header), Create(hline), FadeIn(rows[:VISIBLE + 2]),
                  FadeIn(bottom_line), FadeIn(more), run_time=1.0)
        self.add(rows[VISIBLE + 2:])
        self.play(FadeIn(grid), FadeIn(axes), FadeIn(ticks), run_time=1.0)

        # ---------------- 2. choose x and y columns, headers become axis titles ----------------
        def col_box(key, col):
            k = CI[key]
            w = COLS[k][2]
            box = Rectangle(width=w - 0.08, height=(win_top - win_bot) + 0.55, stroke_color=col,
                            stroke_width=3, fill_opacity=0)
            box.move_to([xs[k] + w / 2, (win_top + 0.55 + win_bot) / 2, 0]).set_z_index(7)
            return box

        def tag(letter, box):
            t = T(letter, G["size_header"] + 2, G["background"], BOLD)
            bg = RoundedRectangle(corner_radius=0.08, width=0.42, height=0.36, fill_color=INK,
                                  fill_opacity=1, stroke_width=0)
            grp = VGroup(bg, t.move_to(bg)).next_to(box, UP, buff=0.05).set_z_index(8)
            return grp

        bx, by = col_box(XC, INK), col_box(YC, INK)
        tx, ty = tag("x", bx), tag("y", by)
        self.play(Create(bx), FadeIn(tx), Create(by), FadeIn(ty), FadeIn(caption), run_time=1.0)
        xtitle = T(S["x_label"], G["size_axis_label"], MUTED).move_to(xlab_pos)
        ytitle = T(S["y_label"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to(ylab_pos)
        hx = header[CI[XC]].copy().set_z_index(9)
        hy = header[CI[YC]].copy().set_z_index(9)
        self.play(Transform(hx, xtitle, path_arc=0.4), Transform(hy, ytitle, path_arc=-0.4), run_time=1.4)
        self.wait(0.4)
        caption = swap_caption(caption, S["caption_2"])

        # ---------------- 3. one row at a time ----------------
        band = Rectangle(width=table_right - TABLE_LEFT, height=ROW_H, fill_color=G["row_highlight"],
                         fill_opacity=1, stroke_width=0).set_z_index(-1)
        dots = []
        for i in range(N_SLOW):
            fast = i >= N_FAST_AFTER
            r = pen.iloc[i]
            xv, yv = float(r[XC]), float(r[YC])
            P = np.array([px(xv), py(yv), 0])
            band.move_to([mid, row_y(i), 0])
            if i == 0:
                self.play(FadeIn(band), run_time=0.25)
            else:
                self.play(band.animate.move_to([mid, row_y(i), 0]), run_time=0.15 if fast else 0.3)
            cx = rows[i][CI[XC]].copy().set_z_index(9)
            cy = rows[i][CI[YC]].copy().set_z_index(9)
            mark_x = T(fmt(r[XC]), G["size_axis"], INK, BOLD).move_to([px(xv), ax_y0 - 0.28, 0]).set_z_index(9)
            mark_y = T(fmt(r[YC]), G["size_axis"], INK, BOLD).next_to([ax_x0, py(yv), 0], LEFT, buff=0.15).set_z_index(9)
            # background behind the moved number so it reads over the tick labels
            plate_x = BackgroundRectangle(mark_x, color=G["background"], fill_opacity=1, buff=0.14).set_z_index(8)
            plate_y = BackgroundRectangle(mark_y, color=G["background"], fill_opacity=1, buff=0.1).set_z_index(8)
            t_step = G["step_time_fast"] if fast else G["step_time_slow"]
            self.play(Transform(cx, mark_x), Transform(cy, mark_y), FadeIn(plate_x), FadeIn(plate_y),
                      run_time=t_step, rate_func=smooth)
            gx = DashedLine([px(xv), ax_y0, 0], P, stroke_color=MUTED, stroke_width=2, dash_length=0.08)
            gy = DashedLine([ax_x0, py(yv), 0], P, stroke_color=MUTED, stroke_width=2, dash_length=0.08)
            dot = Dot(P, radius=R, color=G["point_neutral"], fill_opacity=OPA).set_z_index(3)
            self.play(Create(gx), Create(gy), run_time=t_step * 0.5)
            self.play(GrowFromCenter(dot), run_time=0.2 if fast else 0.35)
            self.play(FadeOut(gx), FadeOut(gy), FadeOut(cx), FadeOut(cy), FadeOut(plate_x), FadeOut(plate_y),
                      run_time=0.15 if fast else 0.3)
            dots.append(dot)
            if i == 0:
                self.wait(0.3)

        # ---------------- 4. the rest, fast ----------------
        self.play(FadeOut(band), run_time=0.2)
        caption = swap_caption(caption, S["caption_3"].format(N=N_TOTAL), rt=0.4)
        rest = [Dot([px(float(r[XC])), py(float(r[YC])), 0], radius=R, color=G["point_neutral"],
                    fill_opacity=OPA).set_z_index(3) for _, r in pen.iloc[N_SLOW:].iterrows()]
        scroll_dist = ROW_H * (N_SCROLL - VISIBLE - 1)
        self.play(rows.animate.shift(UP * scroll_dist),
                  LaggedStart(*[FadeIn(d, scale=0.5) for d in rest], lag_ratio=0.02),
                  run_time=G["fast_forward_time"], rate_func=rate_functions.ease_in_out_sine)
        dots += rest
        n_lab = T(f"N = {N_TOTAL} penguins", G["size_cell"], MUTED).move_to([ax_x1 - 0.95, ax_y1 + 0.3, 0])
        self.play(FadeIn(n_lab), FadeOut(bx), FadeOut(by), FadeOut(tx), FadeOut(ty), run_time=0.5)
        self.wait(0.8)

        # ---------------- 5. colour by hue_1, then by hue_2 ----------------
        def legend_for(hue):
            cats = [c for c in sorted(pen[hue].dropna().unique())]
            has_na = pen[hue].isna().any()
            items = VGroup(T(HEADER_NAMES.get(hue, hue), G["size_axis_label"], MUTED, BOLD))
            for c in cats + (["unknown"] if has_na else []):
                col = color(None) if c == "unknown" else color(c)
                items.add(VGroup(Dot(radius=0.08, color=col), T(c, G["size_axis_label"], INK)).arrange(RIGHT, buff=0.15))
            items.arrange(DOWN, aligned_edge=LEFT, buff=0.12)
            bg = BackgroundRectangle(items, color=G["background"], fill_opacity=0.9, buff=0.12)
            return VGroup(bg, items).move_to([ax_x0 + 0.25, ax_y1 - 0.2, 0], aligned_edge=UL).set_z_index(6)

        visible_rows = [k for k in range(N_SCROLL) if win_bot - 0.01 <= rows[k][0].get_center()[1] <= win_top + 0.01]
        hue_box, hue_tag, legend = None, None, None
        for j, hue in enumerate(HUES):
            caption = swap_caption(caption, S[f"caption_{4 + j}"].format(hue=hue), rt=0.5)
            new_box = col_box(hue, INK)
            new_tag = tag("colour", new_box)
            new_tag[0].stretch_to_fit_width(1.15)
            new_tag[1].move_to(new_tag[0])
            if hue_box is None:
                self.play(Create(new_box), FadeIn(new_tag), run_time=0.8)
            else:
                self.play(Transform(hue_box, new_box), Transform(hue_tag, new_tag), run_time=0.8)
                new_box, new_tag = hue_box, hue_tag
            hue_box, hue_tag = new_box, new_tag
            k = CI[hue]
            cell_anims = [rows[i][k].animate.set_color(color(pen[hue].iloc[i])) for i in visible_rows]
            other = [rows[i][CI[h]].animate.set_color(INK) for h in HUES if h != hue for i in visible_rows]
            new_leg = legend_for(hue)
            self.play(*cell_anims, *other, run_time=0.6)
            self.play(LaggedStart(*[d.animate.set_color(color(pen[hue].iloc[n])) for n, d in enumerate(dots)],
                                  lag_ratio=0.004),
                      FadeOut(legend) if legend else Wait(0), FadeIn(new_leg), run_time=2.0)
            legend = new_leg
            self.wait(2.0 if j == 0 else G["end_hold"])
