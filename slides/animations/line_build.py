"""Line plot: how it is built.

Part 1: one species only. Table (date, nests so far) -> points -> join them in date order.
Part 2: the full table (all species) fades in; each other species gets its points and its own line.

Data: penguins_raw.csv, nests first found with an egg in November of one season, counted per species.
All choices are read from anim_settings.xlsx (sheets 'Line' and 'Global').
Render:  manim -qh --fps 30 line_build.py LineBuild
"""
import numpy as np
import pandas as pd
from manim import *
from anim_common import (G, settings, cols, color, T, nests_table, HEADER_NAMES, INK, MUTED, GRID,
                         col_width)

S = settings("Line")
YEAR = int(S["year"])
XC, YC, HUE = S["x_column"], S["y_column"], S["group_column"]
FIRST = S["first_group"]
full = nests_table(YEAR)
first = full[full[HUE] == FIRST].reset_index(drop=True)
GROUPS = [FIRST] + [g for g in full.sort_values("date")[HUE].drop_duplicates() if g != FIRST]  # others by first date
N_SLOW = int(G["slow_rows"])
N_FAST_AFTER = int(G["slow_rows_fast_after"])
ROW_H = float(G["row_height"])
TABLE_LEFT = -6.75
HEADER_Y = 2.55
VISIBLE = int(G["visible_rows"])
R = float(S["point_radius"])
LW = float(S["line_width"])
STEPS = str(S["line_style"]).lower().startswith("step")


def cell_text(row, key):
    if key == "date":
        return row["date"].strftime("%b %d").replace(" 0", " ")
    return str(row[key])


def row_y(i):
    return HEADER_Y - 0.28 - ROW_H * (i + 0.5)


WIN_TOP = HEADER_Y - 0.28
WIN_BOT = row_y(VISIBLE - 1) - ROW_H / 2


def build_table(df, columns, note):
    """Header, rows, rules and note for a table; returns a dict of parts."""
    spec = [(c, HEADER_NAMES.get(c, c), col_width(c)) for c in columns]
    xs, x = [], TABLE_LEFT
    for _, _, w in spec:
        xs.append(x)
        x += w
    right = x
    header = VGroup(*[T(label, G["size_header"], MUTED, BOLD).move_to([x0 + w / 2, HEADER_Y, 0])
                      for (_, label, w), x0 in zip(spec, xs)]).set_z_index(6)
    hline = Line([TABLE_LEFT, WIN_TOP, 0], [right, WIN_TOP, 0], stroke_color=INK, stroke_width=2).set_z_index(6)
    rows = VGroup(*[VGroup(*[T(cell_text(df.iloc[i], key), G["size_cell"]).move_to([x0 + w / 2, row_y(i), 0])
                             for (key, _, w), x0 in zip(spec, xs)]) for i in range(len(df))])
    bottom = Line([TABLE_LEFT, WIN_BOT, 0], [right, WIN_BOT, 0], stroke_color=GRID, stroke_width=2).set_z_index(6)
    more = T(note, G["size_header"], MUTED).next_to(bottom, DOWN, buff=0.22).align_to(bottom, LEFT).set_z_index(6)
    return dict(spec=spec, xs=xs, right=right, header=header, hline=hline, rows=rows, bottom=bottom, more=more,
                ci={c: k for k, (c, _, _) in enumerate(spec)})


