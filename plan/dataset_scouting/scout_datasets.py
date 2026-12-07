"""
Dataset scouting for the CSBB data visualisation class (Dec 2026).

For each candidate dataset we make one figure:
  left  = the "easy" plot people usually make
  right = a plot that shows what the easy plot left out
and print the numbers that back up the difference.

Run:  python scout_datasets.py            (figures go to ./figures/)
Needs: numpy pandas scipy matplotlib seaborn scikit-learn scikit-image
"""
import os, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats, ndimage

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)

# one fixed categorical order, never cycled
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]
GREY = "#9c9c9c"
TXT, TXT2 = "#191919", "#666666"
plt.rcParams.update({
    "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.edgecolor": "#bbbbbb", "axes.labelcolor": TXT, "text.color": TXT,
    "xtick.color": TXT2, "ytick.color": TXT2,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 110, "savefig.dpi": 130, "savefig.bbox": "tight",
})
RESULTS = {}


def save(fig, name, headline, numbers):
    fig.suptitle(headline, x=0.01, y=1.07, ha="left", fontsize=12, fontweight="bold")
    fig.text(0.01, -0.04, numbers, ha="left", va="top", fontsize=9, color=TXT2, wrap=True)
    fig.savefig(os.path.join(OUT, f"{name}.png"))
    plt.close(fig)
    print(f"\n[{name}] {headline}\n   {numbers}")


rng = np.random.default_rng(7)

# ---------------------------------------------------------------- A. fMRI time course
fmri = sns.load_dataset("fmri")
d = fmri[(fmri.region == "parietal") & (fmri.event == "stim")]
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
sns.lineplot(d, x="timepoint", y="signal", errorbar=("ci", 95), color=C[0], ax=ax[0])
ax[0].set_title("Easy: mean ± 95% CI")
for s, g in d.groupby("subject"):
    ax[1].plot(g.timepoint, g.signal, color=GREY, lw=0.8, alpha=0.8)
m = d.groupby("timepoint").signal.mean()
ax[1].plot(m.index, m.values, color=C[0], lw=2.2, label="mean")
ax[1].set_title("Revealing: every subject")
for a in ax: a.set_xlabel("time point"); a.set_ylabel("BOLD signal")
peaks = d.groupby("subject").signal.max()
ci_w = d.groupby("timepoint").signal.agg(lambda x: 1.96 * x.std() / np.sqrt(len(x))).max() * 2
RESULTS["fmri"] = dict(n_subjects=int(d.subject.nunique()), peak_min=float(peaks.min()),
                       peak_max=float(peaks.max()), widest_ci=float(ci_w))
save(fig, "A_fmri_timecourse", "A. fMRI (seaborn 'fmri'): the band is narrow, the people are not",
     f"{d.subject.nunique()} subjects. Widest 95% CI band = {ci_w:.2f}; peak signal per subject ranges "
     f"{peaks.min():.2f} to {peaks.max():.2f} (spread {peaks.max()-peaks.min():.2f}).")

# ---------------------------------------------------------------- B. breast cancer: SEM bars vs distributions
from sklearn.datasets import load_breast_cancer
bc = load_breast_cancer(as_frame=True)
df = bc.frame.copy()
df["diagnosis"] = np.where(df.target == 0, "malignant", "benign")
# pick the feature with significant difference but the largest overlap
rows = []
for f in [f for f in bc.feature_names if f.startswith("mean ")]:
    a, b = df.loc[df.diagnosis == "benign", f], df.loc[df.diagnosis == "malignant", f]
    p = stats.mannwhitneyu(a, b).pvalue
    ovl = ((b >= a.quantile(0.05)) & (b <= a.quantile(0.95))).mean()  # malignant inside benign's middle 90%
    rows.append((f, p, ovl))
cand = pd.DataFrame(rows, columns=["feature", "p", "overlap"]).query("p < 1e-4").sort_values("overlap", ascending=False)
feat = cand.iloc[0].feature
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
g = df.groupby("diagnosis")[feat]
ax[0].bar(["benign", "malignant"], g.mean()[["benign", "malignant"]],
          yerr=g.sem()[["benign", "malignant"]], color=[C[0], C[1]], width=0.55, capsize=6)
