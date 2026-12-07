/* =============================================================
   Kauçuk Gündemi — Fiyatlar sayfası (fiyatlar.html)
   Kurlar, hammaddeler ve lisanslı (şifreli) fiyatlar. Ortak kod: assets/ortak.js.
   ============================================================= */
"use strict";

const V = { siteAyar: null, kur: null, emtia: null, enf: null };

function ciz() {
  GRAFIKLER.length = 0;
  const { siteAyar, kur, emtia, enf } = V;
  anaGostergeleriCiz("anaGostergeler", siteAyar, kur, emtia, KILIT.veri, !!KILIT.zarf, enf);
  enflasyonTablosuCiz(enf);
  const kurlar = (kur && kur.kurlar) || [];
  const usd = kurlar.find(x => x.kod === "USD/TRY");
  $("kurIzgara").innerHTML = kurlar.map(kurKarti).join("") || `<p class="bilgi-notu">Kur verisi henüz yok.</p>`;
  aylikOrtalamaCiz(kur && kur.aylik_ortalamalar);
  $("hammaddeIzgara").innerHTML = ((emtia && emtia.kalemler) || []).map(e => emtiaKarti(e, usd && usd.deger)).join("")
    || `<p class="bilgi-notu">Hammadde verisi henüz yok.</p>`;
  const tarih = kur && kur.tcmb_tarih ? `TCMB bülteni: ${gunAdi(kur.tcmb_tarih)}` : "";
  $("gostergeTarih").textContent = tarih;
  $("kurTarih").textContent = tarih;
  ozelCiz();
  analizCiz();
  lisansGrafikCiz();
}

// Son 12 ay TÜFE ve Yİ-ÜFE (yıllık ve aylık %). Kaynak TCMB enflasyon sayfaları (TÜİK verisi).
function enflasyonTablosuCiz(enf) {
  const kap = $("enflasyonTablo"), kalemler = (enf && enf.kalemler) || [];
  const tufe = kalemler.find(k => k.kod === "TUFE"), ufe = kalemler.find(k => k.kod === "UFE");
  if (!tufe || !(tufe.seri || []).length) { kap.innerHTML = `<p class="bilgi-notu">Enflasyon verisi henüz yok.</p>`; return; }
  const ufeAy = Object.fromEntries(((ufe && ufe.seri) || []).map(r => [r[0], r]));
  const satirlar = tufe.seri.slice(-12).reverse();
  const h = v => v == null ? `<td class="bos">–</td>` : `<td>%${sayi(v, 2)}</td>`;
  kap.innerHTML = `<div class="ozel-tablo-kap"><h3>Son 12 ay <small>yüzde değişim</small></h3>
    <div class="tablo-kaydir"><table class="ozel-tablo">
      <thead><tr><th scope="col" class="sol">Ay</th><th scope="col">TÜFE yıllık</th><th scope="col">TÜFE aylık</th><th scope="col">Yİ-ÜFE yıllık</th><th scope="col">Yİ-ÜFE aylık</th></tr></thead>
      <tbody>${satirlar.map(r => { const u = ufeAy[r[0]] || []; return `<tr><th scope="row">${kacis(ayAdi(r[0]))}</th>${h(r[1])}${h(r[2])}${h(u[1])}${h(u[2])}</tr>`; }).join("")}</tbody>
    </table></div>
    <p class="bilgi">TÜFE: tüketici fiyat endeksi. Yİ-ÜFE: yurt içi üretici fiyat endeksi (hammadde ve ara malı maliyetlerine daha yakındır).
    TÜİK her ayın 3'ü civarında açıklar; site ertesi çalışmada TCMB sayfasından alır.</p></div>`;
}

