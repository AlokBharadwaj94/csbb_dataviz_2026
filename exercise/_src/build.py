"""
Builds the interactive activity sheets in exercise/ from the templates in exercise/_src/templates/.

Each sheet is one self-contained HTML file (style, plotting code and data inlined),
so it works offline, from a USB stick, or on GitHub Pages.

Run from anywhere:   python exercise/_src/build.py
Needs: numpy pandas matplotlib seaborn scikit-learn scikit-image pillow
To change a sheet, edit its template (text and JavaScript) and rebuild.
"""
import base64, io, json, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)                      # exercise/
TPL = os.path.join(HERE, "templates")
CSS = open(os.path.join(HERE, "common.css")).read()
DVJS = open(os.path.join(HERE, "dv.js")).read()


def png_b64(arr):
    from PIL import Image
    buf = io.BytesIO(); Image.fromarray(arr).save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


# ---------------------------------------------------------------- data for each sheet
def data_error_bars():
    from sklearn.datasets import load_breast_cancer
    bc = load_breast_cancer(as_frame=True); f = bc.frame
    col = "mean texture"
    return {"benign": f.loc[f.target == 1, col].round(2).tolist(),
            "malignant": f.loc[f.target == 0, col].round(2).tolist()}


def _penguins():
    import seaborn as sns
    return sns.load_dataset("penguins").dropna(subset=["bill_length_mm", "bill_depth_mm", "flipper_length_mm"])


def data_hidden_humps():
    p = _penguins()
    return {"all": p.flipper_length_mm.astype(int).tolist(),
            "species": {s: g.flipper_length_mm.astype(int).tolist() for s, g in p.groupby("species")}}


def data_trend_flip():
    p = _penguins()
    rows = [[float(r.bill_length_mm), float(r.bill_depth_mm), r.species, r.island,
             (r.sex if isinstance(r.sex, str) else None)] for r in p.itertuples()]
    return {"rows": rows}


def data_same_stats():
    import seaborn as sns
    a = sns.load_dataset("anscombe")
    return {"sets": {k: g[["x", "y"]].values.round(2).tolist() for k, g in a.groupby("dataset")}}


def data_kidney_stones():
    # Charig et al. 1986, BMJ 292:879 — [successes, patients]
    return {"A": {"small": [81, 87], "large": [192, 263]}, "B": {"small": [234, 270], "large": [55, 80]}}


def data_dont_split():
    from sklearn.datasets import load_diabetes
    d = load_diabetes(as_frame=True, scaled=False).frame
    return {"bp": d.bp.round(0).astype(int).tolist(), "y": d.target.astype(int).tolist()}


def _luts():
    import matplotlib
    out = {}
    for name, mpl in [("gray", "gray"), ("viridis", "viridis"), ("magma", "magma"), ("jet", "jet"), ("hsv", "hsv")]:
        cm = matplotlib.colormaps[mpl]
        out[name] = (np.array([cm(i / 255)[:3] for i in range(256)]) * 255).round().astype(int).tolist()
    return out


def data_image_display():
    from skimage import data
    img = data.cell()
    return {"w": int(img.shape[1]), "h": int(img.shape[0]), "png": png_b64(img.astype(np.uint8)), "luts": _luts()}


def data_colour_channels():
    from skimage import data, exposure, transform
    ret = data.retina()
    size = 620
    small = (transform.resize(ret, (size, size), anti_aliasing=True, preserve_range=True)).round().astype(np.uint8)
    clahe = exposure.equalize_adapthist(small[..., 1])
    clahe = (clahe * 255).round().astype(np.uint8)
    return {"w": size, "h": size, "rgb": png_b64(small), "clahe": png_b64(clahe)}