ax[0].set_ylim(g.mean().min() * 0.9, g.mean().max() * 1.04)
ax[0].set_title("Easy: mean ± SEM, y-axis not at zero"); ax[0].set_ylabel(feat)
sns.violinplot(df, x="diagnosis", y=feat, order=["benign", "malignant"], palette=[C[0], C[1]],
               inner=None, cut=0, ax=ax[1], hue="diagnosis", hue_order=["benign", "malignant"], legend=False, alpha=0.35)
sns.stripplot(df, x="diagnosis", y=feat, order=["benign", "malignant"], palette=[C[0], C[1]],
              size=2.2, jitter=0.25, ax=ax[1], hue="diagnosis", hue_order=["benign", "malignant"], legend=False)
ax[1].set_title("Revealing: every tumour"); ax[1].set_xlabel(""); ax[0].set_xlabel("")
ov = float(cand.iloc[0].overlap)
RESULTS["breast_cancer"] = dict(feature=feat, p=float(cand.iloc[0].p), overlap=ov,
                                n_benign=int((df.diagnosis == "benign").sum()), n_malignant=int((df.diagnosis == "malignant").sum()))
save(fig, "B_breast_cancer_sem", f"B. Breast cancer (sklearn): '{feat}' looks like a clean split",
     f"n = 357 benign, 212 malignant; Mann-Whitney p = {cand.iloc[0].p:.1e}. Yet {ov*100:.0f}% of malignant tumours "
     f"fall inside the middle 90% of benign values. SEM bars shrink with n; the overlap does not.")

# ---------------------------------------------------------------- C. simulated responders (same mean, two subgroups)
ctrl = rng.normal(1.0, 0.15, 40)
treat = np.concatenate([rng.normal(0.62, 0.10, 20), rng.normal(1.38, 0.10, 20)])
sim = pd.DataFrame({"group": ["control"] * 40 + ["drug"] * 40, "value": np.r_[ctrl, treat]})
fig, ax = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
gg = sim.groupby("group").value
ax[0].bar(["control", "drug"], gg.mean(), yerr=gg.sem(), color=[C[0], C[1]], width=0.55, capsize=6)
ax[0].set_title("Easy: mean ± SEM")
sns.boxplot(sim, x="group", y="value", hue="group", palette=[C[0], C[1]], legend=False, ax=ax[1], width=0.5)
ax[1].set_title("Better? box plot")
sns.violinplot(sim, x="group", y="value", hue="group", palette=[C[0], C[1]], legend=False, inner=None,
               cut=0, alpha=0.35, ax=ax[2])
sns.stripplot(sim, x="group", y="value", hue="group", palette=[C[0], C[1]], legend=False, size=3.5, jitter=0.2, ax=ax[2])
ax[2].set_title("Revealing: violin + points")
for a in ax: a.set_xlabel(""); a.set_ylabel("cell response (a.u.)")
ax[0].text(0.02, 0.97, "SIMULATED DATA", transform=ax[0].transAxes, ha="left", va="top", color=TXT2, fontsize=8)
t = stats.ttest_ind(ctrl, treat)
RESULTS["simulated_responders"] = dict(mean_ctrl=float(ctrl.mean()), mean_drug=float(treat.mean()), p=float(t.pvalue))
save(fig, "C_simulated_responders", "C. Simulated drug response: 'no effect' hides two kinds of cells",
     f"SIMULATED. Means: control {ctrl.mean():.2f}, drug {treat.mean():.2f}; t-test p = {t.pvalue:.2f}. "
     f"The drug pushes half the cells down and half up. Bar and box plot both hide the split; the box only hints with a wider box.")

# ---------------------------------------------------------------- D. penguins: Simpson's paradox
pen = sns.load_dataset("penguins").dropna(subset=["bill_length_mm", "bill_depth_mm"])
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
x, y = pen.bill_length_mm, pen.bill_depth_mm
r_all = stats.pearsonr(x, y)[0]
ax[0].scatter(x, y, s=8, color=GREY)
sl = np.polyfit(x, y, 1); xx = np.linspace(x.min(), x.max(), 2)
ax[0].plot(xx, np.polyval(sl, xx), color=TXT, lw=1.5)
ax[0].set_title(f"Easy: all together, r = {r_all:.2f}")
rs = {}
for i, (sp, gq) in enumerate(pen.groupby("species")):
    ax[1].scatter(gq.bill_length_mm, gq.bill_depth_mm, s=8, color=C[i], label=sp)
    s2 = np.polyfit(gq.bill_length_mm, gq.bill_depth_mm, 1)
    x2 = np.linspace(gq.bill_length_mm.min(), gq.bill_length_mm.max(), 2)
    ax[1].plot(x2, np.polyval(s2, x2), color=C[i], lw=1.5)
    rs[sp] = float(stats.pearsonr(gq.bill_length_mm, gq.bill_depth_mm)[0])