// Bu yılın aylık ortalama kurları (TCMB satış). Ay tamamlanmadıysa "ay başından" olduğu belirtilir.
function aylikOrtalamaCiz(ao) {
  const kap = $("aylikOrtalama");
  if (!ao || !ao.USD || !ao.USD.length) { kap.innerHTML = ""; return; }
  const aylar = ao.USD.map(r => r[0]);
  const bul = (kod, ay) => (ao[kod] || []).find(r => r[0] === ay) || [];
  const buAy = new Date().toISOString().slice(0, 7);
  kap.innerHTML = `<div class="ozel-tablo-kap"><h3>${kacis(aylar[0].slice(0, 4))} aylık ortalama kurlar <small>TCMB döviz satış</small></h3>
    <div class="tablo-kaydir"><table class="ozel-tablo">
      <thead><tr><th scope="col" class="sol">Ay</th><th scope="col">Parite (EUR/USD)</th><th scope="col">USD/TRY</th><th scope="col">EUR/TRY</th><th scope="col">Bülten</th></tr></thead>
      <tbody>${aylar.map(ay => `<tr><th scope="row">${kacis(new Date(ay + "-15T12:00:00").toLocaleDateString("tr-TR", { month: "long" }))}${ay === buAy ? " (ay başından)" : ""}</th>
        <td>${sayi(bul("EURUSD", ay)[1], 4)}</td><td>${sayi(bul("USD", ay)[1], 4)}</td><td>${sayi(bul("EUR", ay)[1], 4)}</td><td>${bul("USD", ay)[2] ?? ""}</td></tr>`).join("")}</tbody>
    </table></div>
    <p class="bilgi">Ortalamalar o aydaki tüm TCMB bültenlerinden hesaplanır; parite, euro ve dolar satış kurlarının oranıdır. Eksik bültenler TCMB arşivinden tamamlanır.</p></div>`;
}

function ozelCiz() {
  const tanimlar = (V.siteAyar && V.siteAyar.ozel_fiyatlar) || [];
  $("ozelKilitle").hidden = !KILIT.veri;
  if (!KILIT.zarf) {
    $("ozelDurum").innerHTML = `<p class="bilgi-notu">Lisanslı fiyat verisi henüz eklenmedi${tanimlar.length
      ? ` (${tanimlar.map(t => kacis(t.ad)).join(", ")})` : ""}. Excel gönderildiğinde burada görünecek.</p>`;
    $("ozelIzgara").innerHTML = ""; $("ozelTablolar").innerHTML = ""; $("ozelTarih").textContent = "";
    return;
  }
  if (!KILIT.veri) {
    $("ozelDurum").innerHTML = `<div class="kilit-cagri"><p>${KILIT_SVG} ${tanimlar.map(t => kacis(t.ad)).join(", ") || "Lisanslı fiyatlar"}
      abonelikle gelen lisanslı verilerdir ve yalnızca parolayla görüntülenir.</p>
      <button type="button" class="dugme" data-kilit-ac>Parola ile görüntüle</button></div>`;
    $("ozelIzgara").innerHTML = ""; $("ozelTablolar").innerHTML = "";
    $("ozelTarih").textContent = KILIT.zarf.guncelleme ? `Veri güncellemesi: ${tarihSaat(KILIT.zarf.guncelleme)}` : "";
    return;
  }
  $("ozelDurum").innerHTML = "";
  $("ozelTarih").textContent = `Veri güncellemesi: ${tarihSaat(KILIT.veri.guncelleme)}`;
  $("ozelIzgara").innerHTML = (KILIT.veri.seriler || []).map(s => ozelKarti({ ...s, ad: ozelAd(s, tanimlar) })).join("") || `<p class="bilgi-notu">Şifreli dosyada seri yok.</p>`;
  $("ozelTablolar").innerHTML = (KILIT.veri.tablolar || []).map(ozelTabloCiz).join("");
}

/* ================= GRAFİK ANALİZİ ================= */
const ANALIZ = { secili: null, ay: 12, endeks: false, tip: null, wdkSutun: null };
const ANALIZ_EN_FAZLA = 6;

function analizSerileri() {
  const { kur, emtia } = V, liste = [];
  ((kur && kur.kurlar) || []).forEach(k => liste.push({ id: "kur:" + k.kod, grup: "Kurlar", ad: k.kod, birim: "", ondalik: 4, aylik: false, seri: k.seri || [] }));
  ((emtia && emtia.kalemler) || []).forEach(e => liste.push({ id: "emtia:" + e.seri, grup: "Hammaddeler", ad: e.ad, birim: e.birim, ondalik: 2,
    aylik: e.siklik === "aylık", seri: e.seri_verisi || [] }));
  ((KILIT.veri && KILIT.veri.seriler) || []).forEach(s => liste.push({ id: "ozel:" + s.kod, grup: "Lisanslı", ad: ozelAd(s, V.siteAyar && V.siteAyar.ozel_fiyatlar), birim: s.birim, ondalik: 2,
    aylik: s.siklik === "aylık", seri: s.seri || [], ozel: true }));
  return liste.filter(s => s.seri.length > 1);
}

