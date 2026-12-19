"""Validation and cleaning of listing tables (used by the pipeline and by the web upload)."""
import re

import numpy as np
import pandas as pd

from .config import BBOX

# Columns of the private collection sheet
RAW_COLUMNS = ["ilan_no", "ilan_tarihi", "url", "imar_durumu", "area_m2", "fiyat_tl",
               "emsal", "gabari", "tapu_durumu", "kimden", "latitude", "longitude"]
# Minimum columns accepted by the web upload (no İlan No / URL is needed there)
UPLOAD_REQUIRED = ["ilan_tarihi", "imar_durumu", "area_m2", "fiyat_tl", "latitude", "longitude"]
UPLOAD_OPTIONAL = ["emsal", "gabari", "tapu_durumu"]
FORBIDDEN = ["seller", "satici", "satıcı", "telefon", "phone", "isim", "name", "ad_soyad"]


def _num(s, thousands=False):
    """'1.250.000 TL', '2,5', '9.50 m' -> float.  Text such as 'Belirtilmemiş' -> NaN."""
    if pd.isna(s):
        return np.nan
    if isinstance(s, (int, float)):
        return float(s)
    t = re.sub(r"[^\d,.\-]", "", str(s))
    if not t or not re.search(r"\d", t):
        return np.nan
    if "," in t and "." in t:                    # 1.250.000,50
        t = t.replace(".", "").replace(",", ".")
    elif "," in t:                               # 2,5
        t = t.replace(",", ".")
    elif t.count(".") > 1 or (thousands and re.fullmatch(r"\d{1,3}(\.\d{3})+", t)):   # 1.250.000
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return np.nan


def _cat(s):
    s = "" if pd.isna(s) else str(s).strip()
    return s if s else "Belirtilmemiş"


def validate_listings(df, required=RAW_COLUMNS, existing_ids=None):
    """Return (clean_df, errors).  clean_df is None when a blocking error is found."""
    errors = []
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    bad = [c for c in df.columns if any(f in c for f in FORBIDDEN)]
    if bad:
        errors.append(f"Personal-data columns are not allowed (seller names / phone numbers): {bad}")
    missing = [c for c in required if c not in df.columns]
    if missing:
        errors.append(f"Missing required column(s): {missing}. Expected columns: {required}")
    if errors:
        return None, errors
    if df.empty:
        return None, ["The file has no rows."]

    for c in ["area_m2", "fiyat_tl", "emsal", "gabari", "latitude", "longitude"]:
        if c not in df.columns:
            df[c] = np.nan
        raw = df[c]
        df[c] = raw.map(lambda v, c=c: _num(v, thousands=c in ("area_m2", "fiyat_tl")))
        if c in ("area_m2", "fiyat_tl", "latitude", "longitude"):
            rows = df.index[df[c].isna()].tolist()
            if rows:
                errors.append(f"Column '{c}': missing or non-numeric value in row(s) {_rows(rows)}")
    for c in ["imar_durumu", "tapu_durumu", "kimden"]:
        df[c] = df[c].map(_cat) if c in df.columns else "Belirtilmemiş"

    w, s, e, n = BBOX
    swapped = df["latitude"].between(w, e) & df["longitude"].between(s, n)
    if swapped.any():
        errors.append(f"Latitude and longitude look swapped in row(s) {_rows(df.index[swapped].tolist())}")
    outside = ~(df["longitude"].between(w, e) & df["latitude"].between(s, n)) & ~swapped \
        & df["latitude"].notna() & df["longitude"].notna()
    if outside.any():
        errors.append(f"Coordinates outside the study area (lon {w}..{e}, lat {s}..{n}) "
                      f"in row(s) {_rows(df.index[outside].tolist())}. Use WGS84 decimal degrees.")
    for c in ("area_m2", "fiyat_tl"):
        neg = df[c] <= 0
        if neg.any():
            errors.append(f"Column '{c}' must be > 0 - row(s) {_rows(df.index[neg].tolist())}")

    txt = df["ilan_tarihi"].astype(str).str.strip()
    dates = pd.to_datetime(txt, errors="coerce", format="%Y-%m-%d")
    for fmt in ("%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y"):
        dates = dates.fillna(pd.to_datetime(txt, errors="coerce", format=fmt))
    if dates.isna().any():
        errors.append("Column 'ilan_tarihi': unreadable date in row(s) "
                      f"{_rows(df.index[dates.isna()].tolist())} (use YYYY-MM-DD)")
    df["ilan_tarihi"] = dates.dt.strftime("%Y-%m-%d")

    if "ilan_no" in df.columns:
        df["ilan_no"] = df["ilan_no"].astype(str).str.strip()
        dup = df["ilan_no"].duplicated()
        if dup.any():
            errors.append(f"Duplicate ilan_no in row(s) {_rows(df.index[dup].tolist())}")
        if existing_ids is not None:
            old = df["ilan_no"].isin(set(existing_ids))
            if old.any():
                errors.append(f"ilan_no already in the dataset - row(s) {_rows(df.index[old].tolist())}")
    if errors:
        return None, errors

    df["unit_tl_m2"] = df["fiyat_tl"] / df["area_m2"]
    return df, []


def _rows(idx, limit=12):
    """Spreadsheet-style row numbers (header = row 1)."""
    rows = [int(i) + 2 for i in idx]
    txt = ", ".join(map(str, rows[:limit]))
    return txt + (f" ... (+{len(rows) - limit} more)" if len(rows) > limit else "")
