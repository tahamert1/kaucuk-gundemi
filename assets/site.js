/* =============================================================
   Kauçuk Gündemi — site betiği
   Veriyi data/*.json dosyalarından okur. Dosyaları scripts/topla.py üretir.
   Ortak yardımcılar, grafik, kartlar ve şifre çözme assets/ortak.js içindedir (önce o yüklenir).
   ============================================================= */
"use strict";

/* ================= SÖZLÜKLER ================= */
const KATEGORILER = {
  dogal: "Doğal kauçuk", sentetik: "Sentetik kauçuk ve petrokimya", dolgu: "Dolgu ve kimyasallar",
  musteri: "Müşteri sektörleri", mevzuat: "Mevzuat ve ticaret", makro: "Kur, enerji ve lojistik"
};
const KAYNAK_TURLERI = { haber: "Haber sitesi", web: "Kurum / şirket sitesi", linkedin: "LinkedIn" };
// Haber kararı: puanlama.yaml'a göre 4 ölçüt (etki, ölçek, zaman, kesinlik) toplamı. "gecsiz" = Kritik ve İzle (varsayılan).
const KARARLAR = { kritik: "Kritik", izle: "İzle", gec: "Geç" };
const KARAR_SECENEK = { gecsiz: "Kritik ve İzle", kritik: "Kritik", izle: "İzle", gec: "Geç" };
let SEKTORLER = {};        // site_ayar.json > sektorler {kod: ad}
let RAKIPLER = [];         // site_ayar.json > rakipler [{firma, grup, web_sitesi}]
const puanOf = h => (h.puan && h.puan.toplam) || 0;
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

/* ================= DURUM ================= */
const durum = { arama: "", donem: "30", kategori: null, kaynakTuru: null, karar: "gecsiz", sektor: null, firma: null, yon: null,
                izleme: false, idler: null, siralama: "yeni", gosterilen: SAYFA };
let HABERLER = [];
let SON_ZIYARET = 0;
let KUR_BAYAT = false;
let SAYFA_VERI = { siteAyar: null, kur: null, emtia: null };

/* ================= YARDIMCILAR ================= */
const kucuk = s => String(s ?? "").replace(/İ/g, "i").replace(/I/g, "i").toLowerCase().replace(/ı/g, "i");
const yas = h => Date.now() - new Date(h.tarih).getTime();

function zamanMetni(isoStr) {
  const t = new Date(isoStr), fark = (Date.now() - t) / 36e5;
  if (fark < 1) return "az önce";
  if (fark < 24) return Math.floor(fark) + " saat önce";
  return t.toLocaleDateString("tr-TR", { day: "numeric", month: "short" }) + " " +
         t.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
}

// Aynı olayı anlatan diğer haberler (toplayıcı birleştirir). Kapalı açılır liste; JS gerektirmez.
function benzerHtml(h) {
  const b = h.benzerler || [];
  if (!b.length) return "";
  return `<details class="benzerler"><summary>Diğer kaynaklar (${b.length})</summary><ul>${b.map(x =>
    `<li><a href="${kacis(guvenliUrl(x.url))}" target="_blank" rel="noopener noreferrer">${kacis(x.baslik)}</a>
       <small>${kacis(x.kaynakAdi)}</small></li>`).join("")}</ul></details>`;
}

/* ================= GÜNDEM ================= */
function etiketliMi(h) { return h.ai || h.manuel; }
const kisalt = (m, n) => !m ? "" : m.length > n ? m.slice(0, n).replace(/\s+\S*$/, "") + "…" : m;

