"""Hybrid plots: two plots side by side slide together into one.

Three scenes (three videos):
  HybridViolinBox    violin plot + box plot
  HybridViolinSwarm  violin plot + swarm plot
  HybridHistKDE      histogram (as density) + density curve
All choices are read from anim_settings.xlsx (sheets 'Hybrid' and 'Global').
Render:  manim -qh --fps 30 hybrid_build.py HybridViolinBox HybridViolinSwarm HybridHistKDE
"""
import numpy as np
import pandas as pd
from manim import *
from anim_common import G, settings, color, T, penguins, HEADER_NAMES, INK, MUTED, GRID, texts, kde, nums

S = settings("Hybrid")
VC = S["value_column"]
GROUPS = texts(S["group_order"])
pen = penguins().dropna(subset=[VC]).reset_index(drop=True)
DATA = {g: pen.loc[pen["species"] == g, VC].values.astype(float) for g in GROUPS}
ALL = pen[VC].values.astype(float)
BW = float(S["bandwidth"])
VMIN, VMAX, VSTEP = float(S["v_min"]), float(S["v_max"]), float(S["v_step"])
Y0, Y1 = -2.2, 2.3
PANEL_W = 5.2
LEFT_X0, RIGHT_X0 = -5.9, 1.4          # left edges of the two panels
MID_X0 = -PANEL_W / 2 + 0.4              # left edge of the merged panel


def vy(v):
    return Y0 + (Y1 - Y0) * (v - VMIN) / (VMAX - VMIN)


def caption_mob(text):
    return T(text, G["size_caption"]).move_to([0, -3.55, 0])


def value_axis(x0):
    g = VGroup()
    for v in np.arange(np.ceil(VMIN / VSTEP) * VSTEP, VMAX + 1e-9, VSTEP):
        g.add(Line([x0, vy(v), 0], [x0 + PANEL_W, vy(v), 0], stroke_color=GRID, stroke_width=1.5))
        g.add(T(int(v), G["size_axis"], MUTED).next_to([x0, vy(v), 0], LEFT, buff=0.12))
    g.add(Line([x0, Y0, 0], [x0, Y1, 0], stroke_color=INK, stroke_width=2.5))
    g.add(T(S["value_label"], G["size_axis_label"], MUTED).rotate(PI / 2).move_to([x0 - 0.75, (Y0 + Y1) / 2, 0]))
    return g


def slots(x0):
    w = PANEL_W / len(GROUPS)
    return {g: x0 + w * (k + 0.5) for k, g in enumerate(GROUPS)}, w


def group_labels(x0):
    c, _ = slots(x0)
    return VGroup(*[T(g, G["size_axis_label"], color(g), BOLD).move_to([c[g], Y0 - 0.32, 0]) for g in GROUPS])


GRIDV = np.linspace(VMIN, VMAX, 400)


def violins(x0, fill=0.45):
    c, w = slots(x0)
    prof = {}
    for g in GROUPS:
        d = kde(DATA[g], GRIDV, BW, "density")
        keep = (GRIDV >= DATA[g].min() - 2 * BW) & (GRIDV <= DATA[g].max() + 2 * BW)
        prof[g] = (GRIDV[keep], d[keep])
    sc = (w * 0.42) / max(p[1].max() for p in prof.values())
    out = VGroup()
    for g in GROUPS:
        vv, d = prof[g]
        left = [[c[g] - a * sc, vy(b), 0] for a, b in zip(d, vv)]
        right = [[c[g] + a * sc, vy(b), 0] for a, b in zip(d, vv)]
        out.add(Polygon(*(left + right[::-1]), stroke_color=color(g), stroke_width=3, fill_color=color(g),
                        fill_opacity=fill))
    return out


def box_stats(v):
    q1, med, q3 = np.percentile(v, [25, 50, 75])
    iqr = q3 - q1
    lo, hi = v[v >= q1 - 1.5 * iqr].min(), v[v <= q3 + 1.5 * iqr].max()
    return q1, med, q3, lo, hi, v[(v < q1 - 1.5 * iqr) | (v > q3 + 1.5 * iqr)]


