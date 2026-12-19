"""Step 6 - predict land value over the whole study area (grid) -> value_map.tif + overlays.
Usage: python scripts/06_value_map.py [resolution_m]   (default from config.json, e.g. 30 for the final map)"""
import sys

import _path  # noqa: F401
from pv.config import CFG, DATASET_PUBLIC
from pv.features import FeatureEngine
from pv.mapping import build_maps
from pv.modeling import load_model
import pandas as pd

res = int(sys.argv[1]) if len(sys.argv) > 1 else CFG["grid_resolution_m"]
pipe, entry = load_model()
meta = build_maps(FeatureEngine(), pipe, pd.read_csv(DATASET_PUBLIC), res)
print(f"Value map: {meta['cells']:,} cells at {res} m, median {meta['median_tl_m2']:,.0f} TL/m2 (index 100)")
