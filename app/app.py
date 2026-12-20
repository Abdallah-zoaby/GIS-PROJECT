"""Land Parcel Valuation - Decision Support web GIS (Flask + Leaflet).

Standalone backend: the trained model, the data, feature computation, retraining, prediction
and map generation all run here from local layers. No third-party API is called at runtime.

    python app/app.py                         (development)
    gunicorn -w 1 -b 0.0.0.0:7860 app.app:app (hosting)
"""
import io
import json
import sys
import threading
from pathlib import Path

import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request, send_file

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pv.config import BBOX, CENTER, CFG, DATASET_PUBLIC, IS_DEMO, OUT  # noqa: E402
from pv.features import DIST_LAYERS, FEATURES, FeatureEngine  # noqa: E402
from pv.mapping import classify, typical_ad  # noqa: E402
from pv.modeling import load_model, predict, registry  # noqa: E402
from pv.pipeline import retrain_with  # noqa: E402
from pv.validate import UPLOAD_OPTIONAL, UPLOAD_REQUIRED, validate_listings  # noqa: E402

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
LOCK = threading.Lock()
S = {}                       # engine, model, listings, map meta
SCENARIO_POI = {"transit": "dist_transit_m", "park": "dist_park_m", "school": "dist_school_m",
                "hospital": "dist_hospital_m"}


def load_state(engine=None):
    S["engine"] = engine or FeatureEngine()
    S["pipe"], S["model"] = load_model()
    if S["pipe"] is None:
        raise SystemExit("No trained model found - run scripts 01..06 first (see README).")
    S["data"] = pd.read_csv(DATASET_PUBLIC)
    S["valuation"] = pd.read_csv(OUT / "valuation_results.csv")
    S["meta"] = json.loads((OUT / "map_meta.json").read_text(encoding="utf-8"))
    S["typical"] = typical_ad(S["data"])


@app.context_processor
def inject():
    return {"cfg": CFG, "is_demo": IS_DEMO, "model": S.get("model"), "nfeat": len(FEATURES)}


def _f(v):
    try:
        v = float(v)
        return v if np.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _ad(payload):
    """Ad details from the request; anything missing falls back to the typical listing."""
    ad = dict(S["typical"])
    for k in ("area_m2", "emsal", "gabari"):
        if _f(payload.get(k)) is not None:
            ad[k] = _f(payload[k])
    for k in ("imar_durumu", "tapu_durumu"):
        if payload.get(k):
            ad[k] = str(payload[k])
    return ad


def _inside(lat, lon):
    w, s, e, n = BBOX
    return lat is not None and lon is not None and w <= lon <= e and s <= lat <= n


WATER_MSG = "This location is on water (sea or lake) - choose a point on land."


def _predict_point(lat, lon, ad, extra=None):
    f = S["engine"].compute([lon], [lat], extra).assign(**ad)
    if f["ndvi"].isna().all():
        return None, None
    return float(predict(S["pipe"], f)[0]), f


def _on_water(lat, lon):
    return bool(S["engine"].on_water([lon], [lat])[0])


# ------------------------------------------------------------------ pages
@app.route("/")
def index():
    return render_template("index.html", page="map")


@app.route("/data")
def data_page():
    return render_template("data.html", page="data", required=UPLOAD_REQUIRED, optional=UPLOAD_OPTIONAL,
                           versions=registry()[::-1])


@app.route("/about")
def about():
    table = (OUT / "model_comparison.csv")
    rows = pd.read_csv(table).to_dict("records") if table.exists() else []
    moran = json.loads((OUT / "moran.json").read_text()) if (OUT / "moran.json").exists() else None
    return render_template("about.html", page="about", rows=rows, moran=moran, features=FEATURES,
                           dictionary=_feature_dictionary())


def _feature_dictionary():
    """Rows of data/public/data_dictionary.md for the model features (unit, source, date of data)."""
    path = DATASET_PUBLIC.parent / "data_dictionary.md"
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and cells[0] in FEATURES:
            out.append(dict(zip(("name", "unit", "description", "source", "date"), cells)))
    return out


# ------------------------------------------------------------------ API
@app.route("/api/meta")
def meta():
    d = S["data"]
    return jsonify({"center": CENTER, "bbox": BBOX, "map": S["meta"], "model": S["model"],
                    "fair_band": CFG["fair_band"], "typical": S["meta"]["typical_ad"],
                    "imar": sorted(d["imar_durumu"].dropna().astype(str).unique().tolist()),
                    "tapu": sorted(d["tapu_durumu"].dropna().astype(str).unique().tolist()),
                    "n": int(len(d)), "v": S["model"]["version"]})


LISTING_COLS = ["pid", "ilan_tarihi", "latitude", "longitude", "imar_durumu", "tapu_durumu", "area_m2", "emsal",
                "gabari", "fiyat_tl", "unit_tl_m2", "pred_tl_m2", "diff_pct", "value_class"]


