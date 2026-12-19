"""Project configuration and paths."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))

# PV_DATA_DIR lets the same code run on the synthetic demo data (demo_data/)
DATA = ROOT / os.environ.get("PV_DATA_DIR", "data")
IS_DEMO = DATA.name == "demo_data"

PRIVATE = DATA / "private"
PUBLIC = DATA / "public"
LAYERS = DATA / "layers"
OSM = LAYERS / "osm"
MODELS = DATA / "models"
OUT = DATA / "outputs"
for _p in (PRIVATE, PUBLIC, OSM, MODELS, OUT):
    _p.mkdir(parents=True, exist_ok=True)

RASTER_STACK = LAYERS / "feature_stack.tif"
LISTINGS_RAW = PRIVATE / "listings.csv"
DATASET_PUBLIC = PUBLIC / "regression_dataset_public.csv"
REGISTRY = MODELS / "registry.json"

BBOX = CFG["study_area"]["bbox"]          # west, south, east, north
CENTER = CFG["study_area"]["center"]      # lat, lon
UTM = CFG["study_area"]["utm_epsg"]