// Gündem filtre hapları: son 7 günün haberleri, etkiye göre
const GUNDEM_FILTRELERI = {
  tumu:          { ad: "Tümü",           uyar: () => true },
  maliyet_artis: { ad: "Maliyet artışı", uyar: h => etiketliMi(h) && h.yon === "maliyet_artis" },
  maliyet_dusus: { ad: "Maliyet düşüşü", uyar: h => etiketliMi(h) && h.yon === "maliyet_dusus" },
  talep:         { ad: "Talep",          uyar: h => etiketliMi(h) && /^talep_/.test(h.yon || "") },
  mevzuat:       { ad: "Mevzuat",        uyar: h => h.kategori === "mevzuat" }
};
const GUNDEM_SAYI = 8;
let GUNDEM_FILTRE = "tumu";

function gundemSec(filtre = "tumu") {
  const f = GUNDEM_FILTRELERI[filtre] || GUNDEM_FILTRELERI.tumu;
  return HABERLER.filter(h => yas(h) < 7 * GUN && f.uyar(h)).sort((a, b) =>
    (puanOf(b) - puanOf(a)) || (etiketliMi(b) - etiketliMi(a)) || (yas(a) - yas(b)));
}

function gundemCiz() {
  $("gundemFiltre").innerHTML = Object.entries(GUNDEM_FILTRELERI).map(([k, f]) =>
    `<button type="button" data-gundem="${k}" aria-pressed="${k === GUNDEM_FILTRE}">${f.ad}</button>`).join("");
  const liste = gundemSec(GUNDEM_FILTRE);
  $("haberGundem").innerHTML = liste.length
    ? liste.slice(0, GUNDEM_SAYI).map(h => haberSatiri(h, true)).join("")
    : `<li class="bos"><p>${GUNDEM_FILTRE === "tumu" ? "Son 7 günde haber yok. Kaynak durumunu kontrol edin." : "Bu başlıkta son 7 günde haber yok."}</p></li>`;
}

