/* =============================================================
   Kauçuk Gündemi — ortak betik (index.html ve fiyatlar.html)
   Yardımcılar, grafik, piyasa kartları, ana göstergeler ve lisanslı fiyatların parolayla çözülmesi.
   Şifre biçimi kg/ozel.py ile aynıdır: PBKDF2-SHA256 -> AES-GCM-256.
   ============================================================= */
"use strict";
/* Üst menüdeki güncelleme durumu: kısa metin görünür, uzun açıklama ipucu ve ekran okuyucu için */
function durumYaz(kisa, uzun, bayat = false) {
  const el = document.getElementById("guncellemeBilgisi");
  if (!el) return;
  el.textContent = kisa;
  el.title = uzun || kisa;
  el.setAttribute("aria-label", uzun || kisa);
  el.parentElement.classList.toggle("bayat", bayat);
}
const KILIT_SVG = '<svg class="ik" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>';

const GUN = 864e5;
const $ = id => document.getElementById(id);
const kacis = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const guvenliUrl = u => /^https?:\/\//i.test(u || "") ? u : "#";
const sayi = (v, h = 2) => v == null ? "—" : Number(v).toLocaleString("tr-TR", { minimumFractionDigits: h, maximumFractionDigits: h });
const yuzde = d => d == null ? "" : `<span class="${d > 0 ? "artis" : d < 0 ? "dusus" : ""}">${d > 0 ? "+" : ""}${sayi(d, 2)}%</span>`;
const gunAdi = ymd => ymd ? new Date(ymd.slice(0, 10) + "T12:00:00").toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" }) : "";
const ayAdi = ym => ym ? new Date(ym.slice(0, 7) + "-15T12:00:00").toLocaleDateString("tr-TR", { month: "long", year: "numeric" }) : "";
function tarihSaat(isoStr) {
  if (!isoStr) return "—";
  const t = new Date(isoStr);
  return t.toLocaleDateString("tr-TR", { day: "numeric", month: "long" }) + " " +
         t.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
}

async function jsonGetir(yol) {
  const r = await fetch(`${yol.includes("/") ? yol : "data/" + yol}?v=${Date.now()}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${yol}: ${r.status}`);
  return r.json();
}

