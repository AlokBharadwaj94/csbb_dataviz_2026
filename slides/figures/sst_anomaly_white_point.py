"""Figure for the slide 'Colormap - colors/range matters': the same 2021 sea-surface-temperature
anomaly map, once with white at 0 (no change) and once with white moved to +0.4 degC.
Data: exercise/_src/data/ersstv5_anomaly_2021.csv (NOAA ERSST v5, 2021 minus 1971-2000)."""
import sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import TwoSlopeNorm
for f in font_manager.findSystemFonts():
    if "Carlito" in f: font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Carlito", "font.size": 15})
src, out = sys.argv[1], sys.argv[2]
m = pd.read_csv(src, comment="#", index_col=0)
lat = m.index.values.astype(float); lon = m.columns.values.astype(float); v = m.values
fig, axs = plt.subplots(1, 2, figsize=(16, 5.4), constrained_layout=True)
cmap = plt.get_cmap("RdBu_r").copy(); cmap.set_bad("#B5B8BD")
for ax, c, title in [(axs[0], 0.0, "White = 0 °C (no change)"), (axs[1], 0.4, "White moved to +0.4 °C")]:
    im = ax.pcolormesh(lon, lat, np.ma.masked_invalid(v), cmap=cmap, norm=TwoSlopeNorm(vcenter=c, vmin=c - 2, vmax=c + 2), shading="nearest")
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_title(title, fontsize=20, weight="bold")
    cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.06, pad=0.03, aspect=40)
    cb.set_label("Sea surface temperature, 2021 minus 1971–2000 (°C)", fontsize=14)
    cb.ax.axvline(0, color="k", lw=2)
fig.savefig(out, dpi=150, facecolor="white")
print("wrote", out)
