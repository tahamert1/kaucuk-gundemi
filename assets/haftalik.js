/* =============================================================
   Kauçuk Gündemi — haftalık yönetim özeti (haftalik.html)
   Ana siteyle aynı data/*.json dosyalarını okur; yazdırılabilir tek sayfa.
   ============================================================= */
"use strict";

const KATEGORILER = {
  dogal: "Doğal kauçuk", sentetik: "Sentetik kauçuk ve petrokimya", dolgu: "Dolgu ve kimyasallar",
  musteri: "Müşteri sektörleri", mevzuat: "Mevzuat ve ticaret", makro: "Kur, enerji ve lojistik"
};
const YONLER = {
  maliyet_artis: { ad: "Maliyet artışı", renk: "var(--maliyet-artis)" },
  maliyet_dusus: { ad: "Maliyet düşüşü", renk: "var(--maliyet-dusus)" },
  talep_artis:   { ad: "Talep artışı",   renk: "var(--talep-artis)" },
  talep_dusus:   { ad: "Talep düşüşü",   renk: "var(--talep-dusus)" },
  belirsiz:      { ad: "Yönü belirsiz",  renk: "var(--belirsiz)" }
};
const KARARLAR = { kritik: "Kritik", izle: "İzle", gec: "Geç" };
const GUN = 864e5, EN_FAZLA = 12;
let SEKTORLER = {};     // site_ayar.json > sektorler
let HAFTA = [];         // son 7 günün Kritik ve İzle haberleri (Excel'e aktarılır)
const puanOf = h => (h.puan && h.puan.toplam) || 0;
const kararOf = h => (h.puan && h.puan.karar) || "gec";

const $ = id => document.getElementById(id);
const kacis = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const guvenliUrl = u => /^https?:\/\//i.test(u || "") ? u : "#";
const sayi = (v, h = 2) => v == null ? "—" : Number(v).toLocaleString("tr-TR", { minimumFractionDigits: h, maximumFractionDigits: h });
const gun = d => new Date(d).toLocaleDateString("tr-TR", { day: "numeric", month: "long" });
const gunYil = d => new Date(d).toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" });
const ayAdi = ym => new Date(ym.slice(0, 7) + "-15T12:00:00").toLocaleDateString("tr-TR", { month: "long", year: "numeric" });
const etiketli = h => h.ai || h.manuel;
const yuzde = d => d == null ? "—" : `<span class="${d > 0 ? "artis" : d < 0 ? "dusus" : ""}">${d > 0 ? "+" : ""}${sayi(d, 2)}%</span>`;

async function getir(ad) {
  const r = await fetch(`data/${ad}?v=${Date.now()}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${ad}: ${r.status}`);
  return r.json();
}

/* Seride son değer ile en az 7 gün önceki son değer (haftalık değişim) */
function haftalik(seri) {
  if (!seri || seri.length < 2) return null;
  const [sonT, son] = seri.at(-1);
  const sinir = new Date(sonT).getTime() - 7 * GUN;
  const once = [...seri].reverse().find(([t]) => new Date(t).getTime() <= sinir);
  if (!once) return null;
  return { son, sonT, once: once[1], onceT: once[0], degisim: (son / once[1] - 1) * 100 };
}

