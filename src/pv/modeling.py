"""Model development: RF / XGBoost / LightGBM, tuning, spatial block CV, SHAP, model registry."""
import json
import os
import warnings
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GroupKFold, RandomizedSearchCV, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

from .config import MODELS, OUT, REGISTRY
from .features import CAT, FEATURES, clean_frame

warnings.filterwarnings("ignore", category=UserWarning)
TARGET = "unit_tl_m2"
NUM = [f for f in FEATURES if f not in CAT]
MODEL_FEATURES = CAT + NUM            # column order after preprocessing
SEED = 42
N_JOBS = int(os.environ.get("PV_N_JOBS", "2"))      # set PV_N_JOBS=1 on small hosts

def _xgb(**p):
    from xgboost import XGBRegressor      # imported only when used, to keep the web app light
    return XGBRegressor(random_state=SEED, n_jobs=2, **p)


REGRESSORS = {
    "RandomForest": lambda **p: RandomForestRegressor(random_state=SEED, n_jobs=2, **p),
    "XGBoost": _xgb,
    "LightGBM": lambda **p: LGBMRegressor(random_state=SEED, n_jobs=N_JOBS, verbose=-1, **p),
}
SEARCH = {
    "RandomForest": {"n_estimators": [200, 400, 700], "max_depth": [None, 6, 10, 16],
                     "min_samples_leaf": [1, 2, 4, 8], "max_features": [0.3, 0.5, 0.8, 1.0]},
    "XGBoost": {"n_estimators": [200, 400, 700], "learning_rate": [0.02, 0.05, 0.1],
                "max_depth": [3, 4, 6, 8], "subsample": [0.7, 0.85, 1.0],
                "colsample_bytree": [0.5, 0.7, 1.0], "min_child_weight": [1, 3, 6],
                "reg_lambda": [0.5, 1, 3]},
    "LightGBM": {"n_estimators": [200, 400, 700], "learning_rate": [0.02, 0.05, 0.1],
                 "num_leaves": [7, 15, 31], "min_child_samples": [5, 10, 20],
                 "subsample": [0.7, 0.85, 1.0], "subsample_freq": [1],
                 "colsample_bytree": [0.5, 0.7, 1.0], "reg_lambda": [0, 1, 3]},
}


def make_pipe(name, params=None):
    prep = ColumnTransformer([
        ("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CAT),
        ("num", SimpleImputer(strategy="median", keep_empty_features=True), NUM)])
    reg = REGRESSORS[name](**(params or {}))
    # price/m2 is right-skewed -> model log(price); predictions are returned in TL/m2
    return Pipeline([("prep", prep),
                     ("model", TransformedTargetRegressor(reg, func=np.log1p, inverse_func=np.expm1))])


def spatial_groups(df, n_splits=5):
    """Spatial blocks = K-means clusters of the projected coordinates (whole blocks are held out)."""
    k = int(min(12, max(n_splits, len(df) // 30)))
    return KMeans(n_clusters=k, n_init=10, random_state=SEED).fit_predict(df[["x", "y"]].to_numpy())


def spatial_cv(pipe, df, groups, n_splits=5):
    X, y = clean_frame(df)[FEATURES], df[TARGET].to_numpy()
    oof = cross_val_predict(pipe, X, y, groups=groups, cv=GroupKFold(n_splits))
    return {"r2": round(float(r2_score(y, oof)), 4),
            "rmse": round(float(root_mean_squared_error(y, oof)), 1),
            "mae": round(float(mean_absolute_error(y, oof)), 1)}, oof


def compare_models(df, n_iter=12, n_splits=5):
    """Default vs tuned hyper-parameters for the 3 models, scored by spatial block CV."""
    groups = spatial_groups(df, n_splits)
    X, y = clean_frame(df)[FEATURES], df[TARGET].to_numpy()
    cv = list(GroupKFold(n_splits).split(X, y, groups))
    rows, best = [], None
    for name in REGRESSORS:
        m0, _ = spatial_cv(make_pipe(name), df, groups, n_splits)
        rows.append({"model": name, "setting": "default", **m0, "params": "{}"})
        search = RandomizedSearchCV(
            make_pipe(name), {f"model__regressor__{k}": v for k, v in SEARCH[name].items()},
            n_iter=n_iter, cv=cv, scoring="neg_root_mean_squared_error", random_state=SEED, n_jobs=1)
        search.fit(X, y)
        params = {k.split("__")[-1]: v for k, v in search.best_params_.items()}
        m1, oof = spatial_cv(make_pipe(name, params), df, groups, n_splits)
        rows.append({"model": name, "setting": "tuned", **m1, "params": json.dumps(params)})
        for m, p, o in ((m0, {}, None), (m1, params, oof)):
            if best is None or m["rmse"] < best["metrics"]["rmse"]:
                best = {"name": name, "params": p, "metrics": m, "oof": o}
    if best["oof"] is None:
        _, best["oof"] = spatial_cv(make_pipe(best["name"], best["params"]), df, groups, n_splits)
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "model_comparison.csv", index=False)
    (OUT / "model_comparison.md").write_text(
        "| Model | Setting | R² | RMSE (TL/m²) | MAE (TL/m²) |\n|---|---|---|---|---|\n" + "\n".join(
            f"| {r.model} | {r.setting} | {r.r2:.3f} | {r.rmse:,.0f} | {r.mae:,.0f} |"
            for r in table.itertuples()) + "\n", encoding="utf-8")
    return table, best


# ---------------- registry ----------------
def registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8")) if REGISTRY.exists() else []


def current():
    reg = registry()
    return reg[-1] if reg else None


def fit_and_register(df, name, params, metrics=None, note=""):
    if metrics is None:
        metrics, _ = spatial_cv(make_pipe(name, params), df, spatial_groups(df))
    pipe = make_pipe(name, params).fit(clean_frame(df)[FEATURES], df[TARGET].to_numpy())
    reg = registry()
    entry = {"version": len(reg) + 1, "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
             "model": name, "params": params, "n_listings": int(len(df)),
             "cv": metrics, "note": note, "file": f"model_v{len(reg) + 1}.joblib"}
    joblib.dump(pipe, MODELS / entry["file"])
    reg.append(entry)
    REGISTRY.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
    return pipe, entry


def load_model():
    cur = current()
    return (joblib.load(MODELS / cur["file"]), cur) if cur else (None, None)


def predict(pipe, frame):
    return pipe.predict(clean_frame(frame)[FEATURES])


def shap_report(pipe, df):
    """SHAP explanation of the best model (values are in log(TL/m2) units)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import shap
    Xt = pd.DataFrame(pipe["prep"].transform(clean_frame(df)[FEATURES]), columns=MODEL_FEATURES)
    sv = shap.TreeExplainer(pipe["model"].regressor_).shap_values(Xt)
    imp = pd.DataFrame({"feature": MODEL_FEATURES, "mean_abs_shap": np.abs(sv).mean(0)}) \
        .sort_values("mean_abs_shap", ascending=False)
    imp.to_csv(OUT / "shap_importance.csv", index=False)
    for kind, fname in (("dot", "shap_summary.png"), ("bar", "shap_bar.png")):
        plt.figure()
        shap.summary_plot(sv, Xt, plot_type=kind, show=False, max_display=21)
        plt.title("SHAP - impact on log(TL/m²)")
        plt.tight_layout()
        plt.savefig(OUT / fname, dpi=160)
        plt.close()
    return imp
