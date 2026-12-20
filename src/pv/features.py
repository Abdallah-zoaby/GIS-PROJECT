"""Feature engine: computes every model feature for any location from LOCAL layers only.

Rasters  : data/layers/feature_stack.tif   (exported once from Google Earth Engine)
Vectors  : data/layers/osm/*.gpkg          (downloaded once from OpenStreetMap)
No external API is called here, so the web application stays standalone.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
from pyproj import Transformer
from scipy.ndimage import uniform_filter

from .config import CENTER, CFG, OSM, RASTER_STACK, UTM

AD_NUM = ["area_m2", "emsal", "gabari"]
AD_CAT = ["imar_durumu", "tapu_durumu"]
RS = list(CFG["raster_bands"])
RS_CAT = ["landcover"]
DIST_LAYERS = {"dist_main_road_m": "main_roads", "dist_transit_m": "transit",
               "dist_school_m": "schools", "dist_hospital_m": "hospitals",
               "dist_park_m": "parks", "dist_water_m": "water"}
DIST = ["dist_center_m"] + list(DIST_LAYERS)
CAT = AD_CAT + RS_CAT
WATER_CLASS = 80                                # ESA WorldCover: permanent water (sea, lakes)
FEATURES = AD_NUM + AD_CAT + RS + DIST          # 21 features


def _release_memory():
    """Give freed temporary arrays back to the operating system (Linux hosts with little RAM)."""
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass


class FeatureEngine:
    def __init__(self):
        self._to_utm = Transformer.from_crs(4326, UTM, always_xy=True)
        self._load_rasters()
        self._load_vectors()
        _release_memory()

    # ---------------- rasters ----------------
    def _load_rasters(self):
        """Bands are read one at a time and kept as float32 to keep the memory footprint small."""
        self.bands = {}
        with rasterio.open(RASTER_STACK) as src:
            if src.count != len(RS):
                raise ValueError(f"feature_stack.tif has {src.count} bands, config expects {len(RS)}: {RS}")
            self.transform, self.rcrs = src.transform, src.crs
            self.shape = (src.height, src.width)
            self._to_r = Transformer.from_crs(4326, self.rcrs, always_xy=True)
            px = abs(self.transform.a)
            if self.rcrs.is_geographic:
                px *= 111320 * np.cos(np.radians(CENTER[0]))
            size = 2 * max(1, int(round(CFG["buffer_m"] / px))) + 1
            for i, name in enumerate(RS, 1):
                a = src.read(i).astype("float32")
                if src.nodata is not None:
                    a[a == src.nodata] = np.nan
                if name not in RS_CAT:               # continuous: NaN-aware mean around the point
                    ok = np.isfinite(a)
                    num = uniform_filter(np.where(ok, a, np.float32(0)), size, mode="nearest")
                    den = uniform_filter(ok.astype("float32"), size, mode="nearest")
                    a = np.where(den > 0, num / np.maximum(den, np.float32(1e-6)), np.float32(np.nan)).astype("float32")
                    del ok, num, den
                self.bands[name] = a                 # categorical bands: value at the point

    def raster_features(self, lon, lat):
        x, y = self._to_r.transform(np.asarray(lon, float), np.asarray(lat, float))
        col, row = ~self.transform * (np.asarray(x), np.asarray(y))
        col, row = np.floor(col).astype(int), np.floor(row).astype(int)
        inside = (row >= 0) & (row < self.shape[0]) & (col >= 0) & (col < self.shape[1])
        r, c = np.clip(row, 0, self.shape[0] - 1), np.clip(col, 0, self.shape[1] - 1)
        return pd.DataFrame({n: np.where(inside, a[r, c], np.nan) for n, a in self.bands.items()})

    # ---------------- vectors ----------------
    def _load_vectors(self):
        self.geoms = {}
        for feat, layer in DIST_LAYERS.items():
            g = gpd.read_file(OSM / f"{layer}.gpkg").to_crs(UTM).geometry
            self.geoms[feat] = np.asarray(g[~g.is_empty & g.notna()].values)
        self.trees = {f: shapely.STRtree(g) for f, g in self.geoms.items()}
        self.center_xy = self._to_utm.transform(CENTER[1], CENTER[0])

    def distance_features(self, lon, lat, extra=None):
        """extra = {"dist_transit_m": [(lon, lat), ...]} adds hypothetical facilities (scenarios)."""
        x, y = self._to_utm.transform(np.asarray(lon, float), np.asarray(lat, float))
        x, y = np.atleast_1d(x), np.atleast_1d(y)
        pts = shapely.points(x, y)
        out = {"dist_center_m": np.hypot(x - self.center_xy[0], y - self.center_xy[1])}
        for feat, tree in self.trees.items():
            if len(self.geoms[feat]):
                _, d = tree.query_nearest(pts, return_distance=True, all_matches=False)
            else:
                d = np.full(len(pts), np.nan)
            for elon, elat in (extra or {}).get(feat, []):
                ex, ey = self._to_utm.transform(elon, elat)
                d = np.fmin(d, np.hypot(x - ex, y - ey))
            out[feat] = d
        return pd.DataFrame(out)

    def on_water(self, lon, lat):
        """True where the point falls on permanent water - no land value is predicted there."""
        lc = self.raster_features(lon, lat)["landcover"].to_numpy()
        return lc == WATER_CLASS

    def compute(self, lon, lat, extra=None):
        lon, lat = np.atleast_1d(lon), np.atleast_1d(lat)
        df = pd.concat([self.raster_features(lon, lat), self.distance_features(lon, lat, extra)], axis=1)
        x, y = self._to_utm.transform(lon.astype(float), lat.astype(float))
        df["x"], df["y"] = x, y
        return df


def clean_frame(df):
    """Make dtypes model-ready (categoricals as strings, numerics as float)."""
    df = df.copy()
    for c in FEATURES:
        if c not in df.columns:
            df[c] = np.nan
    for c in CAT:
        if c in RS_CAT:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(-1).astype(int).astype(str)
        else:
            df[c] = df[c].fillna("Belirtilmemiş").astype(str)
    for c in FEATURES:
        if c not in CAT:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df