ax[1].legend(frameon=False, fontsize=8); ax[1].set_title("Revealing: coloured by species")
for a in ax: a.set_xlabel("bill length (mm)"); a.set_ylabel("bill depth (mm)")
RESULTS["penguins"] = dict(r_all=float(r_all), **{f"r_{k}": v for k, v in rs.items()})
save(fig, "D_penguins_simpson", "D. Penguins (seaborn): the trend flips when you split by species",
     f"All {len(pen)} birds: r = {r_all:.2f} (longer bill, shallower). Within each species r = "
     + ", ".join(f"{k} {v:.2f}" for k, v in rs.items()) + ". Not biomedical, but the cleanest Simpson's paradox.")

# ---------------------------------------------------------------- E. Anscombe
an = sns.load_dataset("anscombe")
fig, ax = plt.subplots(1, 5, figsize=(13, 2.9), gridspec_kw=dict(width_ratios=[1.3, 1, 1, 1, 1]))
st = an.groupby("dataset").agg(mean_x=("x", "mean"), mean_y=("y", "mean"), sd_y=("y", "std"))
st["r"] = an.groupby("dataset").apply(lambda q: stats.pearsonr(q.x, q.y)[0], include_groups=False)
ax[0].axis("off")
ax[0].table(cellText=st.round(2).values, rowLabels=st.index, colLabels=["mean x", "mean y", "sd y", "r"],
            loc="center", cellLoc="center").scale(1, 1.4)
ax[0].set_title("Easy: summary table")
for i, (k, q) in enumerate(an.groupby("dataset")):
    ax[i + 1].scatter(q.x, q.y, color=C[0], s=14); ax[i + 1].set_title(f"set {k}")
    ax[i + 1].set_xlim(3, 20); ax[i + 1].set_ylim(2, 14)
RESULTS["anscombe"] = {k: {str(i): v for i, v in d_.items()} for k, d_ in st.round(3).to_dict().items()}
save(fig, "E_anscombe", "E. Anscombe's quartet: four identical summaries, four different datasets",
     f"All four sets: mean y = {st.mean_y.mean():.2f}, sd y = {st.sd_y.mean():.2f}, r = {st.r.mean():.2f}. "
     "Classic, short, but not biomedical and students may have seen it.")

# ---------------------------------------------------------------- F. exercise: repeated measures
ex = sns.load_dataset("exercise")
ex["t"] = ex.time.str.replace(" min", "").astype(int)
kinds = ["rest", "walking", "running"]
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
gm = ex.groupby("kind", observed=True).pulse
ax[0].bar(kinds, gm.mean()[kinds], yerr=gm.sem()[kinds], color=C[:3], width=0.55, capsize=6)
ax[0].set_title("Easy: mean pulse per activity"); ax[0].set_ylabel("pulse (bpm)")
for i, k in enumerate(kinds):
    for _, q in ex[ex.kind == k].groupby("id"):
        ax[1].plot(q.t, q.pulse, color=C[i], lw=1, alpha=0.8, marker="o", ms=3)
    ax[1].plot([], [], color=C[i], label=k)
ax[1].legend(frameon=False, fontsize=8); ax[1].set_xlabel("minutes"); ax[1].set_ylabel("pulse (bpm)")
ax[1].set_title("Revealing: each person over time")
run = ex[ex.kind == "running"].pivot(index="id", columns="t", values="pulse")
RESULTS["exercise"] = dict(running_t1=float(run[1].mean()), running_t30=float(run[30].mean()),
                           running_rise_min=float((run[30] - run[1]).min()), running_rise_max=float((run[30] - run[1]).max()))
save(fig, "F_exercise_repeated", "F. Exercise (seaborn): one bar per activity hides time and people",
     f"30 people, each measured at 1, 15, 30 min. Running: mean pulse {run[1].mean():.0f} → {run[30].mean():.0f} bpm; "
     f"rise per person from {(run[30]-run[1]).min():.0f} to {(run[30]-run[1]).max():.0f} bpm. The bar averages this away.")

