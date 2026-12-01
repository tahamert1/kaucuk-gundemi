# Arayüz yenileme Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Üç sayfayı (Gündem, Fiyatlar, Haftalık özet) onaylanan "Sakin açık + Rekor renkleri + koyu mod" tasarımına geçirmek.

**Architecture:** Ortak tasarım değişkenleri ve üst menü `assets/tema.css` + `assets/tema.js` içinde; sayfaya özgü stiller mevcut `site.css` / `haftalik.css` içinde yeni değişkenleri kullanır. Kart/gösterge HTML'i `ortak.js` ve `site.js` üretir; veri sözleşmesi ve toplayıcı değişmez.

**Tech Stack:** Düz HTML/CSS/JS (derleme yok), Google Fonts (Lexend, Source Sans 3, IBM Plex Mono), satır içi SVG; testler pytest (statik denetim).

**Spec:** `docs/superpowers/specs/2026-12-01-arayuz-yenileme-design.md` · onaylı taslak: `.superpowers/taslak/calisma-3.html`

## Global Constraints
- Derleme adımı, JS çerçevesi, ücretli yazı tipi/ikon yok; emoji ikon yok (🔒 dahil → SVG).
- Veri sözleşmesi (`data/*.json`, `ozel/fiyatlar.json`) ve `kg/` değişmez.
- Taban yazı 17 px; boyut düğmesi 17 / 19 / 21 px; satır aralığı 1,55.
- Renkler taslaktaki iki palet (`[data-tema="acik"]`, `[data-tema="koyu"]`); tüm metin çiftleri ≥ 4,5:1, arayüz çizgileri ≥ 3:1.
- Talep düşüşü rengi mor (#6B46C1 açık / #B9A3F0 koyu); marka turuncusu #FF7600 yazıda kullanılmaz (yazı #B34A00 / #FFA05C).
- Rekor adı/logosu yok; yalnızca renkler.
- `prefers-reduced-motion` ile tüm hareket kapanır; yazdırma her zaman açık palet.
- Mevcut işlevler aynen çalışır: filtreler, arama, kilit açma, grafik ipuçları, 30/90 gün, yazdırma, `?v=SURUM` önbellek kırma.

## Review Focus
- Tema seçimi kaydı yokken ilk açılış: işletim sistemi koyu moddaysa koyu açılmalı; sayfa yüklenirken açık→koyu "yanıp sönme" olmamalı (tema `<head>` içinde boyamadan önce uygulanır).
- `localStorage` kapalı/özel pencere: düğmeler çalışmalı, yalnızca hatırlanmamalı (hata atmamalı).
- A++ (21 px) boyutunda 1280 px genişlikte yatay taşma olmamalı; göstergeler ve haber listesi kırılmamalı.
- Koyu modda yazdırma: çıktı açık palette olmalı.
- Lisanslı kart kilitliyken ve açıkken iki modda da okunur olmalı (kesik kenar, SVG kilit, değerler).

---

### Task 1: Tasarım değişkenleri, üst menü, tema/boyut düğmeleri

**Files:**
- Create: `assets/tema.css`, `assets/tema.js`
- Modify: `index.html`, `fiyatlar.html`, `haftalik.html` (head + üst menü), `.github/workflows/guncelle.yml` (gerekmez: `assets/**` zaten kopyalanıyor)
- Test: `tests/test_tema.py`

**Interfaces:**
- Produces: CSS değişkenleri `--zemin --yuzey --yuzey2 --cizgi --cizgi2 --metin --metin2 --soluk --marka --marka-cizgi --marka-yazi --marka-zemin --marka-ustu --ust --ust-yazi --ust-soluk --ust-hover --ust-ara --ust-cizgi --art --dus --art-zemin --dus-zemin --m-art --m-dus --t-art --t-dus --bel --golge --kilit-zemin --ozet-zemin --ozet-yazi --ozet-soluk --ozet-etiket --baslik --govde --sayi` (değerler taslaktaki gibi).
- Produces: sınıflar `.ust .ust-ic .logo .sek .ara .durum .tema .boyut .sayi svg.ik`; `<html data-tema="acik|koyu" data-boyut="1|2|3">`.
- Produces: `tema.js` → `temaUygula(t: "acik"|"koyu")`, `boyutUygula(n: 1|2|3)`; anahtarlar `kg_tema`, `kg_boyut`. Her sayfanın `<head>`'inde boyamadan önce çalışan satır içi küçük betik: kayıtlı tema yoksa `matchMedia('(prefers-color-scheme: dark)')`.

- [ ] **Step 1: Write the failing test** `tests/test_tema.py`
  - `test_tema_paletleri_aa_kontrast`: `assets/tema.css`'ten iki palet bloğunu ayrıştır; şu çiftler ≥ 4,5: (metin,zemin), (metin2,yuzey), (soluk,zemin), (soluk,kilit-zemin), (marka-yazi,yuzey), (marka-yazi,marka-zemin), (ust-yazi,ust), (ust-soluk,ust), (ozet-yazi,ozet-zemin), (ozet-etiket,ozet-zemin), (m-art,yuzey), (m-dus,yuzey), (t-art,yuzey), (t-dus,yuzey), (art,art-zemin), (dus,dus-zemin); (marka-cizgi,yuzey) ≥ 3.
  - `test_sayfalar_tema_baglantilari`: üç HTML de `assets/tema.css?v=SURUM` ve `assets/tema.js?v=SURUM` içerir; `<head>` içinde `kg_tema` okuyan satır içi betik var; `.tema` ve `.boyut` düğme grupları `aria-label` taşır.
  - `test_emoji_ikon_yok`: `assets/*.js` ve üç HTML'de "🔒" geçmez.
- [ ] **Step 2: Run** `.venv/bin/python -m pytest tests/test_tema.py -q` → FAIL (dosyalar yok).
- [ ] **Step 3: Implement** `assets/tema.css` (paletler, yazı tipleri, temel gövde, odak halkası, üst menü, `prefers-reduced-motion`, `@media print` → açık palet değişkenleri zorla), `assets/tema.js` (düğme olayları, `aria-pressed`, `localStorage` try/catch), üç sayfanın head + üst menüsü (eski `.durum-cubugu` ve `.gezinme` kaldırılır; güncelleme bilgisi `.durum` içine taşınır, `#guncellemeBilgisi` ve `#uyariBilgisi` kimlikleri korunur).
- [ ] **Step 4: Run** testler + `ruff check .` → PASS; tarayıcıda üç sayfa açılır, Açık/Koyu ve A/A+/A++ çalışır, yenileyince hatırlanır.
- [ ] **Step 5: Commit** `feat(arayüz): tema değişkenleri, üst menü, açık/koyu ve yazı boyutu`

### Task 2: Gündem sayfası düzeni ve bileşenleri

**Files:**
- Modify: `index.html` (selam satırı, `.ustblok`, `.altblok`), `assets/site.js` (haber satırı, gündem, denge, kelimeler, konular, kaynaklar markup'ı), `assets/ortak.js` (`anaGostergeleriCiz`, `grafik` çizgi kalınlığı/renk), `assets/site.css` (eski gazete stillerinin yerine yeni bileşen stilleri)
- Test: `tests/test_tema.py`

**Interfaces:**
- Consumes: Task 1 değişkenleri ve sınıfları.
- Produces: `index.html` kimlikleri: `#anaGostergeler` (4×2), `#ozetKutu #ozetListesi #ozetBilgi`, `#haberGundem` (son 7 gün, etkiye göre, filtre hapları), `#dengeDikey #dengeNot`, `#kelimeler #kelimeKutu`, `#sistemDurumu`, `#konuIzgara`, `#tum` (mevcut filtre kimlikleri aynen: `filtreDonem filtreYon filtreKategori filtreKaynak filtreEtki arama izlemeFiltre siralama haberler dahaFazla`), `#kaynakDurumu`.
- Produces: `ortak.js` → `KILIT_SVG` (string sabiti), gösterge kartı sınıfları `.k .k.kil .deg.art .deg.dus`.
- Produces: `site.js` → `haberSatiri(h)` yeni yapı: `article.haber > .serit + div(h3, p, .etiketler) + .meta`; `sistemDurumuCiz(kaynak, yz, kur, emtia)`.

- [ ] **Step 1: Write the failing test** `test_gundem_yapisi`: `index.html` içinde `#anaGostergeler`, `#ozetKutu`, `#haberGundem`, `#sistemDurumu`, `#konuIzgara`, `#tum` ve listedeki filtre kimlikleri var; `assets/site.css` "Archivo" içermez.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** taslaktaki düzen: selam (gün adı, tarih, son 24 saatte yeni haber sayısı `HABERLER` içinden, 30/90 gün), üst blok (`grid-template-columns: minmax(0,1fr) 400px`), alt blok gündem listesi (`gundemSec()` sonucundan ilk 8 + "Tüm haberler →"), sağ sütun; `sistemDurumuCiz` kaynak_durumu, yz ve kur/emtia tazeliğinden 4 satır üretir (Çalışıyor / Gecikmeli / Sorunlu). Lisanslı kilit kartında `KILIT_SVG`.
- [ ] **Step 4: Run** testler, demo (`tests/fixtures_uret.py` + `topla.py --demo`), tarayıcıda iki mod ve A++: konsol hatasız, filtreler/arama/kilit/ipucu çalışır, 1280 px'te yatay taşma yok.
- [ ] **Step 5: Commit** `feat(arayüz): Gündem sayfası yeni düzen`

### Task 3: Fiyatlar sayfası

**Files:**
- Modify: `fiyatlar.html`, `assets/fiyatlar.js`, `assets/ortak.js` (`kurKarti`, `emtiaKarti`, `ozelKarti`, `ozelTabloCiz`, `kilitFormuCiz` stilleri), `assets/site.css`
- Test: `tests/test_tema.py`

**Interfaces:**
- Consumes: Task 1–2 sınıfları, `KILIT_SVG`.
- Produces: bölümler `#kurlar #aylikOrtalama #hammaddeler #lisansli #ozelIzgara #ozelTablolar` (kimlikler korunur).

- [ ] **Step 1: Write the failing test** `test_fiyatlar_yapisi`: kimlikler var; `fiyatlar.html` yeni üst menüyü (`.ust`) kullanıyor ve "Fiyatlar" sekmesi `aria-current="page"`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** kartlar 4 sütun (≥1440 px), tablolar yeni stil (yapışkan ilk sütun, satır üzeri vurgu, yüzde renkleri `--art/--dus`), kilit çağrısı ve parola formu yeni stil (etiket görünür, alan ≥ 44 px).
- [ ] **Step 4: Run** testler; tarayıcıda örnek (uydurma) şifreli veriyle iki modda kilit aç/kapat, tablolar ve ipuçları; konsol hatasız.
- [ ] **Step 5: Commit** `feat(arayüz): Fiyatlar sayfası yeni görünüm`

### Task 4: Haftalık özet, yazdırma, belgeler

**Files:**
- Modify: `haftalik.html`, `assets/haftalik.css`, `assets/haftalik.js` (yalnızca sınıf adları gerekiyorsa), `README.md` (Dosyalar tablosu: `tema.css`, `tema.js`; Günlük kullanım: Açık/Koyu ve yazı boyutu), `CLAUDE.md` (mimari: tema dosyaları)
- Test: `tests/test_tema.py`

**Interfaces:**
- Consumes: Task 1 değişkenleri.

- [ ] **Step 1: Write the failing test** `test_yazdirma_acik_palet`: `assets/tema.css` içinde `@media print` bloğu `[data-tema="koyu"]` için açık palet değişkenlerini yeniden tanımlıyor (en az `--zemin` ve `--metin`); `haftalik.css` "Archivo" ya da sabit `#1D2421` içermiyor.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** haftalık sayfa yeni palet/yazı ve üst menü; yazdırmada menü/düğmeler gizli, A4 düzeni korunur; README ve CLAUDE.md güncelle.
- [ ] **Step 4: Run** tüm testler, ruff, demo; tarayıcıda yazdırma önizlemesi koyu moddayken açık çıkar.
- [ ] **Step 5: Commit** `feat(arayüz): Haftalık özet, yazdırma, belgeler` ve gönder; GitHub çalışması yeşil, canlı sitede üç sayfa iki modda kontrol.

### Task 5: Fiyatlar için grafiksel analiz (kullanıcı eki, 01.12.2026)

**Files:**
- Create: `assets/analiz.js` (kütüphanesiz SVG grafikler)
- Modify: `fiyatlar.html` (analiz bölümleri), `assets/fiyatlar.js`, `assets/site.css`
- Test: `tests/test_tema.py`

**Interfaces:**
- Consumes: `ortak.js` → `sayi, kacis, ayAdi, gunAdi`, `KILIT.veri`; veri: `kurlar.json`, `emtia.json`, şifreli `seriler` ve `tablolar`.
- Produces: `analiz.js` →
  - `buyukGrafik(seriler: {ad, renk, seri:[[t,v]]}[], secenek: {ondalik, aylik, endeks100}) -> string` (eksenli, ızgaralı, çok serili SVG; üzerine gelince dikey imleç ve serilerin değeri; `endeks100` ise her seri ilk noktası = 100),
  - `degisimTablosu(seri, aylik) -> {son, d1, d3, d12, enDusuk, enYuksek, ort}` (yüzdeler; veri yoksa null),
  - `cubukGrafik(satirlar: [ad, deger][], secenek: {ondalik}) -> string` (yatay, sıfır ekseni; pozitif = maliyet artışı rengi, negatif = maliyet düşüşü rengi).
- Bölümler: `#analiz` (seri seçici: kurlar + hammaddeler + kilit açıksa lisanslılar; dönem 3/6/12 ay/tümü; "100 bazlı karşılaştır"; altında değişim tablosu), kilit açıkken `#wdkGrafik` (WDK Ø26/Ø25 % sıralı çubuk) ve `#tipGrafik` (tip fiyatları aylık çizgi, grup seçimi EPDM/NBR/CR).

- [ ] **Step 1: Write the failing test** `test_analiz_yapisi`: `assets/analiz.js` var ve üç fonksiyon tanımlı; `fiyatlar.html` `#analiz`, `#wdkGrafik`, `#tipGrafik` ve `analiz.js?v=SURUM` içeriyor.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement**; lisanslı grafikler yalnızca `KILIT.veri` varken çizilir; kilitliyken kilit çağrısı.
- [ ] **Step 4: Run** testler; tarayıcıda uydurma şifreli veriyle iki modda: seri seçimi, dönem, 100 bazlı, imleç, WDK ve tip grafikleri; konsol hatasız.
- [ ] **Step 5: Commit** `feat(arayüz): fiyat grafik analizleri`