def data_table_vs_plot():
    import seaborn as sns
    h = sns.load_dataset("healthexp")
    p = h.pivot(index="Year", columns="Country", values="Life_Expectancy")
    sp = h.pivot(index="Year", columns="Country", values="Spending_USD")
    # answers are computed from the data, so they cannot drift from it
    highest_le_from_1990 = set(p.loc[1990:].idxmax(axis=1)); assert len(highest_le_from_1990) == 1
    rose_2020 = (p.loc[2020] - p.loc[2019]); assert (rose_2020 > 0).sum() == 1
    q = {"table": [
            {"q": "Which country had the second highest life expectancy in 2010?", "a": p.loc[2010].sort_values().index[-2]},
            {"q": "Only one country's life expectancy went up from 2019 to 2020. Which one?", "a": rose_2020.idxmax()},
            {"q": "Before 1990, which country had the lowest life expectancy in most years?", "a": p.loc[:1989].idxmin(axis=1).mode()[0]}],
         "plot": [
            {"q": "Which country spent the second most per person in 2020?", "a": sp.loc[2020].sort_values().index[-2]},
            {"q": "Whose spending grew the most (in dollars) from 2000 to 2010?", "a": (sp.loc[2010] - sp.loc[2000]).idxmax()},
            {"q": "From 1990 on, which country had the highest life expectancy every single year?", "a": highest_le_from_1990.pop()}]}
    rows = [[int(r.Year), r.Country, round(float(r.Spending_USD), 1), round(float(r.Life_Expectancy), 1)] for r in h.itertuples()]
    return {"rows": rows, "countries": sorted(h.Country.unique()), "questions": q}


def data_challenger():
    # Dalal, Fowlkes & Hoadley (1989) via R package vcd (SpaceShuttle); flight 4 has no data (boosters not recovered)
    import pandas as pd
    d = pd.read_csv(os.path.join(HERE, "data", "SpaceShuttle.csv")).dropna(subset=["nFailures"])
    return {"flights": [[int(r.Temperature), int(r.nFailures), i + 1] for i, r in zip(d.index, d.itertuples())]}


def data_plots_explained():
    # the same three datasets and plot choices as the block 3 slides (b3/make_b3.py)
    import seaborn as sns
    from sklearn.datasets import load_breast_cancer
    bc = load_breast_cancer(as_frame=True).frame
    feats = [c for c in bc.columns if c.startswith("mean ")]
    diag = np.where(bc.target == 1, "benign", "malignant")
    fm = sns.load_dataset("fmri").query("region == 'parietal' and event == 'stim'")
    fm = fm.sort_values(["subject", "timepoint"], key=lambda c: c.str[1:].astype(int) if c.name == "subject" else c).reset_index(drop=True)
    pen = sns.load_dataset("penguins").dropna(subset=["flipper_length_mm"]).reset_index(drop=True)
    # facts quoted in the answers: computed here so they cannot drift from the data
    peak = fm.pivot_table(index="timepoint", columns="subject", values="signal").max()
    tex = {d: bc.loc[diag == d, "mean texture"] for d in ("benign", "malignant")}
    q = {s: np.percentile(g, [25, 50, 75]).tolist() for s, g in pen.groupby("species")["flipper_length_mm"]}
    facts = {"peak_lo": round(float(peak.min()), 2), "peak_hi": round(float(peak.max()), 2),
             "tex": {d: [round(float(v.mean()), 1), float(v.min()), float(v.max()), int(len(v))] for d, v in tex.items()},
             "pen_n": pen.species.value_counts().to_dict(), "pen_q": q,
             "rad_min": float(bc["mean radius"].min()), "rad_max": float(bc["mean radius"].max())}
    return {"bc": {**{c: bc[c].tolist() for c in feats}, "diagnosis": diag.tolist()},
            "fmri": {"subject": fm.subject.tolist(), "timepoint": fm.timepoint.astype(int).tolist(),
                     "event": fm.event.tolist(), "region": fm.region.tolist(), "signal": fm.signal.round(4).tolist()},
            "pen": {"species": pen.species.tolist(), "flipper_length_mm": pen.flipper_length_mm.astype(int).tolist()},
            "facts": facts}


