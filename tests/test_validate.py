"""Unit tests for the listing validation used by the pipeline and by the web upload.

    python tests/test_validate.py        (or: pytest tests/test_validate.py)
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pv.config import BBOX  # noqa: E402
from pv.validate import RAW_COLUMNS, UPLOAD_REQUIRED, validate_listings  # noqa: E402

W, S, E, N = BBOX
LAT, LON = (S + N) / 2, (W + E) / 2


def row(**over):
    base = {"ilan_no": "1001", "ilan_tarihi": "2026-12-01", "url": "https://example.com/1001",
            "imar_durumu": "Konut İmarlı", "area_m2": 500, "fiyat_tl": 2_500_000, "emsal": 0.3, "gabari": 6.5,
            "tapu_durumu": "Müstakil Tapulu", "kimden": "Emlak Ofisinden", "latitude": LAT, "longitude": LON}
    base.update(over)
    return base


def check(rows, required=RAW_COLUMNS, **kw):
    return validate_listings(pd.DataFrame(rows), required=required, **kw)


def test_valid_row_gets_unit_price():
    df, errors = check([row()])
    assert errors == [] and df.loc[0, "unit_tl_m2"] == 5000


def test_missing_required_column_is_reported():
    r = row()
    del r["fiyat_tl"]
    df, errors = check([r])
    assert df is None and "fiyat_tl" in errors[0]


def test_non_numeric_value_names_the_spreadsheet_row():
    df, errors = check([row(), row(ilan_no="1002", area_m2="abc")])
    assert df is None and "area_m2" in errors[0] and "row(s) 3" in errors[0]


def test_coordinates_outside_study_area_are_rejected():
    df, errors = check([row(latitude=39.92, longitude=32.85)])          # Ankara
    assert df is None and "outside the study area" in errors[0]


def test_swapped_latitude_longitude_is_detected():
    df, errors = check([row(latitude=LON, longitude=LAT)])
    assert df is None and "swapped" in errors[0]


def test_zero_or_negative_price_and_area_are_rejected():
    df, errors = check([row(fiyat_tl=0), row(ilan_no="1002", area_m2=-5)])
    assert df is None and len(errors) == 2


def test_duplicate_listing_numbers_are_rejected():
    df, errors = check([row(), row()])
    assert df is None and "Duplicate ilan_no" in errors[0]


def test_listing_already_in_dataset_is_rejected():
    df, errors = check([row()], existing_ids=["1001"])
    assert df is None and "already in the dataset" in errors[0]


def test_personal_data_columns_are_refused():
    df, errors = check([row(telefon="0500 000 00 00")])
    assert df is None and "Personal-data" in errors[0]


def test_turkish_number_formats_are_parsed():
    df, errors = check([row(fiyat_tl="2.500.000 TL", area_m2="1.250", emsal="0,30", gabari="9.50 m")])
    assert errors == []
    assert df.loc[0, "fiyat_tl"] == 2_500_000 and df.loc[0, "area_m2"] == 1250
    assert df.loc[0, "emsal"] == 0.30 and df.loc[0, "gabari"] == 9.5


def test_coordinates_are_never_read_as_thousands():
    df, errors = check([row(latitude=f"{LAT:.3f}", longitude=f"{LON:.3f}")])
    assert errors == [] and abs(df.loc[0, "latitude"] - LAT) < 0.001


def test_turkish_date_formats_are_normalised():
    df, errors = check([row(ilan_tarihi="15.11.2026"), row(ilan_no="1002", ilan_tarihi="2026-11-16")])
    assert errors == [] and df["ilan_tarihi"].tolist() == ["2026-11-15", "2026-11-16"]


def test_unreadable_date_is_reported():
    df, errors = check([row(ilan_tarihi="last week")])
    assert df is None and "ilan_tarihi" in errors[0]


def test_blank_optional_fields_are_kept_as_missing():
    df, errors = check([row(emsal="", gabari="Serbest", tapu_durumu="")])
    assert errors == [] and pd.isna(df.loc[0, "emsal"]) and pd.isna(df.loc[0, "gabari"])
    assert df.loc[0, "tapu_durumu"] == "Belirtilmemiş"


def test_web_upload_needs_only_the_public_columns():
    r = {k: v for k, v in row().items() if k in UPLOAD_REQUIRED}
    df, errors = check([r], required=UPLOAD_REQUIRED)
    assert errors == [] and df.loc[0, "unit_tl_m2"] == 5000 and pd.isna(df.loc[0, "emsal"])


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    for name, fn in tests:
        fn()
        print("ok  ", name)
    print(f"{len(tests)} tests passed")
