const $ = id => document.getElementById(id);
const fmt = n => Math.round(n).toLocaleString('en-US');
async function send(retrain) {
  const f = $('file').files[0], out = $('up-result');
  if (!f) { out.innerHTML = '<div class="errbox">Choose a file first.</div>'; return; }
  const fd = new FormData(); fd.append('file', f);
  out.innerHTML = `<div class="okbox">${retrain ? 'Retraining the model and rebuilding the maps — this can take a minute…' : 'Checking…'}</div>`;
  $('btn-retrain').disabled = true;
  let j;
  try { j = await (await fetch('/api/upload' + (retrain ? '?retrain=1' : ''), {method: 'POST', body: fd})).json(); }
  catch (e) { out.innerHTML = `<div class="errbox">Upload failed: ${e.message}</div>`; return; }
  if (!j.ok) {
    out.innerHTML = `<div class="errbox"><b>The file was not accepted:</b><ul>${j.errors.map(e => `<li>${e}</li>`).join('')}</ul></div>`;
    return;
  }
  if (!retrain) {
    out.innerHTML = `<div class="okbox"><b>${j.rows} row(s) are valid.</b> You can now add them and retrain the model.</div>`;
    $('btn-retrain').disabled = false; return;
  }
  const b = j.before, a = j.after;
  out.innerHTML = `<div class="okbox"><b>${j.added} listing(s) added. Model updated to v${a.version} (${a.date}).</b>
    <table class="t" style="margin-top:8px"><tr><th></th><th>Version</th><th>Date</th><th>Listings</th><th>R²</th><th>RMSE (TL/m²)</th><th>MAE (TL/m²)</th></tr>
    <tr><td>Before</td><td>v${b.version}</td><td>${b.date}</td><td>${b.n}</td><td>${b.r2.toFixed(3)}</td><td>${fmt(b.rmse)}</td><td>${fmt(b.mae)}</td></tr>
    <tr><td>After</td><td>v${a.version}</td><td>${a.date}</td><td>${a.n}</td><td>${a.r2.toFixed(3)}</td><td>${fmt(a.rmse)}</td><td>${fmt(a.mae)}</td></tr></table>
    <p>The value map and price index were regenerated (median now ${fmt(j.map.median_tl_m2)} TL/m²). <a href="/">Open the updated map</a></p></div>`;
}
$('btn-validate').onclick = () => send(false);
$('btn-retrain').onclick = () => send(true);
$('file').onchange = () => { $('btn-retrain').disabled = true; $('up-result').innerHTML = ''; };