def boxes(x0, width_frac=0.45, fill=0.35, slim=False):
    c, w = slots(x0)
    out = VGroup()
    for g in GROUPS:
        q1, med, q3, lo, hi, outl = box_stats(DATA[g])
        bw = w * width_frac
        col = color(g)
        box = Rectangle(width=bw, height=vy(q3) - vy(q1), stroke_color=INK, stroke_width=3 if not slim else 2.5,
                        fill_color=INK if slim else col, fill_opacity=0.85 if slim else fill).move_to([c[g], (vy(q1) + vy(q3)) / 2, 0])
        medl = Line([c[g] - bw / 2, vy(med), 0], [c[g] + bw / 2, vy(med), 0],
                    stroke_color=G["background"] if slim else INK, stroke_width=5)
        whisk = VGroup(Line([c[g], vy(lo), 0], [c[g], vy(q1), 0], stroke_color=INK, stroke_width=3),
                       Line([c[g], vy(q3), 0], [c[g], vy(hi), 0], stroke_color=INK, stroke_width=3),
                       Line([c[g] - bw / 3, vy(lo), 0], [c[g] + bw / 3, vy(lo), 0], stroke_color=INK, stroke_width=3),
                       Line([c[g] - bw / 3, vy(hi), 0], [c[g] + bw / 3, vy(hi), 0], stroke_color=INK, stroke_width=3))
        outs = VGroup(*[Circle(radius=0.06, stroke_color=INK, stroke_width=2).move_to([c[g], vy(v), 0]) for v in outl])
        out.add(VGroup(whisk, box, medl, outs))
    return out


def swarm(x0, r):
    c, w = slots(x0)
    out = VGroup()
    for g in GROUPS:
        placed = []
        for v in np.sort(DATA[g]):
            y = vy(v)
            for k in range(200):
                dx = (k + 1) // 2 * (2 * r * 0.55) * (1 if k % 2 else -1)
                if all((dx - px_) ** 2 + (y - py_) ** 2 >= (2 * r) ** 2 * 0.98 for px_, py_ in placed):
                    break
            placed.append((dx, y))
            out.add(Dot([c[g] + dx, y, 0], radius=r, color=color(g)).set_stroke(INK, width=0.6))
    return out


def panel_title(text, x0):
    return T(text, G["size_axis_label"] + 2, INK, BOLD).move_to([x0 + PANEL_W / 2, Y1 + 0.55, 0])


class _Hybrid(Scene):
    def merge(self, left_parts, right_parts, right_axis, extra_after=None, caption_text=""):
        dl = MID_X0 - LEFT_X0
        dr = MID_X0 - RIGHT_X0
        self.play(left_parts.animate.shift(RIGHT * dl), right_parts.animate.shift(RIGHT * dr),
                  right_axis.animate.shift(RIGHT * dr).set_opacity(0), run_time=2.0)
        self.remove(right_axis)
        anims = extra_after() if extra_after else []
        cap = caption_mob(caption_text)
        self.play(*anims, FadeIn(cap), run_time=1.0)
        self.wait(G["end_hold"] + 1)


class HybridViolinBox(_Hybrid):
    def construct(self):
        axL, axR = value_axis(LEFT_X0), value_axis(RIGHT_X0)
        labL, labR = group_labels(LEFT_X0), group_labels(RIGHT_X0)
        vio, bx = violins(LEFT_X0), boxes(RIGHT_X0)
        tL, tR = panel_title(S["vb_left"], LEFT_X0), panel_title(S["vb_right"], RIGHT_X0)
        self.play(FadeIn(axL), FadeIn(labL), FadeIn(tL), run_time=0.8)
        self.play(LaggedStart(*[DrawBorderThenFill(v) for v in vio], lag_ratio=0.3), run_time=1.8)
        self.play(FadeIn(axR), FadeIn(labR), FadeIn(tR), run_time=0.8)
        self.play(LaggedStart(*[GrowFromCenter(b) for b in bx], lag_ratio=0.3), run_time=1.5)
        self.wait(1.0)
        slim = boxes(MID_X0, width_frac=0.09, slim=True)

        def after():
            return [Transform(bx, slim), vio.animate.set_fill(opacity=0.35)]

        self.play(FadeOut(tL), FadeOut(tR), FadeOut(labR), run_time=0.4)
        self.merge(VGroup(axL, labL, vio), VGroup(bx), axR, after, S["vb_caption"])