def _filtered_listings(a):
    """Listings filtered by imar, value class, budget and area - best value first."""
    v = S["valuation"]
    if a.get("imar"):
        v = v[v["imar_durumu"].astype(str) == a["imar"]]
    if a.get("vclass"):
        v = v[v["value_class"] == a["vclass"]]
    for key, col, op in (("budget", "fiyat_tl", "le"), ("min_area", "area_m2", "ge"), ("max_area", "area_m2", "le")):
        x = _f(a.get(key))
        if x is not None:
            v = v[getattr(v[col], op)(x)]
    return v.sort_values("diff_pct")[LISTING_COLS]


@app.route("/api/listings")
def listings():
    rec = json.loads(_filtered_listings(request.args).round(6).to_json(orient="records"))
    return jsonify({"count": len(rec), "listings": rec})


@app.route("/api/listings.csv")
def listings_csv():
    """The current search result as a CSV download (same filters as /api/listings)."""
    csv = _filtered_listings(request.args).round(2).to_csv(index=False)
    return send_file(io.BytesIO(csv.encode("utf-8-sig")), mimetype="text/csv", as_attachment=True,
                     download_name="search_results.csv")


@app.route("/api/predict", methods=["POST"])
def api_predict():
    p = request.get_json(force=True)
    lat, lon = _f(p.get("lat")), _f(p.get("lon"))
    if not _inside(lat, lon):
        return jsonify({"error": "The location is outside the study area."}), 400
    if _on_water(lat, lon):
        return jsonify({"error": WATER_MSG}), 400
    ad = _ad(p)
    pred, f = _predict_point(lat, lon, ad)
    if pred is None:
        return jsonify({"error": "No feature data at this location (outside the mapped area)."}), 400
    out = {"lat": lat, "lon": lon, "pred_tl_m2": round(pred), "ad": _clean(ad),
           "index": round(pred / S["meta"]["median_tl_m2"] * 100, 1),
           "total_value_tl": round(pred * ad["area_m2"]),
           "features": _clean(f[FEATURES].iloc[0].to_dict()),
           "model": {"version": S["model"]["version"], "date": S["model"]["date"]}}
    asking = _f(p.get("asking_price"))
    if asking and ad["area_m2"]:
        cls, diff = classify(asking / ad["area_m2"], pred)
        out.update({"asking_tl_m2": round(asking / ad["area_m2"]), "value_class": cls, "diff_pct": round(diff, 1)})
    return jsonify(out)


@app.route("/api/scenario", methods=["POST"])
def api_scenario():
    """What-if: change emsal / imar, or add a new metro station, park, school or hospital."""
    p = request.get_json(force=True)
    lat, lon = _f(p.get("lat")), _f(p.get("lon"))
    if not _inside(lat, lon):
        return jsonify({"error": "The location is outside the study area."}), 400
    if _on_water(lat, lon):
        return jsonify({"error": WATER_MSG}), 400
    ad = _ad(p)
    base, _ = _predict_point(lat, lon, ad)
    if base is None:
        return jsonify({"error": "No feature data at this location."}), 400
    ad2, extra, changes = dict(ad), {}, []
    if _f(p.get("new_emsal")) is not None:
        ad2["emsal"] = _f(p["new_emsal"])
        changes.append(f"emsal {ad.get('emsal')} → {ad2['emsal']}")
    if p.get("new_imar"):
        ad2["imar_durumu"] = str(p["new_imar"])
        changes.append(f"imar {ad['imar_durumu']} → {ad2['imar_durumu']}")
    poi = p.get("new_poi") or {}
    if poi.get("kind") in SCENARIO_POI and _inside(_f(poi.get("lat")), _f(poi.get("lon"))):
        extra[SCENARIO_POI[poi["kind"]]] = [(_f(poi["lon"]), _f(poi["lat"]))]
        changes.append(f"new {poi['kind']} at {_f(poi['lat']):.5f}, {_f(poi['lon']):.5f}")
    if not changes:
        return jsonify({"error": "Choose at least one change for the scenario."}), 400
    scen, f2 = _predict_point(lat, lon, ad2, extra)
    notes = []
    if ad2.get("emsal") != ad.get("emsal"):
        only_emsal, _ = _predict_point(lat, lon, {**ad, "emsal": ad2["emsal"]})
        if abs(only_emsal / base - 1) < 0.0005:       # be honest when the model cannot answer the question
            d = S["data"]
            notes.append({"code": "emsal_no_effect", "with_emsal": int(d["emsal"].notna().sum()), "total": int(len(d)),
                          "text": f"Changing emsal alone does not move the estimate: emsal is stated in only "
                                  f"{int(d['emsal'].notna().sum())} of {len(d)} listings, so the model could not "
                                  f"learn its effect. Treat emsal scenarios as not informative for this dataset."})
    out = {"base_tl_m2": round(base), "scenario_tl_m2": round(scen), "changes": changes, "notes": notes,
           "change_pct": round((scen / base - 1) * 100, 1),
           "base_total_tl": round(base * ad["area_m2"]), "scenario_total_tl": round(scen * ad2["area_m2"])}
    if extra:                                            # effect on the existing listings nearby
        d = S["data"]
        f_new = S["engine"].distance_features(d.longitude.to_numpy(), d.latitude.to_numpy(), extra)
        d2 = d.copy()
        for c in DIST_LAYERS:
            d2[c] = f_new[c].to_numpy()
        b, s2 = predict(S["pipe"], d), predict(S["pipe"], d2)
        ch = (s2 / b - 1) * 100
        moved = np.abs(ch) > 0.5
        out["listings_affected"] = int(moved.sum())
        out["listings_mean_change_pct"] = round(float(ch[moved].mean()), 1) if moved.any() else 0.0
    return jsonify(out)