function selamCiz() {
  const simdi = new Date(), saat = simdi.getHours();
  $("selamBaslik").textContent = saat < 12 ? "Günaydın" : saat < 18 ? "İyi günler" : "İyi akşamlar";
  const tarih = simdi.toLocaleDateString("tr-TR", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  const yeni = HABERLER.filter(h => yas(h) < GUN).length;
  $("selamBilgi").textContent = HABERLER.length ? `${tarih} · son 24 saatte ${yeni} yeni gelişme` : tarih;
}

function ozetCiz(o) {
  if (!o || !o.maddeler || !o.maddeler.length) { $("ozetKutu").hidden = true; return; }
  $("ozetKutu").hidden = false;
  $("ozetBilgi").textContent = `Günün özeti · ${tarihSaat(o.guncelleme)}`;
  $("ozetListesi").innerHTML = o.maddeler.map((m, i) =>
    `<li>${kacis(m.metin)}${m.haber_idleri && m.haber_idleri.length
      ? `<button type="button" data-ozet="${i}">İlgili ${m.haber_idleri.length} haber →</button>` : ""}</li>`).join("");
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
      <span>${y.ad}</span><span class="iz" aria-hidden="true"><i style="width:${n / enCok * 100}%;background:${y.renk}"></i></span><b>${n}</b></button></li>`;
  }).join("");
}

function kelimeCiz() {
  const sayac = {};
  HABERLER.filter(h => yas(h) < 7 * GUN).forEach(h => (h.izleme || []).forEach(k => { sayac[k] = (sayac[k] || 0) + 1; }));
  const liste = Object.entries(sayac).sort((a, b) => b[1] - a[1]).slice(0, 14);
  $("kelimeKutu").hidden = !liste.length;
  $("kelimeler").innerHTML = liste.map(([k, n]) => `<button type="button" data-kelime="${kacis(k)}">${kacis(k)}<b>${n}</b></button>`).join("");
}

/* ================= SİSTEM DURUMU ================= */
// Push çalışmalarında anahtar bilerek kapalıdır, kota dolması geçicidir: yöneticiye yalnızca kalıcı ya da süren sorun gösterilir.
function yzSorunlu(yz) {
  const kalici = yz && /^(anahtar ya da istek reddedildi|geçerli model yok|yanıt biçimi hatalı)/.test(yz.durum || "");
  return !!(yz && (kalici || (yz.ardisik_sorun || 0) >= 2));
}
const DURUM_IKON = {
  calisiyor: '<svg class="ik" viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12 5 5 9-10"/></svg>',
  gecikmeli: '<svg class="ik" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
  sorunlu: '<svg class="ik" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 21h20z"/><path d="M12 10v4M12 17.5v.5"/></svg>'
};
function sistemDurumuCiz(kaynak, kur, emtia) {
  const satir = (ad, d, metin) => `<li><span>${ad}</span><span class="d-${d}">${DURUM_IKON[d]}${kacis(metin)}</span></li>`;
  const liste = (kaynak && kaynak.kaynaklar) || [], sorunlu = liste.filter(x => x.uyari || x.son_hata).length;
  const satirlar = [];
  satirlar.push(!liste.length ? satir("Haber kaynakları", "sorunlu", "Bilgi yok")
    : satir("Haber kaynakları", sorunlu >= Math.ceil(liste.length / 2) ? "sorunlu" : "calisiyor", `${liste.length - sorunlu} / ${liste.length} çalışıyor`));
  const yz = kaynak && kaynak.yz;
  satirlar.push(!yz ? satir("Yapay zekâ", "gecikmeli", "Bilgi yok")
    : yzSorunlu(yz) ? satir("Yapay zekâ", "sorunlu", "Çalışmıyor")
    : /kota/.test(yz.durum || "") ? satir("Yapay zekâ", "gecikmeli", "Kota doldu, sonra dener")
    : satir("Yapay zekâ", "calisiyor", "Çalışıyor"));
  if (kur && kur.tcmb_tarih) {
    const gun = (Date.now() - new Date(kur.tcmb_tarih + "T15:30:00+03:00")) / GUN;
    const kisa = new Date(kur.tcmb_tarih + "T12:00:00").toLocaleDateString("tr-TR", { day: "numeric", month: "long" });
    satirlar.push(satir("TCMB kurları", gun > 7 ? "sorunlu" : gun > 4 || kur.hata ? "gecikmeli" : "calisiyor", `${kisa} bülteni`));
  } else satirlar.push(satir("TCMB kurları", "sorunlu", "Yüklenemedi"));
  const kalemler = (emtia && emtia.kalemler) || [], hatali = kalemler.filter(e => e.hata).length;
  satirlar.push(!kalemler.length ? satir("Hammaddeler", "sorunlu", "Yüklenemedi")
    : hatali ? satir("Hammaddeler", "gecikmeli", `${hatali} seri güncellenemedi`)
    : satir("Hammaddeler", "calisiyor", `${kalemler.length} seri güncel`));
  $("sistemDurumu").innerHTML = satirlar.join("");
}

/* ================= ANA GÖSTERGELER ================= */
function gostergeleriCiz() {
  const { siteAyar, kur, emtia, enf } = SAYFA_VERI;
  anaGostergeleriCiz("anaGostergeler", siteAyar, kur, emtia, KILIT.veri, !!KILIT.zarf, enf);
  $("gostergeKilitKapat").hidden = !KILIT.veri;
  KUR_BAYAT = !!(kur && kur.tcmb_tarih && (Date.now() - new Date(kur.tcmb_tarih + "T15:30:00+03:00")) / GUN > 7);
  $("gostergeTarih").textContent = kur && kur.tcmb_tarih ? `TCMB bülteni ${gunAdi(kur.tcmb_tarih)}` : "";
}

/* ================= SEKTÖRLER ================= */
function kisaListe(liste) {
  return `<ul>${liste.map(h => {
    const y = YONLER[h.yon] || YONLER.belirsiz;
    return `<li><i style="background:${etiketliMi(h) ? y.renk : "var(--cizgi)"}" title="${etiketliMi(h) ? y.ad : "Etiketlenmedi"}"></i>
      <a href="${kacis(guvenliUrl(h.url))}" target="_blank" rel="noopener noreferrer">${kacis(h.baslik)}</a>
      <small>${kararRozet(h)} ${kacis(h.kaynakAdi)}, ${zamanMetni(h.tarih)}</small></li>`;
  }).join("")}</ul>`;
}

// Son 7 günün haberleri sektöre göre; haberi olan sektörler önce (çoktan aza), içeride puana göre
function konuCiz() {
  const son7 = HABERLER.filter(h => yas(h) < 7 * GUN);
  const sirali = Object.entries(SEKTORLER).map(([k, ad]) => [k, ad, son7.filter(h => h.sektor === k)
    .sort((x, y) => (puanOf(y) - puanOf(x)) || (yas(x) - yas(y)))]).sort((x, y) => y[2].length - x[2].length);
  $("konuIzgara").innerHTML = sirali.map(([k, ad, liste]) => `<section class="konu">
      <h3>${kacis(ad)} <span>${liste.length}</span></h3>
      ${liste.length ? kisaListe(liste.slice(0, 5)) +
        (liste.length > 5 ? `<button type="button" class="metin-dugme" data-git-sektor="${k}">Tümünü gör (${liste.length})</button>` : "")
      : `<p class="bos-konu">Son 7 günde haber yok.</p>`}
    </section>`).join("") || `<p class="bilgi-notu">Sektör listesi yüklenemedi.</p>`;
}

/* ================= RAKİPLER ================= */
// kaynaklar.yaml > rakipler (ve elle eklenen haberlerdeki firma adları); son 90 günün haberleri
function rakipCiz() {
  const son90 = HABERLER.filter(h => h.firma && yas(h) < 90 * GUN);
  const firmalar = [...RAKIPLER];
  [...new Set(son90.map(h => h.firma))].forEach(f => { if (!firmalar.some(r => r.firma === f)) firmalar.push({ firma: f, grup: "", web_sitesi: "" }); });
  if (!firmalar.length) {
    $("rakipIzgara").innerHTML = `<div class="kart ic rakip-bos"><h3>Henüz takip edilen firma yok</h3>
      <p>Rakip, müşteri ve tedarikçi firmalar eklendiğinde burada firma bazında son 90 günün haberleri ve haber sayıları görünecek.
      Firmaların internet sitesi ve basın sayfası her gün kontrol edilir; LinkedIn paylaşımları elle eklenir.</p></div>`;
    return;
  }
  $("rakipIzgara").innerHTML = firmalar.map(r => {
    const liste = son90.filter(h => h.firma === r.firma).sort((x, y) => yas(x) - yas(y));
    const site = guvenliUrl(r.web_sitesi);
    return `<section class="konu rakip">
      <h3>${kacis(r.firma)} <span title="Son 90 gündeki haber sayısı">${liste.length}</span></h3>
      <p class="rakip-bilgi">${r.grup ? kacis(r.grup) : "Firma"}${site !== "#" ? ` · <a href="${kacis(site)}" target="_blank" rel="noopener noreferrer">İnternet sitesi</a>` : ""}</p>
      ${liste.length ? kisaListe(liste.slice(0, 5)) +
        (liste.length > 5 ? `<button type="button" class="metin-dugme" data-git-firma="${kacis(r.firma)}">Tümünü gör (${liste.length})</button>` : "")
      : `<p class="bos-konu">Son 90 günde haber yok.</p>`}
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
    (haric === "karar"      || kararUyar(h)) &&
    (haric === "sektor"     || !durum.sektor     || h.sektor     === durum.sektor) &&
    (haric === "firma"      || !durum.firma      || h.firma      === durum.firma) &&
    (haric === "yon"        || !durum.yon        || (etiketliMi(h) && h.yon === durum.yon)) &&
    (!q || kucuk([h.baslik, h.baslik_ozgun, h.ozet, h.kaynakAdi, h.etki_notu, (h.izleme || []).join(" "),
                 ...(h.benzerler || []).map(b => b.baslik + " " + b.kaynakAdi)].join(" ")).includes(q))
  );
}

