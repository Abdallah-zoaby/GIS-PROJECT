"""Land value mapping: predicts TL/m2 on a regular grid and writes GeoTIFF + PNG overlays."""
import json

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_origin


def _mpl():
    """matplotlib is imported only when maps are drawn, to keep the web app light."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return matplotlib, plt

from .config import BBOX, CENTER, CFG, OUT  # noqa: E402
from .features import WATER_CLASS  # noqa: E402
from .modeling import TARGET, predict  # noqa: E402


def typical_ad(df):
    """Ad details used where the user gives none (grid map, map clicks): the typical listing."""
    return {"area_m2": float(df["area_m2"].median()),
            "emsal": float(df["emsal"].median()) if df["emsal"].notna().any() else np.nan,
            "gabari": float(df["gabari"].median()) if df["gabari"].notna().any() else np.nan,
            "imar_durumu": str(df["imar_durumu"].mode().iat[0]),
            "tapu_durumu": str(df["tapu_durumu"].mode().iat[0])}


def build_maps(engine, pipe, df, res_m=None, figure=True):
    res_m = res_m or CFG["grid_resolution_m"]
    w, s, e, n = BBOX
    dlat = res_m / 110574.0
    dlon = res_m / (111320.0 * np.cos(np.radians(CENTER[0])))
    lons = np.arange(w + dlon / 2, e, dlon)
    lats = np.arange(n - dlat / 2, s, -dlat)
    LON, LAT = np.meshgrid(lons, lats)
    ad = typical_ad(df)
    pred = np.full(LON.size, np.nan, dtype="float32")
    flat_lon, flat_lat = LON.ravel(), LAT.ravel()
    for i in range(0, LON.size, 40_000):
        sl = slice(i, i + 40_000)
        f = engine.compute(flat_lon[sl], flat_lat[sl])
        # no value outside the exported raster or on permanent water (WorldCover class 80 = sea / lakes)
        ok = (f["ndvi"].notna() & (f["landcover"] != WATER_CLASS)).to_numpy()
        if ok.any():
            f = f[ok].assign(**ad)
            p = pred[sl]
            p[ok] = predict(pipe, f)
            pred[sl] = p
    value = pred.reshape(LON.shape)
    del LON, LAT, flat_lon, flat_lat
    return _write_maps(value, df, ad, res_m, figure)


def mask_water_in_existing_map(df):
    """Remove permanent water (sea, lakes) from an already generated value_map.tif and redraw the overlays."""
    from .config import RASTER_STACK
    with rasterio.open(OUT / "value_map.tif") as src:
        value, tr = src.read(1), src.transform
    rows, cols = np.indices(value.shape)
    lon, lat = tr * (cols + 0.5, rows + 0.5)
    with rasterio.open(RASTER_STACK) as st:
        lc = st.read(CFG["raster_bands"].index("landcover") + 1)
        c, r = ~st.transform * (lon, lat)
        r = np.clip(np.floor(r).astype(int), 0, st.height - 1)
        c = np.clip(np.floor(c).astype(int), 0, st.width - 1)
    value = np.where(lc[r, c] == WATER_CLASS, np.nan, value).astype("float32")
    old = json.loads((OUT / "map_meta.json").read_text(encoding="utf-8"))
    return _write_maps(value, df, typical_ad(df), old["resolution_m"])


def _write_maps(value, df, ad, res_m, figure=True):
    w, s, e, n = BBOX
    dlat = res_m / 110574.0
    dlon = res_m / (111320.0 * np.cos(np.radians(CENTER[0])))
    median = float(df[TARGET].median())
    index = value / median * 100.0                  # price index: study-area median = 100

    tr = from_origin(w, n, dlon, dlat)
    with rasterio.open(OUT / "value_map.tif", "w", driver="GTiff", height=value.shape[0],
                       width=value.shape[1], count=2, dtype="float32", crs="EPSG:4326",
                       transform=tr, nodata=np.nan, compress="deflate") as dst:
        dst.write(value, 1)
        dst.write(index.astype("float32"), 2)
        dst.set_band_description(1, "predicted_tl_m2")
        dst.set_band_description(2, "price_index_median100")

    v = value[np.isfinite(value)]
    lo, hi = (float(np.percentile(v, 2)), float(np.percentile(v, 98))) if v.size else (0.0, 1.0)
    if hi <= lo:
        hi = lo + 1
    _, plt = _mpl()
    from matplotlib.colors import Normalize, TwoSlopeNorm
    legends = {
        "value": _png(value, "value.png", plt.get_cmap("YlOrRd"), Normalize(lo, hi), "TL/m²"),
        "index": _png(index, "index.png", plt.get_cmap("RdYlBu_r"),
                      TwoSlopeNorm(100, min(lo / median * 100, 99), max(hi / median * 100, 101)),
                      "Index (median = 100)"),
    }
    meta = {"bounds": [[s, w], [n, e]], "resolution_m": res_m, "median_tl_m2": median,
            "typical_ad": {k: (None if isinstance(x, float) and np.isnan(x) else x) for k, x in ad.items()},
            "legends": legends, "cells": int(v.size)}
    (OUT / "map_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    if figure:                      # the static report figure is skipped for web retraining (saves memory)
        _static_figure(value, lo, hi)
    return meta


def _png(grid, fname, cmap, norm, unit):
    matplotlib, plt = _mpl()
    from matplotlib.colors import TwoSlopeNorm
    rgba = cmap(norm(np.nan_to_num(grid, nan=norm.vmin)))
    rgba[..., 3] = np.where(np.isfinite(grid), 0.72, 0.0)
    plt.imsave(OUT / fname, rgba)
    ticks = np.linspace(norm.vmin, norm.vmax, 6) if not isinstance(norm, TwoSlopeNorm) else \
        np.r_[np.linspace(norm.vmin, 100, 3), np.linspace(100, norm.vmax, 3)[1:]]
    return {"unit": unit, "stops": [{"v": round(float(t)), "c": matplotlib.colors.to_hex(cmap(norm(t)))}
                                    for t in ticks]}


def _static_figure(value, lo, hi):
    """Static heat map for the report."""
    _, plt = _mpl()
    w, s, e, n = BBOX
    fig, ax = plt.subplots(figsize=(9, 7))
    im = ax.imshow(value, extent=[w, e, s, n], cmap="YlOrRd", vmin=lo, vmax=hi,
                   aspect=1 / np.cos(np.radians(CENTER[0])))
    fig.colorbar(im, ax=ax, label="Predicted land value (TL/m²)")
    ax.set(title=f"Predicted land value - {CFG['study_area']['name']}", xlabel="Longitude", ylabel="Latitude")
    fig.tight_layout()
    fig.savefig(OUT / "value_map.png", dpi=170)
    plt.close(fig)


def valuation_table(df, pipe, oof=None):
    """Listings with predicted value and under/fair/over-priced class (band from config)."""
    out = df.copy()
    out["pred_tl_m2"] = predict(pipe, df) if oof is None else oof
    out["diff_pct"] = (out[TARGET] / out["pred_tl_m2"] - 1) * 100
    band = CFG["fair_band"] * 100
    out["value_class"] = np.select([out["diff_pct"] < -band, out["diff_pct"] > band],
                                   ["underpriced", "overpriced"], "fair")
    return out


def classify(asking_tl_m2, pred_tl_m2):
    d = (asking_tl_m2 / pred_tl_m2 - 1) * 100
    band = CFG["fair_band"] * 100
    return ("underpriced" if d < -band else "overpriced" if d > band else "fair"), float(d)


def save_valuation(table):
    cols = [c for c in table.columns if c not in ("ilan_no", "url", "kimden")]
    table[cols].to_csv(OUT / "valuation_results.csv", index=False)
    return pd.read_csv(OUT / "valuation_results.csv")