# ---------------------------------------------------------------- G. dots: neuron firing, continuous variable
dots = sns.load_dataset("dots").query("align == 'dots'")
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
sns.lineplot(dots, x="time", y="firing_rate", hue="choice", palette=[C[0], C[1]], errorbar=None, ax=ax[0])
ax[0].set_title("Easy: average over all coherences")
sns.lineplot(dots, x="time", y="firing_rate", hue="coherence", style="choice", palette="Blues",
             errorbar=None, ax=ax[1], legend="brief")
ax[1].legend(frameon=False, fontsize=7, ncol=2); ax[1].set_title("Revealing: split by stimulus strength")
for a in ax: a.set_xlabel("time (ms)"); a.set_ylabel("firing rate (Hz)")
late = dots[dots.time >= 600].groupby(["choice", "coherence"]).firing_rate.mean().unstack(0)
RESULTS["dots"] = {str(k): {str(c): v for c, v in d_.items()} for k, d_ in late.round(1).to_dict().items()}
save(fig, "G_dots_neuron", "G. Neuron firing (seaborn 'dots'): averaging over stimulus strength blurs the effect",
     f"Late firing rate (t ≥ 600 ms) for choice T1 rises from {late['T1'].dropna().iloc[0]:.0f} Hz at the weakest to {late['T1'].dropna().iloc[-1]:.0f} Hz at the strongest stimulus"
     + ". Harder to explain to non-neuroscientists.")

# ---------------------------------------------------------------- H. healthexp: public health
he = sns.load_dataset("healthexp")
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
last = he[he.Year == he.Year.max()].sort_values("Life_Expectancy")
cols = {c: C[i] for i, c in enumerate(sorted(he.Country.unique()))}
ax[0].barh(last.Country, last.Life_Expectancy, color=[cols[c] for c in last.Country])
ax[0].set_xlim(70, 86); ax[0].set_title(f"Easy: life expectancy {he.Year.max()}"); ax[0].set_xlabel("years")
for c, q in he.groupby("Country"):
    ax[1].plot(q.Spending_USD, q.Life_Expectancy, color=cols[c], lw=1.5, label=c)
ax[1].legend(frameon=False, fontsize=7); ax[1].set_xlabel("health spending per person (USD)")
ax[1].set_ylabel("life expectancy (years)"); ax[1].set_title("Revealing: spending vs life expectancy over time")
us = last.set_index("Country").loc["USA"]
RESULTS["healthexp"] = dict(year=int(he.Year.max()), usa_spend=float(us.Spending_USD), usa_le=float(us.Life_Expectancy),
                            max_other_spend=float(last[last.Country != "USA"].Spending_USD.max()))
save(fig, "H_healthexp", "H. Health spending (seaborn 'healthexp'): the bar chart hides why the USA is last",
     f"{he.Year.max()}: USA spends {us.Spending_USD:,.0f} USD per person (next highest "
     f"{last[last.Country!='USA'].Spending_USD.max():,.0f}) with life expectancy {us.Life_Expectancy:.1f} years. "
     "Good for a non-specialist audience. Bar x-axis starts at 70: itself a talking point.")

# ---------------------------------------------------------------- I. kidney stones (Charig et al. 1986, BMJ)
ks = pd.DataFrame({"treatment": ["A open surgery"] * 2 + ["B percutaneous"] * 2, "stone": ["small", "large"] * 2,
                   "success": [81, 192, 234, 55], "total": [87, 263, 270, 80]})
tot = ks.groupby("treatment")[["success", "total"]].sum(); tot["rate"] = tot.success / tot.total
ks["rate"] = ks.success / ks.total
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
ax[0].bar(["A", "B"], tot.rate * 100, color=[C[0], C[1]], width=0.5)
ax[0].set_title("Easy: overall success rate"); ax[0].set_ylabel("success (%)"); ax[0].set_ylim(0, 100)
w = 0.38
for i, (t_, q) in enumerate(ks.groupby("treatment")):
    xs = np.arange(2) + (i - 0.5) * w
    ax[1].bar(xs, q.rate * 100, width=w, color=C[i], label=t_.split()[0])
    for xi, (_, r) in zip(xs, q.iterrows()):
        ax[1].text(xi, 3, f"n={r.total}", ha="center", color="white", fontsize=8)