/* ================= GRAFİK ================= */
// Kütüphanesiz çizgi grafik. Üzerine gelince (ya da dokununca / klavyeyle ok tuşları) o noktanın tarihi ve değeri görünür.
const GRAFIKLER = [];
let GRAFIK_GUN = 30;          // 30 ya da 90 gün
try { GRAFIK_GUN = localStorage.getItem("kg_grafik_gun") === "90" ? 90 : 30; } catch (_) { /* depolama kapalı olabilir */ }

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
      <polyline points="${p}" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>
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
// Bir kapsayıcıdaki tüm grafiklere fare/dokunma/klavye olaylarını bağlar (bir kez çağrılır).
function grafikOlaylari(kap) {
  if (!kap) return;
  kap.addEventListener("pointermove", e => {
    const g0 = e.target.closest(".grafik");
    if (!g0) return;
    const g = GRAFIKLER[Number(g0.dataset.grafik)], r = g0.getBoundingClientRect();
    if (g && r.width) grafikGoster(g0, Math.round((e.clientX - r.left) / r.width * (g.seri.length - 1)));
  });
  kap.addEventListener("pointerleave", () => kap.querySelectorAll(".grafik").forEach(grafikGizle), true);
  kap.addEventListener("focusout", e => { if (e.target.closest(".grafik")) grafikGizle(e.target.closest(".grafik")); });
  kap.addEventListener("keydown", e => {
    const g0 = e.target.closest(".grafik");
    if (!g0 || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
    e.preventDefault();
    const son = GRAFIKLER[Number(g0.dataset.grafik)].seri.length - 1;
    const i = g0.dataset.i === undefined ? son : Number(g0.dataset.i);
    grafikGoster(g0, { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: son }[e.key]);
  });
}

// Seçilen döneme göre seri: günlük seriler son N gözlem, aylık seriler 30 günde 12 ay, 90 günde 24 ay
const donemSeri = (seri, aylik) => (seri || []).slice(-(aylik ? (GRAFIK_GUN === 30 ? 12 : 24) : GRAFIK_GUN));
function donemDugmeleri() {
  document.querySelectorAll("[data-grafik-gun]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.grafikGun === String(GRAFIK_GUN))));
}
const degisimHesapla = seri => (seri && seri.length > 1 && seri.at(-2)[1]) ? (seri.at(-1)[1] / seri.at(-2)[1] - 1) * 100 : null;

/* ================= KARTLAR ================= */
const bultenNotu = n => n ? ` <span title="Ortalamaya giren TCMB bülteni sayısı">(${n} bülten)</span>` : "";

function donusumSatiri(e, usdTry) {
  // ¢/lb ya da $/kg -> $/ton ve TL/kg (1 lb = 0,45359237 kg)
  if (e.deger == null || !["cent_lb", "usd_kg"].includes(e.donusum)) return "";
  const usdKg = e.donusum === "usd_kg" ? e.deger : e.deger / 100 / 0.45359237;
  return `<div class="donusum">≈ ${sayi(usdKg * 1000, 0)} $/ton${usdTry ? `, ≈ ${sayi(usdKg * usdTry, 2)} TL/kg (bugünkü kurla)` : ""}</div>`;
}

const yonSinifi = d => d > 0 ? " yukari" : d < 0 ? " asagi" : "";

function kurKarti(x) {
  return `<div class="piyasa${yonSinifi(x.degisim_yuzde)}">
    <div class="ad"><span>${kacis(x.kod)}</span><span>${kacis(x.ad)}</span></div>
    <div class="deger">${sayi(x.deger, 4)}</div>
    <div class="degisim">${degRozet(x.degisim_yuzde)} <span class="soluk-not">önceki bültene göre</span></div>
    ${grafik(donemSeri(x.seri), 4)}
    <div class="alt">${x.ay_ort != null ? `${ayAdi(x.ay)} (ay başından): ${sayi(x.ay_ort, 4)}${bultenNotu(x.ay_bulten)}` : ""}${x.onceki_ay_ort != null ? `<br>${ayAdi(x.onceki_ay)} ortalaması: ${sayi(x.onceki_ay_ort, 4)}${bultenNotu(x.onceki_ay_bulten)}` : ""}<br>Grafik: son ${Math.min(GRAFIK_GUN, (x.seri || []).length)} TCMB bülteni</div>
  </div>`;
}

function emtiaKarti(e, usdTry) {
  const aylik = e.siklik === "aylık";
  return `<div class="piyasa${yonSinifi(e.degisim_yuzde)}">
    <div class="ad"><span>${kacis(e.ad)}</span><span>${aylik ? "aylık" : "günlük"}</span></div>
    <div class="deger">${sayi(e.deger, 2)}<small>${kacis(e.birim || "")}</small></div>
    <div class="degisim">${degRozet(e.degisim_yuzde)} <span class="soluk-not">${aylik ? "önceki aya göre" : "önceki güne göre"}</span></div>
    ${donusumSatiri(e, usdTry)}
    ${grafik(donemSeri(e.seri_verisi, aylik), 2, aylik)}
    <div class="alt">Son veri: ${aylik ? ayAdi(e.tarih) : gunAdi(e.tarih)}${e.aciklama ? `<br>${kacis(e.aciklama)}` : ""}
      ${e.hata ? `<br><span class="hata">Son güncelleme başarısız; önceki değer gösteriliyor.</span>` : ""}</div>
  </div>`;
}

function ozelKarti(s) {
  const son = (s.seri || []).at(-1) || [], aylik = s.siklik === "aylık", d = degisimHesapla(s.seri);
  return `<div class="piyasa ozel-kart${yonSinifi(d)}">
    <div class="ad"><span>${kacis(s.ad)} <span class="kilit-rozet" title="Lisanslı veri">${KILIT_SVG}<span class="gizli">Lisanslı veri</span></span></span></div>
    <div class="deger">${sayi(son[1], 2)}<small>${kacis(s.birim || "")}</small></div>
    <div class="degisim">${degRozet(d)} <span class="soluk-not">${aylik ? "önceki aya göre" : "önceki değere göre"}</span></div>
    ${grafik(donemSeri(s.seri, aylik), 2, aylik)}
    <div class="alt">Son veri: ${aylik ? ayAdi(son[0]) : gunAdi(son[0])}</div>
  </div>`;
}

// Lisanslı tablo (WDK endeksi, tip fiyat listeleri). t: {kod, ad, birim, not, sutunlar, satirlar, ondalik[], renkli[], vurgulu[]}
function ozelTabloCiz(t) {
  const ondalik = t.ondalik || [], renkli = new Set(t.renkli || []), vurgulu = new Set(t.vurgulu || []);
  const hucre = (v, i) => {
    if (i === 0) return `<th scope="row">${kacis(v)}</th>`;
    if (v === null || v === undefined || v === "") return `<td class="bos">–</td>`;
    if (typeof v !== "number") return `<td>${kacis(v)}</td>`;
    const metin = sayi(v, ondalik[i] ?? 0);
    return `<td${renkli.has(i) ? ` class="${v > 0 ? "artis" : v < 0 ? "dusus" : ""}"` : ""}>${renkli.has(i) && v > 0 ? "+" : ""}${metin}</td>`;
  };
  return `<div class="ozel-tablo-kap">
    <h3>${kacis(t.ad)} <span class="kilit-rozet" title="Lisanslı veri">${KILIT_SVG}<span class="gizli">Lisanslı veri</span></span>${t.birim ? ` <small>${kacis(t.birim)}</small>` : ""}</h3>
    <div class="tablo-kaydir"><table class="ozel-tablo">
      <thead><tr>${t.sutunlar.map((s, i) => `<th scope="col"${i ? "" : ' class="sol"'}>${kacis(s)}</th>`).join("")}</tr></thead>
      <tbody>${(t.satirlar || []).map(r => `<tr${vurgulu.has(r[0]) ? ' class="vurgulu"' : ""}>${r.map(hucre).join("")}</tr>`).join("")}</tbody>
    </table></div>
    ${t.not ? `<p class="bilgi">${kacis(t.not)}</p>` : ""}
  </div>`;
}

/* ================= ANA GÖSTERGELER ================= */
// Lisanslı serinin sitede gösterilen adı: kaynaklar.yaml > ozel_fiyatlar > ad (şifreli dosyadaki ad eski kalabilir)
function ozelAd(s, tanimlar) {
  const t = (tanimlar || []).find(x => x.kod === s.kod);
  return (t && t.ad) || s.ad;
}

// Kod: kur (USD/TRY), emtia seri kodu (DCOILBRENTEU) ya da lisanslı seri kodu (ICIS_BDE). Sıra kaynaklar.yaml > ana_gostergeler.
function gostergeBul(kod, kur, emtia, ozelVeri, ozelTanim) {
  const k = ((kur && kur.kurlar) || []).find(x => x.kod === kod);
  if (k) return { ad: k.kod, alt: "TCMB", deger: k.deger, ondalik: 4, birim: "", degisim: k.degisim_yuzde, tarih: k.seri?.at(-1)?.[0], seri: k.seri };
  const e = ((emtia && emtia.kalemler) || []).find(x => x.seri === kod);
  if (e) return { ad: e.ad, alt: e.siklik, deger: e.deger, ondalik: 2, birim: e.birim, degisim: e.degisim_yuzde, tarih: e.tarih, seri: e.seri_verisi, aylik: e.siklik === "aylık" };
  const tanim = (ozelTanim || []).find(x => x.kod === kod);
  const s = ((ozelVeri && ozelVeri.seriler) || []).find(x => x.kod === kod);
  if (s) return { ad: ozelAd(s, ozelTanim), alt: "", deger: s.seri?.at(-1)?.[1], ondalik: 2, birim: s.birim, degisim: degisimHesapla(s.seri),
                  tarih: s.seri?.at(-1)?.[0], seri: s.seri, ozel: true, aylik: s.siklik === "aylık" };
  if (tanim) return { ad: tanim.ad, alt: "", birim: "", ozel: true, kilitli: true };   // lisanslı: adın yanına ek yazı yok
  return null;
}

// Değişim rozeti: fiyat artışı maliyet artışıdır (kırmızı), düşüşü yeşil; yön ok ve metinle de verilir (yalnız renk değil).
const kisaTarih = (t, aylik) => aylik
  ? new Date(t.slice(0, 7) + "-15T12:00:00").toLocaleDateString("tr-TR", { month: "short", year: "numeric" })
  : new Date(t.slice(0, 10) + "T12:00:00").toLocaleDateString("tr-TR", { day: "numeric", month: "short" });
function degRozet(d) {
  if (d == null) return "<span></span>";
  const yon = d > 0 ? "yukari" : d < 0 ? "asagi" : "";
  return `<span class="deg ${yon}">${d > 0 ? "▲" : d < 0 ? "▼" : "■"} ${sayi(Math.abs(d), 2)}%<span class="gizli">${d > 0 ? " artış" : d < 0 ? " düşüş" : " değişmedi"}</span></span>`;
}

// Enflasyon (TCMB: TÜFE, Yİ-ÜFE): yıllık % büyük, değişim önceki aya göre "puan" olarak (yüzde değişim değil).
function puanRozet(d) {
  if (d == null) return "<span></span>";
  const yon = d > 0 ? "yukari" : d < 0 ? "asagi" : "";
  return `<span class="deg ${yon}">${d > 0 ? "▲" : d < 0 ? "▼" : "■"} ${sayi(Math.abs(d), 2)} puan<span class="gizli">${d > 0 ? " arttı" : d < 0 ? " azaldı" : " değişmedi"}</span></span>`;
}
const enfSeri = (k, alan = 1) => (k.seri || []).filter(r => r[alan] != null).map(r => [r[0] + "-01", r[alan]]);

function enflasyonKarti(enf) {
  const kalemler = ((enf && enf.kalemler) || []).filter(k => k.yillik != null);
  if (!kalemler.length) return "";
  const yarim = k => {
    const d = k.onceki_yillik != null ? k.yillik - k.onceki_yillik : null;
    return `<div class="enf-yarim${yonSinifi(d)}">
      <div class="ad"><span>${kacis(k.ad)} <small>yıllık</small></span><small>${kacis(ayAdi(k.ay))}</small></div>
      <div class="d sayi">%${sayi(k.yillik, 2)}</div>
      <div class="alt">${puanRozet(d)}<span>aylık %${sayi(k.aylik, 2)}</span></div>
      ${grafik(enfSeri(k).slice(-24), 2, true, 200, 38)}
      ${k.hata ? `<div class="hata">Son güncelleme başarısız; önceki değer gösteriliyor.</div>` : ""}
    </div>`;
  };
  return `<div class="k enf" role="group" aria-label="Enflasyon">
    <div class="enf-baslik"><span>Enflasyon</span><small>TÜİK verisi, TCMB · değişim önceki aya göre · grafik son 24 ay</small></div>
    <div class="enf-govde">${kalemler.map(yarim).join("")}</div>
  </div>`;
}

function anaGostergeleriCiz(kapId, siteAyar, kur, emtia, ozelVeri, zarfVar, enf) {
  const kap = $(kapId);
  if (!kap) return;
  const kodlar = (siteAyar && siteAyar.ana_gostergeler && siteAyar.ana_gostergeler.length)
    ? siteAyar.ana_gostergeler : ["USD/TRY", "EUR/TRY", "EUR/USD", "DCOILBRENTEU"];
  const altYazi = g => g.ozel ? "" : [g.birim, g.alt].filter(Boolean).join(" · ");
  kap.innerHTML = kodlar.map(kod => {
    if (kod === "ENFLASYON") return enflasyonKarti(enf);
    const g = gostergeBul(kod, kur, emtia, ozelVeri, siteAyar && siteAyar.ozel_fiyatlar);
    if (!g) return "";
    if (g.kilitli) {
      return `<div class="k kil">
        <div class="ad"><span title="${kacis(g.ad)}">${kacis(g.ad)}</span><small>${kacis(altYazi(g))}</small></div>
        <div class="d">${!KILIT.yuklendi ? "Yükleniyor…" : zarfVar
          ? `<button type="button" class="kilit-dugme" data-kilit-ac>${KILIT_SVG}Parola ile görüntüle</button>` : `${KILIT_SVG} Veri bekleniyor`}</div>
        <div class="alt"><span>Lisanslı veri</span></div>
      </div>`;
    }
    const yon = g.degisim > 0 ? " yukari" : g.degisim < 0 ? " asagi" : "";
    return `<div class="k${yon}${g.ozel ? " ozel" : ""}">
      <div class="ad"><span title="${kacis(g.ad)}">${kacis(g.ad)}${g.ozel ? ` <span class="kilit-rozet" title="Lisanslı veri">${KILIT_SVG}<span class="gizli">Lisanslı veri</span></span>` : ""}</span><small>${kacis(altYazi(g))}</small></div>
      <div class="d sayi">${sayi(g.deger, g.ondalik)}${g.ozel && g.birim ? `<small>${kacis(g.birim)}</small>` : ""}</div>
      <div class="alt">${degRozet(g.degisim)}<span>${g.tarih ? kisaTarih(g.tarih, g.aylik) : ""}</span></div>
      ${grafik(donemSeri(g.seri, !!g.aylik), g.ondalik, !!g.aylik, 200, 38)}
    </div>`;
  }).join("");
}

/* ================= LİSANSLI FİYATLAR (ŞİFRELİ) ================= */
const KILIT = { zarf: null, veri: null, yuklendi: false };
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));