# ---------------------------------------------------------------- one dataset, eight plots (penguins)
PP_SECTIONS = [
    # (data key, columns shown, code, "try this" code)
    ("pen_all", ["species", "island"],
     """import seaborn as sns

# df is the table above: one row per penguin
# count the rows of each species: bar height = count
sns.countplot(data=df, x="species", order=["Adelie", "Chinstrap", "Gentoo"])""",
     """import seaborn as sns
import matplotlib.pyplot as plt

sns.countplot(data=df, x="species", order=["Adelie", "Chinstrap", "Gentoo"])

# try this: start the y-axis at 60 instead of 0
plt.ylim(60, 160)"""),
    ("pen", ["species", "flipper_length_mm", "body_mass_g"],
     """import seaborn as sns

# df is the table above: one row per penguin
# each row becomes one point: x = flipper length, y = body mass, colour = species
sns.scatterplot(data=df, x="flipper_length_mm", y="body_mass_g", hue="species")""",
     """import seaborn as sns

# try this: change the marker size with s= (the default is about 36)
sns.scatterplot(data=df, x="flipper_length_mm", y="body_mass_g", hue="species", s=250)"""),
    ("nests", ["day", "species", "nests"],
     """import seaborn as sns

# df is the table above: one row per day and species
# nests = nests found with an egg so far (November 2008)
# points joined in order of day, one line per species; marker="o" keeps the dots
sns.lineplot(data=df, x="day", y="nests", hue="species", marker="o",
             hue_order=["Adelie", "Chinstrap", "Gentoo"])""",
     """import seaborn as sns

# try this: no markers, and a step after each visit instead of a straight line
sns.lineplot(data=df, x="day", y="nests", hue="species", drawstyle="steps-post",
             hue_order=["Adelie", "Chinstrap", "Gentoo"])"""),
    ("pen", ["species", "flipper_length_mm"],
     """import seaborn as sns

# df is the table above: one row per penguin
# per species: box from 25% to 75%, line at 50% (the median),
# whiskers to the furthest value within 1.5 box lengths, circles beyond
sns.boxplot(data=df, x="species", y="flipper_length_mm")""",
     """import seaborn as sns

# try this: show the mean too, and let the whiskers reach the min and max
sns.boxplot(data=df, x="species", y="flipper_length_mm", showmeans=True, whis=(0, 100))"""),
    ("pen", ["species", "flipper_length_mm"],
     """import seaborn as sns

# df is the table above: one row per penguin
# cut flipper length into bins 5 mm wide, count the penguins in each bin
sns.histplot(data=df, x="flipper_length_mm", binwidth=5)""",
     """import seaborn as sns

# try this: bins 20 mm wide (then try binwidth=1)
sns.histplot(data=df, x="flipper_length_mm", binwidth=20, binrange=(160, 240))"""),
    ("pen", ["species", "flipper_length_mm"],
     """import seaborn as sns

# df is the table above: one row per penguin
# a small bell curve on every value, all added up; the area under the curve is 1
sns.kdeplot(data=df, x="flipper_length_mm")

# small ticks at the bottom: the values themselves
sns.rugplot(data=df, x="flipper_length_mm", color="black")""",
     """import seaborn as sns

# try this: bw_adjust makes every bell narrower (< 1) or wider (> 1)
sns.kdeplot(data=df, x="flipper_length_mm", bw_adjust=0.25)
sns.kdeplot(data=df, x="flipper_length_mm", bw_adjust=2.5)"""),
    ("pen", ["species", "flipper_length_mm"],
     """import seaborn as sns

# df is the table above: one row per penguin
# per species: a density curve, turned on its side and mirrored
sns.violinplot(data=df, x="species", y="flipper_length_mm", hue="species")""",
     """import seaborn as sns

# try this: narrower bells, and every penguin as a dot inside
sns.violinplot(data=df, x="species", y="flipper_length_mm", hue="species",
               bw_adjust=0.4, inner="point")"""),
    ("pen", ["species", "flipper_length_mm"],
     """import seaborn as sns
import matplotlib.pyplot as plt

# violin + swarm: the shape, and every penguin as a dot
plt.figure()
sns.violinplot(data=df, x="species", y="flipper_length_mm", inner=None, fill=False)
sns.swarmplot(data=df, x="species", y="flipper_length_mm", hue="species", size=3)

# violin + box: the shape, and the summary numbers (inner="box")
plt.figure()
sns.violinplot(data=df, x="species", y="flipper_length_mm", hue="species", inner="box")

# histogram + density curve, both as density so they share the y-axis
plt.figure()
sns.histplot(data=df, x="flipper_length_mm", binwidth=5, stat="density", kde=True)""",
     """import seaborn as sns

# try this: split each violin by sex (a fourth kind of hybrid)
sns.violinplot(data=df, x="species", y="flipper_length_mm", hue="sex", split=True, inner="quart")"""),
]
PP_HYBRID_EXTRA_COLS = ["sex"]


