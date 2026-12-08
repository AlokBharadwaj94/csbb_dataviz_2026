"""What is a plot? Five parts, added one at a time to one example plot.

1 perpendicular axes, 2 numerical range, 3 graphics (points, curves, bars), 4 category legend,
5 statistical markers. A list on the right names each part as it appears.
All choices are read from anim_settings.xlsx (sheets 'Anatomy' and 'Global').
Render:  manim -qh --fps 30 anatomy_build.py PlotAnatomy
"""
import numpy as np
import pandas as pd
from manim import *
from anim_common import G, settings, color, T, penguins, HEADER_NAMES, INK, MUTED, GRID

S = settings("Anatomy")
XC, YC, HUE = S["x_column"], S["y_column"], S["group_column"]
pen = penguins().dropna(subset=[XC, YC]).reset_index(drop=True)
GROUPS = sorted(pen[HUE].dropna().unique())


class PlotAnatomy(Scene):
    def construct(self):
        ax_x0, ax_x1 = -5.6, 0.9
        ax_y0, ax_y1 = -2.4, 2.4
        if str(S.get("title", "")).strip():
            self.add(T(S["title"], G["size_caption"] + 6, INK, BOLD).to_edge(UP, buff=0.3))
            ax_y1 = 2.1
        xmin, xmax, xstep = float(S["x_min"]), float(S["x_max"]), float(S["x_step"])
        ymin, ymax, ystep = float(S["y_min"]), float(S["y_max"]), float(S["y_step"])

        def px(v):
            return ax_x0 + (ax_x1 - ax_x0) * (v - xmin) / (xmax - xmin)

        def py(v):
            return ax_y0 + (ax_y1 - ax_y0) * (v - ymin) / (ymax - ymin)

        # ---------------- the list on the right ----------------
        names = [S[f"part_{k}"] for k in range(1, 6)]
        items = VGroup()
        for k, name in enumerate(names, start=1):
            num = VGroup(Circle(radius=0.24, stroke_color=INK, stroke_width=2.5, fill_color=INK, fill_opacity=1),
                         T(k, G["size_axis_label"] + 2, G["background"], BOLD))
            num[1].move_to(num[0])
            txt = T(name, G["size_caption"] - 4, INK)
            items.add(VGroup(num, txt).arrange(RIGHT, buff=0.25))
        items.arrange(DOWN, aligned_edge=LEFT, buff=0.55).move_to([4.3, 0.1, 0]).align_to([1.55, 0, 0], LEFT)
        notes = {3: S["note_3"], 5: S["note_5"]}

        def show_item(k):
            it = items[k - 1]
            anims = [FadeIn(it, shift=LEFT * 0.3)]
            for j in range(k - 1):
                anims.append(items[j].animate.set_opacity(0.45))
            return anims

        def note(k):
            return T(notes[k], G["size_axis"] + 2, MUTED).next_to(items[k - 1][1], DOWN, buff=0.1).align_to(items[k - 1][1], LEFT)

        # ---------------- 1. perpendicular axes ----------------
        xa = Line([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0], stroke_color=INK, stroke_width=4)
        ya = Line([ax_x0, ax_y0, 0], [ax_x0, ax_y1, 0], stroke_color=INK, stroke_width=4)
        corner = VGroup(Line([ax_x0 + 0.28, ax_y0, 0], [ax_x0 + 0.28, ax_y0 + 0.28, 0], stroke_color=MUTED, stroke_width=2.5),
                        Line([ax_x0, ax_y0 + 0.28, 0], [ax_x0 + 0.28, ax_y0 + 0.28, 0], stroke_color=MUTED, stroke_width=2.5))
        self.play(*show_item(1), run_time=0.6)
        self.play(Create(xa), Create(ya), run_time=1.2)
        self.play(Create(corner), run_time=0.5)
        self.wait(1.2)
        self.play(FadeOut(corner), run_time=0.3)

        # ---------------- 2. numerical range ----------------
        gridl, tk = VGroup(), VGroup()
        for v in np.arange(xmin, xmax + 1e-9, xstep):
            gridl.add(Line([px(v), ax_y0, 0], [px(v), ax_y1, 0], stroke_color=GRID, stroke_width=1.5))
            tk.add(Line([px(v), ax_y0, 0], [px(v), ax_y0 - 0.1, 0], stroke_color=INK, stroke_width=2.5))
            tk.add(T(int(v), G["size_axis"], MUTED).move_to([px(v), ax_y0 - 0.33, 0]))
        for v in np.arange(ymin - ymin % ystep + (ystep if ymin % ystep else 0), ymax + 1e-9, ystep):
            gridl.add(Line([ax_x0, py(v), 0], [ax_x1, py(v), 0], stroke_color=GRID, stroke_width=1.5))
            tk.add(Line([ax_x0, py(v), 0], [ax_x0 - 0.1, py(v), 0], stroke_color=INK, stroke_width=2.5))
            tk.add(T(int(v), G["size_axis"], MUTED).next_to([ax_x0 - 0.1, py(v), 0], LEFT, buff=0.1))
        gridl.set_z_index(-1)
        xt = T(S["x_label"], G["size_axis_label"], MUTED).move_to([(ax_x0 + ax_x1) / 2, ax_y0 - 0.8, 0])
        yt = T(S["y_label"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to([ax_x0 - 1.0, (ax_y0 + ax_y1) / 2, 0])
        self.play(*show_item(2), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(m) for m in tk], lag_ratio=0.05), FadeIn(gridl), run_time=1.6)
        self.play(FadeIn(xt), FadeIn(yt), run_time=0.6)
        self.wait(1.0)

        # ---------------- 3. graphics: points, then a curve ----------------
        R = float(S["point_radius"])
        dots = VGroup(*[Dot([px(r[XC]), py(r[YC]), 0], radius=R, color=G["point_neutral"], fill_opacity=0.8)
                        for _, r in pen.iterrows()])
        b, a = np.polyfit(pen[XC], pen[YC], 1)
        fit = Line([px(xmin + 200), py(a + b * (xmin + 200)), 0], [px(xmax - 200), py(a + b * (xmax - 200)), 0],
                   stroke_color=INK, stroke_width=5).set_z_index(3)
        self.play(*show_item(3), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in dots], lag_ratio=0.004), run_time=1.8)
        n3 = note(3)
        self.play(Create(fit), FadeIn(n3), run_time=1.2)
        self.wait(1.0)

        # ---------------- 4. category legend ----------------
        self.play(*show_item(4), n3.animate.set_opacity(0.45), run_time=0.6)
        self.play(*[d.animate.set_color(color(pen[HUE].iloc[k])) for k, d in enumerate(dots)],
                  fit.animate.set_stroke(opacity=0.35), run_time=1.4)
        leg_items = VGroup(T(HEADER_NAMES.get(HUE, HUE), G["size_axis_label"], MUTED, BOLD))
        for g in GROUPS:
            leg_items.add(VGroup(Dot(radius=0.08, color=color(g)), T(g, G["size_axis_label"], INK)).arrange(RIGHT, buff=0.15))
        leg_items.arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        legend = VGroup(SurroundingRectangle(leg_items, color=GRID, buff=0.15, corner_radius=0.06, stroke_width=2,
                                             fill_color=G["background"], fill_opacity=0.95), leg_items)
        legend.move_to([ax_x0 + 0.2, ax_y1 - 0.15, 0], aligned_edge=UL).set_z_index(6)
        self.play(FadeIn(legend, shift=DOWN * 0.2), run_time=0.8)
        self.wait(1.0)

        # ---------------- 5. statistical markers ----------------
        self.play(*show_item(5), run_time=0.6)
        markers = VGroup()
        for g in GROUPS:
            sub = pen[pen[HUE] == g]
            mx, my, sx, sy = sub[XC].mean(), sub[YC].mean(), sub[XC].std(), sub[YC].std()
            c = color(g)
            eb = VGroup(Line([px(mx - sx), py(my), 0], [px(mx + sx), py(my), 0], stroke_color=INK, stroke_width=3.5),
                        Line([px(mx), py(my - sy), 0], [px(mx), py(my + sy), 0], stroke_color=INK, stroke_width=3.5),
                        *[Line([px(mx + s * sx), py(my) - 0.09, 0], [px(mx + s * sx), py(my) + 0.09, 0], stroke_color=INK, stroke_width=3.5) for s in (-1, 1)],
                        *[Line([px(mx) - 0.09, py(my + s * sy), 0], [px(mx) + 0.09, py(my + s * sy), 0], stroke_color=INK, stroke_width=3.5) for s in (-1, 1)])
            m = Dot([px(mx), py(my), 0], radius=0.13, color=c).set_stroke(INK, width=3)
            markers.add(VGroup(eb, m).set_z_index(5))
        n5 = note(5)
        self.play(dots.animate.set_opacity(0.35), FadeOut(fit), run_time=0.6)
        self.play(LaggedStart(*[GrowFromCenter(mk) for mk in markers], lag_ratio=0.3), FadeIn(n5), run_time=1.6)
        self.wait(1.0)
        # all five together
        self.play(*[it.animate.set_opacity(1) for it in items], n3.animate.set_opacity(1), run_time=0.6)
        self.wait(G["end_hold"] + 1)