function kararUyar(h) {
  const k = (h.puan && h.puan.karar) || "gec";
  return !durum.karar || (durum.karar === "gecsiz" ? k !== "gec" : k === durum.karar);
}

function secenekCiz(kapId, alan, sozluk, sayimli = true) {
  const liste = filtrele(alan), sayilar = {};
  liste.forEach(h => {
    const d = alan === "yon" && !etiketliMi(h) ? "_" : alan === "karar" ? (h.puan && h.puan.karar) || "gec" : h[alan];
    sayilar[d] = (sayilar[d] || 0) + 1;
  });
  if (alan === "karar") sayilar.gecsiz = (sayilar.kritik || 0) + (sayilar.izle || 0);
  const satir = (deger, ad, n) =>
    `<li><button type="button" data-alan="${alan}" data-deger="${deger ?? ""}" aria-pressed="${durum[alan] === deger}">
       <span>${kacis(ad)}</span>${sayimli ? `<span class="sayi">${n}</span>` : ""}</button></li>`;
  $(kapId).innerHTML = (alan === "donem" ? "" : satir(null, "Tümü", liste.length)) +
    Object.entries(sozluk).map(([k, ad]) => satir(k, ad, sayilar[k] || 0)).join("");
}

// kisa = Gündem kartı (özet satır); uzun = Tüm haberler (özet, neden önemli, izleme kelimeleri, diğer kaynaklar)
function kararRozet(h) {
  const p = h.puan;
  if (!p || !KARARLAR[p.karar]) return "";
  const aciklama = `Puan ${p.toplam}/12: etki ${p.etki}, ölçek ${p.olcek}, zaman ${p.zaman}, kesinlik ${p.kesinlik}${p.kilitli ? " (elle düzeltildi)" : ""}`;
  return `<span class="karar k-${p.karar}" title="${aciklama}">${KARARLAR[p.karar]} · ${p.toplam}<span class="gizli"> puan. ${aciklama}</span></span>`;
}

