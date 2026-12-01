/* =============================================================
   Kauçuk Gündemi — grafik analizi (fiyatlar.html). Kütüphanesiz SVG.
   buyukGrafik: eksenli, ızgaralı, çok serili çizgi grafik (isteğe bağlı 100 bazlı).
   degisimTablosu: 1/3/12 aylık değişim ve 12 aylık en düşük/en yüksek/ortalama.
   cubukGrafik: yatay, sıfır eksenli çubuklar (artış = maliyet artışı rengi).
   ortak.js'e dayanır: sayi, kacis, ayAdi, gunAdi.
   ============================================================= */
"use strict";

const ANALIZ_GRAFIKLER = [];
const RENKLER = ["var(--g1)", "var(--g2)", "var(--g3)", "var(--g4)", "var(--g5)", "var(--g6)", "var(--g7)", "var(--g8)"];

// "2026-11" (aylık) ya da "2026-11-30" (günlük) -> zaman damgası
const zamanDamgasi = t => new Date((String(t).length === 7 ? t + "-15" : String(t).slice(0, 10)) + "T12:00:00").getTime();

// Eksen için "yuvarlak" aralıklar (1, 2, 2,5, 5 × 10^n)
function eksenAdimlari(en, ust, hedef = 5) {
  if (en === ust) { const d = Math.abs(en) * 0.05 || 1; en -= d; ust += d; }
  const kaba = (ust - en) / hedef, us = Math.pow(10, Math.floor(Math.log10(kaba)));
  const adim = [1, 2, 2.5, 5, 10].map(k => k * us).find(a => a >= kaba) || 10 * us;
  const bas = Math.floor(en / adim) * adim, son = Math.ceil(ust / adim) * adim, liste = [];
  for (let v = bas; v <= son + adim / 2; v += adim) liste.push(Number(v.toFixed(10)));
  return { bas, son, adim, liste };
}

/**
 * seriler: [{ad, renk?, seri: [[tarih|etiket, değer]], birim?}]
 * secenek: {ondalik=2, aylik=false, endeks100=false, etiketler=null (x ekseni metin etiketleri: zaman yerine sıra), lejant=true, yukseklik=330}
 */
