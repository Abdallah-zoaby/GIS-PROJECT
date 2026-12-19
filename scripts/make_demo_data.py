"""Creates SYNTHETIC demo data in demo_data/ so the whole system can be tried before the real
listings are collected.   !!! NOT REAL LISTINGS - never submit or publish these as project data !!!

    python scripts/make_demo_data.py
    set PV_DATA_DIR=demo_data      (Linux/macOS: export PV_DATA_DIR=demo_data)
    python scripts/01_make_value_points.py   ... 03, 04, 05, 06, then  python app/app.py
"""
import os

os.environ["PV_DATA_DIR"] = "demo_data"
import _path  # noqa: E402,F401
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import rasterio  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402
from scipy.ndimage import gaussian_filter  # noqa: E402
from shapely.geometry import LineString, Point  # noqa: E402

from pv.config import BBOX, CENTER, CFG, LISTINGS_RAW, OSM, RASTER_STACK  # noqa: E402

rng = np.random.default_rng(7)
W, S, E, N = BBOX
res = 0.0003                                   # ~30 m
h, w = int((N - S) / res), int((E - W) / res)


def field(sigma):
    f = gaussian_filter(rng.normal(size=(h // 4, w // 4)), sigma)
    f = np.kron(f, np.ones((4, 4)))
    f = np.pad(f, ((0, h - f.shape[0]), (0, w - f.shape[1])), mode="edge")
    return (f - f.min()) / (f.max() - f.min())


yy, xx = np.mgrid[0:h, 0:w]
lat, lon = N - yy * res, W + xx * res
dc = np.hypot((lat - CENTER[0]) * 111, (lon - CENTER[1]) * 84)          # km to centre
urban = np.exp(-dc / 6) * (0.6 + 0.4 * field(6))
bands = {"ndvi": 0.75 - 0.6 * urban + 0.1 * field(3), "ndbi": -0.25 + 0.5 * urban,
         "mndwi": -0.4 + 0.2 * field(5), "viirs": 45 * urban ** 1.5,
         "elevation": 250 * field(10), "slope": 18 * field(4),
         "landcover": np.where(urban > 0.45, 50, np.where(field(5) > 0.5, 40, 10)),
         "builtup_share": np.clip(urban * 1.2, 0, 1), "builtup_change": 0.25 * urban * field(5)}
RASTER_STACK.parent.mkdir(parents=True, exist_ok=True)
with rasterio.open(RASTER_STACK, "w", driver="GTiff", height=h, width=w, count=len(bands), dtype="float32",
                   crs="EPSG:4326", transform=from_origin(W, N, res, res), compress="deflate") as dst:
    for i, name in enumerate(CFG["raster_bands"], 1):
        dst.write(bands[name].astype("float32"), i)
        dst.set_band_description(i, name)


def pts(n):
    return [Point(rng.uniform(W, E), rng.uniform(S, N)) for _ in range(n)]


layers = {"main_roads": [LineString([(W, rng.uniform(S, N)), (CENTER[1], CENTER[0]), (E, rng.uniform(S, N))]),
                         LineString([(rng.uniform(W, E), S), (CENTER[1], CENTER[0]), (rng.uniform(W, E), N)])],
          "transit": pts(60), "schools": pts(40), "hospitals": pts(8), "parks": pts(30),
          "water": [LineString([(W, S + 0.01), (E, S + 0.02)])]}
for name, geoms in layers.items():
    gpd.GeoDataFrame({"name": [""] * len(geoms)}, geometry=geoms, crs=4326).to_file(OSM / f"{name}.gpkg", driver="GPKG")

n = 330
la = np.clip(CENTER[0] + rng.normal(0, 0.06, n), S + .005, N - .005)
lo = np.clip(CENTER[1] + rng.normal(0, 0.08, n), W + .005, E - .005)
r, c = ((N - la) / res).astype(int), ((lo - W) / res).astype(int)
u = urban[r, c]
imar = rng.choice(["Konut", "Ticari", "Tarla", "Bağ & Bahçe", "Sanayi"], n, p=[.45, .1, .25, .12, .08])
emsal = np.where(np.isin(imar, ["Konut", "Ticari"]), rng.choice([0.3, 0.5, 1.0, 1.5, 2.0], n), np.nan)
area = np.round(rng.lognormal(6.6, 0.8, n))
unit = 2500 * np.exp(2.2 * u) * (1 + 0.5 * np.nan_to_num(emsal)) * \
    np.where(imar == "Tarla", 0.35, np.where(imar == "Ticari", 1.4, 1.0)) * rng.lognormal(0, 0.25, n)
dates = pd.Timestamp("2026-11-01") + pd.to_timedelta(rng.integers(0, 45, n), unit="D")
pd.DataFrame({
    "ilan_no": [f"DEMO-{i:04d}" for i in range(n)], "ilan_tarihi": dates.strftime("%Y-%m-%d"),
    "url": "https://example.com/demo", "imar_durumu": imar, "area_m2": area,
    "fiyat_tl": np.round(unit * area, -3), "emsal": emsal,
    "gabari": np.where(np.isnan(emsal), np.nan, rng.choice([6.5, 9.5, 12.5, 15.5], n)),
    "tapu_durumu": rng.choice(["Müstakil Parsel", "Hisseli Tapu", "Tahsis"], n, p=[.6, .3, .1]),
    "kimden": rng.choice(["Sahibinden", "Emlak Ofisinden"], n),
    "latitude": la.round(6), "longitude": lo.round(6), "collected_by": "demo", "collected_on": "2026-12-17",
}).to_csv(LISTINGS_RAW, index=False)
print("Synthetic demo data written to demo_data/  (NOT real listings).")