function haberSatiri(h, kisa = false) {
  const yon = YONLER[h.yon] || YONLER.belirsiz, etiketli = etiketliMi(h);
  const yeni = SON_ZIYARET && new Date(h.eklendi).getTime() > SON_ZIYARET;
  const benzer = (h.benzerler || []).length;
  const url = kacis(guvenliUrl(h.url));
  const metin = kisa
    ? ((h.etki_notu || h.ozet) ? `<p>${kacis(kisalt(h.etki_notu || h.ozet, 200))}</p>` : "")
    : `${h.baslik_ozgun ? `<p class="ozgun" lang="en">Özgün başlık: ${kacis(h.baslik_ozgun)}</p>` : ""}
       ${h.ozet ? `<p class="ozet-metin">${kacis(h.ozet)}</p>` : ""}
       ${h.etki_notu ? `<p class="not"><b>Neden önemli (YZ):</b> ${kacis(h.etki_notu)}</p>` : ""}`;
  return `<li class="haber${h.puan && h.puan.karar === "kritik" ? " kritik" : ""}"${kisa ? "" : ` id="h-${kacis(h.id)}"`}>
    <div class="serit" style="background:${etiketli ? yon.renk : "var(--cizgi2)"}" aria-hidden="true"></div>
    <div>
      <h3><a href="${url}" target="_blank" rel="noopener noreferrer">${kacis(h.baslik)}</a>${
        yeni ? '<span class="rozet yeni">Yeni</span>' : ""}${h.manuel ? '<span class="rozet elle">Elle eklendi</span>' : ""}</h3>
      ${metin}
      <div class="etiketler">
        ${kararRozet(h)}
        ${etiketli
          ? `<span class="yon" style="color:${yon.renk}"><i style="background:${yon.renk}" aria-hidden="true"></i>${yon.ad}</span>`
          : `<span class="etki yok">Yönü etiketlenmedi</span>`}
        ${h.firma ? `<span class="firma-etiketi">${kacis(h.firma)}</span>` : ""}
        <span class="konu-ad">${kacis(SEKTORLER[h.sektor] || KATEGORILER[h.kategori] || "")}</span>
        ${h.ai ? '<span class="yz" title="Yapay zekâ değerlendirmesi">YZ</span>' : ""}
        ${kisa ? "" : (h.izleme || []).map(k => `<span class="izleme-etiketi">${kacis(k)}</span>`).join("")}
      </div>
      ${kisa ? "" : benzerHtml(h)}
    </div>
    <div class="meta"><b>${kacis(h.kaynakAdi)}</b>${zamanMetni(h.tarih)}${kisa
      ? (benzer ? `<br><span class="ek-kaynak">+${benzer} kaynak</span>` : "")
      : `<br>${KAYNAK_TURLERI[h.kaynakTuru] || "Kaynak"}`}</div>
  </li>`;
}