function analizKes(s) {
  if (!ANALIZ.ay) return s.seri;
  const d = new Date(zamanDamgasi(s.seri.at(-1)[0]));
  d.setMonth(d.getMonth() - ANALIZ.ay);
  return s.seri.filter(n => zamanDamgasi(n[0]) >= d.getTime());
}

function analizCiz() {
  ANALIZ_GRAFIKLER.length = 0;
  const liste = analizSerileri();
  // ilk açılış: ilk hammadde; kilit kapanınca lisanslı seçimler düşer
  if (!ANALIZ.secili) ANALIZ.secili = new Set([(liste.find(s => s.grup === "Hammaddeler") || liste[0] || {}).id].filter(Boolean));
  ANALIZ.secili = new Set([...ANALIZ.secili].filter(id => liste.some(s => s.id === id)));
  if (!ANALIZ.secili.size && liste.length) ANALIZ.secili.add(liste[0].id);
  $("analizSeriler").innerHTML = [...new Set(liste.map(s => s.grup))].map(g => `<div class="seri-grup"><span class="seri-grup-ad">${g}</span>${
    liste.filter(s => s.grup === g).map(s => `<button type="button" data-analiz-seri="${kacis(s.id)}" aria-pressed="${ANALIZ.secili.has(s.id)}">${
      s.ozel ? KILIT_SVG + " " : ""}${kacis(s.ad)}</button>`).join("")}</div>`).join("") || `<p class="bilgi-notu">Grafik için veri yok.</p>`;
  document.querySelectorAll("[data-analiz-ay]").forEach(b => b.setAttribute("aria-pressed", String(Number(b.dataset.analizAy) === ANALIZ.ay)));
  const secili = liste.filter(s => ANALIZ.secili.has(s.id));
  const zorunlu = secili.length > 1, kutu = $("analizEndeks");
  kutu.checked = zorunlu || ANALIZ.endeks; kutu.disabled = zorunlu;
  $("analizGrafik").innerHTML = secili.length
    ? buyukGrafik(secili.map(s => ({ ad: s.ad, seri: analizKes(s) })), { ondalik: secili.length === 1 ? secili[0].ondalik : 2, endeks100: kutu.checked, aylik: secili.every(s => s.aylik) })
    : "";
  const yz = v => v == null ? `<td class="bos">–</td>` : `<td class="${v > 0 ? "artis" : v < 0 ? "dusus" : ""}">${v > 0 ? "+" : ""}${sayi(v, 1)}%</td>`;
  $("analizTablo").innerHTML = secili.length ? `<thead><tr><th scope="col" class="sol">Seri</th><th scope="col">Son</th><th scope="col">1 ay</th>
      <th scope="col">3 ay</th><th scope="col">12 ay</th><th scope="col">12 ay en düşük</th><th scope="col">12 ay en yüksek</th><th scope="col">12 ay ortalama</th></tr></thead>
    <tbody>${secili.map(s => {
      const d = degisimTablosu(s.seri, s.aylik);
      return `<tr><th scope="row">${kacis(s.ad)}${s.birim ? ` <small>${kacis(s.birim)}</small>` : ""}</th><td>${sayi(d.son, s.ondalik)}</td>${yz(d.d1)}${yz(d.d3)}${yz(d.d12)}
        <td>${sayi(d.enDusuk, s.ondalik)}</td><td>${sayi(d.enYuksek, s.ondalik)}</td><td>${sayi(d.ort, s.ondalik)}</td></tr>`;
    }).join("")}</tbody>` : "";
  $("analizNot").textContent = (zorunlu ? "Birden fazla seri seçildiği için her seri dönem başında 100 kabul edilerek karşılaştırılır. " : "") +
    `En fazla ${ANALIZ_EN_FAZLA} seri seçilebilir. Kurlarda son 90 TCMB bülteni vardır; yeterli geçmiş yoksa değişim “–” görünür. Değişim tablosu dönem seçiminden bağımsızdır.`;
}

