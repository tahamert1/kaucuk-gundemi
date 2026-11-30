/* =============================================================
   Kauçuk Gündemi — site betiği
   Veriyi data/*.json dosyalarından okur. Dosyaları scripts/topla.py üretir.
   ============================================================= */
"use strict";

/* ================= SÖZLÜKLER ================= */
const KATEGORILER = {
  dogal: "Doğal kauçuk", sentetik: "Sentetik kauçuk ve petrokimya", dolgu: "Dolgu ve kimyasallar",
  musteri: "Müşteri sektörleri", mevzuat: "Mevzuat ve ticaret", makro: "Kur, enerji ve lojistik"
};
const KAYNAK_TURLERI = { haber: "Haber sitesi", web: "Kurum / şirket sitesi", linkedin: "LinkedIn" };
const ETKI_DUZEYLERI = { yuksek: "Yüksek", orta: "Orta", dusuk: "Düşük" };
const ETKI_SIRASI = { yuksek: 3, orta: 2, dusuk: 1 };
const DONEMLER = { "1": "Son 24 saat", "7": "Son 7 gün", "30": "Son 30 gün", "90": "Son 90 gün" };
const YONLER = {
  maliyet_artis: { ad: "Maliyet artışı", renk: "var(--maliyet-artis)" },
  maliyet_dusus: { ad: "Maliyet düşüşü", renk: "var(--maliyet-dusus)" },
  talep_artis:   { ad: "Talep artışı",   renk: "var(--talep-artis)" },
  talep_dusus:   { ad: "Talep düşüşü",   renk: "var(--talep-dusus)" },
  belirsiz:      { ad: "Yönü belirsiz",  renk: "var(--belirsiz)" }
};
const YON_ADLARI = Object.fromEntries(Object.entries(YONLER).map(([k, v]) => [k, v.ad]));
const SAYFA = 50;
const GUN = 864e5;

/* ================= DURUM ================= */
const durum = { arama: "", donem: "30", kategori: null, kaynakTuru: null, etki: null, yon: null,
                izleme: false, idler: null, siralama: "yeni", gosterilen: SAYFA };
let HABERLER = [];
let SON_ZIYARET = 0;
let KUR_BAYAT = false;
let GRAFIK_GUN = 30;          // Piyasalar: 30 ya da 90 gün
let PIYASA_VERI = [null, null];

/* ================= YARDIMCILAR ================= */
const $ = id => document.getElementById(id);
const kacis = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const kucuk = s => String(s ?? "").replace(/İ/g, "i").replace(/I/g, "i").toLowerCase().replace(/ı/g, "i");
const guvenliUrl = u => /^https?:\/\//i.test(u || "") ? u : "#";
const yas = h => Date.now() - new Date(h.tarih).getTime();
const sayi = (v, h = 2) => v == null ? "—" : Number(v).toLocaleString("tr-TR", { minimumFractionDigits: h, maximumFractionDigits: h });
const yuzde = d => d == null ? "" : `<span class="${d > 0 ? "artis" : d < 0 ? "dusus" : ""}">${d > 0 ? "+" : ""}${sayi(d, 2)}%</span>`;

function zamanMetni(isoStr) {
  const t = new Date(isoStr), fark = (Date.now() - t) / 36e5;
  if (fark < 1) return "az önce";
  if (fark < 24) return Math.floor(fark) + " saat önce";
  return t.toLocaleDateString("tr-TR", { day: "numeric", month: "short" }) + " " +
         t.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
}
function tarihSaat(isoStr) {
  if (!isoStr) return "—";
  const t = new Date(isoStr);
  return t.toLocaleDateString("tr-TR", { day: "numeric", month: "long" }) + " " +
         t.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
}
const gunAdi = ymd => ymd ? new Date(ymd.slice(0, 10) + "T12:00:00").toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" }) : "";
const ayAdi = ym => ym ? new Date(ym.slice(0, 7) + "-15T12:00:00").toLocaleDateString("tr-TR", { month: "long", year: "numeric" }) : "";