function listeCiz() {
  const liste = filtrele().slice().sort((a, b) =>
    durum.siralama === "puan"
      ? (puanOf(b) - puanOf(a)) || (yas(a) - yas(b))
      : yas(a) - yas(b));
  $("sonucSayisi").textContent = `${liste.length} haber listeleniyor`;
  const etkin = ["kategori", "kaynakTuru", "sektor", "firma", "yon"].some(k => durum[k]) || durum.karar !== "gecsiz" || durum.arama || durum.izleme || durum.idler || durum.donem !== "30";
  $("filtreNot").innerHTML = (durum.idler ? "Günün özetindeki bir maddeye ait haberler gösteriliyor. " : "") +
    (etkin ? `<button type="button" class="metin-dugme" id="hepsiniTemizle2">Filtreleri temizle</button>` : "");
  if (!liste.length) {
    $("haberler").innerHTML = `<li class="bos"><h4>Bu filtrelerle eşleşen haber yok</h4>
      <p>Dönemi genişletin, aramayı kısaltın ya da filtreleri temizleyin.</p>
      <button type="button" class="dugme" id="hepsiniTemizle">Filtreleri temizle</button></li>`;
    $("dahaKap").hidden = true; return;
  }
  $("haberler").innerHTML = liste.slice(0, durum.gosterilen).map(h => haberSatiri(h)).join("");
  $("dahaKap").hidden = liste.length <= durum.gosterilen;
}

function listeyiYenile() {
  secenekCiz("filtreDonem", "donem", DONEMLER, false);
  secenekCiz("filtreYon", "yon", YON_ADLARI);
  secenekCiz("filtreKategori", "kategori", KATEGORILER);
  secenekCiz("filtreKaynak", "kaynakTuru", KAYNAK_TURLERI);
  secenekCiz("filtreKarar", "karar", KARAR_SECENEK);
  secenekCiz("filtreSektor", "sektor", SEKTORLER);
  const firmalar = Object.fromEntries([...new Set(HABERLER.filter(h => h.firma).map(h => h.firma))].sort().map(f => [f, f]));
  $("firmaGrup").hidden = !Object.keys(firmalar).length;
  if (Object.keys(firmalar).length) secenekCiz("filtreFirma", "firma", firmalar);
  dengeCiz();
  listeCiz();
}

