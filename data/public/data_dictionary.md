# Data dictionary - regression_dataset.csv

Study area: Silivri, İstanbul  |  Listings collected: 2026-12-17 to 2026-12-17

Fill in the exact image/download dates of every layer in the last column before submitting.

| Column | Unit | Description | Source / resolution | Date of data |
|---|---|---|---|---|
| ilan_no | - | Listing number (private, not published) | listing website | 2026-12-17 |
| ilan_tarihi | date | Listing date | listing website | 2026-07-25 to 2026-12-16 |
| latitude | deg (WGS84) | Parcel centroid latitude | located on the listing map | 2026-12-17 |
| longitude | deg (WGS84) | Parcel centroid longitude | located on the listing map | 2026-12-17 |
| x | m | Easting, EPSG:32635 | projected from lat/lon | 2026-12-17 |
| y | m | Northing, EPSG:32635 | projected from lat/lon | 2026-12-17 |
| unit_tl_m2 | TL/m² | LABEL: unit price = fiyat_tl / area_m2 | computed | 2026-12-17 |
| fiyat_tl | TL | Asking price | listing website | 2026-12-17 |
| area_m2 | m² | Parcel area | listing website | 2026-12-17 |
| emsal | ratio | Floor area ratio (Kaks / Emsal) | listing website | 2026-12-17 |
| gabari | m | Maximum building height (blank if not stated / Serbest) | listing website | 2026-12-17 |
| imar_durumu | category | Zoning status | listing website | 2026-12-17 |
| tapu_durumu | category | Title deed status | listing website | 2026-12-17 |
| ndvi | index | Mean NDVI within 100 m | Sentinel-2 SR (GEE), 10 m | 2026-07-20 / 2026-09-05 (Sentinel-2 L2A) |
| ndbi | index | Mean NDBI within 100 m | Sentinel-2 SR (GEE), 20 m | 2026-07-20 / 2026-09-05 (Sentinel-2 L2A) |
| mndwi | index | Mean MNDWI within 100 m | Sentinel-2 SR (GEE), 20 m | 2026-07-20 / 2026-09-05 (Sentinel-2 L2A) |
| viirs | nW/cm²/sr | Mean night-light radiance within 100 m | VIIRS DNB monthly (GEE), ~500 m | NASA GIBS VIIRS Black Marble |
| elevation | m | Mean elevation within 100 m | SRTM (GEE), 30 m | Copernicus DEM GLO-30 |
| slope | deg | Mean slope within 100 m | SRTM (GEE), 30 m | Copernicus DEM GLO-30 |
| landcover | class code | Land-cover class at the point | ESA WorldCover v200 2021 (GEE), 10 m | 2021 (ESA WorldCover v200) |
| builtup_share | 0-1 | Share of built-up land within 250 m | ESA WorldCover v200 2021 (GEE) | 2021 (ESA WorldCover v200) |
| builtup_change | probability diff. | Change of built-up probability (recent - 2018) | Dynamic World V1 (GEE), 10 m | 2018-08-31/10-25 to 2026-07-20/09-05 (S2 NDBI diff) |
| dist_center_m | m | Distance to the city centre | config.json centre point | 2026-12-17 |
| dist_main_road_m | m | Distance to nearest main road | OpenStreetMap | 2026-12-17 (OSM Overpass) |
| dist_transit_m | m | Distance to nearest public-transport stop/station | OpenStreetMap | 2026-12-17 (OSM Overpass) |
| dist_school_m | m | Distance to nearest school | OpenStreetMap | 2026-12-17 (OSM Overpass) |
| dist_hospital_m | m | Distance to nearest hospital/clinic | OpenStreetMap | 2026-12-17 (OSM Overpass) |
| dist_park_m | m | Distance to nearest park | OpenStreetMap | 2026-12-17 (OSM Overpass) |
| dist_water_m | m | Distance to coast / river / lake | OpenStreetMap | 2026-12-17 (OSM Overpass) |