// Kütüphanesiz çizgi grafik. Üzerine gelince (ya da dokununca / klavyeyle ok tuşları) o noktanın tarihi ve değeri görünür.
const GRAFIKLER = [];
function grafik(seri, ondalik = 2, aylik = false, w = 300, h = 56) {
  if (!seri || seri.length < 2) return "";
  const v = seri.map(s => s[1]), en = Math.min(...v), ust = Math.max(...v);
  const y = d => ust === en ? h / 2 : h - 3 - (d - en) / (ust - en) * (h - 6);
  const p = v.map((d, i) => `${(i / (v.length - 1) * w).toFixed(1)},${y(d).toFixed(1)}`).join(" ");
  const no = GRAFIKLER.push({ seri, ondalik, aylik, w, h, y }) - 1;
  const etiket = t => aylik ? ayAdi(t) : gunAdi(t);
  const ozet = `${etiket(seri[0][0])} – ${etiket(seri.at(-1)[0])}: en düşük ${sayi(en, ondalik)}, en yüksek ${sayi(ust, ondalik)}, son ${sayi(v.at(-1), ondalik)}. Ok tuşlarıyla noktalar arasında gezinin.`;
  return `<div class="grafik" data-grafik="${no}" tabindex="0" role="img" aria-label="${kacis(ozet)}">
    <svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">
      <polyline points="${p}" fill="none" stroke="currentColor" stroke-width="1.6" vector-effect="non-scaling-stroke"/>
      <line class="imlec" x1="0" x2="0" y1="0" y2="${h}" vector-effect="non-scaling-stroke" visibility="hidden"/></svg>
    <span class="nokta" hidden></span><span class="ipucu" aria-live="polite" hidden></span></div>`;
}

function grafikGoster(kap, i) {
  const g = GRAFIKLER[Number(kap.dataset.grafik)];
  if (!g) return;
  i = Math.max(0, Math.min(g.seri.length - 1, i));
  kap.dataset.i = i;
  const [t, d] = g.seri[i], oran = i / (g.seri.length - 1);
  const cizgi = kap.querySelector(".imlec"), nokta = kap.querySelector(".nokta"), ipucu = kap.querySelector(".ipucu");
  cizgi.setAttribute("x1", oran * g.w); cizgi.setAttribute("x2", oran * g.w); cizgi.setAttribute("visibility", "visible");
  nokta.hidden = false; nokta.style.left = `${oran * 100}%`; nokta.style.top = `${g.y(d) / g.h * 100}%`;
  ipucu.hidden = false; ipucu.textContent = `${g.aylik ? ayAdi(t) : gunAdi(t)}: ${sayi(d, g.ondalik)}`;
  ipucu.style.left = `${Math.min(Math.max(oran * 100, 18), 82)}%`;
}
function grafikGizle(kap) {
  kap.querySelector(".imlec")?.setAttribute("visibility", "hidden");
  kap.querySelectorAll(".nokta,.ipucu").forEach(x => { x.hidden = true; });
}

// Aynı olayı anlatan diğer haberler (toplayıcı birleştirir). Kapalı açılır liste; JS gerektirmez.
function benzerHtml(h) {
  const b = h.benzerler || [];
  if (!b.length) return "";
  return `<details class="benzerler"><summary>Diğer kaynaklar (${b.length})</summary><ul>${b.map(x =>
    `<li><a href="${kacis(guvenliUrl(x.url))}" target="_blank" rel="noopener noreferrer">${kacis(x.baslik)}</a>
       <small>${kacis(x.kaynakAdi)}</small></li>`).join("")}</ul></details>`;
}

/* ================= VERİ ================= */
async function jsonGetir(ad) {
  const r = await fetch(`data/${ad}?v=${Date.now()}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${ad}: ${r.status}`);
  return r.json();
}

/* ================= GÜNDEM ================= */
function etiketliMi(h) { return h.ai || h.manuel; }

function yonIsareti(h) {
  if (!etiketliMi(h)) return "";
  const y = YONLER[h.yon] || YONLER.belirsiz;
  return `<span class="yon-isaret" style="color:${y.renk}">${y.ad}${h.ai ? '<span class="yz" title="Yapay zekâ değerlendirmesi">YZ</span>' : ""}</span>`;
}

function gundemSec() {
  const sirala = l => l.slice().sort((a, b) =>
    ((ETKI_SIRASI[b.etki] || 0) - (ETKI_SIRASI[a.etki] || 0)) || (etiketliMi(b) - etiketliMi(a)) || (yas(a) - yas(b)));
  let havuz = sirala(HABERLER.filter(h => yas(h) < 36 * 36e5));
  if (havuz.length < 4) havuz = havuz.concat(sirala(HABERLER.filter(h => yas(h) >= 36 * 36e5 && yas(h) < 7 * GUN)));
  if (!havuz.length) return { manset: null, ikincil: [], diger: [] };
  const manset = havuz[0], ikincil = [], kullanilan = new Set([manset.kategori]);
  for (const h of havuz.slice(1)) {            // önce farklı konulardan seç
    if (ikincil.length === 3) break;
    if (!kullanilan.has(h.kategori)) { ikincil.push(h); kullanilan.add(h.kategori); }
  }
  for (const h of havuz.slice(1)) {
    if (ikincil.length === 3) break;
    if (!ikincil.includes(h)) ikincil.push(h);
  }
  const diger = havuz.slice(1).filter(h => !ikincil.includes(h)).slice(0, 8);
  return { manset, ikincil, diger };
}

