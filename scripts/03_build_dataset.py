"""Step 3 - join all features to the listing points -> regression_dataset.csv, value_points.gpkg/.shp."""
import _path  # noqa: F401
from pv.features import FEATURES
from pv.pipeline import build_dataset

df = build_dataset()
print(f"{len(df)} rows x {len(FEATURES)} features")
print("Missing values per feature (only non-zero shown):")
miss = df[FEATURES].isna().sum()
print(miss[miss > 0].to_string() if miss.any() else "  none")
