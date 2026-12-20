/* Land Parcel Valuation - map client. All calls go to this application's own backend. */
const $ = id => document.getElementById(id);
const fmt = n => n == null ? '–' : Math.round(n).toLocaleString('en-US');
const COLORS = {underpriced: '#1a8f4c', fair: '#2f6fb7', overpriced: '#c8402f'};
let META, map, pin, poiPin, poi = null, picking = false, listingLayer, overlays = {}, activeOverlay = 'value';

async function api(url, body) {
  const r = await fetch(url, body ? {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)} : undefined);
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || 'Request failed');
  return j;
}

async function init() {
  META = await api('/api/meta');
  map = L.map('map', {preferCanvas: true}).setView(META.center, 11);
  const b = META.map.bounds;
  map.fitBounds(b);
  L.rectangle(b, {color: '#16242f', weight: 1.5, fill: false, dashArray: '5 4', interactive: false}).addTo(map);
  // Optional online basemap: the system works without it (grey background + local layers).
  const base = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 19, attribution: '&copy; OpenStreetMap contributors'}).addTo(map);
  overlays.value = L.imageOverlay('/overlay/value.png?v=' + META.v, b, {opacity: 1});
  overlays.index = L.imageOverlay('/overlay/index.png?v=' + META.v, b, {opacity: 1});
  overlays.value.addTo(map);
  listingLayer = L.layerGroup().addTo(map);
  L.control.layers({'Predicted value (TL/m²)': overlays.value, 'Land price index (median = 100)': overlays.index},
                   {'Listings': listingLayer, 'Online basemap (optional)': base}, {collapsed: false}).addTo(map);
  L.control.scale({imperial: false}).addTo(map);
  map.on('baselayerchange', e => { activeOverlay = e.layer === overlays.index ? 'index' : 'value'; legend(); });
  map.on('click', onMapClick);

  for (const [id, list, first] of [['imar', META.imar], ['tapu', META.tapu], ['s-imar', META.imar, 1], ['sc-imar', META.imar, 1]])
    for (const v of list) $(id).add(new Option(v, v));
  const t = META.typical;
  $('area').value = Math.round(t.area_m2); $('imar').value = t.imar_durumu; $('tapu').value = t.tapu_durumu;
  if (t.emsal != null) $('emsal').value = t.emsal;
  if (t.gabari != null) $('gabari').value = t.gabari;
  legend();
  loadListings();
}

function legend() {
  const lg = META.map.legends[activeOverlay], s = lg.stops;
  const grad = s.map((x, i) => `${x.c} ${Math.round(i / (s.length - 1) * 100)}%`).join(',');
  $('legend').innerHTML = `<b>${activeOverlay === 'value' ? 'Predicted land value' : 'Land price index'}</b> <span style="color:#5b6b78">${lg.unit}</span>
    <div class="bar" style="background:linear-gradient(90deg,${grad})"></div>
    <div class="ticks">${s.filter((_, i) => i % 2 === 0 || i === s.length - 1).map(x => `<span>${fmt(x.v)}</span>`).join('')}</div>
    <div class="dots"><span><i style="background:${COLORS.underpriced}"></i>Underpriced</span><span><i style="background:${COLORS.fair}"></i>Fair</span><span><i style="background:${COLORS.overpriced}"></i>Overpriced</span></div>
    <div style="color:#5b6b78;margin-top:5px">Grid ${META.map.resolution_m} m · ${META.n} listings · model v${META.v}</div>`;
}

async function loadListings(params = '') {
  const d = await api('/api/listings' + params);
  listingLayer.clearLayers();
  for (const l of d.listings) {
    L.circleMarker([l.latitude, l.longitude], {radius: 5.5, color: '#fff', weight: 1, fillColor: COLORS[l.value_class], fillOpacity: .95})
      .bindTooltip(`${l.pid} · ${fmt(l.unit_tl_m2)} TL/m² · ${l.value_class}`)
      .on('click', e => { L.DomEvent.stopPropagation(e); selectListing(l); }).addTo(listingLayer);
  }
  return d;
}

