"""Step 4 - spatial autocorrelation of land value: Global Moran's I and LISA cluster map."""
import json

import _path  # noqa: F401
import matplotlib
import numpy as np
import pandas as pd
from esda.moran import Moran, Moran_Local
from libpysal.weights import KNN

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from pv.config import CFG, DATASET_PUBLIC, OUT  # noqa: E402

df = pd.read_csv(DATASET_PUBLIC)
y = np.log(df["unit_tl_m2"].to_numpy())
# tiny jitter so listings that share a coordinate do not break the KNN weights
xy = df[["x", "y"]].to_numpy() + np.random.default_rng(0).normal(0, 0.5, (len(df), 2))
w = KNN.from_array(xy, k=8)
w.transform = "r"
mi = Moran(y, w, permutations=999)
lisa = Moran_Local(y, w, permutations=999, seed=0)
labels = np.array(["Not significant", "High-High", "Low-High", "Low-Low", "High-Low"])
df["lisa"] = np.where(lisa.p_sim < 0.05, labels[lisa.q], labels[0])
res = {"morans_I": round(float(mi.I), 4), "expected_I": round(float(mi.EI), 4),
       "z_score": round(float(mi.z_sim), 2), "p_value": float(mi.p_sim), "weights": "KNN k=8, row-standardised",
       "variable": "log(unit_tl_m2)", "lisa_counts": df["lisa"].value_counts().to_dict()}
(OUT / "moran.json").write_text(json.dumps(res, indent=2))
df[["pid", "latitude", "longitude", "unit_tl_m2", "lisa"]].to_csv(OUT / "lisa_clusters.csv", index=False)
print(json.dumps(res, indent=2))

colors = {"High-High": "#d7191c", "Low-Low": "#2c7bb6", "Low-High": "#abd9e9", "High-Low": "#fdae61",
          "Not significant": "#cccccc"}
fig, ax = plt.subplots(1, 2, figsize=(14, 6))
lag = w.sparse @ y
ax[0].scatter(y, lag, s=14, c="#444", alpha=.6)
b = np.polyfit(y, lag, 1)
xs = np.linspace(y.min(), y.max(), 10)
ax[0].plot(xs, np.polyval(b, xs), c="#d7191c")
ax[0].axvline(y.mean(), c="k", lw=.5); ax[0].axhline(lag.mean(), c="k", lw=.5)
ax[0].set(title=f"Moran scatterplot  (I = {mi.I:.3f}, p = {mi.p_sim:.3f})",
          xlabel="log(TL/m²)", ylabel="Spatial lag of log(TL/m²)")
for lab, c in colors.items():
    d = df[df.lisa == lab]
    ax[1].scatter(d.longitude, d.latitude, s=22, c=c, label=f"{lab} ({len(d)})", edgecolor="k", lw=.2)
ax[1].set(title=f"LISA cluster map - {CFG['study_area']['name']} (p < 0.05)", xlabel="Longitude", ylabel="Latitude",
          aspect=1 / np.cos(np.radians(df.latitude.mean())))
ax[1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(OUT / "moran_lisa.png", dpi=170)
print("Saved", OUT / "moran_lisa.png")
