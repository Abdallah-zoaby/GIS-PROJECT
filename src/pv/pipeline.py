"""End-to-end steps shared by the scripts and by the web application (upload -> retrain)."""
import geopandas as gpd
import pandas as pd

from .config import CFG, DATASET_PUBLIC, LISTINGS_RAW, OUT, PRIVATE, PUBLIC
from .features import AD_CAT, AD_NUM, DIST, FEATURES, RS, FeatureEngine, _release_memory
from .mapping import build_maps, save_valuation, valuation_table
from .modeling import TARGET, compare_models, current, fit_and_register, shap_report, spatial_cv, \
    spatial_groups, make_pipe
from .validate import validate_listings

PRIVATE_ONLY = ["ilan_no", "url", "kimden", "collected_by", "collected_on"]


def build_value_points():
    """listings.csv -> value_points (SHP / GeoJSON / GPKG / CSV)."""
    raw = pd.read_csv(LISTINGS_RAW, dtype={"ilan_no": str})
    df, errors = validate_listings(raw)
    if errors:
        raise SystemExit("listings.csv has problems:\n - " + "\n - ".join(errors))
    gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.longitude, df.latitude), crs=4326)
    gdf.to_file(PRIVATE / "value_points.geojson", driver="GeoJSON")
    gdf.to_file(PRIVATE / "value_points_raw.gpkg", driver="GPKG")
    gdf.rename(columns={"imar_durumu": "imar", "tapu_durumu": "tapu", "ilan_tarihi": "ilan_tarih",
                        "unit_tl_m2": "unit_tl_m2", "collected_by": "coll_by",
                        "collected_on": "coll_on"}).to_file(PRIVATE / "value_points.shp", encoding="utf-8")
    df.to_csv(PRIVATE / "value_points.csv", index=False)
    return df


def build_dataset(engine=None):
    """Join every feature to the listing points (one row = one parcel)."""
    engine = engine or FeatureEngine()
    pts = pd.read_csv(PRIVATE / "value_points.csv", dtype={"ilan_no": str})
    feats = engine.compute(pts.longitude.to_numpy(), pts.latitude.to_numpy())
    df = pd.concat([pts.reset_index(drop=True), feats], axis=1)
    cols = ["ilan_no", "ilan_tarihi", "latitude", "longitude", "x", "y", TARGET, "fiyat_tl"] + FEATURES
    df = df[cols]
    df.to_csv(PRIVATE / "regression_dataset.csv", index=False)
    gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.longitude, df.latitude), crs=4326)
    gdf.to_file(PRIVATE / "value_points.gpkg", driver="GPKG")
    gdf.rename(columns=_short_names(df.columns)).to_file(PRIVATE / "value_points.shp", encoding="utf-8")
    pub = df.drop(columns=["ilan_no"])
    pub.insert(0, "pid", [f"P{i + 1:04d}" for i in range(len(pub))])
    pub.to_csv(DATASET_PUBLIC, index=False)
    write_data_dictionary()
    return df


def _short_names(cols):
    """Shapefile field names are limited to 10 characters."""
    short = {"imar_durumu": "imar", "tapu_durumu": "tapu", "ilan_tarihi": "ilan_tarih",
             "builtup_share": "bu_share", "builtup_change": "bu_change",
             "dist_center_m": "d_center", "dist_main_road_m": "d_road", "dist_transit_m": "d_transit",
             "dist_school_m": "d_school", "dist_hospital_m": "d_hospital", "dist_park_m": "d_park",
             "dist_water_m": "d_water"}
    return {c: short.get(c, c[:10]) for c in cols}


def train(n_iter=12):
    df = pd.read_csv(DATASET_PUBLIC)
    table, best = compare_models(df, n_iter=n_iter)
    pipe, entry = fit_and_register(df, best["name"], best["params"], best["metrics"], note="initial training")
    shap_report(pipe, df)
    save_valuation(valuation_table(df, pipe, best["oof"]))
    return table, pipe, entry


def make_maps(engine=None, pipe=None):
    from .modeling import load_model
    engine = engine or FeatureEngine()
    if pipe is None:
        pipe, _ = load_model()
    return build_maps(engine, pipe, pd.read_csv(DATASET_PUBLIC))