def _pp_tables():
    import pandas as pd
    import seaborn as sns
    raw = sns.load_dataset("penguins")
    order = ["Adelie", "Chinstrap", "Gentoo"]
    pen = raw.dropna(subset=["flipper_length_mm", "body_mass_g"]).reset_index(drop=True)
    pen["flipper_length_mm"] = pen.flipper_length_mm.astype(int)
    pen["body_mass_g"] = pen.body_mass_g.astype(int)
    # nests: Palmer Penguins raw table (CC0), each nest once, on the day it was found with an egg (2008)
    r = pd.read_csv(os.path.join(HERE, "data", "penguins_raw.csv"))
    r["date"] = pd.to_datetime(r["Date Egg"])
    r["species"] = r["Species"].str.split().str[0]
    r["nest"] = r["Individual ID"].str.extract(r"(N\d+)", expand=False)
    s = r[r.date.dt.year == 2008].drop_duplicates(["species", "Island", "nest"])
    t = s.groupby(["date", "species"]).size().rename("found").reset_index().sort_values(["date", "species"])
    t["nests"] = t.groupby("species")["found"].cumsum()
    t["day"] = t.date.dt.day
    nests = t[["day", "species", "nests"]].reset_index(drop=True)
    return {"pen_all": raw[["species", "island"]], "pen": pen, "nests": nests}


def _pp_png(code, df):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns
    plt.close("all")
    plt.rcParams.update({"figure.figsize": (6.4, 4.2), "figure.dpi": 100, "axes.spines.top": False, "axes.spines.right": False})
    exec(code, {"sns": sns, "plt": plt, "df": df.copy(), "pd": __import__("pandas"), "np": np})
    out = []
    for num in plt.get_fignums():
        buf = io.BytesIO()
        plt.figure(num).savefig(buf, format="png", dpi=90, bbox_inches="tight", facecolor="white")
        out.append("data:image/png;base64," + base64.b64encode(buf.getvalue()).decode())
    plt.close("all")
    return out


def data_penguin_plots():
    tabs = _pp_tables()
    sections = []
    for key, cols, code, tryc in PP_SECTIONS:
        df = tabs[key]
        use = cols + [c for c in PP_HYBRID_EXTRA_COLS if code is PP_SECTIONS[-1][2] and c in df.columns]
        sub = df[use]
        sections.append({"cols": use,
                         "data": {c: [None if (isinstance(v, float) and np.isnan(v)) else (v.item() if hasattr(v, "item") else v)
                                      for v in sub[c].tolist()] for c in use},
                         "code": code,
                         "img": _pp_png(code, df)})
    return {"sections": sections}


