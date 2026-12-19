/**** CME434 Final Project - Step 1: study area + recent Sentinel-2 RGB image (with image date)
 Paste into https://code.earthengine.google.com  and press Run.
 1) Set IL / ILCE below (GAUL spelling - the script prints the district names it knows).
 2) If your district is not found, draw a polygon with the geometry tool, name it `geometry`
    and set USE_DRAWN = true.                                                              ****/
var IL = 'Istanbul', ILCE = 'Silivri';
var START = '2026-08-01', END = '2026-11-30';       // recent, low-cloud period
var USE_DRAWN = false;

var gaul = ee.FeatureCollection('FAO/GAUL/2015/level2').filter(ee.Filter.eq('ADM0_NAME', 'Turkey'));
print('Districts of ' + IL + ':', gaul.filter(ee.Filter.eq('ADM1_NAME', IL)).aggregate_array('ADM2_NAME').sort());
var aoi = USE_DRAWN ? geometry
        : gaul.filter(ee.Filter.and(ee.Filter.eq('ADM1_NAME', IL), ee.Filter.eq('ADM2_NAME', ILCE))).geometry();

var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(aoi).filterDate(START, END)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 10))
  .sort('CLOUDY_PIXEL_PERCENTAGE');
var first = ee.Image(s2.first());
var date = ee.Date(first.get('system:time_start')).format('YYYY-MM-dd');
// mosaic of all tiles acquired on that same day, so the whole district has ONE image date
var day = ee.Date(first.get('system:time_start'));
var rgb = s2.filterDate(day.advance(-1, 'day'), day.advance(1, 'day')).mosaic().clip(aoi);

Map.centerObject(aoi, 11);
Map.addLayer(rgb, {bands: ['B4', 'B3', 'B2'], min: 0, max: 3000, gamma: 1.2}, 'Sentinel-2 RGB');
Map.addLayer(ee.Image().paint(aoi, 0, 2), {palette: 'red'}, 'Study area');
date.evaluate(function (d) {
  Map.add(ui.Label('Sentinel-2 L2A true colour (B4-B3-B2) - image date: ' + d + ' - ' + ILCE + ', ' + IL,
                   {position: 'top-center', fontWeight: 'bold'}));
});
print('Image date:', date, 'Bounding box (west, south, east, north) -> config.json:', aoi.bounds().coordinates());
print('Area km2:', aoi.area(100).divide(1e6));

Export.image.toDrive({image: rgb.select(['B4', 'B3', 'B2']).visualize({min: 0, max: 3000, gamma: 1.2}),
  description: 'S2_RGB_study_area', folder: 'CME434', region: aoi, scale: 10, maxPixels: 1e10});
