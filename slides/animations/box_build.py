"""Box plot: how it is built.

One group first: each row is a point (x = value, y = row) -> sort table and plot together
-> mark 25 / 50 / 75 % -> squeeze into a box -> whiskers and outliers
-> then one box per group, coloured, on the same axis.
All choices are read from anim_settings.xlsx (sheets 'Box' and 'Global').
Render:  manim -qh --fps 30 box_build.py BoxBuild
"""
import numpy as np
import pandas as pd
from manim import *
from anim_common import (G, settings, cols, color, T, penguins, fmt, HEADER_NAMES, INK, MUTED, GRID,
                         col_width)

S = settings("Box")
VC, HUE, FIRST = S["value_column"], S["group_column"], S["first_group"]
pen = penguins().dropna(subset=[VC]).reset_index(drop=True)
sub = pen[pen[HUE] == FIRST].reset_index(drop=True)
VALS = sub[VC].values.astype(float)
N = len(sub)
ORDER = np.argsort(VALS, kind="stable")          # row i of the sorted table = original row ORDER[i]
RANK = np.empty(N, int)
RANK[ORDER] = np.arange(N)
SORTED = VALS[ORDER]
GROUPS = [FIRST] + [g for g in sorted(pen[HUE].dropna().unique()) if g != FIRST]
WR = float(S["whisker_rule"])
FILL = float(S["box_fill_opacity"])

ROW_H = float(G["row_height"])
TABLE_LEFT = -6.75
HEADER_Y = 2.55
VISIBLE = int(G["visible_rows"])
COLS = [("row", "#", col_width("row")), (HUE, HEADER_NAMES.get(HUE, HUE), col_width(HUE)),
        (VC, HEADER_NAMES.get(VC, VC), col_width(VC))]
CI = {c: k for k, (c, _, _) in enumerate(COLS)}


def stats(v):
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    iqr = q3 - q1
    lo = v[v >= q1 - WR * iqr].min()
    hi = v[v <= q3 + WR * iqr].max()
    out = v[(v < q1 - WR * iqr) | (v > q3 + WR * iqr)]
    return q1, med, q3, lo, hi, out