class HybridViolinSwarm(_Hybrid):
    def construct(self):
        axL, axR = value_axis(LEFT_X0), value_axis(RIGHT_X0)
        labL, labR = group_labels(LEFT_X0), group_labels(RIGHT_X0)
        vio, sw = violins(LEFT_X0), swarm(RIGHT_X0, float(S["swarm_point_radius"]))
        tL, tR = panel_title(S["vs_left"], LEFT_X0), panel_title(S["vs_right"], RIGHT_X0)
        self.play(FadeIn(axL), FadeIn(labL), FadeIn(tL), run_time=0.8)
        self.play(LaggedStart(*[DrawBorderThenFill(v) for v in vio], lag_ratio=0.3), run_time=1.8)
        self.play(FadeIn(axR), FadeIn(labR), FadeIn(tR), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(d, scale=0.5) for d in sw], lag_ratio=0.005), run_time=2.0)
        self.wait(1.0)

        def after():
            return [vio.animate.set_fill(opacity=0.18)]

        self.play(FadeOut(tL), FadeOut(tR), FadeOut(labR), run_time=0.4)
        self.merge(VGroup(axL, labL, vio), VGroup(sw), axR, after, S["vs_caption"])


class HybridHistKDE(_Hybrid):
    def construct(self):
        xmin, xmax = VMIN, VMAX
        ymax = 0.045

        def ax(x0):
            g = VGroup()
            px = lambda v: x0 + PANEL_W * (v - xmin) / (xmax - xmin)
            for v in np.arange(0, ymax + 1e-9, 0.01):
                y = Y0 + (Y1 - Y0) * v / ymax
                g.add(Line([x0, y, 0], [x0 + PANEL_W, y, 0], stroke_color=GRID, stroke_width=1.5))
                g.add(T(f"{v:g}", G["size_axis"], MUTED).next_to([x0, y, 0], LEFT, buff=0.12))
            for v in np.arange(np.ceil(xmin / 10) * 10, xmax + 1e-9, 10):
                g.add(T(int(v), G["size_axis"], MUTED).move_to([px(v), Y0 - 0.28, 0]))
            g.add(Line([x0, Y0, 0], [x0 + PANEL_W, Y0, 0], stroke_color=INK, stroke_width=2.5))
            g.add(T(S["value_label"], G["size_axis_label"], MUTED).move_to([x0 + PANEL_W / 2, Y0 - 0.7, 0]))
            g.add(T("density", G["size_axis_label"], MUTED).rotate(PI / 2).move_to([x0 - 0.8, (Y0 + Y1) / 2, 0]))
            return g, px

        axL, pxL = ax(LEFT_X0)
        axR, pxR = ax(RIGHT_X0)

        def yy(d):
            return Y0 + (Y1 - Y0) * d / ymax

        w, st = float(S["hist_bin_width"]), float(S["hist_bin_start"])
        edges = np.arange(st, ALL.max() + w + 1e-9, w)
        cnt, _ = np.histogram(ALL, edges)
        dens = cnt / (len(ALL) * w)
        col = "#5A7D9A"
        bars = VGroup(*[Rectangle(width=pxL(edges[k + 1]) - pxL(edges[k]), height=max(yy(d) - Y0, 1e-4),
                                  fill_color=col, fill_opacity=0.55, stroke_color=G["background"], stroke_width=2)
                        .move_to([(pxL(edges[k]) + pxL(edges[k + 1])) / 2, (Y0 + yy(d)) / 2, 0]) for k, d in enumerate(dens)])
        gx = np.linspace(xmin, xmax, 400)
        dk = kde(ALL, gx, nums(settings("KDE")["bandwidths"])[0], "density")   # same bell width as the KDE video
        curve = VMobject(stroke_color=INK, stroke_width=6).set_points_smoothly([[pxR(a), yy(b), 0] for a, b in zip(gx, dk)])
        tL, tR = panel_title(S["hk_left"], LEFT_X0), panel_title(S["hk_right"], RIGHT_X0)
        self.play(FadeIn(axL), FadeIn(tL), run_time=0.8)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.08), run_time=1.6)
        self.play(FadeIn(axR), FadeIn(tR), run_time=0.8)
        self.play(Create(curve), run_time=1.6)
        self.wait(1.0)
        self.play(FadeOut(tL), FadeOut(tR), run_time=0.4)
        self.merge(VGroup(axL, bars), VGroup(curve), axR, None, S["hk_caption"])
