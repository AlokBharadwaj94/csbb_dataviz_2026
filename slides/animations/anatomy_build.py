"""What is a plot? The elements of a plot, added one at a time to one example plot.

Follows the slide:
  Basic elements:  1 Axis (perpendicular, range)   2 Data (point, area)   3 Legend   4 Labels (title, axis, data)
  Other elements:  5 Statistical markers: error bars, confidence intervals, number of data points
Labels are kept generic ("Plot title", "x-axis label (unit)") so the video is about plots, not about penguins.
The data are the Palmer Penguins (columns from anim_settings.xlsx, sheet 'Anatomy').
Render:  manim -qh --fps 30 anatomy_build.py PlotAnatomy
"""
import numpy as np
from manim import *
from anim_common import G, settings, color, T, penguins, INK, MUTED, GRID

S = settings("Anatomy")
XC, YC, HUE = S["x_column"], S["y_column"], S["group_column"]
pen = penguins().dropna(subset=[XC, YC]).reset_index(drop=True)
GROUPS = sorted(pen[HUE].dropna().unique())

TITLE = "Plot title"
XLAB, YLAB = "x-axis label (unit)", "y-axis label (unit)"
X_MINOR, Y_MINOR = 4, 2          # minor intervals per major interval


class PlotAnatomy(Scene):
    def construct(self):
        ax_x0, ax_x1 = -5.5, 0.9
        ax_y0, ax_y1 = -2.5, 2.0
        xmin, xmax, xstep = float(S["x_min"]), float(S["x_max"]), float(S["x_step"])
        ymin, ymax, ystep = float(S["y_min"]), float(S["y_max"]), float(S["y_step"])
        px = lambda v: ax_x0 + (ax_x1 - ax_x0) * (v - xmin) / (xmax - xmin)
        py = lambda v: ax_y0 + (ax_y1 - ax_y0) * (v - ymin) / (ymax - ymin)
        small = G["size_axis"] + 1

        # ---------------- the list on the right (same words as the slide) ----------------
        LX = 1.75
        h1 = T("Basic elements", G["size_caption"] - 4, MUTED, BOLD)
        h2 = T("Other elements", G["size_caption"] - 4, MUTED, BOLD)
        rows = [("Axis", "perpendicular, range"), ("Data", "point, area"), ("Legend", ""),
                ("Labels", "title, axis, data"), ("Statistical markers", "")]
        items = VGroup()
        for k, (name, sub) in enumerate(rows, start=1):
            num = VGroup(Circle(radius=0.22, stroke_width=0, fill_color=INK, fill_opacity=1),
                         T(k, G["size_axis_label"], G["background"], BOLD))
            num[1].move_to(num[0])
            txt = T(name, G["size_caption"] - 4, INK)
            row = VGroup(num, txt).arrange(RIGHT, buff=0.22)
            if sub:
                row.add(T(f"({sub})", small, MUTED).next_to(txt, RIGHT, buff=0.15, aligned_edge=DOWN))
            items.add(row)
        stat_subs = VGroup(*[T("· " + s, small, MUTED) for s in ("error bars", "confidence intervals", "number of data points")])
        col = VGroup(h1, items[0], items[1], items[2], items[3], h2, items[4], *stat_subs)
        col.arrange(DOWN, aligned_edge=LEFT, buff=0.32)
        for s in stat_subs:
            s.shift(RIGHT * 0.6 + UP * 0.08)
        h2.shift(DOWN * 0.15); items[4].shift(DOWN * 0.15); stat_subs.shift(DOWN * 0.15)
        col.move_to([0, 0, 0]).align_to([LX, 0, 0], LEFT)

        def show(k):
            anims = [FadeIn(items[k - 1], shift=LEFT * 0.3)]
            anims += [items[j].animate.set_opacity(0.45) for j in range(k - 1)]
            return anims

        self.play(FadeIn(h1), run_time=0.4)

        # ---------------- 1. axis: perpendicular, then range (major and minor ticks) ----------------
        xa = Line([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0], stroke_color=INK, stroke_width=4)
        ya = Line([ax_x0, ax_y0, 0], [ax_x0, ax_y1, 0], stroke_color=INK, stroke_width=4)
        corner = VGroup(Line([ax_x0 + 0.28, ax_y0, 0], [ax_x0 + 0.28, ax_y0 + 0.28, 0], stroke_color=MUTED, stroke_width=2.5),
                        Line([ax_x0, ax_y0 + 0.28, 0], [ax_x0 + 0.28, ax_y0 + 0.28, 0], stroke_color=MUTED, stroke_width=2.5))
        self.play(*show(1), run_time=0.6)
        self.play(Create(xa), Create(ya), run_time=1.0)
        self.play(Create(corner), run_time=0.4)
        self.wait(0.6)
        self.play(FadeOut(corner), run_time=0.3)

        gridl, major, minor = VGroup(), VGroup(), VGroup()
        xs = np.arange(xmin, xmax + 1e-9, xstep)
        ys = np.arange(ymin - ymin % ystep + (ystep if ymin % ystep else 0), ymax + 1e-9, ystep)
        for v in xs:
            gridl.add(Line([px(v), ax_y0, 0], [px(v), ax_y1, 0], stroke_color=GRID, stroke_width=1.5))
            major.add(Line([px(v), ax_y0, 0], [px(v), ax_y0 - 0.12, 0], stroke_color=INK, stroke_width=2.5))
            major.add(T(int(v), G["size_axis"], MUTED).move_to([px(v), ax_y0 - 0.36, 0]))
        for v in ys:
            gridl.add(Line([ax_x0, py(v), 0], [ax_x1, py(v), 0], stroke_color=GRID, stroke_width=1.5))
            major.add(Line([ax_x0, py(v), 0], [ax_x0 - 0.12, py(v), 0], stroke_color=INK, stroke_width=2.5))
            major.add(T(int(v), G["size_axis"], MUTED).next_to([ax_x0 - 0.12, py(v), 0], LEFT, buff=0.1))
        for v in np.arange(xmin, xmax + 1e-9, xstep / X_MINOR):
            if not np.isclose((v - xmin) % xstep, 0):
                minor.add(Line([px(v), ax_y0, 0], [px(v), ax_y0 - 0.08, 0], stroke_color=INK, stroke_width=1.8))
        for v in np.arange(ymin, ymax + 1e-9, ystep / Y_MINOR):
            if not any(np.isclose(v, ys)):
                minor.add(Line([ax_x0, py(v), 0], [ax_x0 - 0.08, py(v), 0], stroke_color=INK, stroke_width=1.8))
        gridl.set_z_index(-1)
        self.play(LaggedStart(*[FadeIn(m) for m in major], lag_ratio=0.04), FadeIn(gridl), run_time=1.4)
        self.play(LaggedStart(*[Create(m) for m in minor], lag_ratio=0.02), run_time=0.9)
        self.wait(0.8)

        # ---------------- 2. data: points, then an area ----------------
        R = float(S["point_radius"])
        dots = VGroup(*[Dot([px(r[XC]), py(r[YC]), 0], radius=R, color=G["point_neutral"], fill_opacity=0.8)
                        for _, r in pen.iterrows()])
        self.play(*show(2), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in dots], lag_ratio=0.004), run_time=1.6)
        # area: the region the data cover, one shape per group (drawn grey for now)
        areas = VGroup()
        for g in GROUPS:
            sub = pen[pen[HUE] == g]
            pts = np.c_[sub[XC].map(px), sub[YC].map(py)]
            areas.add(Polygon(*[[*p, 0] for p in _hull(pts)], stroke_width=0, fill_color=G["point_neutral"], fill_opacity=0.18).set_z_index(-0.5))
        self.play(FadeIn(areas), run_time=1.0)
        self.wait(0.8)

        # ---------------- 3. legend ----------------
        self.play(*show(3), run_time=0.6)
        self.play(*[d.animate.set_color(color(pen[HUE].iloc[k])) for k, d in enumerate(dots)],
                  *[a.animate.set_fill(color(g), opacity=0.16) for a, g in zip(areas, GROUPS)], run_time=1.2)
        leg_rows = VGroup(*[VGroup(Dot(radius=0.08, color=color(g)), T(g, G["size_axis_label"], INK)).arrange(RIGHT, buff=0.15)
                            for g in GROUPS]).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        box = SurroundingRectangle(leg_rows, color=GRID, buff=0.15, corner_radius=0.06, stroke_width=2,
                                   fill_color=G["background"], fill_opacity=0.95)
        legend = VGroup(box, leg_rows).move_to([ax_x0 + 0.2, ax_y1 - 0.1, 0], aligned_edge=UL).set_z_index(6)
        self.play(FadeIn(legend, shift=DOWN * 0.2), run_time=0.7)
        self.wait(0.8)

        # ---------------- 4. labels: title, axis, data ----------------
        self.play(*show(4), run_time=0.6)
        title = T(TITLE, G["size_caption"], INK, BOLD).move_to([(ax_x0 + ax_x1) / 2, ax_y1 + 0.55, 0])
        xt = T(XLAB, G["size_axis_label"], INK).move_to([(ax_x0 + ax_x1) / 2, ax_y0 - 0.85, 0])
        yt = T(YLAB, G["size_axis_label"], INK).rotate(PI / 2).move_to([ax_x0 - 1.05, (ax_y0 + ax_y1) / 2, 0])
        self.play(Write(title), run_time=0.7)
        self.play(FadeIn(xt, shift=UP * 0.1), FadeIn(yt, shift=RIGHT * 0.1), run_time=0.7)
        k = int(pen[XC].idxmax())                    # label one data point with its values
        p = np.array([px(pen[XC][k]), py(pen[YC][k]), 0])
        dl = T(f"({int(pen[XC][k])}, {int(pen[YC][k])})", small, INK).move_to(p + np.array([-0.9, 0.75, 0])).set_z_index(7)
        arrow = Arrow(dl.get_bottom() + DOWN * 0.02, p + np.array([-0.05, 0.05, 0]), buff=0.06, stroke_width=2.5,
                      color=INK, max_tip_length_to_length_ratio=0.25).set_z_index(7)
        ring = Circle(radius=0.11, stroke_color=INK, stroke_width=2.5).move_to(p).set_z_index(7)
        self.play(Create(ring), GrowArrow(arrow), FadeIn(dl), run_time=0.8)
        self.wait(0.9)

        # ---------------- 5. statistical markers: error bars, confidence intervals, N ----------------
        self.play(FadeIn(h2), *show(5), run_time=0.7)
        self.play(dots.animate.set_opacity(0.3), areas.animate.set_fill(opacity=0.06),
                  FadeOut(ring), FadeOut(arrow), FadeOut(dl), run_time=0.5)
        sd_bars, ci_bars, means = VGroup(), VGroup(), VGroup()
        for g in GROUPS:
            sub = pen[pen[HUE] == g]
            mx, my, sx, sy, n = sub[XC].mean(), sub[YC].mean(), sub[XC].std(), sub[YC].std(), len(sub)
            cx, cy = 1.96 * sx / np.sqrt(n), 1.96 * sy / np.sqrt(n)
            sd_bars.add(_cross(px, py, mx, my, sx, sy, INK, 2.5, 0.08))
            # 95 % confidence interval of the mean: a small box (it is small: n is large)
            ci_bars.add(Rectangle(width=px(mx + cx) - px(mx - cx), height=py(my + cy) - py(my - cy), stroke_color=INK, stroke_width=2,
                                  fill_color=color(g), fill_opacity=1).move_to([px(mx), py(my), 0]))
            means.add(Dot([px(mx), py(my), 0], radius=0.11, color=color(g)).set_stroke(INK, width=2.5))
        for grp in (sd_bars, ci_bars, means):
            grp.set_z_index(5)
        ci_bars.set_z_index(5.5); means.set_z_index(6)
        self.play(FadeIn(stat_subs[0], shift=LEFT * 0.2), LaggedStart(*[GrowFromCenter(b) for b in sd_bars], lag_ratio=0.25),
                  FadeIn(means), run_time=1.3)
        self.wait(0.6)
        # zoom-in label on one group, so the small boxes are noticed
        gi = len(GROUPS) - 1
        sub = pen[pen[HUE] == GROUPS[gi]]
        mx, my, sx = sub[XC].mean(), sub[YC].mean(), sub[XC].std()
        sd_lab = T("± 1 SD", small, INK).next_to([px(mx + sx), py(my), 0], DOWN, buff=0.12)
        sd_lab = VGroup(BackgroundRectangle(sd_lab, color=G["background"], fill_opacity=0.9, buff=0.05), sd_lab).set_z_index(7)
        self.play(FadeIn(sd_lab), run_time=0.4)
        self.play(FadeIn(stat_subs[1], shift=LEFT * 0.2), FadeOut(means), LaggedStart(*[GrowFromCenter(b) for b in ci_bars], lag_ratio=0.25), run_time=1.2)
        ci_lab = T("95 % CI of the mean", small, INK).move_to([px(mx) + 0.55, py(my) - 1.15, 0]).set_z_index(7)
        ci_lab = VGroup(BackgroundRectangle(ci_lab, color=G["background"], fill_opacity=0.9, buff=0.06), ci_lab).set_z_index(7)
        ci_arrow = Arrow(ci_lab.get_top() + LEFT * 0.4, [px(mx) + 0.04, py(my) - 0.06, 0], buff=0.05, stroke_width=2.5, color=INK,
                         max_tip_length_to_length_ratio=0.25).set_z_index(7)
        self.play(FadeIn(ci_lab), GrowArrow(ci_arrow), run_time=0.7)
        self.wait(0.6)
        new_rows = VGroup(*[VGroup(Dot(radius=0.08, color=color(g)),
                                   T(f"{g} (n = {int((pen[HUE] == g).sum())})", G["size_axis_label"], INK)).arrange(RIGHT, buff=0.15)
                            for g in GROUPS]).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        new_box = SurroundingRectangle(new_rows, color=GRID, buff=0.15, corner_radius=0.06, stroke_width=2,
                                       fill_color=G["background"], fill_opacity=0.95)
        new_legend = VGroup(new_box, new_rows).move_to([ax_x0 + 0.2, ax_y1 - 0.1, 0], aligned_edge=UL).set_z_index(6)
        self.play(FadeIn(stat_subs[2], shift=LEFT * 0.2), Transform(legend, new_legend), run_time=1.0)
        self.wait(1.0)
        # everything together
        self.play(*[it.animate.set_opacity(1) for it in items], dots.animate.set_opacity(0.55), run_time=0.6)
        self.wait(G["end_hold"] + 1)


def _cross(px, py, mx, my, dx, dy, col, w, cap):
    """horizontal and vertical bar of half-length dx, dy around (mx, my), with small end caps"""
    parts = [Line([px(mx - dx), py(my), 0], [px(mx + dx), py(my), 0], stroke_color=col, stroke_width=w),
             Line([px(mx), py(my - dy), 0], [px(mx), py(my + dy), 0], stroke_color=col, stroke_width=w)]
    if cap:
        for s in (-1, 1):
            parts.append(Line([px(mx + s * dx), py(my) - cap, 0], [px(mx + s * dx), py(my) + cap, 0], stroke_color=col, stroke_width=w))
            parts.append(Line([px(mx) - cap, py(my + s * dy), 0], [px(mx) + cap, py(my + s * dy), 0], stroke_color=col, stroke_width=w))
    return VGroup(*parts)


def _hull(pts):
    """convex hull (monotone chain) of 2-D points, counter-clockwise"""
    pts = sorted(map(tuple, pts))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]