class BoxBuild(Scene):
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

        def cell(i, key, text):
            k = CI[key]
            return T(text, G["size_cell"]).move_to([xs[k] + COLS[k][2] / 2, row_y(i), 0])

        header = VGroup(*[T(label, G["size_header"], MUTED, BOLD).move_to([x0 + w / 2, HEADER_Y, 0])
                          for (_, label, w), x0 in zip(COLS, xs)]).set_z_index(6)
        hline = Line([TABLE_LEFT, HEADER_Y - 0.28, 0], [table_right, HEADER_Y - 0.28, 0], stroke_color=INK,
                     stroke_width=2).set_z_index(6)
        n_show = VISIBLE + 1
        rows = VGroup(*[VGroup(cell(i, "row", i + 1), cell(i, HUE, sub[HUE].iloc[i]), cell(i, VC, fmt(VALS[i])))
                        for i in range(n_show)])
        win_top = HEADER_Y - 0.28
        win_bot = row_y(VISIBLE - 1) - ROW_H / 2
        mask_bot = Rectangle(width=5.6, height=4, fill_color=G["background"], fill_opacity=1,
                             stroke_width=0).next_to([mid, win_bot, 0], DOWN, buff=0).set_z_index(5)
        bottom_line = Line([TABLE_LEFT, win_bot, 0], [table_right, win_bot, 0], stroke_color=GRID,
                           stroke_width=2).set_z_index(6)
        more = T(f"{FIRST} only: {N} rows", G["size_header"], MUTED)
        more.next_to(bottom_line, DOWN, buff=0.22).align_to(bottom_line, LEFT).set_z_index(6)

        # ---------------- plot ----------------
        ax_x0, ax_x1 = 0.6, 6.6
        ax_y0, ax_y1 = -2.2, 2.5
        xmin, xmax, xstep = float(S["x_min"]), float(S["x_max"]), float(S["x_step"])

        def px(v):
            return ax_x0 + (ax_x1 - ax_x0) * (v - xmin) / (xmax - xmin)

        def py_row(i):        # row 0 at the top
            return ax_y1 - (ax_y1 - ax_y0) * (i + 0.5) / N

        grid = VGroup(*[Line([px(v), ax_y0, 0], [px(v), ax_y1, 0], stroke_color=GRID, stroke_width=1.5)
                        for v in np.arange(np.ceil(xmin / xstep) * xstep, xmax + 1e-9, xstep)])
        xticks = VGroup(*[T(int(v), G["size_axis"], MUTED).move_to([px(v), ax_y0 - 0.28, 0])
                          for v in np.arange(np.ceil(xmin / xstep) * xstep, xmax + 1e-9, xstep)])
        axes = VGroup(Line([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0], stroke_color=INK, stroke_width=2.5),
                      Line([ax_x0, ax_y0, 0], [ax_x0, ax_y1, 0], stroke_color=INK, stroke_width=2.5))
        xtitle = T(S["x_label"], G["size_axis_label"], MUTED).move_to([(ax_x0 + ax_x1) / 2, ax_y0 - 0.75, 0])
        ytitle = T("row", G["size_axis_label"], MUTED).rotate(PI / 2).move_to([ax_x0 - 0.35, (ax_y0 + ax_y1) / 2, 0])
        ytitle_sorted = T(S["y_label"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to(ytitle)
        R = 0.035

        def swap_caption(old, text, rt=0.5):
            new = T(text, G["size_caption"]).move_to([0, -3.55, 0]).set_z_index(7)
            self.play(*([FadeOut(old)] if old else []), FadeIn(new), run_time=rt)
            return new

        # ---------------- 1. table + empty plot, choose the column ----------------
        self.add(mask_bot)
        self.play(FadeIn(header), Create(hline), FadeIn(rows), FadeIn(bottom_line), FadeIn(more), run_time=1.0)
        self.play(FadeIn(grid), FadeIn(axes), FadeIn(xticks), FadeIn(xtitle), FadeIn(ytitle), run_time=1.0)
        kv = CI[VC]
        vbox = Rectangle(width=COLS[kv][2] - 0.08, height=(win_top - win_bot) + 0.55, stroke_color=INK,
                         stroke_width=3, fill_opacity=0)
        vbox.move_to([xs[kv] + COLS[kv][2] / 2, (win_top + 0.55 + win_bot) / 2, 0]).set_z_index(7)
        caption = swap_caption(None, S["caption_1"].format(col=HEADER_NAMES.get(VC, VC)))
        self.play(Create(vbox), run_time=0.8)

        # ---------------- 2. each row is a point ----------------
        caption = swap_caption(caption, S["caption_2"])
        dots = [Dot([px(VALS[i]), py_row(i), 0], radius=R, color=G["point_neutral"]).set_z_index(3) for i in range(N)]
        band = Rectangle(width=table_right - TABLE_LEFT, height=ROW_H, fill_color=G["row_highlight"],
                         fill_opacity=1, stroke_width=0).set_z_index(-1)
        for i in range(4):
            band.move_to([mid, row_y(i), 0])
            if i == 0:
                self.play(FadeIn(band), run_time=0.25)
            cp = rows[i][kv].copy().set_z_index(9)
            self.play(Transform(cp, dots[i]), run_time=G["step_time_slow"])
            self.remove(cp)
            self.add(dots[i])
            if i < 3:
                self.play(band.animate.move_to([mid, row_y(i + 1), 0]), run_time=0.25)
        self.play(FadeOut(band), run_time=0.2)
        self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in dots[4:]], lag_ratio=0.02), run_time=2.5)
        self.wait(0.5)

        # ---------------- 3. sort table and plot together ----------------
        caption = swap_caption(caption, S["caption_3"])
        sorted_rows = VGroup(*[VGroup(cell(i, "row", i + 1), cell(i, HUE, sub[HUE].iloc[ORDER[i]]),
                                      cell(i, VC, fmt(SORTED[i]))) for i in range(n_show)])
        self.play(*[Transform(rows[i][1:], sorted_rows[i][1:]) for i in range(n_show)],
                  *[dots[i].animate.move_to([px(VALS[i]), py_row(RANK[i]), 0]) for i in range(N)],
                  Transform(ytitle, ytitle_sorted), run_time=2.5)
        self.wait(0.6)

        # ---------------- 4. quartiles ----------------
        caption = swap_caption(caption, S["caption_4"])
        q1, med, q3, lo, hi, out = stats(VALS)
        qmarks = VGroup()
        for frac, q, name in [(0.25, q1, "25%"), (0.5, med, "50%"), (0.75, q3, "75%")]:
            yq = ax_y1 - (ax_y1 - ax_y0) * frac
            hl = DashedLine([ax_x0, yq, 0], [px(q), yq, 0], stroke_color=MUTED, stroke_width=2, dash_length=0.08)
            vl = Line([px(q), ax_y0, 0], [px(q), ax_y1, 0], stroke_color=INK, stroke_width=3)
            lab = T(f"{name}: {q:g}", G["size_axis"], INK, BOLD).next_to([ax_x0, yq, 0], RIGHT, buff=0.08).shift(UP * 0.18)
            self.play(Create(hl), FadeIn(lab), run_time=0.6)
            self.play(Create(vl), run_time=0.6)
            qmarks.add(hl, vl, lab)
        self.wait(0.8)

        # ---------------- 5. squeeze into a box ----------------
        caption = swap_caption(caption, S["caption_5"])
        yc, bh = (ax_y0 + ax_y1) / 2, 0.9

        def box_parts(q1, med, q3, lo, hi, yc, col, fill):
            box = Rectangle(width=px(q3) - px(q1), height=bh, stroke_color=INK, stroke_width=3,
                            fill_color=col, fill_opacity=fill).move_to([(px(q1) + px(q3)) / 2, yc, 0])
            medl = Line([px(med), yc - bh / 2, 0], [px(med), yc + bh / 2, 0], stroke_color=INK, stroke_width=5)
            wl = Line([px(lo), yc, 0], [px(q1), yc, 0], stroke_color=INK, stroke_width=3)
            wr = Line([px(q3), yc, 0], [px(hi), yc, 0], stroke_color=INK, stroke_width=3)
            cl = Line([px(lo), yc - bh / 4, 0], [px(lo), yc + bh / 4, 0], stroke_color=INK, stroke_width=3)
            cr = Line([px(hi), yc - bh / 4, 0], [px(hi), yc + bh / 4, 0], stroke_color=INK, stroke_width=3)
            return box, medl, VGroup(wl, wr, cl, cr)

        box, medl, whisk = box_parts(q1, med, q3, lo, hi, yc, G["point_neutral"], 0.12)
        self.play(*[d.animate.move_to([px(VALS[i]), yc + (py_row(RANK[i]) - yc) * 0.18, 0]) for i, d in enumerate(dots)],
                  FadeOut(VGroup(*[m for m in qmarks if isinstance(m, DashedLine)])),
                  FadeOut(ytitle), run_time=1.6)
        self.play(Create(box), ReplacementTransform(qmarks[4], medl),
                  FadeOut(qmarks[1]), FadeOut(qmarks[7]), FadeOut(qmarks[2]), FadeOut(qmarks[5]), FadeOut(qmarks[8]),
                  run_time=1.0)
        self.wait(0.6)

        # ---------------- 6. whiskers and outliers ----------------
        caption = swap_caption(caption, S["caption_6"].format(w=f"{WR:g}"))
        is_out = (VALS < q1 - WR * (q3 - q1)) | (VALS > q3 + WR * (q3 - q1))
        out_dots = VGroup(*[Circle(radius=0.07, stroke_color=INK, stroke_width=2.5).move_to([px(v), yc, 0])
                            for v in VALS[is_out]]).set_z_index(4)
        self.play(Create(whisk), run_time=1.0)
        self.play(*[FadeOut(d) for i, d in enumerate(dots) if not is_out[i]],
                  *[Transform(dots[i], out_dots[j]) for j, i in enumerate(np.flatnonzero(is_out))], run_time=1.0)
        out_lab = VGroup(*[T(f"{v:g}", G["size_axis"], MUTED).next_to(c, UP, buff=0.16) for v, c in zip(VALS[is_out], out_dots)])
        self.play(FadeIn(out_lab), run_time=0.5)
        self.wait(1.2)

        # ---------------- 7. one box per group ----------------
        caption = swap_caption(caption, S["caption_7"])
        n_g = len(GROUPS)
        slot = (ax_y1 - ax_y0) / n_g
        ys = {g: ax_y1 - slot * (k + 0.5) for k, g in enumerate(GROUPS)}
        bh2 = min(0.9, slot * 0.55)
        bh_old = bh

        def full_box(g):
            v = pen.loc[pen[HUE] == g, VC].values.astype(float)
            a, m, b, l, h, o = stats(v)
            nonlocal bh
            bh = bh2
            bx, ml, wk = box_parts(a, m, b, l, h, ys[g], color(g), FILL)
            outs = VGroup(*[Circle(radius=0.07, stroke_color=color(g), stroke_width=2.5).move_to([px(x), ys[g], 0]) for x in o])
            lab = T(g, G["size_axis_label"], color(g), BOLD).next_to([ax_x0, ys[g], 0], LEFT, buff=0.15)
            return VGroup(bx, ml, wk, outs), lab

        first_box, first_lab = full_box(FIRST)
        old = VGroup(box, medl, whisk, *[dots[i] for i in np.flatnonzero(is_out)])
        self.play(FadeOut(header), FadeOut(hline), FadeOut(rows), FadeOut(bottom_line), FadeOut(more), FadeOut(vbox),
                  FadeOut(out_lab), run_time=0.5)
        self.play(ReplacementTransform(old, first_box), FadeIn(first_lab), run_time=1.2)
        ylab = T(HEADER_NAMES.get(HUE, HUE), G["size_axis_label"], MUTED).rotate(PI / 2).move_to([ax_x0 - 1.85, (ax_y0 + ax_y1) / 2, 0])
        self.play(FadeIn(ylab), run_time=0.4)
        for g in GROUPS[1:]:
            bxg, labg = full_box(g)
            self.play(GrowFromCenter(bxg), FadeIn(labg), run_time=1.0)
            self.wait(0.3)
        n_lab = T(f"N = {len(pen)} penguins", G["size_cell"], MUTED).move_to([ax_x1 - 0.95, ax_y1 + 0.3, 0])
        self.play(FadeIn(n_lab), run_time=0.4)
        self.wait(G["end_hold"])