function filtreSifirla(ek = {}) {
  Object.assign(durum, { arama: "", kategori: null, kaynakTuru: null, karar: "gecsiz", sektor: null, firma: null, yon: null, izleme: false,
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
  const yzSorun = yzSorunlu(yz);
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
  const el = e.target.closest("[data-alan],[data-git-yon],[data-git-kategori],[data-git-sektor],[data-git-firma],[data-kelime],[data-ozet],[data-gundem],[data-grafik-gun],button,a");
  if (!el) return;
  if (el.dataset.alan) {
    const alan = el.dataset.alan, deger = el.dataset.deger || null;
    durum[alan] = alan === "donem" ? deger : (durum[alan] === deger ? null : deger);
    durum.gosterilen = SAYFA; return listeyiYenile();
  }
  if (el.dataset.gitYon) { filtreSifirla({ yon: el.dataset.gitYon, donem: "7", karar: null }); return listeyeGit(); }
  if (el.dataset.gitKategori) { filtreSifirla({ kategori: el.dataset.gitKategori, donem: "7", karar: null }); return listeyeGit(); }
  if (el.dataset.gitSektor) { filtreSifirla({ sektor: el.dataset.gitSektor, donem: "7", karar: null }); return listeyeGit(); }
  if (el.dataset.gitFirma) { filtreSifirla({ firma: el.dataset.gitFirma, donem: "90", karar: null }); return listeyeGit(); }
  if (el.dataset.kelime) { filtreSifirla({ arama: el.dataset.kelime, donem: "7" }); return listeyeGit(); }
  if (el.dataset.ozet !== undefined) {
    const idler = JSON.parse($("ozetListesi").dataset.json || "[]")[Number(el.dataset.ozet)] || [];
    filtreSifirla({ idler, karar: null }); return listeyeGit();
  }
  if (el.dataset.gundem) { GUNDEM_FILTRE = el.dataset.gundem; return gundemCiz(); }
  if (el.dataset.grafikGun) {
    GRAFIK_GUN = Number(el.dataset.grafikGun);
    try { localStorage.setItem("kg_grafik_gun", String(GRAFIK_GUN)); } catch (_) { /* depolama kapalı olabilir */ }
    donemDugmeleri(); return gostergeleriCiz();
  }
  if (el.dataset.kilitAc !== undefined) return kilitFormuCiz("gostergeKilit", gostergeleriCiz);
  switch (el.id) {
    case "hepsiniTemizle": case "hepsiniTemizle2": return filtreSifirla();
    case "dahaFazla": durum.gosterilen += SAYFA; return listeCiz();
    case "yazdir": return window.print();
    case "kaynakAc": $("kaynakDurumu").open = true; return;
    case "gostergeKilitKapat": kilidiKapat(); return gostergeleriCiz();
  }
});
grafikOlaylari($("anaGostergeler"));
// Üst menüdeki arama: bu sayfada sayfayı yenilemeden Tüm haberler'e süzer; diğer sayfalardan ?q= ile gelinir.
const ustAramaUygula = q => { $("arama").value = q; filtreSifirla({ arama: q, donem: "90" }); listeyeGit(); };
document.querySelector(".ust .ara")?.addEventListener("submit", e => { e.preventDefault(); ustAramaUygula($("ustArama").value.trim()); });
$("arama").addEventListener("input", e => { durum.arama = e.target.value; durum.gosterilen = SAYFA; listeyiYenile(); });
$("izlemeFiltre").addEventListener("change", e => { durum.izleme = e.target.checked; durum.gosterilen = SAYFA; listeyiYenile(); });
$("siralama").addEventListener("change", e => { durum.siralama = e.target.value; listeCiz(); });

// Üst menüde bulunulan bölümü işaretle (veri çizildikten sonra başlar; sayfa başında ya da hiçbir bölüm görünmezken "Gündem")
function bolumIzle() {
  const linkler = [...document.querySelectorAll(".sek a")];
  const hedef = a => (a.getAttribute("href").split("#")[1] || (a.getAttribute("href") === "./" ? "gundem" : ""));
  const gorunen = new Set();
  const isaretle = () => {
    const id = window.scrollY < 200 ? "gundem" : ["kaynaklar", "rakipler", "tum", "konular", "gundem"].find(x => gorunen.has(x)) || "gundem";
    linkler.forEach(a => { if (hedef(a) === id) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
  };
  if ("IntersectionObserver" in window) {
    const gozlem = new IntersectionObserver(girdiler => {
      girdiler.forEach(g => { if (g.isIntersecting) gorunen.add(g.target.id); else gorunen.delete(g.target.id); });
      isaretle();
    }, { rootMargin: "-40% 0px -55% 0px" });
    ["gundem", "konular", "tum", "rakipler", "kaynaklar"].forEach(id => $(id) && gozlem.observe($(id)));
  }
  isaretle();
}

/* ================= BAŞLAT ================= */
(async function () {
  selamCiz();
  donemDugmeleri();
  try { SON_ZIYARET = Number(localStorage.getItem("kg_son_ziyaret")) || 0; localStorage.setItem("kg_son_ziyaret", String(Date.now())); } catch (_) { /* depolama kapalı olabilir */ }

  const [haber, kur, ozet, kaynak, emtia, siteAyar, enf] = await Promise.allSettled(
    ["haberler.json", "kurlar.json", "ozet.json", "kaynak_durumu.json", "emtia.json", "site_ayar.json", "enflasyon.json"].map(jsonGetir));
  const deger = s => s.status === "fulfilled" ? s.value : null;

  SAYFA_VERI = { siteAyar: deger(siteAyar), kur: deger(kur), emtia: deger(emtia), enf: deger(enf) };
  SEKTORLER = (SAYFA_VERI.siteAyar && SAYFA_VERI.siteAyar.sektorler) || {};
  RAKIPLER = (SAYFA_VERI.siteAyar && SAYFA_VERI.siteAyar.rakipler) || [];
  gostergeleriCiz();
  ozelZarfYukle(SAYFA_VERI.siteAyar).then(async z => { if (z) await kayitliAnahtarlaAc(); gostergeleriCiz(); });
  ozetCiz(deger(ozet));
  kaynakCiz(deger(kaynak));
  sistemDurumuCiz(deger(kaynak), deger(kur), deger(emtia));

  if (!deger(haber)) {
    durumYaz("Veriler yüklenemedi", "Haber verisi yüklenemedi.", true);
    $("haberGundem").innerHTML = `<li class="hata-kutu"><h4>Haber verisi yüklenemedi</h4>
      <p>Site dosyadan (çift tıklayarak) açıldıysa tarayıcı veriyi okuyamaz; siteyi GitHub Pages adresinden açın.
      Kendi bilgisayarınızda denemek için klasörde <code>python -m http.server</code> çalıştırıp <code>http://localhost:8000</code> adresine gidin.
      İlk kurulumdaysanız GitHub'da Actions sekmesinden "Haberleri güncelle" iş akışını bir kez çalıştırın.</p></li>`;
    bolumIzle();
    return;
  }
  HABERLER = deger(haber).haberler || [];
  const saat = (Date.now() - new Date(deger(haber).guncelleme)) / 36e5;
  // Hafta içi en uzun ara akşam 17:00 -> sabah 07:00 (14 saat). Hafta sonu güncelleme yok: cumartesi, pazar ve
  // pazartesi sabahı cuma akşamından beri geçen süre (en fazla ~62 saat) normaldir.
  const gun = new Date().getDay(), sinirSaat = (gun === 6 || gun === 0 || (gun === 1 && new Date().getHours() < 9)) ? 70 : 16;
  if (saat > sinirSaat) {
    durumYaz(`${Math.floor(saat)} saattir güncellenmedi`, `Dikkat: site ${Math.floor(saat)} saattir güncellenmedi (son güncelleme ${tarihSaat(deger(haber).guncelleme)}). Haberler eski olabilir.`, true);
  } else {
    durumYaz(`Güncel · ${tarihSaat(deger(haber).guncelleme)}`, `Son güncelleme: ${tarihSaat(deger(haber).guncelleme)}. Hafta içi her gün 07:00, 12:00 ve 17:00 civarında kendiliğinden güncellenir.`);
  }
  selamCiz();
  gundemCiz();
  kelimeCiz();
  konuCiz();
  rakipCiz();
  listeyiYenile();
  const q = new URLSearchParams(location.search).get("q");
  if (q) { $("ustArama").value = q; ustAramaUygula(q); }
  bolumIzle();
})();
