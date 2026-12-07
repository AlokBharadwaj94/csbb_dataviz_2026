# Dataset scouting: which data should students "dance with"?

Wide-net test of 14 candidate datasets for the CSBB dataviz class (9 Dec 2026).
For each one, `scout_datasets.py` makes one figure: the **easy plot** people usually make next to a **revealing plot** that shows what the easy one left out. The numbers below come from running the script (also saved in `figures/numbers.json`).

Run it yourself: `python scout_datasets.py` (needs numpy, pandas, scipy, matplotlib, seaborn, scikit-learn, scikit-image).

## Summary

| | Dataset | Data type | Biomedical? | What the easy plot hides (numbers) | Hidden story strength | Works on paper (no code)? |
|---|---|---|---|---|---|---|
| A | seaborn `fmri` | time course, 14 subjects | yes (brain imaging) | 95% CI band at most 0.13 wide, but subject peaks range 0.18–0.56 | medium | yes |
| B | sklearn breast cancer, `mean texture` | table, 2 groups, n = 357 / 212 | yes (clinical) | p = 3.4e-28 and tiny SEM bars, yet 88% of malignant tumours sit inside benign's middle 90% | **strong** | yes |
| C | simulated drug response | 2 groups, n = 40 each | yes (made-up) | means 0.94 vs 1.00, p = 0.32 ("no effect"), but the drug splits cells into two groups | **strong** (by design) | yes |
| D | seaborn `penguins` | 2 numeric + category | no | all birds r = −0.24; within each species r = +0.39 to +0.65 | **strong** | yes |
| E | Anscombe's quartet | 4 × 11 points | no | same mean, SD, r = 0.82 for four very different shapes | strong but well known | yes |
| F | seaborn `exercise` | repeated measures, 30 people × 3 times | yes (physiology) | running pulse rises 96 → 126 bpm; per person the rise is 1 to 51 bpm; bars show neither | medium–strong | yes |
| G | seaborn `dots` | neuron firing over time | yes (neuroscience) | averaging over stimulus strength; late T1 rate 52 → 58 Hz | weak, hard to explain | so-so |
| H | seaborn `healthexp` | 6 countries × 50 years | public health | USA spends 11,859 USD per person (next: 6,939) and has the lowest life expectancy (77.0) | **strong**, good for non-specialists | yes |
| I | kidney stones (Charig et al. 1986, BMJ) | counts, 2 × 2 × 2 | yes (clinical, real) | B wins overall (83% vs 78%); A wins for small (93 vs 87%) and large stones (73 vs 69%) | **strong**, only 8 numbers | **yes, ideal** |
| J | sklearn diabetes | 2 numeric | yes (clinical) | median split looks decisive; full scatter r = 0.59 (34% of variance) | medium | yes |
| K | skimage `cell` image | 2D image | yes (microscopy) | jet invents edges; pushing contrast shows faint detail but clips 4% of pixels | medium | yes (printed) |
| L | skimage `immunohistochemistry` | RGB image → 2 stains | yes (pathology) | the photo mixes two measurements (DAB protein + nuclei) into one colour | medium, needs explaining | yes (printed) |
| M | skimage `retina` | RGB fundus image | yes (ophthalmology) | vessel contrast lives in the green channel (vessel dip ≈ 15 grey levels in green vs ≈ 4.5 in red) | weak for plotting, good for discussion | yes (printed) |
| N | simulated 3D cell stack | 3D volume | yes (made-up) | 60 cells placed; 3D count finds 53, max projection finds 35 | **strong** (by design) | yes (printed slices) |

## Notes
- **Blocked here:** skimage `cells3d`, `human_mitosis`, `kidney`, `brain` download from GitLab, which this sandbox cannot reach. They should load on your Mac. `cells3d` would replace N with real data.
- **Simulated data** (C, N) is labelled "SIMULATED" on the figure itself.
- B picks the feature automatically: the `mean …` feature with p < 1e-4 and the largest overlap.