ax[1].set_xticks([0, 1], ["small stones", "large stones"]); ax[1].legend(frameon=False)
ax[1].set_title("Revealing: split by stone size")
RESULTS["kidney"] = dict(overall=tot.rate.round(3).to_dict(), by_size={f"{a} | {b}": round(r, 3) for a, b, r in zip(ks.treatment, ks.stone, ks.rate)})
save(fig, "I_kidney_stones", "I. Kidney stones (Charig 1986): B wins overall, A wins in every group",
     f"Overall: A {tot.rate.iloc[0]*100:.0f}%, B {tot.rate.iloc[1]*100:.0f}%. Small stones: A 93% vs B 87%; "
     "large stones: A 73% vs B 69%. Doctors gave A to the hard (large) cases. Real clinical data, 8 numbers, works on paper.")

# ---------------------------------------------------------------- J. diabetes (sklearn)
from sklearn.datasets import load_diabetes
db = load_diabetes(as_frame=True, scaled=False).frame
db["BMI group"] = np.where(db.bmi > db.bmi.median(), "high BMI", "low BMI")
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
gd = db.groupby("BMI group").target
ax[0].bar(["low BMI", "high BMI"], gd.mean()[["low BMI", "high BMI"]], yerr=gd.sem()[["low BMI", "high BMI"]],
          color=[C[0], C[1]], width=0.5, capsize=6)
ax[0].set_title("Easy: split at the median, mean ± SEM"); ax[0].set_ylabel("disease progression (1 yr)")
ax[1].scatter(db.bmi, db.target, s=8, color=C[0], alpha=0.7); ax[1].set_xlabel("BMI"); ax[1].set_ylabel("disease progression (1 yr)")
r_d = stats.pearsonr(db.bmi, db.target)[0]
ax[1].set_title(f"Revealing: the full scatter, r = {r_d:.2f}")
RESULTS["diabetes"] = dict(r=float(r_d))
save(fig, "J_diabetes", "J. Diabetes (sklearn): splitting a continuous variable in two throws data away",
     f"442 patients. r(BMI, progression) = {r_d:.2f}, so BMI explains {r_d**2*100:.0f}% of the variance. "
     "The two bars look decisive; the scatter shows how noisy it is.")

# ---------------------------------------------------------------- K. microscopy image: colour map and contrast
from skimage import data, color, measure
cell = data.cell().astype(float)
lo, hi = np.percentile(cell, [1, 99])
fig, ax = plt.subplots(1, 4, figsize=(14, 3.3), gridspec_kw=dict(wspace=0.35))
ax[0].imshow(cell, cmap="gray"); ax[0].set_title("grey, full range")
ax[1].imshow(cell, cmap="jet"); ax[1].set_title("jet (rainbow)")
ax[2].imshow(cell, cmap="gray", vmin=lo, vmax=lo + (hi - lo) * 0.35); ax[2].set_title("grey, contrast pushed")
for a in ax[:3]: a.axis("off")
ax[3].hist(cell.ravel(), bins=128, color=C[0]); ax[3].set_title("pixel histogram"); ax[3].set_xlabel("intensity")
sat = float((cell > lo + (hi - lo) * 0.35).mean())
RESULTS["cell_image"] = dict(shape=list(cell.shape), clipped_fraction=sat)
save(fig, "K_cell_image_display", "K. Cell image (skimage 'cell'): the same pixels, three stories",
     f"{cell.shape[0]}×{cell.shape[1]} px. Pushing the contrast shows faint structure but saturates "
     f"{sat*100:.0f}% of pixels. Jet invents boundaries that are not in the data.")

