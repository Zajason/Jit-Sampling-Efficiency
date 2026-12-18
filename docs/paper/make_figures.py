"""Build the paper and poster figures from the archived experiment results.

Run: python docs/paper/make_figures.py  (needs matplotlib, numpy, Pillow)
Every plotted value is read from docs/experiment-artifacts (2026-11-05, 2026-11-29, extension-20261130-complete).
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ART = HERE.parent / "experiment-artifacts" / "2026-11-05"
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7, "xtick.labelsize": 7,
    "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42,
})
COL = {"euler": "#1f5f9e", "heun": "#1b2430", "ab2": "#b8460e"}
NAME = {"euler": "Euler", "heun": "Heun", "ab2": "AB2"}


def load(run):
    rows = {r["configuration"]: r for r in csv.DictReader((ART / run / "summary.csv").open())}
    fid = {k: v["frechet_inception_distance"]
           for k, v in json.loads((ART / run / "fid_screen.json").read_text())["metrics"].items()}
    return rows, fid


# ---------------------------------------------------------------- Fig. 1: frontier
rows, fid = load("uniform-screen")
ms = {k: float(r["amortized_ms_per_image"]) for k, r in rows.items()}
steps = {"euler": [5, 10, 15, 25, 50], "heun": [3, 5, 8, 13, 25], "ab2": [5, 10, 15, 25, 50]}
ref_ms, ref_fid = ms["heun_50"], fid["heun_50"]

fig, ax = plt.subplots(figsize=(3.45, 2.45))
ax.add_patch(plt.Rectangle((8, 17.5), ref_ms / 2 - 8, 1.1 * ref_fid - 17.5,
                           color="#efe6dc", zorder=0, lw=0))
ax.axhline(1.1 * ref_fid, color="#8a8f96", lw=0.7, ls="--", zorder=1)
ax.axvline(ref_ms / 2, color="#8a8f96", lw=0.7, ls="--", zorder=1)
for m in ("heun", "euler", "ab2"):
    keys = [f"{m}_{s}" for s in steps[m]] + (["heun_50"] if m == "heun" else [])
    ax.plot([ms[k] for k in keys], [fid[k] for k in keys], "-o", color=COL[m], ms=3.2,
            lw=1.2, label=NAME[m], zorder=3)
ax.plot([ref_ms], [ref_fid], "o", mfc="none", mec=COL["heun"], ms=8, mew=1, zorder=4)
ax.annotate("Heun-50\nreference", (ref_ms, ref_fid), xytext=(ref_ms * 0.80, 25.5),
            ha="center", fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.5, color="#555"))
ax.plot([ms["ab2_25"]], [fid["ab2_25"]], "o", mfc="none", mec=COL["ab2"], ms=8, mew=1, zorder=4)
ax.annotate("AB2-25", (ms["ab2_25"], fid["ab2_25"]), xytext=(ms["ab2_25"] * 0.62, 17.95),
            fontsize=7, color=COL["ab2"])
ax.text(8.6, 1.1 * ref_fid - 0.15, "target: 2$\\times$ faster,\nFID $\\leq$ 1.10$\\times$ ref.",
        fontsize=6.5, va="top", color="#7a4a26")
ax.set_xscale("log")
ax.set_xlim(8, 340)
ax.set_ylim(17.5, 42.5)
ax.set_xticks([10, 20, 50, 100, 200])
ax.set_xticklabels(["10", "20", "50", "100", "200"])
ax.set_xlabel("Sampler time per image (ms, log scale)")
ax.set_ylabel("FID (2,000 images)")
ax.legend(frameon=False, loc="upper right")
fig.tight_layout(pad=0.3)
fig.savefig(OUT / "frontier.pdf")
plt.close(fig)

# ---------------------------------------------------------------- Fig. 2: paired samples
grid = Image.open(ART / "uniform-screen" / "paired_grid.png").convert("RGB")
order = ["heun_50", "euler_5", "euler_10", "euler_15", "euler_25", "euler_50", "heun_3", "heun_5",
         "heun_8", "heun_13", "heun_25", "ab2_5", "ab2_10", "ab2_15", "ab2_25", "ab2_50"]
TILE, HEAD, LEFT = 150, 40, 110  # layout written by jit_pilot.run.make_grid


def tile(name, row):
    c = order.index(name)
    return grid.crop((LEFT + c * TILE, HEAD + row * TILE, LEFT + (c + 1) * TILE, HEAD + (row + 1) * TILE))


cols = [("heun_50", "Heun-50\n198 passes"), ("euler_10", "Euler-10\n20 passes"),
        ("heun_5", "Heun-5\n18 passes"), ("ab2_10", "AB2-10\n20 passes"),
        ("euler_25", "Euler-25\n50 passes"), ("heun_13", "Heun-13\n50 passes"),
        ("ab2_25", "AB2-25\n50 passes")]
rows_shown = [1, 2, 5]
fig, axes = plt.subplots(len(rows_shown), len(cols), figsize=(7.1, 3.25))
for i, r in enumerate(rows_shown):
    for j, (name, label) in enumerate(cols):
        a = axes[i, j]
        a.imshow(np.asarray(tile(name, r)))
        a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values():
            s.set_visible(False)
        if i == 0:
            a.set_title(label, fontsize=7, color=COL[name.split("_")[0]])
fig.subplots_adjust(left=0.005, right=0.995, top=0.88, bottom=0.005, wspace=0.03, hspace=0.03)
fig.savefig(OUT / "samples.pdf", dpi=300)
plt.close(fig)

# ---------------------------------------------------------------- Fig. 3: held-out ratios
ROOT = HERE.parent / "experiment-artifacts"
stages = [("2026-11-05/uniform-screen", "Screen\n2k"),
          ("2026-11-29/final-1", "F1\n5k"), ("2026-11-29/final-2", "F2\n5k"),
          ("extension-20261130-complete/replication-1", "R1\n10k"),
          ("extension-20261130-complete/replication-2", "R2\n10k"),
          ("extension-20261130-complete/replication-3", "R3\n10k")]
ratios = {"euler_25": [], "ab2_25": []}
for path, _ in stages:
    m = json.loads((ROOT / path / "fid_screen.json").read_text())["metrics"]
    for k in ratios:
        ratios[k].append(m[k]["frechet_inception_distance"] / m["heun_50"]["frechet_inception_distance"])
x = np.arange(len(stages))
fig, ax = plt.subplots(figsize=(3.45, 2.1))
for sep in (0.5, 2.5):
    ax.axvline(sep, color="#d5d7d4", lw=0.6)
ax.axhline(1.10, color="#8a8f96", lw=0.8, ls="--")
ax.text(5.45, 1.106, "target 1.10", fontsize=6.5, ha="right", va="bottom", color="#555")
ax.plot(x, ratios["euler_25"], "s", color=COL["euler"], ms=4, label="Euler-25")
ax.plot(x, ratios["ab2_25"], "o", color=COL["ab2"], ms=4, label="AB2-25")
ax.set_xticks(x)
ax.set_xticklabels([s[1] for s in stages])
ax.set_ylabel("FID / Heun-50 FID")
ax.set_ylim(0.98, 1.30)
ax.set_xlim(-0.5, 5.5)
ax.legend(frameon=False, loc="upper left")
fig.tight_layout(pad=0.3)
fig.savefig(OUT / "ratios.pdf")
plt.close(fig)
print("figures written to", OUT)
