"""Step 1 - validate data/private/listings.csv and save the 'value_points' layer."""
import _path  # noqa: F401
from pv.pipeline import build_value_points

df = build_value_points()
print(f"{len(df)} listings OK  |  unit price TL/m2: median {df.unit_tl_m2.median():,.0f}, "
      f"min {df.unit_tl_m2.min():,.0f}, max {df.unit_tl_m2.max():,.0f}")
print("Listing dates:", df.ilan_tarihi.min(), "->", df.ilan_tarihi.max())
if len(df) < 300:
    print(f"WARNING: the project requires at least 300 listings (you have {len(df)}).")