def retrain_with(new_rows, engine):
    """Web upload: add validated listings, retrain the current best model, refresh maps."""
    old = pd.read_csv(DATASET_PUBLIC)
    cur = current()
    feats = engine.compute(new_rows.longitude.to_numpy(), new_rows.latitude.to_numpy())
    add = pd.concat([new_rows.reset_index(drop=True), feats], axis=1)
    add["pid"] = [f"U{len(old) + i + 1:04d}" for i in range(len(add))]
    df = pd.concat([old, add[[c for c in old.columns if c in add.columns]]], ignore_index=True)
    before = cur["cv"]
    after, oof = spatial_cv(make_pipe(cur["model"], cur["params"]), df, spatial_groups(df))
    pipe, entry = fit_and_register(df, cur["model"], cur["params"], after,
                                   note=f"retrained with {len(add)} uploaded listing(s)")
    df.to_csv(DATASET_PUBLIC, index=False)
    save_valuation(valuation_table(df, pipe, oof))
    meta = build_maps(engine, pipe, df, figure=False)
    _release_memory()
    return {"added": int(len(add)), "before": {**before, "version": cur["version"], "date": cur["date"],
                                              "n": cur["n_listings"]},
            "after": {**after, "version": entry["version"], "date": entry["date"], "n": entry["n_listings"]},
            "map": meta}, pipe, entry


DICT = {
    "ilan_no": ("-", "Listing number (private, not published)", "listing website"),
    "ilan_tarihi": ("date", "Listing date", "listing website"),
    "latitude": ("deg (WGS84)", "Parcel centroid latitude", "located on the listing map"),
    "longitude": ("deg (WGS84)", "Parcel centroid longitude", "located on the listing map"),
    "x": ("m", f"Easting, EPSG:{CFG['study_area']['utm_epsg']}", "projected from lat/lon"),
    "y": ("m", f"Northing, EPSG:{CFG['study_area']['utm_epsg']}", "projected from lat/lon"),
    "unit_tl_m2": ("TL/m²", "LABEL: unit price = fiyat_tl / area_m2", "computed"),
    "fiyat_tl": ("TL", "Asking price", "listing website"),
    "area_m2": ("m²", "Parcel area", "listing website"),
    "emsal": ("ratio", "Floor area ratio (Kaks / Emsal)", "listing website"),
    "gabari": ("m", "Maximum building height (blank if not stated / Serbest)", "listing website"),
    "imar_durumu": ("category", "Zoning status", "listing website"),
    "tapu_durumu": ("category", "Title deed status", "listing website"),
    "ndvi": ("index", f"Mean NDVI within {CFG['buffer_m']} m", "Sentinel-2 SR (GEE), 10 m"),
    "ndbi": ("index", f"Mean NDBI within {CFG['buffer_m']} m", "Sentinel-2 SR (GEE), 20 m"),
    "mndwi": ("index", f"Mean MNDWI within {CFG['buffer_m']} m", "Sentinel-2 SR (GEE), 20 m"),
    "viirs": ("nW/cm²/sr", f"Mean night-light radiance within {CFG['buffer_m']} m", "VIIRS DNB monthly (GEE), ~500 m"),
    "elevation": ("m", f"Mean elevation within {CFG['buffer_m']} m", "SRTM (GEE), 30 m"),
    "slope": ("deg", f"Mean slope within {CFG['buffer_m']} m", "SRTM (GEE), 30 m"),
    "landcover": ("class code", "Land-cover class at the point", "ESA WorldCover v200 2021 (GEE), 10 m"),
    "builtup_share": ("0-1", "Share of built-up land within 250 m", "ESA WorldCover v200 2021 (GEE)"),
    "builtup_change": ("probability diff.", "Change of built-up probability (recent - 2018)", "Dynamic World V1 (GEE), 10 m"),
    "dist_center_m": ("m", "Distance to the city centre", "config.json centre point"),
    "dist_main_road_m": ("m", "Distance to nearest main road", "OpenStreetMap"),
    "dist_transit_m": ("m", "Distance to nearest public-transport stop/station", "OpenStreetMap"),
    "dist_school_m": ("m", "Distance to nearest school", "OpenStreetMap"),
    "dist_hospital_m": ("m", "Distance to nearest hospital/clinic", "OpenStreetMap"),
    "dist_park_m": ("m", "Distance to nearest park", "OpenStreetMap"),
    "dist_water_m": ("m", "Distance to coast / river / lake", "OpenStreetMap"),
}


def write_data_dictionary():
    lines = ["# Data dictionary - regression_dataset.csv", "",
             f"Study area: {CFG['study_area']['name']}  |  Listings collected: {CFG['collection_period']}", "",
             "Fill in the exact image/download dates of every layer in the last column before submitting.", "",
             "| Column | Unit | Description | Source / resolution | Date of data |", "|---|---|---|---|---|"]
    lines += [f"| {k} | {u} | {d} | {s} | TODO |" for k, (u, d, s) in DICT.items()]
    for p in (PRIVATE, PUBLIC):
        (p / "data_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


__all__ = ["build_value_points", "build_dataset", "train", "make_maps", "retrain_with",
           "AD_CAT", "AD_NUM", "DIST", "RS", "OUT"]