@app.route("/api/upload", methods=["POST"])
def api_upload():
    """Upload new listings (CSV or GeoJSON). ?retrain=1 retrains the model and rebuilds the maps."""
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"ok": False, "errors": ["No file selected."]}), 400
    name = file.filename.lower()
    try:
        if name.endswith((".geojson", ".json")):
            gj = json.load(file.stream)
            rows = []
            for ft in gj.get("features", []):
                g = ft.get("geometry") or {}
                if g.get("type") != "Point":
                    return jsonify({"ok": False, "errors": ["GeoJSON must contain Point features only."]}), 400
                rows.append({**(ft.get("properties") or {}), "longitude": g["coordinates"][0],
                             "latitude": g["coordinates"][1]})
            df = pd.DataFrame(rows)
        elif name.endswith(".csv"):
            raw = file.stream.read()
            df = pd.read_csv(io.BytesIO(raw), sep=None, engine="python", encoding="utf-8-sig")
        else:
            return jsonify({"ok": False, "errors": ["Unsupported file type - upload .csv or .geojson"]}), 400
    except Exception as exc:
        return jsonify({"ok": False, "errors": [f"The file could not be read: {exc}"]}), 400
    if len(df) > 2000:
        return jsonify({"ok": False, "errors": ["Too many rows (maximum 2000 per upload)."]}), 400

    clean, errors = validate_listings(df, required=UPLOAD_REQUIRED)
    if errors:
        return jsonify({"ok": False, "errors": errors}), 400
    feats = S["engine"].raster_features(clean.longitude.to_numpy(), clean.latitude.to_numpy())
    nodata = feats["ndvi"].isna()
    if nodata.any():
        return jsonify({"ok": False, "errors": [
            f"{int(nodata.sum())} point(s) fall outside the mapped feature layers - check the coordinates."]}), 400
    wet = S["engine"].on_water(clean.longitude.to_numpy(), clean.latitude.to_numpy())
    if wet.any():
        rows = ", ".join(str(int(i) + 2) for i in clean.index[wet][:12])
        return jsonify({"ok": False, "errors": [
            f"{int(wet.sum())} point(s) are on water (sea or lake), row(s) {rows} - check the coordinates."]}), 400
    if request.args.get("retrain") != "1":
        return jsonify({"ok": True, "rows": int(len(clean)), "message": "File is valid.",
                        "preview": json.loads(clean.head(5).to_json(orient="records"))})
    with LOCK:
        result, _, _ = retrain_with(clean, S["engine"])
        load_state(S["engine"])
    return jsonify({"ok": True, "rows": int(len(clean)), **result})


@app.route("/api/template.csv")
def template():
    cols = UPLOAD_REQUIRED + UPLOAD_OPTIONAL
    return send_file(io.BytesIO((",".join(cols) + "\n").encode()), mimetype="text/csv",
                     as_attachment=True, download_name="listings_upload_template.csv")


@app.route("/api/download/<what>")
def download(what):
    files = {"valuation.csv": "valuation_results.csv", "value_map.tif": "value_map.tif",
             "value_map.png": "value_map.png"}
    if what not in files:
        return jsonify({"error": "Unknown file."}), 404
    return send_file(OUT / files[what], as_attachment=True, download_name=what)


@app.route("/overlay/<name>.png")
def overlay(name):
    if name not in ("value", "index"):
        return "", 404
    r = send_file(OUT / f"{name}.png", mimetype="image/png")
    r.headers["Cache-Control"] = "no-store"
    return r


def _clean(d):
    return {k: (None if isinstance(v, float) and not np.isfinite(v) else
                (v.item() if hasattr(v, "item") else v)) for k, v in d.items()}


load_state()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7860, debug=False)
