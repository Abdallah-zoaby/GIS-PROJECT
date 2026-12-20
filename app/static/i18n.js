/* English / Turkish interface. English is the text in the HTML; Turkish strings live here.
   The choice is remembered in the browser. Validation messages for uploaded files stay in English. */
let LANG = 'en';
try { LANG = localStorage.getItem('pv_lang') === 'tr' ? 'tr' : 'en'; } catch (e) { /* storage unavailable */ }
const PVI = window.PV || {};

const TR = {
  'nav.map': 'Harita', 'nav.data': 'Veri ve model', 'nav.method': 'Yöntem',
  'who.group': 'Grup:', 'who.sup': 'Danışman:',
  'note': 'Yalnızca yol göstericidir — gösterilen değerler ilan (talep) fiyatlarından üretilen model tahminleridir ve lisanslı bir değerleme uzmanının <b>resmî ekspertizi değildir</b>.',
  // map page
  'tab.value': 'Değer ve makul fiyat', 'tab.search': 'Arama', 'tab.scenario': 'Senaryolar',
  'hint.click': 'Tahmin edilen değeri görmek için haritada herhangi bir yere veya bir ilan noktasına tıklayın.',
  'f.lat': 'Enlem', 'f.lon': 'Boylam', 'f.area': 'Alan (m²)', 'f.imar': 'İmar durumu', 'f.emsal': 'Emsal (Kaks)',
  'f.gabari': 'Gabari (m)', 'f.tapu': 'Tapu durumu', 'f.asking': 'İstenen fiyat (TL)', 'ph.optional': 'isteğe bağlı',
  'btn.predict': 'Değeri tahmin et / fiyatı kontrol et',
  's.budget': 'Bütçe, en fazla (TL)', 's.min': 'Alan en az (m²)', 's.max': 'Alan en çok (m²)', 's.class': 'Değer sınıfı',
  'opt.any': 'Tümü', 'underpriced': 'Ucuz', 'fair': 'Makul', 'overpriced': 'Pahalı',
  'btn.search': 'Ara ve haritayı filtrele', 'btn.reset': 'Sıfırla', 'btn.dlsearch': 'Bu sonuçları indir (CSV)',
  'sc.hint': 'İlk sekmedeki konum ve ilan bilgileri kullanılır. Bir veya birkaç şeyi değiştirip karşılaştırın.',
  'sc.emsal': 'Yeni emsal', 'sc.imar': 'Yeni imar', 'opt.nochange': 'Değişiklik yok', 'ph.nochange': 'değişiklik yok',
  'sc.add': 'Yeni tesis ekle', 'opt.none': 'Yok', 'opt.transit': 'Metro / toplu taşıma istasyonu', 'opt.park': 'Park',
  'opt.school': 'Okul', 'opt.hospital': 'Hastane', 'sc.loc': 'Tesis konumu', 'btn.pick': 'Haritadan seç',
  'sc.nopoi': 'Tesis konumu seçilmedi.', 'btn.scenario': 'Senaryoyu çalıştır',
  'dl.title': 'İndir:', 'dl.csv': 'Değerleme sonuçları (CSV)', 'dl.tif': 'Değer haritası (GeoTIFF)', 'dl.png': 'Değer haritası (PNG)',
  // map page - dynamic
  'predicted': 'TL/m² tahmin', 'idx': 'Fiyat endeksi (ortanca = 100)', 'imarrow': 'İmar / emsal / gabari',
  'dcenter': 'Merkeze uzaklık', 'road': 'Ana yol', 'transit': 'Toplu taşıma', 'schoolhosp': 'Okul / hastane',
  'parkwater': 'Park / su', 'ndvi': 'NDVI / yapılaşma oranı', 'elev': 'Yükseklik / eğim',
  'guid': 'Yalnızca yol göstericidir, resmî ekspertiz değildir.', 'listing': 'İlan', 'calc': 'Hesaplanıyor…',
  'clickfirst': 'Önce haritada bir konuma tıklayın.', 'lg.value': 'Tahmin edilen arsa değeri', 'lg.index': 'Arsa fiyat endeksi',
  'lg.indexunit': 'Endeks (ortanca = 100)', 'lg.grid': 'Izgara', 'lg.listings': 'ilan',
  'ly.value': 'Tahmin edilen değer (TL/m²)', 'ly.index': 'Arsa fiyat endeksi (ortanca = 100)', 'ly.listings': 'İlanlar',
  'ly.base': 'Çevrimiçi altlık harita (isteğe bağlı)', 'vs': 'tahmin', 'change': 'tahmin edilen değerdeki değişim',
  'now': 'Şimdi', 'scenario': 'Senaryo', 'affected': 'Etkilenen mevcut ilanlar', 'mean': 'ort.', 'changes': 'Değişiklikler:',
  'pickarmed': 'Haritaya tıklayın…', 'newfac': 'Yeni tesis:', 'selfirst': 'Önce haritada bir konum seçin (ilk sekme).',
  'pickfac': 'Tesis konumunu haritadan seçin.',
  // data page
  'd.h1': 'Yeni ilan yükleme ve modeli güncelleme',
  'd.p1': 'Şablona uygun bir <b>CSV</b> veya <b>GeoJSON</b> (nokta) dosyası yükleyin. Dosya önce denetlenir (sütunlar, sayılar, tarihler, çalışma alanı içindeki koordinatlar). Geçerliyse modeli yeniden eğitebilirsiniz: yeni noktaların öznitelikleri yerel katmanlardan hesaplanır, model yeniden eğitilir; değer haritası, fiyat endeksi ve doğruluk güncellenir.',
  'd.template': 'CSV şablonunu indir', 'd.col': 'Sütun', 'd.req': 'Zorunlu', 'd.fmt': 'Biçim', 'd.yes': 'evet', 'd.no': 'hayır',
  'd.fmt.text': 'metin, örn. Konut, Ticari, Tarla', 'd.fmt.pos': 'sayı &gt; 0', 'd.fmt.price': 'sayı &gt; 0 (TL cinsinden istenen fiyat)',
  'd.fmt.coord': `WGS84 ondalık derece, ${PVI.area} içinde (GeoJSON: nokta geometrisinden alınır)`,
  'd.fmt.opt': 'sayı, sayı (m), metin',
  'd.privacy': 'Satıcı adı veya telefon numarası eklemeyin — bu tür sütunlar reddedilir.',
  'd.validate': '1 · Dosyayı doğrula', 'd.retrain': '2 · Veriyi ekle ve modeli yeniden eğit',
  'd.versions': 'Model sürümleri', 'd.version': 'Sürüm', 'd.date': 'Tarih', 'd.listings': 'İlan sayısı',
  'd.r2': 'R² (mekânsal ÇD)', 'd.note': 'Not', 'd.downloads': 'İndirilebilir dosyalar',
  'u.choose': 'Önce bir dosya seçin.', 'u.checking': 'Denetleniyor…',
  'u.retraining': 'Model yeniden eğitiliyor ve haritalar yeniden üretiliyor — bu bir dakika sürebilir…',
  'u.failed': 'Yükleme başarısız:', 'u.rejected': 'Dosya kabul edilmedi:',
  'u.valid': 'satır geçerli.', 'u.cannow': 'Artık ekleyip modeli yeniden eğitebilirsiniz.',
  'u.added': 'ilan eklendi. Model şu sürüme güncellendi:', 'u.before': 'Önce', 'u.after': 'Sonra',
  'u.regen': 'Değer haritası ve fiyat endeksi yeniden üretildi; ortanca şimdi', 'u.open': 'Güncellenen haritayı aç',
  // method page
  'a.what': 'Bu sistem ne yapar?',
  'a.what.p': `<b>${PVI.area}</b> için arsa değerini (TL/m²); “Satılık Arsa” ilanlarından (${PVI.period}), uzaktan algılama özniteliklerinden ve OpenStreetMap erişilebilirlik özniteliklerinden tahmin eder. Arsa alıcılarına, değerleme uzmanlarına, belediyelere ve plancılara istenen fiyatın makul olup olmadığını değerlendirmede ve “ya şöyle olursa” senaryolarını incelemede yardımcı olur.`,
  'a.features': `Modelin kullandığı öznitelikler (${PVI.nfeat})`,
  'a.th.feature': 'Öznitelik', 'a.th.unit': 'Birim', 'a.th.desc': 'Açıklama', 'a.th.source': 'Kaynak / çözünürlük', 'a.th.date': 'Veri tarihi',
  'a.local': 'Tüm raster ve vektör katmanları bu sunucuda saklanır; her tahmin yerel olarak hesaplanır, Google Earth Engine, Google Maps veya başka bir dış servise çağrı yapılmaz. Çevrimiçi altlık harita isteğe bağlıdır.',
  'a.moran': 'Mekânsal otokorelasyon', 'a.compare': 'Model karşılaştırması (mekânsal blok çapraz doğrulama)',
  'a.th.hyper': 'Hiper-parametreler', 'a.read': 'Sonuçlar nasıl okunur?',
  'a.read.fair': `<b>Makul fiyat kontrolü:</b> m² başına istenen fiyat, tahmin edilen değerle karşılaştırılır — %${PVI.band}'ten fazla altında = <i>ucuz</i>, ±%${PVI.band} içinde = <i>makul</i>, %${PVI.band}'ten fazla üstünde = <i>pahalı</i>.`,
  'a.read.index': '<b>Fiyat endeksi:</b> bir ızgara hücresinin tahmin edilen TL/m² değeri, çalışma alanı ortancasına bölünüp 100 ile çarpılır (ortanca = 100).',
  'a.read.oof': 'Haritadaki ilan noktalarının değerleri katlama dışı tahminlerdir (her ilan, onu eğitimde görmemiş bir model tarafından tahmin edilir).',
  'a.team': 'Proje ekibi', 'a.th.member': 'Grup üyesi', 'a.th.number': 'Öğrenci numarası',
  'a.code': 'Kaynak kod (GitHub)', 'a.doi': 'Arşivlenmiş sürüm (Zenodo DOI)', 'a.disc': 'Uyarı',
  'a.disc.p': 'Sonuçlar yalnızca yol göstericidir. Satış fiyatlarına değil, ilanlardaki istenen fiyatlara dayanır ve lisanslı bir değerleme uzmanının resmî ekspertizi değildir.',
};
// messages returned by the backend, shown in Turkish when the interface is Turkish
const TR_SERVER = {
  'The location is outside the study area.': 'Konum çalışma alanının dışında.',
  'This location is on water (sea or lake) - choose a point on land.': 'Bu konum su üzerinde (deniz veya göl) — karada bir nokta seçin.',
  'Choose at least one change for the scenario.': 'Senaryo için en az bir değişiklik seçin.',
  'No feature data at this location (outside the mapped area).': 'Bu konumda öznitelik verisi yok (haritalanan alanın dışında).',
  'No feature data at this location.': 'Bu konumda öznitelik verisi yok.',
};

function t(key, en) { return (LANG === 'tr' && TR[key]) || en; }
function tServer(msg) { return (LANG === 'tr' && TR_SERVER[msg]) || msg; }

function applyI18n(root) {
  if (LANG !== 'tr') return;
  (root || document).querySelectorAll('[data-i18n]').forEach(el => { const v = TR[el.dataset.i18n]; if (v) el.innerHTML = v; });
  (root || document).querySelectorAll('[data-i18n-ph]').forEach(el => { const v = TR[el.dataset.i18nPh]; if (v) el.placeholder = v; });
}

document.documentElement.lang = LANG;
document.addEventListener('DOMContentLoaded', () => {
  applyI18n();
  const b = document.getElementById('lang');
  if (!b) return;
  b.textContent = LANG === 'tr' ? 'English' : 'Türkçe';
  b.onclick = () => {
    try { localStorage.setItem('pv_lang', LANG === 'tr' ? 'en' : 'tr'); } catch (e) { return; }
    location.reload();
  };
});