function gundemCiz() {
  const { manset, ikincil, diger } = gundemSec();
  $("digerKap").hidden = !diger.length;
  $("diger").innerHTML = diger.map(h => {
    const y = YONLER[h.yon] || YONLER.belirsiz;
    return `<li><i style="background:${etiketliMi(h) ? y.renk : "var(--cizgi)"}" title="${etiketliMi(h) ? y.ad : "Etiketlenmedi"}"></i>
      <a href="${kacis(guvenliUrl(h.url))}" target="_blank" rel="noopener noreferrer">${kacis(h.baslik)}</a>
      <small>${kacis(h.kaynakAdi)}, ${zamanMetni(h.tarih)}</small></li>`;
  }).join("");
  if (!manset) {
    $("manset").innerHTML = `<p class="bilgi-notu">Son 7 günde haber yok. Kaynak durumunu kontrol edin.</p>`;
    $("ikincil").innerHTML = ""; return;
  }
  const m = manset;
  $("manset").innerHTML = `
    <div class="ust-etiket">${yonIsareti(m)}${etiketliMi(m) && m.etki ? `<span>Etki: ${ETKI_DUZEYLERI[m.etki]}</span>` : ""}</div>
    <h3><a href="${kacis(guvenliUrl(m.url))}" target="_blank" rel="noopener noreferrer">${kacis(m.baslik)}</a></h3>
    ${m.baslik_ozgun ? `<p class="ozgun" lang="en">Özgün başlık: ${kacis(m.baslik_ozgun)}</p>` : ""}
    ${m.ozet ? `<p class="ozet-metin">${kacis(m.ozet)}</p>` : ""}
    ${m.etki_notu ? `<p class="not"><b>Neden önemli (YZ):</b> ${kacis(m.etki_notu)}</p>` : ""}
    <div class="mini-kunye"><span class="kaynak-turu">${kacis(m.kaynakAdi)}</span><span>${KATEGORILER[m.kategori] || ""}</span><span>${zamanMetni(m.tarih)}</span></div>
    ${benzerHtml(m)}`;
  $("ikincil").innerHTML = ikincil.map(h => {
    const y = YONLER[h.yon] || YONLER.belirsiz;
    return `<article style="border-top-color:${etiketliMi(h) ? y.renk : "var(--cizgi)"}">
      ${yonIsareti(h)}
      <h4><a href="${kacis(guvenliUrl(h.url))}" target="_blank" rel="noopener noreferrer">${kacis(h.baslik)}</a></h4>
      ${h.etki_notu ? `<p>${kacis(h.etki_notu)}</p>` : h.ozet ? `<p>${kacis(h.ozet.slice(0, 140))}${h.ozet.length > 140 ? "…" : ""}</p>` : ""}
      <div class="mini-kunye"><span>${kacis(h.kaynakAdi)}</span><span>${zamanMetni(h.tarih)}</span>${
        (h.benzerler || []).length ? `<span>+${h.benzerler.length} kaynak</span>` : ""}</div>
    </article>`;
  }).join("");
}

function ozetCiz(o) {
  if (!o || !o.maddeler || !o.maddeler.length) { $("ozetKutu").hidden = true; return; }
  $("ozetKutu").hidden = false;
  $("ozetBilgi").textContent = `Yapay zekâ ile üretildi, ${tarihSaat(o.guncelleme)}`;
  $("ozetListesi").innerHTML = o.maddeler.map((m, i) =>
    `<li>${kacis(m.metin)}${m.haber_idleri && m.haber_idleri.length
      ? ` <button type="button" data-ozet="${i}">İlgili haberler (${m.haber_idleri.length})</button>` : ""}</li>`).join("");
  $("ozetListesi").dataset.json = JSON.stringify(o.maddeler.map(m => m.haber_idleri || []));
}

function dengeCiz() {
  const son7 = HABERLER.filter(h => yas(h) < 7 * GUN), sayilar = {};
  son7.forEach(h => { if (etiketliMi(h)) sayilar[h.yon] = (sayilar[h.yon] || 0) + 1; });
  const etiketli = Object.values(sayilar).reduce((a, b) => a + b, 0), etiketsiz = son7.length - etiketli;
  // Yönleri yalnızca YZ (ya da elle ekleme) belirler. YZ kapalıyken (anahtar yok, kota doldu) sıfırlar yanıltıcı olur.
  const not = $("dengeNot");
  not.hidden = !etiketsiz;
  not.textContent = !etiketsiz ? "" : etiketli
    ? `Son 7 günün ${etiketsiz} haberi henüz yapay zekâ ile etiketlenmedi; bu sayılara dahil değil.`
    : `Son 7 günde etiketlenmiş haber yok (${etiketsiz} haber bekliyor). Etki yönleri yapay zekâ çalışınca dolar.`;
  $("dengeDikey").hidden = !etiketli && etiketsiz > 0;
  const enCok = Math.max(1, ...Object.values(sayilar));
  $("dengeDikey").innerHTML = Object.entries(YONLER).map(([k, y]) => {
    const n = sayilar[k] || 0;
    return `<li class="${durum.yon && durum.yon !== k ? "soluk" : ""}"><button type="button" data-git-yon="${k}" aria-label="${y.ad}: ${n} haber">
      <span>${y.ad}</span><span class="cubuk" style="width:${n / enCok * 100}%;background:${y.renk}"></span><span class="sayi">${n}</span></button></li>`;
  }).join("");
}