// Son 7 günün Kritik ve İzle haberleri, puana göre (eşitse daha çok kaynakta geçen, sonra yeni olan önce)
function gelismeler(haberler, simdi) {
  HAFTA = haberler.filter(h => simdi - new Date(h.tarih) < 7 * GUN && kararOf(h) !== "gec")
    .sort((a, b) => (puanOf(b) - puanOf(a)) || ((b.benzerler || []).length - (a.benzerler || []).length) || (new Date(b.tarih) - new Date(a.tarih)));
  const kritik = HAFTA.filter(h => kararOf(h) === "kritik").length;
  $("hGelismeNot").textContent = `Kritik ve İzle kararlı ${HAFTA.length} haber (${kritik} kritik); puanı en yüksek ${Math.min(EN_FAZLA, HAFTA.length)} tanesi aşağıda. ` +
    "Tamamı Excel'e aktarılabilir. Puan kelime kurallarıyla, yön yapay zekâ (YZ) ile belirlenir; kararlarda kaynağı açıp okuyun.";
  $("hGelismeler").innerHTML = HAFTA.length ? HAFTA.slice(0, EN_FAZLA).map(h => {
    const y = YONLER[h.yon] || YONLER.belirsiz, ek = (h.benzerler || []).length, p = h.puan;
    return `<li class="${kararOf(h) === "kritik" ? "h-kritik" : ""}" style="border-left-color:${kararOf(h) === "kritik" ? "var(--dus)" : etiketli(h) ? y.renk : "var(--cizgi)"}">
      <div class="h-etiket"><span class="karar k-${kararOf(h)}">${KARARLAR[kararOf(h)]} · ${p ? p.toplam : 0}</span>
        ${etiketli(h) ? `<span style="color:${y.renk}">${y.ad}</span>${h.ai ? ' <span class="yz" title="Yapay zekâ değerlendirmesi">YZ</span>' : ""}` : ""}
        · ${kacis(SEKTORLER[h.sektor] || KATEGORILER[h.kategori] || "")}${h.firma ? ` · <b>${kacis(h.firma)}</b>` : ""}</div>
      <h3><a href="${kacis(guvenliUrl(h.url))}" target="_blank" rel="noopener noreferrer">${kacis(h.baslik)}</a></h3>
      ${h.etki_notu ? `<p class="h-neden"><b>Neden önemli (YZ):</b> ${kacis(h.etki_notu)}</p>` : h.ozet ? `<p class="h-neden">${kacis(h.ozet.slice(0, 220))}</p>` : ""}
      <p class="h-kaynak">${kacis(h.kaynakAdi)}, ${gun(h.tarih)}${ek ? ` · ${ek} kaynak daha` : ""}</p>
    </li>`;
  }).join("") : `<li class="h-bos">Son 7 günde Kritik ya da İzle kararlı haber yok.</li>`;
}