# ---------------------------------------------------------------- plot aesthetics (block 4)
def _jpg_b64(arr, q=88):
    from PIL import Image
    buf = io.BytesIO(); Image.fromarray(arr).save(buf, format="JPEG", quality=q, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def _fig_png(fig):
    import matplotlib.pyplot as plt
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=100, facecolor="white"); plt.close(fig)
    from PIL import Image
    arr = np.asarray(Image.open(io.BytesIO(buf.getvalue())).convert("RGB"))
    return png_b64(arr)


def _aes_charts():
    """Plots used as input for the colour-blindness simulator."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns
    plt.rcParams.update({"font.size": 13, "axes.spines.top": False, "axes.spines.right": False})
    out = {}
    f = sns.load_dataset("flights")
    fig, ax = plt.subplots(figsize=(9, 5.6))
    cols = sns.color_palette("hls", 12)
    for c, (yr, g) in zip(cols, f.groupby("year")):
        ax.plot(range(12), g.passengers.values, "-", color=c, lw=2.2, label=str(yr))
    ax.set_xticks(range(12), [m[:3] for m in f.month.cat.categories]); ax.set_ylabel("Passengers (thousands)")
    ax.set_title("Airline passengers per month, one line per year")
    ax.legend(ncol=2, fontsize=10.5, frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0)); fig.tight_layout()
    out["lines"] = _fig_png(fig)
    pen = sns.load_dataset("penguins").dropna(subset=["flipper_length_mm", "body_mass_g"])
    for key, pal in [("scatter", None), ("scatter_rg", {"Adelie": "#d62728", "Chinstrap": "#2ca02c", "Gentoo": "#8c564b"})]:
        fig, ax = plt.subplots(figsize=(9, 5.6))
        sns.scatterplot(data=pen, x="flipper_length_mm", y="body_mass_g", hue="species", palette=pal, s=42, ax=ax,
                        hue_order=["Adelie", "Chinstrap", "Gentoo"])
        ax.set_xlabel("Flipper length (mm)"); ax.set_ylabel("Body mass (g)"); ax.legend(title="species", frameon=False)
        ax.set_title("Penguins: " + ("seaborn's default colours" if pal is None else "red, green and brown")); fig.tight_layout()
        out[key] = _fig_png(fig)
    return out


def data_plot_aesthetics():
    from PIL import Image
    from skimage import data, exposure, transform
    D = os.path.join(HERE, "data")
    rd = lambda n: np.asarray(Image.open(os.path.join(D, "bbbc034", n)).convert("RGB"))
    small = lambda a, n=512: transform.resize(a, (n, n), anti_aliasing=True, preserve_range=True).round().astype(np.uint8)
    ret = small(data.retina())
    cells_raw = small(rd("cells_raw_rgb.png"))
    cells_enh = small(rd("cells_enhanced_rgb.png"))
    gfp = small(rd("cells_gfp.png"))[..., 1]
    ret_crop = ret[130:386, 0:256]                   # 256 x 256 pixels around the optic disc
    img = {"retina": _jpg_b64(ret, 92), "cells_raw": _jpg_b64(cells_raw, 94), "cells": _jpg_b64(cells_enh, 90),
           "gfp": _jpg_b64(gfp, 92), "retina_green": _jpg_b64(ret[..., 1], 92),
           "cells_crop": png_b64(rd("cells_crop256.png")), "retina_crop": png_b64(ret_crop)}
    img.update(_aes_charts())
    clahe = {}
    for key, g in [("retina", ret[..., 1]), ("cells_raw", cells_raw[..., 1])]:
        for k, lim in enumerate([0.005, 0.015, 0.04]):
            c = exposure.equalize_adapthist(g, clip_limit=lim)
            img[f"clahe_{key}_{k}"] = _jpg_b64((c * 255).round().astype(np.uint8), 90)
    t = pd_read(os.path.join(D, "hadcrut5_global_annual.csv"))
    m = pd_read(os.path.join(D, "ersstv5_anomaly_2021.csv"), index_col=0)
    grid = [[None if np.isnan(v) else round(float(v), 2) for v in row] for row in m.values]
    return {"img": img, "luts": _luts2(),
            "temp": {"year": t.year.tolist(), "anom": t.anomaly_C.round(3).tolist()},
            "sst": {"lat": [float(v) for v in m.index], "lon": [float(v) for v in m.columns], "v": grid}}


def pd_read(path, **kw):
    import pandas as pd
    return pd.read_csv(path, comment="#", **kw)


def _luts2():
    import matplotlib
    out = {}
    for name in ["gray", "jet", "viridis", "cividis", "magma", "RdBu_r", "hot"]:
        cm = matplotlib.colormaps[name]
        out[name] = (np.array([cm(i / 255)[:3] for i in range(256)]) * 255).round().astype(int).tolist()
    return out


SHEETS = [  # file name, data function, one-line description for the index, folder
    ("table_vs_plot", data_table_vs_plot, "Answer questions from a table, then from a plot, against the clock. Everyone does both, then judges whether it was a fair test.", "why_dataviz"),
    ("same_stats", data_same_stats, "Anscombe's quartet plus a point editor: build your own fake with r = 0.82.", "why_dataviz"),
    ("challenger", data_challenger, "The Challenger launch: the same flights plotted with and without the ones that went well.", "why_dataviz"),
    ("error_bars", data_error_bars, "SEM vs SD vs points: tiny error bars next to huge overlap. Real breast tumour data.", ""),
    ("hidden_humps", data_hidden_humps, "Bar, box, histogram, KDE, violin, strip: which plot can show two humps? Bins and smoothing as choices.", ""),
    ("trend_flip", data_trend_flip, "Simpson's paradox: a falling trend that rises inside every species. Colour as a scientific choice.", ""),
    ("kidney_stones", data_kidney_stones, "B wins overall, A wins in every group. Composition plots and a mix slider. Real clinical data.", ""),
    ("dont_split", data_dont_split, "Median splits and tuned cut-offs vs the full scatter. Blood pressure and diabetes progression.", ""),
    ("image_display", data_image_display, "Contrast and colour maps on a microscopy image; line profile shows rainbow's fake edges.", ""),
    ("colour_channels", data_colour_channels, "A retina photo pulled into red, green and blue; measure a vessel in each channel.", ""),
    ("penguin_plots", data_penguin_plots, "Plotting with Palmer Penguins: eight plots. Watch how each plot is built, look at the data, and discuss what the plot shows and leaves out. Optional live Python.", "data_types"),
    ("plot_aesthetics", data_plot_aesthetics, "Axes, colour and images: change the settings and see what they do. Real data: HadCRUT5, ERSST, BBBC034, a retina photo.", "aesthetics"),
    ("plots_explained", data_plots_explained, "Scatter, line, bar, histogram, density, box, violin and heatmap: see the data, the plot and the code side by side, and ask what each plot leaves out. Optional live Python.", "data_types"),
]

THEMED = {"penguin_plots": "#009B77", "plot_aesthetics": "#EF60A3"}   # sheet -> block colour on the slides
THEME_CSS = open(os.path.join(HERE, "theme_c.css")).read()
LOGO = "data:image/png;base64," + base64.b64encode(open(os.path.join(HERE, "data", "tudelft_logo.png"), "rb").read()).decode()
FONT_LINK = '<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,400;7..72,600&display=swap" rel="stylesheet">'

HEAD = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,400;7..72,600&display=swap" rel="stylesheet">
<style>
{css}
</style>
<script>
{dvjs}
</script>
<script>const DATA = {data};</script>
</head><body>
<nav class="band" style="padding-top:12px;padding-bottom:0"><div class="wrap note"><a href="index.html">← all activities</a></div></nav>
"""


