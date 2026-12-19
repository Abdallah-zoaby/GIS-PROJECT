"""Optional - remove sea / lakes from an existing value map without re-running the prediction."""
import _path  # noqa: F401
import pandas as pd

from pv.config import DATASET_PUBLIC
from pv.mapping import mask_water_in_existing_map

meta = mask_water_in_existing_map(pd.read_csv(DATASET_PUBLIC))
print(f"Value map now has {meta['cells']:,} land cells (water removed).")
