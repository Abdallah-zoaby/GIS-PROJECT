# A GIS and ML-Based Land Parcel Valuation System for Decision Support

**Course:** CME434 Geographic Information Systems — Department of Computer Engineering, Karabük University
**Supervisor:** Dr. Öğr. Üyesi Sohaib K. M. Abujayyab

| Group member | Student number |
|---|---|
| ABDELRAHMAN ELSAYED AHEMD ELHADI ABDELRHMAN | 2110205535 |
| AMMAR HANI MOHAMMAD ALBDOUR | 2210205549 |
| ABDALLAH ALZOABI | 2110205556 |

**Hosted application:** [https://gis-project-mo6v.onrender.com](https://gis-project-mo6v.onrender.com) **DOI:** [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25427743.svg)](https://doi.org/10.5281/zenodo.25427743)


The system estimates land value (TL/m²) in **Silivri, İstanbul** from "Satılık Arsa"
listings, remote-sensing features and accessibility features (OpenStreetMap).
Three ML models are compared with spatial block cross-validation; the best one produces a land value
heat map and powers a web GIS decision-support application (Flask + Leaflet).

> The results are guidance only and not an official appraisal by a licensed valuation expert.

## Workflow

| Step | What | How | Main outputs |
|---|---|---|---|
| 0 | Study area + Sentinel-2 RGB with image date | `gee/01_study_area_rgb.js` (GEE Code Editor) | RGB image, bbox |
| 1 | Listings → point layer | `python scripts/01_make_value_points.py` | `value_points.shp/.geojson/.csv` |
| 2a | Remote-sensing features | `gee/02_export_feature_stack.js` → `data/layers/feature_stack.tif` | 9-band GeoTIFF (30 m) |
| 2b | Accessibility layers | `python scripts/02_download_osm.py` | `data/layers/osm/*.gpkg` |
| 3 | Spatial regression dataset | `python scripts/03_build_dataset.py` | `regression_dataset.csv`, `value_points.gpkg/.shp`, `data_dictionary.md` |
| 4 | Spatial autocorrelation | `python scripts/04_spatial_autocorrelation.py` | Global Moran's I, LISA map |
| 5 | Models | `python scripts/05_train_models.py` | RF / XGBoost / LightGBM table, SHAP plots, model v1 |
| 6 | Land value map | `python scripts/06_value_map.py 30` | `value_map.tif`, PNG overlays, price index |
| 6b | Remove sea and lakes from the value map | `python scripts/07_mask_water.py` | masked `value_map.tif` and overlays |
| 7 | Web application | `python app/app.py` → http://localhost:7860 | decision-support system |

### 21 features
- **Ad details (5):** area_m2, emsal, gabari, imar_durumu, tapu_durumu
- **Remote sensing, GEE (9):** ndvi, ndbi, mndwi, viirs, elevation, slope, landcover, builtup_share, builtup_change
- **GIS / accessibility, OSM (7):** distance to city centre, main road, public transport, school, hospital, park, coast/river

Continuous rasters are averaged within 100 m of each point. Source, date and resolution of every
feature: `data/public/data_dictionary.md`.

### Models and validation
RandomForest, XGBoost and LightGBM are trained on log(TL/m²), each with default and tuned
hyper-parameters (randomised search). Evaluation uses **spatial block cross-validation**
(K-means blocks of the projected coordinates, GroupKFold) with R² and RMSE in TL/m².
The best model is explained with SHAP. Results: `data/outputs/model_comparison.md`.

## Web application
- Click any location or listing → predicted TL/m², price index and listing details
- **Fair-price check**: asking price vs predicted value → underpriced / fair / overpriced (±15 %)
- **Search** by budget, area and imar durumu; best-value options shown on the map
- **Filter** listings and predictions by imar durumu and value class
- **Scenarios**: change emsal / imar, or add a new metro station, park, school or hospital
- **Land price index map** (study-area median = 100) with legend
- **Upload** new listings (CSV / GeoJSON) with column and coordinate validation and clear error messages
- **Update the model**: retrain with the uploaded data; maps, index and accuracy before/after, with model version and date
- **Download** the valuation results (CSV, GeoTIFF, PNG)

**Standalone backend:** the model, data, feature computation, retraining, prediction and map generation
run on our own backend from local layers (`data/layers`). No Google Earth Engine, Google Maps or other
external API is called while the application runs. The online basemap is an optional background layer.

## Run locally
```bash
# Python 3.13 (the versions in requirements.txt are the ones the hosted system was tested with)
python -m venv .venv && .venv\Scripts\activate        # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python scripts/01_make_value_points.py   # ... then 02, 03, 04, 05, 06, 07
python app/app.py
```
Try the system before the data is ready (synthetic test data, never to be submitted):
```bash
python scripts/make_demo_data.py
set PV_DATA_DIR=demo_data            # Linux/macOS: export PV_DATA_DIR=demo_data
python scripts/01_make_value_points.py && python scripts/03_build_dataset.py && python scripts/04_spatial_autocorrelation.py && python scripts/05_train_models.py && python scripts/06_value_map.py
python app/app.py
```

## Hosting
The `Dockerfile` runs the Flask backend with gunicorn (Render → New Web Service → this repository → Docker, free instance). The app needs about 350 MB of RAM (about 420 MB while retraining).

## Data policy
TODO (write this yourselves, accurately): how, when and from which website(s) the listings were collected.
Seller names and phone numbers are not recorded.
The raw listings (İlan No, URLs) are **not published**: `data/private/` is git-ignored and the URLs are
given only in the private report appendix. This repository contains only the variables the model needs
(`data/public/regression_dataset_public.csv`).

## Repository layout
```
config.json      study area, group members, settings        gee/      Earth Engine scripts
src/pv/          library (features, models, mapping)        scripts/  numbered pipeline steps
app/             Flask + Leaflet web GIS                    data/     public data, layers, models, outputs
```
