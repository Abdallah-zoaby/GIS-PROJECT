# دليل الفريق — إيه المطلوب منكم بالظبط

آخر ميعاد: **20 ديسمبر 2026**. الكود كله جاهز؛ اللي ناقص حاجات لازم تتعمل بإيديكم.

## 1) جمع الإعلانات (أهم وأطول خطوة) — يدوي فقط
- لازم **300 إعلان «Satılık Arsa» على الأقل** في نفس المنطقة، وكلهم في فترة قصيرة (اكتبوا تاريخ البداية والنهاية).
- **ممنوع أي سكرابينج أو بوت** — الدكتور كاتبها صريحة. افتحوا كل إعلان وانقلوا بياناته بإيدكم.
- **ممنوع** تسجيل اسم البايع أو رقم تليفونه.
- انسخوا `data/private/listings_template.csv` باسم `listings.csv` واملوا صف لكل إعلان:

| العمود | المعنى | مثال |
|---|---|---|
| ilan_no | İlan No | 1234567890 |
| ilan_tarihi | İlan Tarihi | 2026-12-10 |
| url | رابط الإعلان | https://... |
| imar_durumu | İmar Durumu | Konut / Ticari / Tarla ... |
| area_m2 | m² | 750 |
| fiyat_tl | Fiyat (TL) | 4500000 |
| emsal | Kaks (Emsal) — سيبوه فاضي لو مش مكتوب | 0.30 |
| gabari | Gabari بالمتر — فاضي لو مش مكتوب أو Serbest | 9.5 |
| tapu_durumu | Tapu Durumu | Müstakil Parsel |
| kimden | Kimden | Sahibinden / Emlak Ofisinden |
| latitude, longitude | إحداثيات مركز الأرض من خريطة الإعلان (WGS84 عشري) | 41.0733, 28.2464 |
| collected_by, collected_on | مين جمع وإمتى | Ali, 2026-12-18 |

- قسّموا الشغل: 4 أفراد × 75 إعلان. كل واحد ياخد محلّات (mahalle) مختلفة عشان ما يتكررش إعلان.
- الإحداثيات: من خريطة الإعلان نفسها، كليك يمين على مكان الأرض في خريطة وانسخوا الإحداثيات.

## 2) Google Earth Engine (حساب واحد من الفريق)
1. `gee/01_study_area_rgb.js` → غيّروا IL / ILCE → Run → خدوا screenshot للصورة بالتاريخ، وانسخوا الـ bbox لـ `config.json`.
2. `gee/02_export_feature_stack.js` → Run → Tasks → Run → نزّلوا `feature_stack.tif` من Drive وحطوه في `data/layers/`.

## 3) config.json
اكتبوا: أسماء وأرقام الطلبة، اسم المنطقة، bbox، مركز المدينة (lat, lon)، UTM zone (32635 لغرب تركيا لحد 30° شرق، 32636 من 30° لـ 36°، 32637 بعد كده)، وفترة الجمع.

## 4) تشغيل الخطوات
```
pip install -r requirements.txt
python scripts/01_make_value_points.py
python scripts/02_download_osm.py
python scripts/03_build_dataset.py
python scripts/04_spatial_autocorrelation.py
python scripts/05_train_models.py
python scripts/06_value_map.py 30
python app/app.py        →  http://localhost:7860
```

## 5) النشر
- GitHub عام: كل عضو يعمل commits باسمه (مطلوب commit history يبيّن مساهمة كل واحد). فولدر `data/private` مش بيترفع تلقائياً.
- Zenodo: اربطوه بالـ repo، اعملوا Release، خدوا الـ DOI وحطوا الـ badge في README. كل الأعضاء authors + اسم المشرف.
- الاستضافة: Hugging Face Spaces (Docker) أو Render بالـ Dockerfile الموجود.

## 6) التقرير
استخدموا `docs/REPORT_OUTLINE.md` — وروابط الإعلانات وأرقامها في ملحق خاص بالتقرير بس، مش على GitHub.