function kelimeCiz() {
  const sayac = {};
  HABERLER.filter(h => yas(h) < 7 * GUN).forEach(h => (h.izleme || []).forEach(k => { sayac[k] = (sayac[k] || 0) + 1; }));
  const liste = Object.entries(sayac).sort((a, b) => b[1] - a[1]).slice(0, 14);
  $("kelimeKutu").hidden = !liste.length;
  $("kelimeler").innerHTML = liste.map(([k, n]) => `<button type="button" data-kelime="${kacis(k)}">${kacis(k)}<b>${n}</b></button>`).join("");
}

/* ================= PİYASALAR ================= */
const bultenNotu = n => n ? ` <span title="Ortalamaya giren TCMB bülteni sayısı">(${n} bülten)</span>` : "";

function donusumSatiri(e, usdTry) {
  // ¢/lb ya da $/kg -> $/ton ve TL/kg (1 lb = 0,45359237 kg)
  if (e.deger == null || !["cent_lb", "usd_kg"].includes(e.donusum)) return "";
  const usdKg = e.donusum === "usd_kg" ? e.deger : e.deger / 100 / 0.45359237;
  return `<div class="donusum">≈ ${sayi(usdKg * 1000, 0)} $/ton${usdTry ? `, ≈ ${sayi(usdKg * usdTry, 2)} TL/kg (bugünkü kurla)` : ""}</div>`;
}

// Seçilen döneme göre seri: günlük seriler son N gözlem, aylık seriler 30 günde 12 ay, 90 günde 24 ay
const donemSeri = (seri, aylik) => (seri || []).slice(-(aylik ? (GRAFIK_GUN === 30 ? 12 : 24) : GRAFIK_GUN));

function piyasaCiz(kur, emtia) {
  PIYASA_VERI = [kur, emtia];
  GRAFIKLER.length = 0;
  const kartlar = [], serit = [];
  const kurlar = (kur && kur.kurlar) || [];
  kurlar.forEach(x => {
    kartlar.push(`<div class="piyasa">
      <div class="ad"><span>${kacis(x.kod)}</span><span>${kacis(x.ad)}</span></div>
      <div class="deger">${sayi(x.deger, 4)}</div>
      <div class="degisim">${yuzde(x.degisim_yuzde)}</div>
      ${grafik(donemSeri(x.seri), 4)}
      <div class="alt">${x.ay_ort != null ? `${ayAdi(x.ay)} (ay başından): ${sayi(x.ay_ort, 4)}${bultenNotu(x.ay_bulten)}` : ""}${x.onceki_ay_ort != null ? `<br>${ayAdi(x.onceki_ay)} ortalaması: ${sayi(x.onceki_ay_ort, 4)}${bultenNotu(x.onceki_ay_bulten)}` : ""}<br>Grafik: son ${Math.min(GRAFIK_GUN, (x.seri || []).length)} TCMB bülteni</div>
    </div>`);
    if (["USD/TRY", "EUR/TRY", "EUR/USD"].includes(x.kod))
      serit.push(`<span class="kalem"><b>${kacis(x.kod)}</b><span class="d">${sayi(x.deger, 4)}</span> ${yuzde(x.degisim_yuzde)}</span>`);
  });
  const usd = kurlar.find(x => x.kod === "USD/TRY");
  KUR_BAYAT = !!(kur && kur.tcmb_tarih && (Date.now() - new Date(kur.tcmb_tarih + "T15:30:00+03:00")) / GUN > 7);
  ((emtia && emtia.kalemler) || []).forEach(e => {
    const aylik = e.siklik === "aylık";
    kartlar.push(`<div class="piyasa">
      <div class="ad"><span>${kacis(e.ad)}</span><span>${aylik ? "aylık" : "günlük"}</span></div>
      <div class="deger">${sayi(e.deger, 2)}<small>${kacis(e.birim || "")}</small></div>
      <div class="degisim">${yuzde(e.degisim_yuzde)} <span style="color:var(--soluk);font-weight:400">${aylik ? "önceki aya göre" : "önceki güne göre"}</span></div>
      ${donusumSatiri(e, usd && usd.deger)}
      ${grafik(donemSeri(e.seri_verisi, aylik), 2, aylik)}
      <div class="alt">Son veri: ${aylik ? ayAdi(e.tarih) : gunAdi(e.tarih)}${e.aciklama ? `<br>${kacis(e.aciklama)}` : ""}
        ${e.hata ? `<br><span class="hata">Son güncelleme başarısız; önceki değer gösteriliyor.</span>` : ""}</div>
    </div>`);
    if (e.deger != null)
      serit.push(`<span class="kalem"><b>${kacis(e.ad)}</b><span class="d">${sayi(e.deger, 2)}</span> ${kacis(e.birim || "")} ${yuzde(e.degisim_yuzde)}</span>`);
  });
  $("piyasaIzgara").innerHTML = kartlar.join("") || `<p class="bilgi-notu" style="padding:16px">Piyasa verisi henüz yok.</p>`;
  $("seritPiyasa").innerHTML = serit.length ? `<div class="sarmal" style="display:flex">${serit.join("")}</div>` : "";
  $("piyasaTarih").textContent = kur && kur.tcmb_tarih ? `TCMB bülteni: ${gunAdi(kur.tcmb_tarih)}` : "";
  $("piyasaNot").textContent = "Kurlar TCMB'nin gösterge niteliğindeki döviz satış kurlarıdır; değişim bir önceki bültene göredir. " +
    "EUR/USD, TCMB euro ve dolar satış kurlarından hesaplanır. Aylık ortalamalar TCMB bültenlerinden hesaplanır (eksik günler TCMB arşivinden tamamlanır); parantezdeki sayı ortalamaya giren bülten sayısıdır. " +
    "Hammadde göstergeleri Dünya Bankası (Pink Sheet) ve FRED'den alınır ve kaynağına göre gecikmeli yayımlanır; günlük fiyat takibi için değil, yön göstergesi olarak kullanın. " +
    "TL/kg karşılıkları bugünkü dolar kuruyla hesaplanan yaklaşık değerlerdir." +
    (kur && kur.hata ? " Son kur güncellemesi başarısız oldu, önceki değerler gösteriliyor." : "");
}