// Lisanslı grafikler (yalnızca kilit açıkken): WDK endeksi değişim çubukları ve tip fiyatları çizgileri
function lisansGrafikCiz() {
  const tablolar = (KILIT.veri && KILIT.veri.tablolar) || [];
  const wdk = tablolar.find(t => /^WDK/i.test(t.kod)), wdkKap = $("wdkGrafik");
  const sayisal = (t, i) => (t.satirlar || []).some(r => typeof r[i] === "number");
  if (wdk) {
    const yuzdeSut = wdk.sutunlar.map((ad, i) => [ad, i]).filter(([ad, i]) => i && /%/.test(ad) && sayisal(wdk, i));
    if (!yuzdeSut.some(([, i]) => i === ANALIZ.wdkSutun)) ANALIZ.wdkSutun = yuzdeSut.length ? yuzdeSut.at(-1)[1] : null;
    const satirlar = ANALIZ.wdkSutun == null ? [] : wdk.satirlar.filter(r => typeof r[ANALIZ.wdkSutun] === "number")
      .map(r => [r[0], r[ANALIZ.wdkSutun]]).sort((a, b) => b[1] - a[1]);
    wdkKap.hidden = !satirlar.length;
    wdkKap.innerHTML = satirlar.length ? `<div class="kart-bas"><h2>${kacis(wdk.ad)}</h2><span class="s">değişim, büyükten küçüğe</span>${yuzdeSut.length > 1
      ? `<div class="filtre" role="group" aria-label="Karşılaştırma dönemi">${yuzdeSut.map(([ad, i]) =>
        `<button type="button" data-wdk-sutun="${i}" aria-pressed="${i === ANALIZ.wdkSutun}">${kacis(ad.replace(/\s*%$/, ""))}</button>`).join("")}</div>` : ""}</div>
      <div class="ic">${cubukGrafik(satirlar)}<p class="bilgi">Artış maliyet artışı (kırmızı), düşüş maliyet düşüşü (yeşil) renginde.</p></div>` : "";
  } else { wdkKap.hidden = true; wdkKap.innerHTML = ""; }
  const tipler = tablolar.filter(t => /^TIP_/i.test(t.kod)), tipKap = $("tipGrafik");
  if (tipler.length) {
    if (!tipler.some(t => t.kod === ANALIZ.tip)) ANALIZ.tip = tipler[0].kod;
    const t = tipler.find(x => x.kod === ANALIZ.tip);
    const sutunlar = t.sutunlar.map((ad, i) => [ad, i]).filter(([ad, i]) => i && !/%|fark|değişim/i.test(ad) && sayisal(t, i));
    const seriler = t.satirlar.map(r => ({ ad: String(r[0]), seri: sutunlar.map(([ad, i]) => [ad, typeof r[i] === "number" ? r[i] : null]) }));
    tipKap.hidden = false;
    tipKap.innerHTML = `<div class="kart-bas"><h2>Tip fiyatları</h2>${t.birim ? `<span class="s">${kacis(t.birim)}</span>` : ""}
      <div class="filtre" role="group" aria-label="Kauçuk grubu">${tipler.map(x =>
        `<button type="button" data-tip="${kacis(x.kod)}" aria-pressed="${x.kod === ANALIZ.tip}">${kacis((x.ad || x.kod).split(" ")[0])}</button>`).join("")}</div></div>
      <div class="ic">${buyukGrafik(seriler, { etiketler: sutunlar.map(([ad]) => ad), ondalik: sutunlar.length ? ((t.ondalik || [])[sutunlar[0][1]] ?? 2) : 2, yukseklik: 300 })}
      <p class="bilgi">Bir tipi gizlemek ya da göstermek için adına tıklayın.</p></div>`;
  } else { tipKap.hidden = true; tipKap.innerHTML = ""; }
}

