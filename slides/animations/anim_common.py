"""Shared pieces for the plot animations: settings from anim_settings.xlsx, data, text helper."""
import os
import pandas as pd
from openpyxl import load_workbook
from manim import Text, ManimColor, WHITE, NORMAL, interpolate_color, config

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(HERE, "anim_settings.xlsx")


def _read_sheet(ws):
    out = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        key, val = row[0], row[1] if len(row) > 1 else None
        if key and val is not None:
            out[str(key).strip()] = val
    return out


_wb = load_workbook(SETTINGS_FILE, data_only=True)
G = _read_sheet(_wb["Global"])


def settings(sheet):
    """Settings of one plot sheet, e.g. settings('Scatter')."""
    return _read_sheet(_wb[sheet])


def cols(text):
    return [c.strip() for c in str(text).split(",") if c.strip()]


config.background_color = G["background"]
FONT = G["font"]
INK, MUTED, GRID = G["ink"], G["muted"], G["grid"]


def color(category):
    """Colour for a category value (Adelie, female, …); NaN -> unknown."""
    if category is None or (isinstance(category, float) and pd.isna(category)):
        return G["color_unknown"]
    return G.get(f"color_{category}", G["color_unknown"])


def tint(c, amount=0.72):
    return interpolate_color(ManimColor(c), WHITE, amount)


def T(s, size=None, col=None, weight=NORMAL):
    return Text(str(s), font=FONT, font_size=size or G["size_cell"], color=col or INK, weight=weight)


def penguins():
    """Palmer Penguins (CC0), rows in a shuffled order (order does not change any plot)."""
    pen = pd.read_csv(os.path.join(HERE, "penguins.csv"))
    return pen.sample(frac=1, random_state=int(G["shuffle_seed"])).reset_index(drop=True)


def fmt(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "NA"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def nests_table(year):
    """One row per (date, species): nests first found with an egg on that date, and the running total.

    From penguins_raw.csv: each nest (two adults) is counted once, on its 'Date Egg'.
    """
    r = pd.read_csv(os.path.join(HERE, "penguins_raw.csv"))
    r["date"] = pd.to_datetime(r["Date Egg"])
    r["species"] = r["Species"].str.split().str[0]
    r["nest"] = r["Individual ID"].str.extract(r"(N\d+)", expand=False)
    s = r[r.date.dt.year == int(year)].drop_duplicates(["species", "Island", "nest"])
    t = s.groupby(["date", "species"]).size().rename("found").reset_index().sort_values(["date", "species"])
    t["nests"] = t.groupby("species")["found"].cumsum()
    t["day"] = t["date"].dt.day
    return t.reset_index(drop=True)


HEADER_NAMES = {"species": "species", "island": "island", "sex": "sex",
                "flipper_length_mm": "flipper (mm)", "body_mass_g": "mass (g)",
                "bill_length_mm": "bill length (mm)", "bill_depth_mm": "bill depth (mm)",
                "date": "date", "nests": "nests so far", "bin": "bin", "row": "#"}


def col_width(column):
    return float(G.get(f"width_{column}", 1.5))


def nums(text):
    return [float(v) for v in str(text).split(",") if v.strip()]


def texts(text):
    return [t.strip() for t in str(text).split(",")]


def kde(values, grid, bw, scale="count"):
    """Gaussian KDE on grid; scale='count' gives penguins per unit, 'density' integrates to 1."""
    import numpy as np
    v = np.asarray(values, float)[:, None]
    d = np.exp(-0.5 * ((grid[None, :] - v) / bw) ** 2).sum(0) / (bw * np.sqrt(2 * np.pi))
    return d if scale == "count" else d / len(values)