/* ================= KONULAR ================= */
function konuCiz() {
  const son7 = HABERLER.filter(h => yas(h) < 7 * GUN).sort((a, b) => yas(a) - yas(b));
  $("konuIzgara").innerHTML = Object.entries(KATEGORILER).map(([k, ad]) => {
    const liste = son7.filter(h => h.kategori === k);
    return `<section class="konu">
      <h3>${ad} <span>${liste.length}</span></h3>
      ${liste.length ? `<ul>${liste.slice(0, 5).map(h => {
        const y = YONLER[h.yon] || YONLER.belirsiz;
        return `<li><i style="background:${etiketliMi(h) ? y.renk : "var(--cizgi)"}" title="${etiketliMi(h) ? y.ad : "Etiketlenmedi"}"></i>
          <a href="${kacis(guvenliUrl(h.url))}" target="_blank" rel="noopener noreferrer">${kacis(h.baslik)}</a>
          <small>${kacis(h.kaynakAdi)}, ${zamanMetni(h.tarih)}</small></li>`;
      }).join("")}</ul>
      ${liste.length > 5 ? `<button type="button" class="metin-dugme" data-git-kategori="${k}">Tümünü gör (${liste.length})</button>` : ""}`
      : `<p class="bos-konu">Son 7 günde haber yok.</p>`}
    </section>`;
  }).join("");
}

/* ================= TÜM HABERLER ================= */
function filtrele(haric) {
  const q = kucuk(durum.arama.trim());
  const sinir = Date.now() - Number(durum.donem) * GUN;
  return HABERLER.filter(h =>
    new Date(h.tarih).getTime() >= sinir &&
    (!durum.idler || durum.idler.includes(h.id)) &&
    (!durum.izleme || (h.izleme && h.izleme.length)) &&
    (haric === "kategori"   || !durum.kategori   || h.kategori   === durum.kategori) &&
    (haric === "kaynakTuru" || !durum.kaynakTuru || h.kaynakTuru === durum.kaynakTuru) &&
    (haric === "etki"       || !durum.etki       || h.etki       === durum.etki) &&
    (haric === "yon"        || !durum.yon        || (etiketliMi(h) && h.yon === durum.yon)) &&
    (!q || kucuk([h.baslik, h.baslik_ozgun, h.ozet, h.kaynakAdi, h.etki_notu, (h.izleme || []).join(" "),
                 ...(h.benzerler || []).map(b => b.baslik + " " + b.kaynakAdi)].join(" ")).includes(q))
  );
}