class LineBuild(Scene):
    def construct(self):
        mid_mask = TABLE_LEFT + 3.3
        mask_top = Rectangle(width=6.8, height=4, fill_color=G["background"], fill_opacity=1,
                             stroke_width=0).next_to([mid_mask, WIN_TOP, 0], UP, buff=0).set_z_index(5)
        mask_bot = Rectangle(width=6.8, height=4, fill_color=G["background"], fill_opacity=1,
                             stroke_width=0).next_to([mid_mask, WIN_BOT, 0], DOWN, buff=0).set_z_index(5)

        # ---------------- axes (right) ----------------
        ax_x0, ax_x1 = 1.3, 6.6
        ax_y0, ax_y1 = -2.2, 2.5
        xmin, xmax, xstep = float(S["x_min_day"]), float(S["x_max_day"]), float(S["x_step_days"])
        ymin, ymax, ystep = float(S["y_min"]), float(S["y_max"]), float(S["y_step"])

        def px(v):
            return ax_x0 + (ax_x1 - ax_x0) * (v - xmin) / (xmax - xmin)

        def py(v):
            return ax_y0 + (ax_y1 - ax_y0) * (v - ymin) / (ymax - ymin)

        def pt(r):
            return np.array([px(float(r["day"])), py(float(r[YC])), 0])

        grid, ticks = VGroup(), VGroup()
        for v in np.arange(np.ceil(xmin / xstep) * xstep, xmax + 1e-9, xstep):
            grid.add(Line([px(v), ax_y0, 0], [px(v), ax_y1, 0], stroke_color=GRID, stroke_width=1.5))
            ticks.add(T(f"Nov {int(v)}", G["size_axis"], MUTED).move_to([px(v), ax_y0 - 0.28, 0]))
        for v in np.arange(np.ceil(ymin / ystep) * ystep, ymax + 1e-9, ystep):
            grid.add(Line([ax_x0, py(v), 0], [ax_x1, py(v), 0], stroke_color=GRID, stroke_width=1.5))
            ticks.add(T(int(v), G["size_axis"], MUTED).next_to([ax_x0, py(v), 0], LEFT, buff=0.15))
        axes = VGroup(Line([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0], stroke_color=INK, stroke_width=2.5),
                      Line([ax_x0, ax_y0, 0], [ax_x0, ax_y1, 0], stroke_color=INK, stroke_width=2.5))

        def line_through(df, col):
            pts = []
            for _, r in df.sort_values("day").iterrows():
                p = list(pt(r))
                if STEPS and pts:
                    pts.append([p[0], pts[-1][1], 0])
                pts.append(p)
            return VMobject(stroke_color=col, stroke_width=LW).set_points_as_corners(pts).set_z_index(3)

        def swap_caption(old, text, rt=0.5):
            new = T(text, G["size_caption"]).move_to([0, -3.55, 0]).set_z_index(7)
            self.play(*([FadeOut(old)] if old else []), FadeIn(new), run_time=rt)
            return new

        def col_box(tb, key):
            k = tb["ci"][key]
            w = tb["spec"][k][2]
            box = Rectangle(width=w - 0.08, height=(WIN_TOP - WIN_BOT) + 0.55, stroke_color=INK,
                            stroke_width=3, fill_opacity=0)
            return box.move_to([tb["xs"][k] + w / 2, (WIN_TOP + 0.55 + WIN_BOT) / 2, 0]).set_z_index(7)

        def tag(word, box):
            t = T(word, G["size_header"] + 2, G["background"], BOLD)
            bg = RoundedRectangle(corner_radius=0.08, width=max(0.42, t.width + 0.22), height=0.36,
                                  fill_color=INK, fill_opacity=1, stroke_width=0)
            return VGroup(bg, t.move_to(bg)).next_to(box, UP, buff=0.05).set_z_index(8)

        # ================= PART 1: one species =================
        t1 = build_table(first, cols(S["table_columns_first"]),
                         f"{FIRST} only: {len(first)} rows, one per day")
        mid1 = (TABLE_LEFT + t1["right"]) / 2
        self.add(mask_top, mask_bot)
        self.play(FadeIn(t1["header"]), Create(t1["hline"]), FadeIn(t1["rows"][:VISIBLE + 2]),
                  FadeIn(t1["bottom"]), FadeIn(t1["more"]), run_time=1.0)
        self.add(t1["rows"][VISIBLE + 2:])
        self.play(FadeIn(grid), FadeIn(axes), FadeIn(ticks), run_time=1.0)

        # choose x and y; headers become axis titles
        caption = swap_caption(None, S["caption_1"])
        bx, by = col_box(t1, XC), col_box(t1, YC)
        tx, ty = tag("x", bx), tag("y", by)
        self.play(Create(bx), FadeIn(tx), Create(by), FadeIn(ty), run_time=1.0)
        xtitle = T(S["x_label"].format(year=YEAR), G["size_axis_label"], MUTED).move_to([(ax_x0 + ax_x1) / 2, ax_y0 - 0.75, 0])
        ytitle = T(S["y_label"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to([ax_x0 - 0.85, (ax_y0 + ax_y1) / 2, 0])
        hx = t1["header"][t1["ci"][XC]].copy().set_z_index(9)
        hy = t1["header"][t1["ci"][YC]].copy().set_z_index(9)
        self.play(Transform(hx, xtitle, path_arc=0.4), Transform(hy, ytitle, path_arc=-0.4), run_time=1.4)
        self.wait(0.4)
        caption = swap_caption(caption, S["caption_2"])

        # rows one by one
        band = Rectangle(width=t1["right"] - TABLE_LEFT, height=ROW_H, fill_color=G["row_highlight"],
                         fill_opacity=1, stroke_width=0).set_z_index(-1)
        dots = []
        rows1 = t1["rows"]
        for i in range(min(N_SLOW, len(first))):
            fast = i >= N_FAST_AFTER
            r = first.iloc[i]
            P = pt(r)
            if i == 0:
                band.move_to([mid1, row_y(i), 0])
                self.play(FadeIn(band), run_time=0.25)
            else:
                self.play(band.animate.move_to([mid1, row_y(i), 0]), run_time=0.15 if fast else 0.3)
            cx = rows1[i][t1["ci"][XC]].copy().set_z_index(9)
            cy = rows1[i][t1["ci"][YC]].copy().set_z_index(9)
            mark_x = T(cell_text(r, XC), G["size_axis"], INK, BOLD).move_to([P[0], ax_y0 - 0.28, 0]).set_z_index(9)
            mark_y = T(cell_text(r, YC), G["size_axis"], INK, BOLD).next_to([ax_x0, P[1], 0], LEFT, buff=0.15).set_z_index(9)
            plate_x = BackgroundRectangle(mark_x, color=G["background"], fill_opacity=1, buff=0.14).set_z_index(8)
            plate_y = BackgroundRectangle(mark_y, color=G["background"], fill_opacity=1, buff=0.1).set_z_index(8)
            t_step = G["step_time_fast"] if fast else G["step_time_slow"]
            self.play(Transform(cx, mark_x), Transform(cy, mark_y), FadeIn(plate_x), FadeIn(plate_y),
                      run_time=t_step, rate_func=smooth)
            gx = DashedLine([P[0], ax_y0, 0], P, stroke_color=MUTED, stroke_width=2, dash_length=0.08)
            gy = DashedLine([ax_x0, P[1], 0], P, stroke_color=MUTED, stroke_width=2, dash_length=0.08)
            dot = Dot(P, radius=R, color=G["point_neutral"]).set_z_index(4)
            self.play(Create(gx), Create(gy), run_time=t_step * 0.5)
            self.play(GrowFromCenter(dot), run_time=0.2 if fast else 0.35)
            self.play(FadeOut(gx), FadeOut(gy), FadeOut(cx), FadeOut(cy), FadeOut(plate_x), FadeOut(plate_y),
                      run_time=0.15 if fast else 0.3)
            dots.append(dot)
            if i == 0:
                self.wait(0.3)

        # the rest of this species, fast
        self.play(FadeOut(band), run_time=0.2)
        caption = swap_caption(caption, S["caption_3"].format(N=len(first)), rt=0.4)
        rest = [Dot(pt(r), radius=R, color=G["point_neutral"]).set_z_index(4)
                for _, r in first.iloc[N_SLOW:].iterrows()]
        shift1 = ROW_H * max(0, len(first) - VISIBLE)
        self.play(rows1.animate.shift(UP * shift1),
                  LaggedStart(*[FadeIn(d, scale=0.5) for d in rest], lag_ratio=0.3),
                  run_time=2.0, rate_func=rate_functions.ease_in_out_sine)
        dots += rest

        # join in x order
        caption = swap_caption(caption, S["caption_4"])
        line1 = line_through(first, G["point_neutral"])
        self.play(Create(line1), run_time=2.0, rate_func=linear)
        self.wait(1.0)

        # ================= PART 2: all species =================
        caption = swap_caption(caption, S["caption_5"])
        t2 = build_table(full, cols(S["table_columns"]), f"All species: {len(full)} rows, one per day and species")
        self.play(FadeOut(t1["header"]), FadeOut(t1["hline"]), FadeOut(rows1), FadeOut(t1["bottom"]),
                  FadeOut(t1["more"]), FadeOut(bx), FadeOut(by), FadeOut(tx), FadeOut(ty), run_time=0.6)
        self.play(FadeIn(t2["header"]), FadeIn(t2["hline"]), FadeIn(t2["rows"][:VISIBLE + 2]),
                  FadeIn(t2["bottom"]), FadeIn(t2["more"]), run_time=0.8)
        self.add(t2["rows"][VISIBLE + 2:])
        rows2 = t2["rows"]
        hk = t2["ci"][HUE]

        def visible(rows):
            return [k for k in range(len(rows)) if WIN_BOT - 0.01 <= rows[k][0].get_center()[1] <= WIN_TOP + 0.01]

        def tint_rows(g):
            return [rows2[k][hk].animate.set_color(color(g)) for k in visible(rows2) if full[HUE].iloc[k] == g]

        # the first species takes its colour
        self.play(*[d.animate.set_color(color(FIRST)) for d in dots], line1.animate.set_stroke(color=color(FIRST)),
                  *tint_rows(FIRST), run_time=0.8)

        # legend, filled in one species at a time
        leg_title = T(HEADER_NAMES.get(HUE, HUE), G["size_axis_label"], MUTED, BOLD)
        leg_items = [VGroup(Dot(radius=0.08, color=color(g)), T(g, G["size_axis_label"], INK)).arrange(RIGHT, buff=0.15)
                     for g in GROUPS]
        leg = VGroup(leg_title, *leg_items).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        leg.move_to([ax_x1 - 0.1, ax_y1 - 0.1, 0], aligned_edge=UR).set_z_index(6)
        self.play(FadeIn(leg_title), FadeIn(leg_items[0]), run_time=0.4)

        shift2 = ROW_H * max(0, len(full) - VISIBLE)
        scrolled = False
        for j, g in enumerate(GROUPS[1:], start=1):
            sub = full[full[HUE] == g]
            last_row = int(np.flatnonzero(full[HUE].values == g).max())
            if last_row >= VISIBLE and not scrolled:   # bring this group's later rows into view first
                self.play(rows2.animate.shift(UP * shift2), run_time=0.8)
                scrolled = True
                self.play(*[a for h in GROUPS[:j] for a in tint_rows(h)], run_time=0.3)
            new = [Dot(pt(r), radius=R, color=color(g)).set_z_index(4) for _, r in sub.iterrows()]
            self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in new], lag_ratio=0.25),
                      *tint_rows(g), FadeIn(leg_items[j]), run_time=1.6)
            self.play(Create(line_through(sub, color(g))), run_time=1.6, rate_func=linear)
            self.wait(0.3)

        caption = swap_caption(caption, S["caption_6"])
        self.wait(G["end_hold"])