async function ozelZarfYukle(siteAyar) {
  if (siteAyar && siteAyar.ozel_var === false) { KILIT.zarf = null; KILIT.yuklendi = true; return null; }
  try {
    const r = await fetch(`ozel/fiyatlar.json?v=${Date.now()}`, { cache: "no-store" });
    KILIT.zarf = r.ok ? await r.json() : null;
  } catch (_) { KILIT.zarf = null; }
  KILIT.yuklendi = true;
  return KILIT.zarf;
}

async function zarfiCoz(anahtar) {
  const z = KILIT.zarf;
  const duz = await crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(z.iv) }, anahtar, b64(z.veri));
  return JSON.parse(new TextDecoder().decode(duz));
}

// Zarfın kimliği: yeniden şifrelenince değişir (hatırlanan anahtar o zaman geçersiz sayılır).
const zarfKimlik = z => z.surum >= 2 ? z.iv : z.tuz;

async function parolaAnahtari(parola, tuz, tur, kullanim) {
  const temel = await crypto.subtle.importKey("raw", new TextEncoder().encode(parola), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt: b64(tuz), iterations: Number(tur) },
    temel, { name: "AES-GCM", length: 256 }, true, kullanim);
}

// surum 2: ana anahtar her parola için ayrı yuvada sarılı (sahip, müdür). surum 1: parolanın anahtarı veriyi doğrudan açar.
async function anaAnahtar(z, parola) {
  if (!(z.surum >= 2)) return parolaAnahtari(parola, z.tuz, z.tur, ["decrypt"]);
  for (const y of z.anahtarlar || []) {
    try {
      const k = await parolaAnahtari(parola, y.tuz, z.tur, ["decrypt"]);
      const ham = await crypto.subtle.decrypt({ name: "AES-GCM", iv: b64(y.iv) }, k, b64(y.sarili));
      return crypto.subtle.importKey("raw", ham, "AES-GCM", true, ["decrypt"]);
    } catch (_) { /* bu yuva değil */ }
  }
  throw new Error("Parola yanlış");
}