// Excel'e aktarma: Türkçe Excel'in doğrudan açtığı CSV (UTF-8 BOM, noktalı virgül). Maliyet etkisi ve aksiyon
// sütunları boş gelir; Excel'de doldurulur (şirket içi bilgi siteye yazılmaz).
function hucre(v) {
  let m = String(v ?? "");
  if (/^[=+\-@\t\r]/.test(m)) m = "'" + m;             // Excel formül olarak çalıştırmasın
  return `"${m.replace(/"/g, '""')}"`;
}
function excelAktar() {
  const basliklar = ["Tarih", "Sektör", "Firma", "Başlık", "Link", "Karar", "Puan", "Maliyet etkisi (TL/kg)", "Aksiyon"];
  const satirlar = HAFTA.map(h => [new Date(h.tarih).toLocaleDateString("tr-TR"), SEKTORLER[h.sektor] || KATEGORILER[h.kategori] || "",
    h.firma || "", h.baslik, guvenliUrl(h.url), KARARLAR[kararOf(h)], puanOf(h), "", ""]);
  const metin = "﻿" + [basliklar, ...satirlar].map(r => r.map(hucre).join(";")).join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([metin], { type: "text/csv;charset=utf-8" }));
  a.download = `kaucuk-gundemi-haftalik-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function denge(haberler, simdi) {
  const son7 = haberler.filter(h => simdi - new Date(h.tarih) < 7 * GUN);
  const yon = {}, konu = {};
  son7.forEach(h => {
    if (etiketli(h)) yon[h.yon] = (yon[h.yon] || 0) + 1;
    konu[h.kategori] = (konu[h.kategori] || 0) + 1;
  });
  const cubuk = (sozluk, sayilar, renk) => {
    const en = Math.max(1, ...Object.values(sayilar));
    return Object.entries(sozluk).map(([k, v]) => {
      const n = sayilar[k] || 0, ad = typeof v === "string" ? v : v.ad;
      return `<li><span>${kacis(ad)}</span><span class="cubuk" style="width:${n / en * 100}%;background:${renk(k)}"></span><b>${n}</b></li>`;
    }).join("");
  };
  const etiketsiz = son7.filter(h => !etiketli(h)).length;
  $("hDenge").innerHTML = cubuk(YONLER, yon, k => YONLER[k].renk) +
    (etiketsiz ? `<li class="h-dipnot">${etiketsiz} haber henüz etiketlenmedi, sayılara dahil değil.</li>` : "");
  $("hKonu").innerHTML = cubuk(KATEGORILER, konu, () => "var(--murekkep)");
}

function piyasa(kur, emtia) {
  const satirlar = [];
  ((kur && kur.kurlar) || []).forEach(x => {
    const h = haftalik(x.seri);
    satirlar.push(`<tr><th scope="row">${kacis(x.kod)}</th><td>${sayi(x.deger, 4)}</td>
      <td>${h ? `${sayi(h.once, 4)} <small>${gun(h.onceT)}</small>` : "—"}</td><td>${h ? yuzde(h.degisim) : "—"}</td></tr>`);
  });
  ((emtia && emtia.kalemler) || []).forEach(e => {
    if (e.deger == null) return;
    const aylik = e.siklik === "aylık", h = aylik ? null : haftalik(e.seri_verisi);
    const once = aylik ? (e.seri_verisi || []).at(-2) : null;
    satirlar.push(`<tr><th scope="row">${kacis(e.ad)} <small>${kacis(e.birim || "")}${aylik ? ", aylık" : ""}</small></th>
      <td>${sayi(e.deger, 2)} <small>${aylik ? ayAdi(e.tarih) : gun(e.tarih)}</small></td>
      <td>${aylik ? (once ? `${sayi(once[1], 2)} <small>${ayAdi(once[0])}</small>` : "—") : (h ? `${sayi(h.once, 2)} <small>${gun(h.onceT)}</small>` : "—")}</td>
      <td>${aylik ? yuzde(e.degisim_yuzde) : (h ? yuzde(h.degisim) : "—")}</td></tr>`);
  });
  $("hPiyasa").querySelector("tbody").innerHTML = satirlar.join("") || `<tr><td colspan="4">Piyasa verisi yok.</td></tr>`;
  $("hPiyasaNot").textContent = "Kurlar: son TCMB bülteni ile en az 7 gün önceki bülten. Aylık hammadde göstergeleri: son ay ile önceki ay " +
    "(Dünya Bankası ve FRED, 1-2 ay gecikmeli). Kurlar TCMB döviz satış kurudur.";
}

async function basla() {
  const simdi = Date.now();
  $("hDonem").textContent = `${gun(simdi - 7 * GUN)} – ${gunYil(simdi)}`;
  const [haber, kur, emtia, siteAyar] = await Promise.allSettled(["haberler.json", "kurlar.json", "emtia.json", "site_ayar.json"].map(getir));
  const deger = s => s.status === "fulfilled" ? s.value : null;
  SEKTORLER = (deger(siteAyar) && deger(siteAyar).sektorler) || {};
  const hb = deger(haber);
  const durum = $("guncellemeBilgisi");
  if (!hb) { $("hBilgi").textContent = "Haber verisi yüklenemedi."; if (durum) durum.textContent = "Veriler yüklenemedi"; return; }
  if (durum) durum.textContent = "Güncel · " + new Date(hb.guncelleme).toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  const haberler = hb.haberler || [];
  gelismeler(haberler, simdi);
  denge(haberler, simdi);
  piyasa(deger(kur), deger(emtia));
  const son7 = haberler.filter(h => simdi - new Date(h.tarih) < 7 * GUN).length;
  $("hBilgi").textContent = `Son 7 günde ${son7} haber. Veri güncellemesi: ${new Date(hb.guncelleme).toLocaleString("tr-TR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })}.`;
  $("hAlt").innerHTML = `Kauçuk Gündemi · ${kacis(location.host + location.pathname.replace(/haftalik\.html$/, ""))} · Haber başlıkları ve kısa özetler; tam metin için kaynağa gidin.`;
}

$("hYazdir").addEventListener("click", () => window.print());
$("hExcel").addEventListener("click", excelAktar);
basla();