# ---------------------------------------------------------------- L. immunohistochemistry: 3 colours -> 1 stain
from skimage.color import rgb2hed
ihc = data.immunohistochemistry()
hed = rgb2hed(ihc)
dab = hed[..., 2]
fig, ax = plt.subplots(1, 3, figsize=(11, 3.5))
ax[0].imshow(ihc); ax[0].set_title("Easy: the RGB photo")
im = ax[1].imshow(dab, cmap="Oranges", vmin=np.percentile(dab, 1), vmax=np.percentile(dab, 99.5)); ax[1].set_title("Revealing: DAB stain only")
ax[2].imshow(hed[..., 0], cmap="Blues", vmin=np.percentile(hed[..., 0], 1), vmax=np.percentile(hed[..., 0], 99.5)); ax[2].set_title("Haematoxylin (nuclei) only")
for a in ax: a.axis("off")
thr = np.percentile(dab, 90)
RESULTS["ihc"] = dict(dab_p90=float(thr))
save(fig, "L_ihc_unmixing", "L. Immunohistochemistry (skimage): one photo, two stains mixed together",
     "Colour unmixing (rgb2hed) splits brown DAB (the protein of interest) from blue haematoxylin (nuclei). "
     "The RGB photo compresses two measurements into one colour. Nice, but needs explanation.")

# ---------------------------------------------------------------- M. retina fundus
ret = data.retina()
g_ch = ret[..., 1].astype(float)
from skimage import exposure
eq = exposure.equalize_adapthist(g_ch / 255)
fig, ax = plt.subplots(1, 3, figsize=(11, 3.6))
ax[0].imshow(ret); ax[0].set_title("Easy: colour photo")
ax[1].imshow(g_ch, cmap="gray"); ax[1].set_title("green channel only")
ax[2].imshow(eq, cmap="gray"); ax[2].set_title("green + local contrast (CLAHE)")
for a in ax: a.axis("off")
save(fig, "M_retina", "M. Retina (skimage): the small vessels live in one channel",
     "Blood absorbs green and reflects red: red is bright everywhere with little vessel contrast, blue is dark and grainy, green carries the vessel contrast. "
     "Local contrast makes tiny vessels visible, but is it still 'the data'? Good discussion, weaker for plotting.")

# ---------------------------------------------------------------- N. simulated 3D stack: max projection merges cells
Z, Y, X = 40, 160, 160
vol = np.zeros((Z, Y, X))
zz, yy, xx = np.mgrid[:Z, :Y, :X]
n_cells = 60
centres = np.c_[rng.uniform(4, Z - 4, n_cells), rng.uniform(8, Y - 8, n_cells), rng.uniform(8, X - 8, n_cells)]
for cz, cy, cx in centres:
    vol += np.exp(-(((zz - cz) / 2.5) ** 2 + ((yy - cy) / 5) ** 2 + ((xx - cx) / 5) ** 2))
vol += rng.normal(0, 0.05, vol.shape)
thr3 = 0.5
lab3, n3 = ndimage.label(vol > thr3)
sz = ndimage.sum(np.ones_like(lab3), lab3, range(1, n3 + 1)); n3 = int((sz >= 30).sum())
mip = vol.max(0)
lab2, n2 = ndimage.label(mip > thr3)
sz2 = ndimage.sum(np.ones_like(lab2), lab2, range(1, n2 + 1)); n2 = int((sz2 >= 10).sum())
fig, ax = plt.subplots(1, 4, figsize=(13, 3.3))
ax[0].imshow(mip, cmap="magma"); ax[0].set_title(f"Easy: max projection ({n2} blobs)")
ax[1].imshow(vol[Z // 3], cmap="magma"); ax[1].set_title(f"slice z = {Z//3}")
ax[2].imshow(vol[2 * Z // 3], cmap="magma"); ax[2].set_title(f"slice z = {2*Z//3}")
ax[3].imshow(vol[:, Y // 2, :], cmap="magma", aspect=2.5); ax[3].set_title("side view (x-z)")
for a in ax: a.axis("off")
ax[0].text(0.5, -0.08, "SIMULATED DATA", transform=ax[0].transAxes, ha="center", color=TXT2, fontsize=8)
RESULTS["sim3d"] = dict(true_cells=n_cells, found_3d=int(n3), found_projection=int(n2))
save(fig, "N_simulated_3d_projection", "N. Simulated 3D cell stack: the projection merges cells that sit on top of each other",
     f"SIMULATED. {n_cells} cells placed. Counting in 3D finds {n3}; counting on the max projection finds {n2}. "
     "Swap in skimage 'cells3d' (real 3D microscopy) on a machine with internet.")

with open(os.path.join(OUT, "numbers.json"), "w") as fh:
    json.dump(RESULTS, fh, indent=1, default=str)
print("\nDone. Figures in", OUT)