function secenekCiz(kapId, alan, sozluk, sayimli = true) {
  const liste = filtrele(alan), sayilar = {};
  liste.forEach(h => { const d = alan === "yon" && !etiketliMi(h) ? "_" : h[alan]; sayilar[d] = (sayilar[d] || 0) + 1; });
  const satir = (deger, ad, n) =>
    `<li><button type="button" data-alan="${alan}" data-deger="${deger ?? ""}" aria-pressed="${durum[alan] === deger}">
       <span>${kacis(ad)}</span>${sayimli ? `<span class="sayi">${n}</span>` : ""}</button></li>`;
  $(kapId).innerHTML = (alan === "donem" ? "" : satir(null, "Tümü", liste.length)) +
    Object.entries(sozluk).map(([k, ad]) => satir(k, ad, sayilar[k] || 0)).join("");
}

function haberSatiri(h) {
  const yon = YONLER[h.yon] || YONLER.belirsiz;
  const yeni = SON_ZIYARET && new Date(h.eklendi).getTime() > SON_ZIYARET;
  return `<li class="haber" id="h-${kacis(h.id)}">
    <div class="serit" style="background:${etiketliMi(h) ? yon.renk : "var(--cizgi)"}" aria-hidden="true"></div>
    <div>
      <h4><a href="${kacis(guvenliUrl(h.url))}" target="_blank" rel="noopener noreferrer">${kacis(h.baslik)}</a>${
        yeni ? '<span class="rozet yeni">Yeni</span>' : ""}${h.manuel ? '<span class="rozet elle">Elle eklendi</span>' : ""}</h4>
      ${h.baslik_ozgun ? `<p class="ozgun" lang="en">Özgün başlık: ${kacis(h.baslik_ozgun)}</p>` : ""}
      ${h.ozet ? `<p class="ozet-metin">${kacis(h.ozet)}</p>` : ""}
      ${h.etki_notu ? `<p class="not"><b>Neden önemli (YZ):</b> ${kacis(h.etki_notu)}</p>` : ""}
      <div class="kunye">
        <span class="kaynak-turu">${KAYNAK_TURLERI[h.kaynakTuru] || "Kaynak"}</span>
        <span>${kacis(h.kaynakAdi)}</span>
        <span>${KATEGORILER[h.kategori] || ""}</span>
        <span>${zamanMetni(h.tarih)}</span>
        ${(h.izleme || []).map(k => `<span class="izleme-etiketi">${kacis(k)}</span>`).join("")}
      </div>
      ${benzerHtml(h)}
    </div>
    <div class="sag">
      ${etiketliMi(h)
        ? `<span class="yon-etiketi" style="color:${yon.renk}">${yon.ad}${h.ai ? '<span class="yz" title="Yapay zekâ değerlendirmesi">YZ</span>' : ""}</span>
           <span class="etki ${h.etki === "yuksek" ? "etki-yuksek" : ""}">Etki: ${ETKI_DUZEYLERI[h.etki] || "—"}</span>`
        : `<span class="etki">Etiketlenmedi</span>`}
    </div>
  </li>`;
}

function listeCiz() {
  const liste = filtrele().slice().sort((a, b) =>
    durum.siralama === "etki"
      ? ((ETKI_SIRASI[b.etki] || 0) - (ETKI_SIRASI[a.etki] || 0)) || (yas(a) - yas(b))
      : yas(a) - yas(b));
  $("sonucSayisi").textContent = `${liste.length} haber listeleniyor`;
  const etkin = ["kategori", "kaynakTuru", "etki", "yon"].some(k => durum[k]) || durum.arama || durum.izleme || durum.idler || durum.donem !== "30";
  $("filtreNot").innerHTML = (durum.idler ? "Günün özetindeki bir maddeye ait haberler gösteriliyor. " : "") +
    (etkin ? `<button type="button" class="metin-dugme" id="hepsiniTemizle2">Filtreleri temizle</button>` : "");
  if (!liste.length) {
    $("haberler").innerHTML = `<li class="bos"><h4>Bu filtrelerle eşleşen haber yok</h4>
      <p>Dönemi genişletin, aramayı kısaltın ya da filtreleri temizleyin.</p>
      <button type="button" class="dugme" id="hepsiniTemizle">Filtreleri temizle</button></li>`;
    $("dahaKap").hidden = true; return;
  }
  $("haberler").innerHTML = liste.slice(0, durum.gosterilen).map(haberSatiri).join("");
  $("dahaKap").hidden = liste.length <= durum.gosterilen;
}

function listeyiYenile() {
  secenekCiz("filtreDonem", "donem", DONEMLER, false);
  secenekCiz("filtreYon", "yon", YON_ADLARI);
  secenekCiz("filtreKategori", "kategori", KATEGORILER);
  secenekCiz("filtreKaynak", "kaynakTuru", KAYNAK_TURLERI);
  secenekCiz("filtreEtki", "etki", ETKI_DUZEYLERI);
  dengeCiz();
  listeCiz();
}

