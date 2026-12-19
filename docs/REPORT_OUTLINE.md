# Report outline (fill with your own results and figures)

**Cover page:** project title · names + student numbers of all members · "Supervisor: Dr. Öğr. Üyesi Sohaib K. M. Abujayyab" · CME434, Karabük University · date

1. **Introduction** – goal, who the users are (buyers, appraisers, municipalities, planners)
2. **Study area and listing collection** – why this ilçe; Sentinel-2 RGB with image date (`gee/01`); number of listings, collection dates, websites; manual collection statement; rules followed (no names/phones)
3. **Parcel coordinates and ad details** – fields recorded; unit_tl_m2 = fiyat / m²; how centroids were located; descriptive statistics (histogram of TL/m², by imar durumu); map of `value_points`
4. **Feature preparation** – table of the 21 features with source, date, resolution (from `data_dictionary.md`); literature justification for each group
5. **Spatial regression dataset** – files produced; missing values; Global Moran's I + LISA map (`outputs/moran_lisa.png`, `moran.json`) and interpretation
6. **Model development and evaluation** – RF / XGBoost / LightGBM, tuning ranges, spatial block CV; comparison table (`model_comparison.md`); best model; SHAP plots and discussion
7. **Land value mapping** – grid resolution, heat map (`value_map.png`), price index
8. **Decision support system** – architecture (standalone backend), screenshots of every function, upload/validation/retrain example with before/after accuracy
9. **Findings, limitations** – asking vs sale prices, sample size, coordinate accuracy, guidance-only note
10. **Links** – GitHub repository · Zenodo DOI · hosted system URL
11. **References**
**Private appendix:** table of İlan No + URL + date for every listing (NOT on GitHub)