def build():
    index = []
    for name, fn, blurb, folder in SHEETS:
        tpl = open(os.path.join(TPL, name + ".html")).read()
        m = re.match(r"<!--title:\s*(.*?)-->\s*", tpl)
        title, body = m.group(1), tpl[m.end():]
        data = json.dumps(fn(), separators=(",", ":"))
        html = HEAD.format(title=title, css=CSS, dvjs=DVJS, data=data) + body + "\n</body></html>\n"
        if name in THEMED:            # the two sheets linked from the slides get the slide theme
            html = html.replace(FONT_LINK, '<link href="https://fonts.googleapis.com/css2?family=Roboto+Slab:wght@400;500;600&display=swap" rel="stylesheet">', 1)
            html = html.replace("</style>\n<script>", "\n" + THEME_CSS + f"\n:root{{--blk:{THEMED[name]}}}\n</style>\n<script>", 1)
            html = html.replace('<header class="band"><div class="wrap">', '<header class="band"><div class="dots" aria-hidden="true"><i></i><i></i><i></i></div><div class="wrap">'
                                f'<img class="logo" src="{LOGO}" alt="TU Delft">', 1)
        up = "../" * folder.count("/") + ("../" if folder else "")
        html = html.replace('<a href="index.html">', f'<a href="{up}index.html">').replace('href="LINK:', f'href="{up}')
        os.makedirs(os.path.join(OUT, folder), exist_ok=True)
        path = os.path.join(OUT, folder, name + ".html")
        open(path, "w").write(html)
        kicker = re.search(r'<p class="kicker">(.*?)</p>', body).group(1)
        index.append(((folder + "/" if folder else "") + name, title, blurb, kicker, folder))
        print(f"wrote {path}  ({len(html)/1024:.0f} kB)")
    card = lambda n, t, b, k: f'<li><a href="{n}.html"><b>{t}</b></a><br><span class="note">{k}</span><br>{b}</li>'
    plaque = card("why_dataviz/plaque_identification_exercise", "Spot the low shear stress", "Find low-shear-stress patches in four simulated arteries, each shown in a different way. Based on Borkin et al. 2011.", "Timed game · about 10 min")
    why = "\n".join([plaque] + [card(n, t, b, k) for n, t, b, k, f in index if f == "why_dataviz"])
    types = "\n".join(card(n, t, b, k) for n, t, b, k, f in index if f == "data_types")
    aes = "\n".join(card(n, t, b, k) for n, t, b, k, f in index if f == "aesthetics")
    rest = "\n".join(card(n, t, b, k) for n, t, b, k, f in index if f not in ("why_dataviz", "data_types", "aesthetics"))
    cards = f'<li style="list-style:none"><h2>Why visualise data, and why do it well?</h2></li>\n{why}\n<li style="list-style:none"><h2 style="margin-top:20px">How is a plot made from data?</h2></li>\n{types}\n<li style="list-style:none"><h2 style="margin-top:20px">How a plot looks: axes, colour and images</h2></li>\n{aes}\n<li style="list-style:none"><h2 style="margin-top:20px">What does a plot leave out?</h2></li>\n{rest}\n' 
    idx = HEAD.format(title="Data visualisation activities", css=CSS, dvjs="", data="{}").replace(
        '<nav class="band" style="padding-top:12px;padding-bottom:0"><div class="wrap note"><a href="index.html">← all activities</a></div></nav>\n', "") + f"""
<header class="band"><div class="wrap">
 <p class="kicker">CSBB minor · Data visualisation</p>
 <h1>Activities</h1>
 <p class="lede">Each activity is a short, self-contained sheet: a question, something to explore, an experiment, and a lesson at the end. They work in any modern browser, also offline.</p>
 <div class="goal"><b>The thread through all of them:</b> every plot compresses the data. Ask what was left out, and whether that is okay for the reader in front of you.</div>
</div></header>
<main class="band" style="padding-top:0"><div class="wrap">
<ul style="list-style:none;padding:0;display:grid;gap:18px">
{cards}
</ul></div></main>
</body></html>
"""
    open(os.path.join(OUT, "index.html"), "w").write(idx)
    print("wrote index.html")


if __name__ == "__main__":
    build()