function filtreSifirla(ek = {}) {
  Object.assign(durum, { arama: "", kategori: null, kaynakTuru: null, etki: null, yon: null, izleme: false,
                         idler: null, donem: "30", gosterilen: SAYFA }, ek);
  $("arama").value = durum.arama; $("izlemeFiltre").checked = durum.izleme;
  listeyiYenile();
}
const listeyeGit = () => $("tum").scrollIntoView({ block: "start" });

/* ================= KAYNAKLAR ================= */
function kaynakCiz(k) {
  const liste = (k && k.kaynaklar) || [];
  const sorunlu = liste.filter(x => x.uyari || x.son_hata);
  $("kaynakOzet").textContent = `Kaynak durumu (${liste.length} kaynak${sorunlu.length ? `, ${sorunlu.length} uyarı` : ""})`;
  $("kaynakTablo").innerHTML = liste.map(x => {
    const sorun = x.uyari || (x.son_hata ? "Son çekim başarısız: " + x.son_hata : "");
    return `<tr><td>${kacis(x.ad)}</td><td>${tarihSaat(x.son_basarili)}</td><td>${x.son_yeni ?? 0}</td><td>${x.haber_7g ?? 0}</td>
      <td class="${sorun ? "sorun" : ""}">${sorun ? kacis(sorun) : (x.not ? kacis(x.not) : "Çalışıyor")}</td></tr>`;
  }).join("");
  const yz = (k && k.yz) || null;
  // Push çalışmalarında anahtar bilerek kapalıdır, kota dolması geçicidir: yöneticiye yalnızca kalıcı ya da süren sorun gösterilir.
  const yzKalici = yz && /^(anahtar ya da istek reddedildi|geçerli model yok|yanıt biçimi hatalı)/.test(yz.durum || "");
  const yzSorun = yz && (yzKalici || (yz.ardisik_sorun || 0) >= 2);
  $("yzDurum").textContent = yz ? `Yapay zekâ (çeviri ve etiketleme): ${yz.durum}. Son 7 günde etiketlenemeyen haber: ${yz.etiketsiz_7g ?? 0}.` : "";
  // Üst çubukta yalnızca okuyucuyu etkileyen ciddi durumlar gösterilir; tek kaynak sorunu yalnızca bu bölümde kalır.
  const parcalar = [];
  if (liste.length && sorunlu.length >= Math.ceil(liste.length / 2)) parcalar.push("Haber kaynaklarının çoğuna ulaşılamıyor; liste eksik olabilir.");
  if (yzSorun) parcalar.push("Yapay zekâ şu an çalışmıyor; yeni haberler İngilizce ve etiketsiz gelebilir.");
  if (KUR_BAYAT) parcalar.push("TCMB kurları 7 günden eski.");
  if (parcalar.length) $("uyariBilgisi").innerHTML = parcalar.join(" ") + ` <a href="#kaynaklar" id="kaynakAc">Ayrıntı</a>`;
}