function setPoint(lat, lon) {
  $('lat').value = (+lat).toFixed(6); $('lon').value = (+lon).toFixed(6);
  if (!pin) pin = L.marker([lat, lon]).addTo(map); else pin.setLatLng([lat, lon]);
}

function onMapClick(e) {
  if (picking) {
    poi = {lat: e.latlng.lat, lon: e.latlng.lng}; picking = false; $('btn-pick').classList.remove('armed'); $('btn-pick').textContent = 'Pick on map';
    if (!poiPin) poiPin = L.circleMarker(e.latlng, {radius: 9, color: '#7a1fa2', weight: 3, fillOpacity: .2}).addTo(map); else poiPin.setLatLng(e.latlng);
    $('sc-poi').textContent = `New facility at ${poi.lat.toFixed(5)}, ${poi.lon.toFixed(5)}`;
    return;
  }
  setPoint(e.latlng.lat, e.latlng.lng); $('asking').value = ''; runPredict();
}

function selectListing(l) {
  showTab('value'); setPoint(l.latitude, l.longitude);
  $('area').value = l.area_m2; $('imar').value = l.imar_durumu; $('tapu').value = l.tapu_durumu;
  $('emsal').value = l.emsal ?? ''; $('gabari').value = l.gabari ?? ''; $('asking').value = l.fiyat_tl;
  runPredict(l);
}

function form() {
  return {lat: $('lat').value, lon: $('lon').value, area_m2: $('area').value, imar_durumu: $('imar').value,
          emsal: $('emsal').value, gabari: $('gabari').value, tapu_durumu: $('tapu').value, asking_price: $('asking').value};
}

async function runPredict(listing) {
  const box = $('result'); box.hidden = false;
  if (!$('lat').value || !$('lon').value) { box.innerHTML = '<span class="err">Click a location on the map first.</span>'; return; }
  box.textContent = 'Calculating…';
  try {
    const r = await api('/api/predict', form());
    const f = r.features;
    let cls = '';
    if (r.value_class) cls = `<p><span class="badge ${r.value_class}">${r.value_class}</span>
      asking ${fmt(r.asking_tl_m2)} TL/m² is <b>${r.diff_pct > 0 ? '+' : ''}${r.diff_pct}%</b> vs. the predicted value (fair band ±${META.fair_band * 100}%)</p>`;
    box.innerHTML = `${listing ? `<div class="hint" style="margin:0 0 4px">Listing ${listing.pid} · ${listing.ilan_tarihi}</div>` : ''}
      <div class="big">${fmt(r.pred_tl_m2)} <small>TL/m² predicted</small></div>${cls}
      <dl class="kv"><dt>Price index (median = 100)</dt><dd>${r.index}</dd>
      <dt>Estimated total for ${fmt(r.ad.area_m2)} m²</dt><dd>${fmt(r.total_value_tl)} TL</dd>
      <dt>İmar / emsal / gabari</dt><dd>${r.ad.imar_durumu} / ${r.ad.emsal ?? '–'} / ${r.ad.gabari ?? '–'}</dd>
      <dt>Distance to centre</dt><dd>${fmt(f.dist_center_m)} m</dd><dt>Main road</dt><dd>${fmt(f.dist_main_road_m)} m</dd>
      <dt>Public transport</dt><dd>${fmt(f.dist_transit_m)} m</dd><dt>School / hospital</dt><dd>${fmt(f.dist_school_m)} / ${fmt(f.dist_hospital_m)} m</dd>
      <dt>Park / water</dt><dd>${fmt(f.dist_park_m)} / ${fmt(f.dist_water_m)} m</dd>
      <dt>NDVI / built-up share</dt><dd>${(+f.ndvi).toFixed(2)} / ${(f.builtup_share * 100).toFixed(0)}%</dd>
      <dt>Elevation / slope</dt><dd>${fmt(f.elevation)} m / ${(+f.slope).toFixed(1)}°</dd></dl>
      <p class="hint" style="margin-bottom:0">Model v${r.model.version} (${r.model.date}). Guidance only, not an official appraisal.</p>`;
  } catch (e) { box.innerHTML = `<span class="err">${e.message}</span>`; }
}