function buyukGrafik(seriler, secenek = {}) {
  const sec = Object.assign({ ondalik: 2, aylik: false, endeks100: false, etiketler: null, lejant: true, yukseklik: 330 }, secenek);
  const temiz = (seriler || []).map((s, i) => ({ ...s, renk: s.renk || RENKLER[i % RENKLER.length],
    seri: (s.seri || []).filter(n => n && n[1] != null && isFinite(n[1])) })).filter(s => s.seri.length);
  if (!temiz.length || temiz.every(s => s.seri.length < 2)) return `<p class="bilgi-notu">Bu seçim için yeterli veri yok.</p>`;
  // 100 bazlı: her serinin ilk noktası 100
  temiz.forEach(s => {
    const taban = s.seri[0][1];
    s.goster = sec.endeks100 && taban ? s.seri.map(([t, v]) => [t, v / taban * 100]) : s.seri;
  });
  const W = 900, H = sec.yukseklik, sol = 64, sag = 16, ust = 16, alt = 34;
  const x = sec.etiketler
    ? (t => sol + (sec.etiketler.length < 2 ? 0 : sec.etiketler.indexOf(t) / (sec.etiketler.length - 1)) * (W - sol - sag))
    : (() => {
        const tum = temiz.flatMap(s => s.seri.map(n => zamanDamgasi(n[0])));
        const t0 = Math.min(...tum), t1 = Math.max(...tum);
        return t => sol + (t1 === t0 ? 0 : (zamanDamgasi(t) - t0) / (t1 - t0)) * (W - sol - sag);
      })();
  const degerler = temiz.flatMap(s => s.goster.map(n => n[1]));
  const ek = eksenAdimlari(Math.min(...degerler), Math.max(...degerler));
  const y = v => ust + (1 - (v - ek.bas) / (ek.son - ek.bas)) * (H - ust - alt);
  const yOndalik = sec.endeks100 ? (ek.adim < 1 ? 1 : 0) : (ek.adim < 0.01 ? 4 : ek.adim < 1 ? 2 : ek.adim < 10 ? 1 : 0);

  // x ekseni etiketleri: en fazla 7
  const xNoktalar = sec.etiketler || [...new Set(temiz.flatMap(s => s.seri.map(n => n[0])))].sort((a, b) => zamanDamgasi(a) - zamanDamgasi(b));
  const adimX = Math.max(1, Math.ceil(xNoktalar.length / 7));
  // aylık seri ya da 10 aydan uzun dönem: "Eki 26"; kısa dönem: "30 Kas"
  const uzun = !sec.etiketler && (sec.aylik || zamanDamgasi(xNoktalar.at(-1)) - zamanDamgasi(xNoktalar[0]) > 300 * 864e5);
  const xEtiket = t => sec.etiketler ? String(t)
    : uzun || String(t).length === 7 ? new Date(zamanDamgasi(t)).toLocaleDateString("tr-TR", { month: "short", year: "2-digit" })
    : new Date(zamanDamgasi(t)).toLocaleDateString("tr-TR", { day: "numeric", month: "short" });
  const izgara = ek.liste.map(v => `<line x1="${sol}" x2="${W - sag}" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}" class="izg"/>
      <text x="${sol - 8}" y="${(y(v) + 5).toFixed(1)}" text-anchor="end" class="eks">${sayi(v, yOndalik)}</text>`).join("");
  const xYazilar = xNoktalar.filter((_, i) => i % adimX === 0 || i === xNoktalar.length - 1)
    .filter((t, i, l) => i === l.length - 1 || x(l[l.length - 1]) - x(t) > 60)
    .map(t => `<text x="${x(t).toFixed(1)}" y="${H - 10}" text-anchor="middle" class="eks">${kacis(xEtiket(t))}</text>`).join("");
  const taban100 = sec.endeks100 && 100 >= ek.bas && 100 <= ek.son
    ? `<line x1="${sol}" x2="${W - sag}" y1="${y(100).toFixed(1)}" y2="${y(100).toFixed(1)}" class="taban"/>` : "";
  const cizgiler = temiz.map((s, i) => `<polyline class="s s${i}" points="${s.goster.map(([t, v]) => `${x(t).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}"
      fill="none" stroke="${s.renk}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>
      ${s.goster.length < 25 ? s.goster.map(([t, v]) => `<circle class="s s${i}" cx="${x(t).toFixed(1)}" cy="${y(v).toFixed(1)}" r="3.2" fill="${s.renk}"/>`).join("") : ""}`).join("");

  const no = ANALIZ_GRAFIKLER.push({ seriler: temiz, x, y, W, H, sol, sag, ust, alt, sec, xNoktalar, gizli: new Set() }) - 1;
  const son = temiz.map(s => `${s.ad}: ${sayi(s.seri.at(-1)[1], sec.ondalik)}`).join("; ");
  const ozet = `${temiz.length} seri, ${xEtiket(xNoktalar[0])} – ${xEtiket(xNoktalar.at(-1))}${sec.endeks100 ? ", 100 bazlı" : ""}. Son değerler: ${son}. Ok tuşlarıyla noktalar arasında gezinin.`;
  const lejant = sec.lejant && temiz.length > 1 ? `<div class="lejant" role="group" aria-label="Serileri göster/gizle">${temiz.map((s, i) =>
    `<button type="button" data-lejant="${i}" aria-pressed="true"><i style="background:${s.renk}"></i>${kacis(s.ad)}</button>`).join("")}</div>` : "";
  return `${lejant}<div class="buyuk-grafik" data-bg="${no}" tabindex="0" role="img" aria-label="${kacis(ozet)}">
    <svg viewBox="0 0 ${W} ${H}" aria-hidden="true">${izgara}${taban100}${xYazilar}${cizgiler}
      <line class="imlec" x1="0" x2="0" y1="${ust}" y2="${H - alt}" visibility="hidden"/></svg>
    <div class="bg-ipucu" hidden></div></div>`;
}

// Fare / dokunma / klavye: en yakın tarihte dikey imleç ve her serinin değeri
function analizGoster(kap, i) {
  const g = ANALIZ_GRAFIKLER[Number(kap.dataset.bg)];
  if (!g) return;
  i = Math.max(0, Math.min(g.xNoktalar.length - 1, i));
  kap.dataset.i = i;
  const t = g.xNoktalar[i], px = g.x(t);
  const imlec = kap.querySelector(".imlec");
  imlec.setAttribute("x1", px); imlec.setAttribute("x2", px); imlec.setAttribute("visibility", "visible");
  const zaman = g.sec.etiketler ? null : zamanDamgasi(t);
  const satirlar = g.seriler.map((s, j) => {
    if (g.gizli.has(j)) return "";
    let n = g.sec.etiketler ? s.seri.find(p => p[0] === t) : null;
    let k = n ? s.seri.indexOf(n) : -1;
    if (!g.sec.etiketler) {         // zaman ekseni: en yakın nokta (yarım periyottan uzaksa gösterme)
      k = s.seri.reduce((en, p, m) => Math.abs(zamanDamgasi(p[0]) - zaman) < Math.abs(zamanDamgasi(s.seri[en][0]) - zaman) ? m : en, 0);
      n = s.seri[k];
      const sinir = String(n[0]).length === 7 ? 20 * 864e5 : 4 * 864e5;
      if (Math.abs(zamanDamgasi(n[0]) - zaman) > sinir) return "";
    }
    if (!n) return "";
    const ham = sayi(n[1], g.sec.ondalik), endeks = g.sec.endeks100 ? ` <small>(${sayi(s.goster[k][1], 1)})</small>` : "";
    return `<div><i style="background:${s.renk}"></i>${kacis(s.ad)}: <b>${ham}</b>${endeks}</div>`;
  }).join("");
  const ip = kap.querySelector(".bg-ipucu");
  const baslik = g.sec.etiketler ? String(t) : (String(t).length === 7 || g.sec.aylik) ? ayAdi(t) : gunAdi(t);
  ip.innerHTML = `<b>${kacis(baslik)}</b>${satirlar || "<div>Veri yok</div>"}`;
  ip.hidden = false;
  const oran = px / g.W;
  ip.style.left = oran > 0.6 ? "" : `calc(${oran * 100}% + 14px)`;
  ip.style.right = oran > 0.6 ? `calc(${(1 - oran) * 100}% + 14px)` : "";
}
function analizGizle(kap) {
  kap.querySelector(".imlec")?.setAttribute("visibility", "hidden");
  const ip = kap.querySelector(".bg-ipucu"); if (ip) ip.hidden = true;
}
// Bir kapsayıcıdaki büyük grafiklere olayları bağlar (bir kez çağrılır)
function analizOlaylari(kap) {
  if (!kap) return;
  kap.addEventListener("pointermove", e => {
    const g0 = e.target.closest(".buyuk-grafik");
    if (!g0) return;
    const g = ANALIZ_GRAFIKLER[Number(g0.dataset.bg)], r = g0.querySelector("svg").getBoundingClientRect();
    if (!g || !r.width) return;
    const px = (e.clientX - r.left) / r.width * g.W;
    let en = 0;
    g.xNoktalar.forEach((t, i) => { if (Math.abs(g.x(t) - px) < Math.abs(g.x(g.xNoktalar[en]) - px)) en = i; });
    analizGoster(g0, en);
  });
  kap.addEventListener("pointerleave", () => kap.querySelectorAll(".buyuk-grafik").forEach(analizGizle), true);
  kap.addEventListener("focusout", e => { const g0 = e.target.closest(".buyuk-grafik"); if (g0) analizGizle(g0); });
  kap.addEventListener("keydown", e => {
    const g0 = e.target.closest(".buyuk-grafik");
    if (!g0 || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
    e.preventDefault();
    const son = ANALIZ_GRAFIKLER[Number(g0.dataset.bg)].xNoktalar.length - 1;
    const i = g0.dataset.i === undefined ? son : Number(g0.dataset.i);
    analizGoster(g0, { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: son }[e.key]);
  });
  kap.addEventListener("click", e => {
    const b = e.target.closest("[data-lejant]");
    if (!b) return;
    const g0 = b.parentElement.nextElementSibling, g = g0 && ANALIZ_GRAFIKLER[Number(g0.dataset.bg)];
    if (!g) return;
    const j = Number(b.dataset.lejant), gizle = !g.gizli.has(j);
    if (gizle && g.gizli.size >= g.seriler.length - 1) return;      // en az bir seri görünür kalsın
    gizle ? g.gizli.add(j) : g.gizli.delete(j);
    b.setAttribute("aria-pressed", String(!gizle));
    g0.querySelectorAll(`.s${j}`).forEach(el => el.classList.toggle("gizli-seri", gizle));
  });
}

// Değişimler (%) son noktaya göre: 1, 3, 12 ay önceki (ya da öncesindeki en yakın) değer. Son 12 ayın en düşük/en yüksek/ortalaması.
function degisimTablosu(seri, aylik = false) {
  const s = (seri || []).filter(n => n && n[1] != null);
  if (!s.length) return { son: null, d1: null, d3: null, d12: null, enDusuk: null, enYuksek: null, ort: null };
  const [tSon, son] = s.at(-1), z = zamanDamgasi(tSon);
  const ayOnce = ay => { const d = new Date(z); d.setMonth(d.getMonth() - ay); return d.getTime() + (aylik ? 864e5 : 0); };
  const once = ay => { const sinir = ayOnce(ay), adaylar = s.filter(n => zamanDamgasi(n[0]) <= sinir); return adaylar.length ? adaylar.at(-1)[1] : null; };
  const yuzdeDegisim = ay => { const o = once(ay); return o ? (son / o - 1) * 100 : null; };
  const son12 = s.filter(n => zamanDamgasi(n[0]) > ayOnce(12)).map(n => n[1]);
  return { son, d1: yuzdeDegisim(1), d3: yuzdeDegisim(3), d12: yuzdeDegisim(12),
           enDusuk: Math.min(...son12), enYuksek: Math.max(...son12), ort: son12.reduce((a, b) => a + b, 0) / son12.length };
}

// satirlar: [[ad, değer]] (değer % ya da düz sayı). Pozitif = maliyet artışı (kırmızı), negatif = maliyet düşüşü (yeşil).
function cubukGrafik(satirlar, secenek = {}) {
  const sec = Object.assign({ ondalik: 1, sonek: "%" }, secenek);
  const temiz = (satirlar || []).filter(r => r[1] != null && isFinite(r[1]));
  if (!temiz.length) return `<p class="bilgi-notu">Gösterilecek değer yok.</p>`;
  const enBuyuk = Math.max(...temiz.map(r => Math.abs(r[1]))) || 1, negatifVar = temiz.some(r => r[1] < 0);
  return `<ul class="cubuk-grafik${negatifVar ? " iki-yon" : ""}">${temiz.map(([ad, v]) => {
    const gen = Math.abs(v) / enBuyuk * (negatifVar ? 50 : 100);
    const yer = negatifVar ? (v >= 0 ? `left:50%;width:${gen}%` : `left:${50 - gen}%;width:${gen}%`) : `left:0;width:${gen}%`;
    return `<li><span class="cg-ad">${kacis(ad)}</span><span class="cg-iz" aria-hidden="true"><i class="${v > 0 ? "art" : v < 0 ? "dus" : ""}" style="${yer}"></i></span>
      <b class="${v > 0 ? "artis" : v < 0 ? "dusus" : ""}">${v > 0 ? "+" : ""}${sayi(v, sec.ondalik)}${sec.sonek}</b></li>`;
  }).join("")}</ul>`;
}