// Parolayla aç. Başarılıysa anahtar bu sekme kapanana kadar hatırlanır (parolanın kendisi saklanmaz).
async function kilidiAc(parola) {
  const z = KILIT.zarf;
  if (!z || !crypto.subtle) throw new Error("Şifreli veri yok ya da tarayıcı desteklemiyor");
  const anahtar = await anaAnahtar(z, parola);
  KILIT.veri = await zarfiCoz(anahtar);            // yanlış parolada hata fırlatır
  try {
    const ham = new Uint8Array(await crypto.subtle.exportKey("raw", anahtar));
    sessionStorage.setItem("kg_ozel_anahtar", JSON.stringify({ kimlik: zarfKimlik(z), k: btoa(String.fromCharCode(...ham)) }));
  } catch (_) { /* depolama kapalı olabilir */ }
  return KILIT.veri;
}

// Hızlı giriş: e-postadaki bağlantı "...#giris=PAROLA" ile gelir. "#" sonrası sunucuya gönderilmez; okunur okunmaz
// adres çubuğundan ve tarayıcı geçmişinden silinir, sonra normal parola gibi kullanılır.
function hizliGirisParolasi() {
  const m = /(?:^#|&)giris=([^&]+)/.exec(location.hash || "");
  if (!m) return "";
  try { history.replaceState(null, "", location.pathname + location.search); } catch (_) { location.hash = ""; }
  try { return decodeURIComponent(m[1]); } catch (_) { return ""; }
}

async function kayitliAnahtarlaAc() {
  const hizli = hizliGirisParolasi();
  if (hizli && KILIT.zarf) {
    try { return await kilidiAc(hizli); } catch (_) { /* bağlantıdaki parola eski olabilir: normal akışa dön */ }
  }
  try {
    const kayit = JSON.parse(sessionStorage.getItem("kg_ozel_anahtar") || "null");
    if (!kayit || !KILIT.zarf || kayit.kimlik !== zarfKimlik(KILIT.zarf)) return null;   // dosya yeniden şifrelendiyse parola tekrar sorulur
    const anahtar = await crypto.subtle.importKey("raw", b64(kayit.k), "AES-GCM", false, ["decrypt"]);
    KILIT.veri = await zarfiCoz(anahtar);
    return KILIT.veri;
  } catch (_) { return null; }
}

function kilidiKapat() {
  KILIT.veri = null;
  try { sessionStorage.removeItem("kg_ozel_anahtar"); } catch (_) { /* yok say */ }
}

// Parola formu: başarılıysa sonra() çağrılır.
function kilitFormuCiz(kapId, sonra) {
  const kap = $(kapId);
  if (!kap) return;
  kap.hidden = false;
  kap.innerHTML = `<form class="kilit-formu" autocomplete="off">
      <label for="${kapId}-p">Lisanslı fiyatlar için parola</label>
      <div><input id="${kapId}-p" type="password" required minlength="8" autocomplete="current-password">
      <button type="submit" class="dugme">Aç</button> <button type="button" class="metin-dugme" data-kilit-iptal>Vazgeç</button></div>
      <p class="kilit-hata" role="alert" hidden></p>
      <p class="bilgi">ICIS, Platts ve SICOM fiyatları abonelikle gelen lisanslı verilerdir; yalnızca parolayı bilenler görebilir.
      Parola bu cihaza kaydedilmez; sekme kapanınca yeniden sorulur.</p></form>`;
  const form = kap.querySelector("form"), hata = kap.querySelector(".kilit-hata");
  kap.querySelector("input").focus();
  form.addEventListener("submit", async e => {
    e.preventDefault();
    hata.hidden = true;
    form.querySelector("button[type=submit]").disabled = true;
    try {
      await kilidiAc(form.querySelector("input").value);
      kap.hidden = true; kap.innerHTML = "";
      sonra();
    } catch (_) {
      hata.hidden = false; hata.textContent = "Parola yanlış.";
      form.querySelector("button[type=submit]").disabled = false;
    }
  });
  kap.querySelector("[data-kilit-iptal]").addEventListener("click", () => { kap.hidden = true; kap.innerHTML = ""; });
}
