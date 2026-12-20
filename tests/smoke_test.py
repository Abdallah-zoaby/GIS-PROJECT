"""End-to-end smoke test of the web API (run after the pipeline):  python tests/smoke_test.py"""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.app import S, app  # noqa: E402

c = app.test_client()
for url in ("/", "/data", "/about", "/api/meta", "/api/listings?vclass=underpriced&budget=5000000",
            "/overlay/value.png", "/overlay/index.png", "/api/download/valuation.csv", "/api/template.csv"):
    r = c.get(url)
    assert r.status_code == 200, (url, r.status_code)
about = c.get("/about").get_data(as_text=True)
assert "dist_water_m" in about and "Source / resolution" in about      # data dictionary is shown
assert "Project team" in about and "Student number" in about
row = S["data"].iloc[0]
lat, lon = float(row.latitude), float(row.longitude)
r = c.post("/api/predict", json={"lat": lat, "lon": lon, "area_m2": 500, "asking_price": 3_000_000}).get_json()
print("predict:", r["pred_tl_m2"], r["value_class"], r["diff_pct"])
r = c.post("/api/scenario", json={"lat": lat, "lon": lon, "new_emsal": 2.0,
                                  "new_poi": {"kind": "transit", "lat": lat + 0.002, "lon": lon}}).get_json()
print("scenario:", r)
assert r["notes"] and r["notes"][0]["code"] == "emsal_no_effect", r["notes"]      # emsal is almost never stated
csv = c.get("/api/listings.csv?imar=Tarla&budget=3000000")
lines = csv.get_data(as_text=True).strip().splitlines()
assert csv.status_code == 200 and lines[0].lstrip("\ufeff").startswith("pid,") and len(lines) > 1
assert len(lines) - 1 == c.get("/api/listings?imar=Tarla&budget=3000000").get_json()["count"]
assert c.post("/api/predict", json={"lat": 0, "lon": 0}).status_code == 400
sea = c.post("/api/predict", json={"lat": 41.04, "lon": 28.30})            # Sea of Marmara
print("sea:", sea.status_code, sea.get_json())
assert sea.status_code == 400 and "water" in sea.get_json()["error"]
wet = "ilan_tarihi,imar_durumu,area_m2,fiyat_tl,latitude,longitude\n2026-12-01,Tarla,900,1800000,41.04,28.30\n"
r = c.post("/api/upload", data={"file": (io.BytesIO(wet.encode()), "wet.csv")})
assert r.status_code == 400 and "water" in r.get_json()["errors"][0], r.get_json()
bad = "ilan_tarihi,imar_durumu,area_m2,fiyat_tl,latitude,longitude\n2026-12-01,Konut,abc,100,10,10\n"
r = c.post("/api/upload", data={"file": (io.BytesIO(bad.encode()), "bad.csv")})
print("bad upload:", r.status_code, r.get_json()["errors"])
assert r.status_code == 400
good = "ilan_tarihi,imar_durumu,area_m2,fiyat_tl,latitude,longitude,emsal\n" + "".join(
    f"2026-12-10,Konut,{400 + i * 10},{2_000_000 + i * 50_000},{lat + i * 0.001:.6f},{lon + i * 0.001:.6f},1.0\n"
    for i in range(5))
r = c.post("/api/upload", data={"file": (io.BytesIO(good.encode()), "new.csv")})
assert r.status_code == 200, r.get_json()
r = c.post("/api/upload?retrain=1", data={"file": (io.BytesIO(good.encode()), "new.csv")}).get_json()
print("retrain:", r["before"], "->", r["after"])
assert r["after"]["version"] == r["before"]["version"] + 1 and r["after"]["n"] == r["before"]["n"] + 5
print("ALL OK")