document.addEventListener("click", e => {
  const el = e.target.closest("[data-grafik-gun],[data-kilit-ac],[data-analiz-seri],[data-analiz-ay],[data-wdk-sutun],[data-tip],button");
  if (!el) return;
  if (el.dataset.grafikGun) {
    GRAFIK_GUN = Number(el.dataset.grafikGun);
    document.querySelectorAll("[data-grafik-gun]").forEach(b => b.setAttribute("aria-pressed", String(b === el)));
    try { localStorage.setItem("kg_grafik_gun", String(GRAFIK_GUN)); } catch (_) { /* depolama kapalı olabilir */ }
    return ciz();
  }
  if (el.dataset.analizSeri) {
    const id = el.dataset.analizSeri, S = ANALIZ.secili;
    if (S.has(id)) { if (S.size > 1) S.delete(id); } else if (S.size < ANALIZ_EN_FAZLA) S.add(id);
    return analizCiz(), lisansGrafikCiz();
  }
  if (el.dataset.analizAy) { ANALIZ.ay = Number(el.dataset.analizAy); return analizCiz(), lisansGrafikCiz(); }
  if (el.dataset.wdkSutun) { ANALIZ.wdkSutun = Number(el.dataset.wdkSutun); return analizCiz(), lisansGrafikCiz(); }
  if (el.dataset.tip) { ANALIZ.tip = el.dataset.tip; return analizCiz(), lisansGrafikCiz(); }
  if (el.dataset.kilitAc !== undefined) {
    kilitFormuCiz("ozelKilit", ciz);
    return $("lisansli").scrollIntoView({ block: "start" });
  }
  if (el.id === "ozelKilitle") { kilidiKapat(); return ciz(); }
  if (el.id === "yazdir") return window.print();
});
["anaGostergeler", "kurIzgara", "hammaddeIzgara", "ozelIzgara"].forEach(id => grafikOlaylari($(id)));
["analizGrafik", "tipGrafik"].forEach(id => analizOlaylari($(id)));
$("analizEndeks").addEventListener("change", e => { ANALIZ.endeks = e.target.checked; analizCiz(); lisansGrafikCiz(); });

(async function () {
  const bugun = new Date();
  $("tarih").innerHTML = `<strong>${bugun.toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" })}</strong>` +
    bugun.toLocaleDateString("tr-TR", { weekday: "long" });
  donemDugmeleri();
  const [kur, emtia, siteAyar, enf] = await Promise.allSettled(["kurlar.json", "emtia.json", "site_ayar.json", "enflasyon.json"].map(jsonGetir));
  const deger = s => s.status === "fulfilled" ? s.value : null;
  Object.assign(V, { kur: deger(kur), emtia: deger(emtia), siteAyar: deger(siteAyar), enf: deger(enf) });
  await ozelZarfYukle(V.siteAyar);
  if (KILIT.zarf) await kayitliAnahtarlaAc();
  ciz();
  if (V.kur && V.kur.guncelleme) durumYaz(`Güncel · ${tarihSaat(V.kur.guncelleme)}`,
    `Son güncelleme: ${tarihSaat(V.kur.guncelleme)}. Hafta içi her gün 07:00, 12:00 ve 17:00 civarında kendiliğinden güncellenir.`);
  else durumYaz("Veriler yüklenemedi", "Kur verisi yüklenemedi.", true);
  $("piyasaNot").textContent = "Kurlar TCMB'nin gösterge niteliğindeki döviz satış kurlarıdır; değişim bir önceki bültene göredir. " +
    "EUR/USD, TCMB euro ve dolar satış kurlarından hesaplanır. Aylık ortalamalar TCMB bültenlerinden hesaplanır (eksik günler TCMB arşivinden tamamlanır). " +
    "Hammadde göstergeleri Dünya Bankası (Pink Sheet) ve FRED'den alınır ve kaynağına göre gecikmeli yayımlanır; yön göstergesi olarak kullanın. " +
    "Enflasyon (TÜFE, Yİ-ÜFE) TÜİK verisidir; TCMB sayfasından alınır, kartta değişim önceki aya göre yüzde puandır. " +
    "TSR20 ve RSS3, SGX/SICOM en yakın vade kontratının aylık ortalamasıdır. TL/kg karşılıkları bugünkü dolar kuruyla hesaplanan yaklaşık değerlerdir. " +
    "Lisanslı fiyatlar (kilit simgeli) şirket aboneliğinden gelir, parolayla görüntülenir ve paylaşılmamalıdır.";
})();