/* ================= OLAYLAR ================= */
document.addEventListener("click", e => {
  const el = e.target.closest("[data-alan],[data-git-yon],[data-git-kategori],[data-kelime],[data-ozet],button,a");
  if (!el) return;
  if (el.dataset.alan) {
    const alan = el.dataset.alan, deger = el.dataset.deger || null;
    durum[alan] = alan === "donem" ? deger : (durum[alan] === deger ? null : deger);
    durum.gosterilen = SAYFA; return listeyiYenile();
  }
  if (el.dataset.gitYon) { filtreSifirla({ yon: el.dataset.gitYon, donem: "7" }); return listeyeGit(); }
  if (el.dataset.gitKategori) { filtreSifirla({ kategori: el.dataset.gitKategori, donem: "7" }); return listeyeGit(); }
  if (el.dataset.kelime) { filtreSifirla({ arama: el.dataset.kelime, donem: "7" }); return listeyeGit(); }
  if (el.dataset.ozet !== undefined) {
    const idler = JSON.parse($("ozetListesi").dataset.json || "[]")[Number(el.dataset.ozet)] || [];
    filtreSifirla({ idler }); return listeyeGit();
  }
  if (el.dataset.grafikGun) {
    GRAFIK_GUN = Number(el.dataset.grafikGun);
    document.querySelectorAll("[data-grafik-gun]").forEach(b => b.setAttribute("aria-pressed", String(b === el)));
    try { localStorage.setItem("kg_grafik_gun", String(GRAFIK_GUN)); } catch (_) { /* depolama kapalı olabilir */ }
    return piyasaCiz(...PIYASA_VERI);
  }
  switch (el.id) {
    case "hepsiniTemizle": case "hepsiniTemizle2": return filtreSifirla();
    case "dahaFazla": durum.gosterilen += SAYFA; return listeCiz();
    case "yazdir": return window.print();
    case "kaynakAc": $("kaynakDurumu").open = true; return;
  }
});
const izgara = $("piyasaIzgara");
izgara.addEventListener("pointermove", e => {
  const kap = e.target.closest(".grafik");
  if (!kap) return;
  const g = GRAFIKLER[Number(kap.dataset.grafik)], r = kap.getBoundingClientRect();
  grafikGoster(kap, Math.round((e.clientX - r.left) / r.width * (g.seri.length - 1)));
});
izgara.addEventListener("pointerleave", () => izgara.querySelectorAll(".grafik").forEach(grafikGizle), true);
izgara.addEventListener("focusout", e => { if (e.target.closest(".grafik")) grafikGizle(e.target.closest(".grafik")); });
izgara.addEventListener("keydown", e => {
  const kap = e.target.closest(".grafik");
  if (!kap || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
  e.preventDefault();
  const son = GRAFIKLER[Number(kap.dataset.grafik)].seri.length - 1;
  const i = kap.dataset.i === undefined ? son : Number(kap.dataset.i);
  grafikGoster(kap, { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: son }[e.key]);
});
$("arama").addEventListener("input", e => { durum.arama = e.target.value; durum.gosterilen = SAYFA; listeyiYenile(); });
$("izlemeFiltre").addEventListener("change", e => { durum.izleme = e.target.checked; durum.gosterilen = SAYFA; listeyiYenile(); });
$("siralama").addEventListener("change", e => { durum.siralama = e.target.value; listeCiz(); });

// gezinmede bulunulan bölümü işaretle
if ("IntersectionObserver" in window) {
  const linkler = [...document.querySelectorAll(".gezinme a")];
  const gozlem = new IntersectionObserver(girdiler => girdiler.forEach(g => {
    if (g.isIntersecting) linkler.forEach(a => a.classList.toggle("etkin", a.getAttribute("href") === "#" + g.target.id));
  }), { rootMargin: "-40% 0px -55% 0px" });
  ["gundem", "piyasalar", "konular", "tum", "kaynaklar"].forEach(id => $(id) && gozlem.observe($(id)));
}

/* ================= BAŞLAT ================= */
(async function () {
  const bugun = new Date();
  $("tarih").innerHTML = `<strong>${bugun.toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" })}</strong>` +
    bugun.toLocaleDateString("tr-TR", { weekday: "long" });
  try {
    GRAFIK_GUN = localStorage.getItem("kg_grafik_gun") === "90" ? 90 : 30;
    document.querySelectorAll("[data-grafik-gun]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.grafikGun === String(GRAFIK_GUN))));
  } catch (_) { /* depolama kapalı olabilir */ }
  try { SON_ZIYARET = Number(localStorage.getItem("kg_son_ziyaret")) || 0; localStorage.setItem("kg_son_ziyaret", String(Date.now())); } catch (_) { /* depolama kapalı olabilir */ }

  const [haber, kur, ozet, kaynak, emtia] = await Promise.allSettled(
    ["haberler.json", "kurlar.json", "ozet.json", "kaynak_durumu.json", "emtia.json"].map(jsonGetir));
  const deger = s => s.status === "fulfilled" ? s.value : null;

  piyasaCiz(deger(kur), deger(emtia));
  ozetCiz(deger(ozet));
  kaynakCiz(deger(kaynak));

  if (!deger(haber)) {
    $("guncellemeBilgisi").textContent = "Veriler yüklenemedi.";
    $("manset").innerHTML = `<div class="hata-kutu"><h4>Haber verisi yüklenemedi</h4>
      <p>Site dosyadan (çift tıklayarak) açıldıysa tarayıcı veriyi okuyamaz; siteyi GitHub Pages adresinden açın.
      Kendi bilgisayarınızda denemek için klasörde <code>python -m http.server</code> çalıştırıp <code>http://localhost:8000</code> adresine gidin.
      İlk kurulumdaysanız GitHub'da Actions sekmesinden "Haberleri güncelle" iş akışını bir kez çalıştırın.</p></div>`;
    return;
  }
  HABERLER = deger(haber).haberler || [];
  const saat = (Date.now() - new Date(deger(haber).guncelleme)) / 36e5;
  if (saat > 30) {
    document.querySelector(".durum-cubugu").classList.add("bayat");
    $("guncellemeBilgisi").textContent = `Dikkat: site ${Math.floor(saat)} saattir güncellenmedi (son güncelleme ${tarihSaat(deger(haber).guncelleme)}). Haberler eski olabilir.`;
  } else {
    $("guncellemeBilgisi").textContent = `Son güncelleme: ${tarihSaat(deger(haber).guncelleme)}. Her gün 07:00 ve 17:15 civarında kendiliğinden güncellenir.`;
  }
  gundemCiz();
  kelimeCiz();
  konuCiz();
  listeyiYenile();
})();
