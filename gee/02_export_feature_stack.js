/**** CME434 Final Project - Step 2: export the remote-sensing feature stack (ONE GeoTIFF, 9 bands)
 Result: Google Drive / CME434 / feature_stack.tif  ->  copy to  data/layers/feature_stack.tif
 Band order MUST stay the same as "raster_bands" in config.json:
 ndvi, ndbi, mndwi, viirs, elevation, slope, landcover, builtup_share, builtup_change
 Write the dates printed in the Console into data_dictionary.md.                           ****/
var IL = 'Istanbul', ILCE = 'Silivri';
var START = '2026-05-01', END = '2026-10-31';       // Sentinel-2 composite period
var USE_DRAWN = false;                               // true -> use a drawn polygon called `geometry`

var gaul = ee.FeatureCollection('FAO/GAUL/2015/level2').filter(ee.Filter.eq('ADM0_NAME', 'Turkey'));
var aoi = USE_DRAWN ? geometry
        : gaul.filter(ee.Filter.and(ee.Filter.eq('ADM1_NAME', IL), ee.Filter.eq('ADM2_NAME', ILCE))).geometry();
var region = aoi.bounds().buffer(1500).bounds();     // rectangle + margin, so every listing is covered

// ---- Sentinel-2 (cloud-masked median) -> NDVI, NDBI, MNDWI
function maskS2(img) {
  var scl = img.select('SCL');
  var ok = scl.neq(3).and(scl.neq(8)).and(scl.neq(9)).and(scl.neq(10)).and(scl.neq(11));
  return img.updateMask(ok).divide(10000).copyProperties(img, ['system:time_start']);
}
var s2c = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(region).filterDate(START, END)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 30));
var s2 = s2c.map(maskS2).median();
var ndvi = s2.normalizedDifference(['B8', 'B4']).rename('ndvi');
var ndbi = s2.normalizedDifference(['B11', 'B8']).rename('ndbi');
var mndwi = s2.normalizedDifference(['B3', 'B11']).rename('mndwi');

// ---- VIIRS night lights (mean of the last 12 monthly composites)
var viirsC = ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG').filterBounds(region)
  .sort('system:time_start', false).limit(12);
var viirs = viirsC.select('avg_rad').mean().rename('viirs');

// ---- Terrain (SRTM 30 m)
var dem = ee.Image('USGS/SRTMGL1_003');
var elevation = dem.rename('elevation');
var slope = ee.Terrain.slope(dem).rename('slope');

// ---- Land cover (ESA WorldCover 10 m, 2021) and built-up share within 250 m
var wc = ee.ImageCollection('ESA/WorldCover/v200').first().select('Map');
var landcover = wc.rename('landcover');
var builtup_share = wc.eq(50).reduceNeighborhood({reducer: ee.Reducer.mean(),
  kernel: ee.Kernel.circle(250, 'meters')}).rename('builtup_share');

// ---- Built-up change: Dynamic World 'built' probability, recent period minus 2018
var dw = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1').filterBounds(region).select('built');
var builtNow = dw.filterDate(START, END).mean();
var builtOld = dw.filterDate('2018-05-01', '2018-10-31').mean();
var builtup_change = builtNow.subtract(builtOld).rename('builtup_change');

var stack = ee.Image.cat([ndvi, ndbi, mndwi, viirs, elevation, slope, landcover, builtup_share, builtup_change])
  .toFloat().clip(region);

print('Bands:', stack.bandNames());
print('Sentinel-2 images used:', s2c.size(), 'period', START, END);
print('VIIRS months:', viirsC.aggregate_array('system:index'));
Map.centerObject(aoi, 11);
Map.addLayer(stack.select('ndvi'), {min: 0, max: 0.8, palette: ['white', 'green']}, 'NDVI');
Map.addLayer(stack.select('viirs'), {min: 0, max: 40, palette: ['black', 'yellow', 'white']}, 'VIIRS', false);
Map.addLayer(stack.select('builtup_share'), {min: 0, max: 1, palette: ['white', 'red']}, 'Built-up share', false);
Map.addLayer(ee.Image().paint(aoi, 0, 2), {palette: 'blue'}, 'Study area');

Export.image.toDrive({image: stack, description: 'feature_stack', folder: 'CME434', fileNamePrefix: 'feature_stack',
  region: region, scale: 30, crs: 'EPSG:4326', maxPixels: 1e10});
