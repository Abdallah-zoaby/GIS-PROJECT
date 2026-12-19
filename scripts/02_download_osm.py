"""Step 2 - download the accessibility layers ONCE from OpenStreetMap (Overpass API) and store
them locally in data/layers/osm/*.gpkg.  The web application never calls OSM again."""
import datetime
import json
import time

import _path  # noqa: F401
import geopandas as gpd
import requests
from shapely.geometry import LineString, Point

from pv.config import BBOX, OSM

W, S, E, N = BBOX
PAD = 0.05   # also fetch facilities a few km outside the study area (edge effect)
BB = f"{S - PAD},{W - PAD},{N + PAD},{E + PAD}"
QUERIES = {
    "main_roads": f'way["highway"~"^(motorway|trunk|primary|secondary)(_link)?$"]({BB});',
    "transit": f'node["highway"="bus_stop"]({BB});nwr["amenity"="bus_station"]({BB});'
               f'nwr["railway"~"^(station|halt|tram_stop|subway_entrance)$"]({BB});'
               f'nwr["public_transport"="station"]({BB});nwr["amenity"="ferry_terminal"]({BB});',
    "schools": f'nwr["amenity"~"^(school|university|college|kindergarten)$"]({BB});',
    "hospitals": f'nwr["amenity"~"^(hospital|clinic)$"]({BB});',
    "parks": f'nwr["leisure"~"^(park|garden|playground)$"]({BB});',
    "water": f'way["natural"="coastline"]({BB});way["waterway"~"^(river|canal)$"]({BB});'
             f'way["natural"="water"]({BB});',
}
HEADERS = {"User-Agent": "CME434-parcel-valuation/1.0 (university course project)", "Accept": "*/*"}
URLS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]


def parse(elements):
    geoms, names = [], []
    for el in elements:
        g = None
        if el["type"] == "node":
            g = Point(el["lon"], el["lat"])
        elif "geometry" in el and len(el["geometry"]) >= 2:
            g = LineString([(p["lon"], p["lat"]) for p in el["geometry"]])
        elif "center" in el:
            g = Point(el["center"]["lon"], el["center"]["lat"])
        elif "bounds" in el:
            b = el["bounds"]
            g = Point((b["minlon"] + b["maxlon"]) / 2, (b["minlat"] + b["maxlat"]) / 2)
        if g is not None:
            geoms.append(g)
            names.append(el.get("tags", {}).get("name", ""))
    return gpd.GeoDataFrame({"name": names}, geometry=geoms, crs=4326)


def fetch(body):
    q = f"[out:json][timeout:180];({body});out geom;"
    last = None
    for attempt in range(4):
        for url in URLS:
            try:
                r = requests.post(url, data={"data": q}, timeout=240, headers=HEADERS)
                r.raise_for_status()
                return r.json()["elements"]
            except Exception as exc:           # try the mirror, then wait and retry
                last = exc
        time.sleep(20 * (attempt + 1))
    raise SystemExit(f"Overpass request failed: {last}")


if __name__ == "__main__":
    log = {"downloaded_on": datetime.date.today().isoformat(), "source": "OpenStreetMap (Overpass API)",
           "bbox": BBOX, "layers": {}}
    for name, body in QUERIES.items():
        gdf = parse(fetch(body))
        gdf.to_file(OSM / f"{name}.gpkg", driver="GPKG")
        time.sleep(5)
        log["layers"][name] = len(gdf)
        print(f"{name:12s} {len(gdf):6d} features")
    (OSM / "download_log.json").write_text(json.dumps(log, indent=2))
    print("Saved to", OSM, "- write the download date in the data dictionary.")
