/* =============================================================
   Kauçuk Gündemi — Fiyatlar sayfası (fiyatlar.html)
   Kurlar, hammaddeler ve lisanslı (şifreli) fiyatlar. Ortak kod: assets/ortak.js.
   ============================================================= */
"use strict";

const V = { siteAyar: null, kur: null, emtia: null };

function ciz() {
  GRAFIKLER.length = 0;
  const { siteAyar, kur, emtia } = V;
  anaGostergeleriCiz("anaGostergeler", siteAyar, kur, emtia, KILIT.veri, !!KILIT.zarf);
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
  $("ozelIzgara").innerHTML = (KILIT.veri.seriler || []).map(ozelKarti).join("") || `<p class="bilgi-notu">Şifreli dosyada seri yok.</p>`;
  $("ozelTablolar").innerHTML = (KILIT.veri.tablolar || []).map(ozelTabloCiz).join("");
}

document.addEventListener("click", e => {
  const el = e.target.closest("[data-grafik-gun],[data-kilit-ac],button");
  if (!el) return;
  if (el.dataset.grafikGun) {
    GRAFIK_GUN = Number(el.dataset.grafikGun);
    document.querySelectorAll("[data-grafik-gun]").forEach(b => b.setAttribute("aria-pressed", String(b === el)));
    try { localStorage.setItem("kg_grafik_gun", String(GRAFIK_GUN)); } catch (_) { /* depolama kapalı olabilir */ }
    return ciz();
  }
  if (el.dataset.kilitAc !== undefined) {
    kilitFormuCiz("ozelKilit", ciz);
    return $("lisansli").scrollIntoView({ block: "start" });
  }
  if (el.id === "ozelKilitle") { kilidiKapat(); return ciz(); }
  if (el.id === "yazdir") return window.print();
});
["anaGostergeler", "kurIzgara", "hammaddeIzgara", "ozelIzgara"].forEach(id => grafikOlaylari($(id)));

(async function () {
  const bugun = new Date();
  $("tarih").innerHTML = `<strong>${bugun.toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" })}</strong>` +
    bugun.toLocaleDateString("tr-TR", { weekday: "long" });
  document.querySelectorAll("[data-grafik-gun]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.grafikGun === String(GRAFIK_GUN))));
  const [kur, emtia, siteAyar] = await Promise.allSettled(["kurlar.json", "emtia.json", "site_ayar.json"].map(jsonGetir));
  const deger = s => s.status === "fulfilled" ? s.value : null;
  Object.assign(V, { kur: deger(kur), emtia: deger(emtia), siteAyar: deger(siteAyar) });
  await ozelZarfYukle(V.siteAyar);
  if (KILIT.zarf) await kayitliAnahtarlaAc();
  ciz();
  if (V.kur && V.kur.guncelleme) durumYaz(`Güncel · ${tarihSaat(V.kur.guncelleme)}`,
    `Son güncelleme: ${tarihSaat(V.kur.guncelleme)}. Hafta içi her gün 07:00, 12:00 ve 17:00 civarında kendiliğinden güncellenir.`);
  else durumYaz("Veriler yüklenemedi", "Kur verisi yüklenemedi.", true);
  $("piyasaNot").textContent = "Kurlar TCMB'nin gösterge niteliğindeki döviz satış kurlarıdır; değişim bir önceki bültene göredir. " +
    "EUR/USD, TCMB euro ve dolar satış kurlarından hesaplanır. Aylık ortalamalar TCMB bültenlerinden hesaplanır (eksik günler TCMB arşivinden tamamlanır). " +
    "Hammadde göstergeleri Dünya Bankası (Pink Sheet) ve FRED'den alınır ve kaynağına göre gecikmeli yayımlanır; yön göstergesi olarak kullanın. " +
    "TSR20 ve RSS3, SGX/SICOM en yakın vade kontratının aylık ortalamasıdır. TL/kg karşılıkları bugünkü dolar kuruyla hesaplanan yaklaşık değerlerdir. " +
    "Lisanslı fiyatlar (kilit simgeli) şirket aboneliğinden gelir, parolayla görüntülenir ve paylaşılmamalıdır.";
})();
