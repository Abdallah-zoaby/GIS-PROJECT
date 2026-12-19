"""Step 5 - compare RandomForest / XGBoost / LightGBM (default vs tuned) with spatial block CV, explain with SHAP."""
import _path  # noqa: F401
from pv.config import OUT
from pv.pipeline import train

table, pipe, entry = train(n_iter=12)
print(table.drop(columns="params").to_string(index=False))
print(f"\nBest model: {entry['model']} (version {entry['version']})  CV: {entry['cv']}")
print("Parameters:", entry["params"])
print("Outputs in", OUT, ": model_comparison.csv/.md, shap_summary.png, shap_bar.png, valuation_results.csv")
