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
  $("hammaddeIzgara").innerHTML = ((emtia && emtia.kalemler) || []).map(e => emtiaKarti(e, usd && usd.deger)).join("")
    || `<p class="bilgi-notu">Hammadde verisi henüz yok.</p>`;
  const tarih = kur && kur.tcmb_tarih ? `TCMB bülteni: ${gunAdi(kur.tcmb_tarih)}` : "";
  $("gostergeTarih").textContent = tarih;
  $("kurTarih").textContent = tarih;
  ozelCiz();
}

function ozelCiz() {
  const tanimlar = (V.siteAyar && V.siteAyar.ozel_fiyatlar) || [];
  $("ozelKilitle").hidden = !KILIT.veri;
  if (!KILIT.zarf) {
    $("ozelDurum").innerHTML = `<p class="bilgi-notu">Lisanslı fiyat verisi henüz eklenmedi${tanimlar.length
      ? ` (${tanimlar.map(t => kacis(t.ad)).join(", ")})` : ""}. Excel gönderildiğinde burada görünecek.</p>`;
    $("ozelIzgara").innerHTML = ""; $("ozelTarih").textContent = "";
    return;
  }
  if (!KILIT.veri) {
    $("ozelDurum").innerHTML = `<div class="kilit-cagri"><p>🔒 ${tanimlar.map(t => kacis(t.ad)).join(", ") || "Lisanslı fiyatlar"}
      abonelikle gelen lisanslı verilerdir ve yalnızca parolayla görüntülenir.</p>
      <button type="button" class="dugme" data-kilit-ac>Parola ile görüntüle</button></div>`;
    $("ozelIzgara").innerHTML = "";
    $("ozelTarih").textContent = KILIT.zarf.guncelleme ? `Veri güncellemesi: ${tarihSaat(KILIT.zarf.guncelleme)}` : "";
    return;
  }
  $("ozelDurum").innerHTML = "";
  $("ozelTarih").textContent = `Veri güncellemesi: ${tarihSaat(KILIT.veri.guncelleme)}`;
  $("ozelIzgara").innerHTML = (KILIT.veri.seriler || []).map(ozelKarti).join("") || `<p class="bilgi-notu">Şifreli dosyada seri yok.</p>`;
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
  $("guncellemeBilgisi").textContent = V.kur && V.kur.guncelleme
    ? `Son güncelleme: ${tarihSaat(V.kur.guncelleme)}. Hafta içi her gün 07:00, 12:00 ve 17:00 civarında kendiliğinden güncellenir.`
    : "Veriler yüklenemedi.";
  $("piyasaNot").textContent = "Kurlar TCMB'nin gösterge niteliğindeki döviz satış kurlarıdır; değişim bir önceki bültene göredir. " +
    "EUR/USD, TCMB euro ve dolar satış kurlarından hesaplanır. Aylık ortalamalar TCMB bültenlerinden hesaplanır (eksik günler TCMB arşivinden tamamlanır). " +
    "Hammadde göstergeleri Dünya Bankası (Pink Sheet) ve FRED'den alınır ve kaynağına göre gecikmeli yayımlanır; yön göstergesi olarak kullanın. " +
    "TSR20 ve RSS3, SGX/SICOM en yakın vade kontratının aylık ortalamasıdır. TL/kg karşılıkları bugünkü dolar kuruyla hesaplanan yaklaşık değerlerdir. " +
    "Lisanslı fiyatlar (🔒) şirket aboneliğinden gelir, parolayla görüntülenir ve paylaşılmamalıdır.";
})();