async function runSearch() {
  const q = new URLSearchParams();
  for (const [k, id] of [['budget', 's-budget'], ['imar', 's-imar'], ['min_area', 's-min'], ['max_area', 's-max'], ['vclass', 's-class']])
    if ($(id).value) q.set(k, $(id).value);
  const d = await loadListings('?' + q);
  $('s-download').href = '/api/listings.csv?' + q; $('s-download').hidden = d.count === 0;
  $('s-count').textContent = `${d.count} listing(s) match — sorted by best value (most below the predicted value first).`;
  $('s-list').innerHTML = '';
  d.listings.slice(0, 40).forEach(l => {
    const li = document.createElement('li');
    li.innerHTML = `<span class="badge ${l.value_class}">${l.value_class}</span> <b>${fmt(l.fiyat_tl)} TL</b> · ${fmt(l.area_m2)} m² · ${l.imar_durumu}<br>
      ${fmt(l.unit_tl_m2)} TL/m² vs predicted ${fmt(l.pred_tl_m2)} (${l.diff_pct > 0 ? '+' : ''}${l.diff_pct.toFixed(0)}%)`;
    li.onclick = () => { map.setView([l.latitude, l.longitude], 15); selectListing(l); };
    $('s-list').append(li);
  });
}

async function runScenario() {
  const box = $('sc-result'); box.hidden = false;
  if (!$('lat').value) { box.innerHTML = '<span class="err">Select a location on the map first (first tab).</span>'; return; }
  const body = {...form(), new_emsal: $('sc-emsal').value, new_imar: $('sc-imar').value};
  if ($('sc-kind').value) {
    if (!poi) { box.innerHTML = '<span class="err">Pick the facility location on the map.</span>'; return; }
    body.new_poi = {kind: $('sc-kind').value, ...poi};
  }
  box.textContent = 'Calculating…';
  try {
    const r = await api('/api/scenario', body);
    const c = r.change_pct >= 0 ? 'up' : 'down';
    box.innerHTML = `<div class="big ${c}">${r.change_pct > 0 ? '+' : ''}${r.change_pct}% <small>change in predicted value</small></div>
      <dl class="kv"><dt>Now</dt><dd>${fmt(r.base_tl_m2)} TL/m² · ${fmt(r.base_total_tl)} TL</dd>
      <dt>Scenario</dt><dd>${fmt(r.scenario_tl_m2)} TL/m² · ${fmt(r.scenario_total_tl)} TL</dd>
      ${r.listings_affected != null ? `<dt>Existing listings affected</dt><dd>${r.listings_affected} (mean ${r.listings_mean_change_pct > 0 ? '+' : ''}${r.listings_mean_change_pct}%)</dd>` : ''}</dl>
      <p class="hint">Changes: ${r.changes.join('; ')}</p>
      ${(r.notes || []).map(n => `<p class="warn">${n.text}</p>`).join('')}`;
  } catch (e) { box.innerHTML = `<span class="err">${e.message}</span>`; }
}

function showTab(name) {
  document.querySelectorAll('.tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === name));
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('on', t.id === 'tab-' + name));
}
document.querySelectorAll('.tabs button').forEach(b => b.onclick = () => showTab(b.dataset.tab));
$('btn-predict').onclick = () => { if ($('lat').value) setPoint($('lat').value, $('lon').value); runPredict(); };
$('btn-search').onclick = runSearch;
$('btn-reset').onclick = () => { ['s-budget', 's-imar', 's-min', 's-max', 's-class'].forEach(i => $(i).value = ''); $('s-list').innerHTML = ''; $('s-count').textContent = ''; $('s-download').hidden = true; loadListings(); };
$('btn-pick').onclick = () => { picking = true; $('btn-pick').classList.add('armed'); $('btn-pick').textContent = 'Click the map…'; };
$('btn-scenario').onclick = runScenario;
init();
