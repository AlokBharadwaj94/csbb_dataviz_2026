"""Bar chart: how it is built. Split screen: penguin table (left) -> count bars (right).

All choices (colours, fonts, timing, captions) are read from anim_settings.xlsx.
Render:  manim -qh --fps 30 bar_build.py BarBuild
"""
import numpy as np
import pandas as pd
from manim import *
from anim_common import G, settings, cols, color, T, penguins, fmt, HEADER_NAMES, INK, MUTED, GRID, col_width

S = settings("Bar")
CAT = S["category_column"]
pen = penguins()
SPECIES = list(dict.fromkeys(sorted(pen[CAT].dropna().unique())))
COL = {s: color(s) for s in SPECIES}
FINAL = pen[CAT].value_counts().reindex(SPECIES).to_dict()
N_TOTAL = len(pen)
N_SLOW = int(G["slow_rows"])
N_FAST_AFTER = int(G["slow_rows_fast_after"])
N_SCROLL = 40

COLS = [(c, HEADER_NAMES.get(c, c), col_width(c)) for c in cols(S["table_columns"])]
ROW_H = float(G["row_height"])
TABLE_LEFT = -6.75
HEADER_Y = 2.55
VISIBLE = int(G["visible_rows"])


class BarBuild(Scene):
    def construct(self):
        # ---------------- table (left half) ----------------
        xs, x = [], TABLE_LEFT
        for _, _, w in COLS:
            xs.append(x)
            x += w
        table_right = x

        header = VGroup()
        for (key, label, w), x0 in zip(COLS, xs):
            header.add(T(label, G["size_header"], MUTED, BOLD).move_to([x0 + w / 2, HEADER_Y, 0]))
        hline = Line([TABLE_LEFT, HEADER_Y - 0.28, 0], [table_right, HEADER_Y - 0.28, 0],
                     stroke_color=INK, stroke_width=2)

        def row_y(i):
            return HEADER_Y - 0.28 - ROW_H * (i + 0.5)

        rows = VGroup()
        for i in range(N_SCROLL):
            r = pen.iloc[i]
            cells = VGroup()
            for (key, _, w), x0 in zip(COLS, xs):
                cells.add(T(fmt(r[key]), G["size_cell"]).move_to([x0 + w / 2, row_y(i), 0]))
            rows.add(cells)

        # white masks above/below the visible window, so scrolling rows disappear
        win_top = HEADER_Y - 0.28
        win_bot = row_y(VISIBLE - 1) - ROW_H / 2
        mask_top = Rectangle(width=7.2, height=4, fill_color=WHITE, fill_opacity=1,
                             stroke_width=0).next_to([TABLE_LEFT + 3.4, win_top, 0], UP, buff=0)
        mask_bot = Rectangle(width=7.2, height=4, fill_color=WHITE, fill_opacity=1,
                             stroke_width=0).next_to([TABLE_LEFT + 3.4, win_bot, 0], DOWN, buff=0)
        mask_top.set_z_index(5); mask_bot.set_z_index(5)
        header.set_z_index(6); hline.set_z_index(6)
        bottom_line = Line([TABLE_LEFT, win_bot, 0], [table_right, win_bot, 0],
                           stroke_color=GRID, stroke_width=2).set_z_index(6)
        more = T(f"… {N_TOTAL} rows in total, one row per penguin", G["size_header"], MUTED)
        more.next_to(bottom_line, DOWN, buff=0.22).align_to(bottom_line, LEFT).set_z_index(6)

        # ---------------- bar chart (right half) ----------------
        ax_x0, ax_x1 = 1.05, 6.6
        ax_y0, ax_h = -2.2, 4.7
        slot = (ax_x1 - ax_x0) / 3
        bar_w = slot * 0.58
        bx = {s: ax_x0 + slot * (k + 0.5) for k, s in enumerate(SPECIES)}
        ymax = ValueTracker(float(S["y_max_start"]))                       # axis top, in penguins
        cnt = {s: ValueTracker(0) for s in SPECIES}  # bar heights, in penguins

        def yp(v):
            return ax_y0 + ax_h * v / ymax.get_value()

        def nice_step(m):
            for st in (1, 2, 5, 10, 20, 25, 50):
                if m / st <= 8:
                    return st
            return 50

        def make_axes():
            g = VGroup()
            m = ymax.get_value()
            st = nice_step(m)
            for v in np.arange(0, m + 1e-6, st):
                y = yp(v)
                g.add(Line([ax_x0, y, 0], [ax_x1, y, 0], stroke_color=GRID, stroke_width=1.5))
                g.add(T(int(v), G["size_axis"], MUTED).next_to([ax_x0, y, 0], LEFT, buff=0.15))
            g.add(Line([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0], stroke_color=INK, stroke_width=2.5))
            return g

        axes = always_redraw(make_axes)
        ylab = T(S["y_label"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to([ax_x0 - 0.95, ax_y0 + ax_h / 2, 0])
        xlabs = VGroup(*[T(s, G["size_cell"], COL[s], BOLD).move_to([bx[s], ax_y0 - 0.35, 0]) for s in SPECIES])
        xtitle = T(S["x_label"], G["size_axis_label"], MUTED).move_to([(ax_x0 + ax_x1) / 2, ax_y0 - 0.85, 0])

        def make_bar(s):
            def f():
                h = max(ax_h * cnt[s].get_value() / ymax.get_value(), 0.0001)
                return Rectangle(width=bar_w, height=h, fill_color=COL[s], fill_opacity=1,
                                 stroke_width=0).move_to([bx[s], ax_y0 + h / 2, 0])
            return always_redraw(f)

        def make_label(s):
            def f():
                v = int(round(cnt[s].get_value()))
                return T(v, G["size_cell"] + 2, INK, BOLD).move_to([bx[s], yp(cnt[s].get_value()) + 0.3, 0])
            return always_redraw(f)

        bars = VGroup(*[make_bar(s) for s in SPECIES])
        labels = VGroup(*[make_label(s) for s in SPECIES])

        caption = T(S["caption_1"], G["size_caption"], INK)
        caption.move_to([0, -3.55, 0]).set_z_index(7)

        # ---------------- 1. table and empty chart appear ----------------
        self.add(mask_top, mask_bot)
        self.play(FadeIn(header), Create(hline), FadeIn(rows[:VISIBLE + 2]),
                  FadeIn(bottom_line), FadeIn(more), run_time=1.0)
        self.add(rows[VISIBLE + 2:])
        self.play(FadeIn(axes), FadeIn(ylab), FadeIn(xlabs), FadeIn(xtitle), run_time=1.0)

        # ---------------- 2. highlight the species column ----------------
        cw = COLS[0][2]
        col_box = Rectangle(width=cw - 0.08, height=(win_top - win_bot) + 0.55,
                            stroke_color=INK, stroke_width=3, fill_opacity=0)
        col_box.move_to([xs[0] + cw / 2, (win_top + 0.55 + win_bot) / 2, 0]).set_z_index(7)
        self.play(Create(col_box), header[0].animate.set_color(INK), FadeIn(caption), run_time=1.0)
        self.add(bars, labels)
        self.wait(0.6)

        # ---------------- 3. one row at a time ----------------
        row_band = Rectangle(width=table_right - TABLE_LEFT, height=ROW_H, fill_color=G["row_highlight"],
                             fill_opacity=1, stroke_width=0).set_z_index(-1)
        for i in range(N_SLOW):
            s = pen[CAT].iloc[i]
            cell = rows[i][0]
            fast = i >= N_FAST_AFTER
            row_band.move_to([(TABLE_LEFT + table_right) / 2, row_y(i), 0])
            chip = RoundedRectangle(corner_radius=0.08, width=cw - 0.2, height=ROW_H - 0.08,
                                    fill_color=COL[s], fill_opacity=1, stroke_width=0)
            chip.move_to(cell)
            chip_txt = T(s, G["size_cell"], WHITE, BOLD).move_to(chip)
            token = VGroup(chip, chip_txt).set_z_index(8)
            # destination: the top of that species' bar (one more unit)
            v_new = cnt[s].get_value() + 1
            dest_h = ax_h / ymax.get_value()
            dest = Rectangle(width=bar_w, height=dest_h, fill_color=COL[s], fill_opacity=1,
                             stroke_width=0).move_to([bx[s], yp(v_new) - dest_h / 2, 0])

            if i == 0:
                self.add(row_band)
            self.play(row_band.animate.move_to([(TABLE_LEFT + table_right) / 2, row_y(i), 0]),
                      run_time=0.01 if i == 0 else (0.15 if fast else 0.3))
            self.play(FadeIn(token, scale=1.1), cell.animate.set_color(COL[s]),
                      run_time=0.2 if fast else 0.45)
            self.play(Transform(token, dest, path_arc=-0.6),
                      run_time=G["step_time_fast"] if fast else G["step_time_slow"], rate_func=smooth)
            self.play(cnt[s].animate.set_value(v_new), FadeOut(token, run_time=0.15),
                      run_time=0.2 if fast else 0.35)
            if i == 0:
                self.wait(0.3)

        # ---------------- 4. the rest, fast ----------------
        self.play(FadeOut(row_band), run_time=0.2)
        cap2 = T(S["caption_2"].format(N=N_TOTAL), G["size_caption"], INK).move_to(caption).set_z_index(7)
        scroll_dist = ROW_H * (N_SCROLL - VISIBLE - 1)
        for k in range(N_SLOW, N_SCROLL):
            rows[k][0].set_color(COL[pen[CAT].iloc[k]])
        self.play(FadeOut(caption), FadeIn(cap2), run_time=0.4)
        self.play(
            rows.animate.shift(UP * scroll_dist),
            ymax.animate.set_value(float(S["y_max_end"])),
            *[cnt[s].animate.set_value(FINAL[s]) for s in SPECIES],
            run_time=G["fast_forward_time"], rate_func=rate_functions.ease_in_out_sine,
        )
        # ---------------- 5. hold the result ----------------
        cap3 = T(S["caption_3"], G["size_caption"], INK).move_to(caption).set_z_index(7)
        n_lab = T(f"N = {N_TOTAL} penguins", G["size_cell"], MUTED).move_to([ax_x1 - 0.95, ax_y0 + ax_h + 0.25, 0])
        show_n = str(S.get("show_n", "yes")).lower().startswith("y")
        self.play(FadeOut(cap2), FadeIn(cap3), *([FadeIn(n_lab)] if show_n else []), run_time=0.8)
        self.wait(G["end_hold"])
