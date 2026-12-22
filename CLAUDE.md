# Kauçuk Gündemi — Claude Code çalışma notları

## Proje
Kauçuk karışımı (compound) üreten bir fabrikanın maliyet analisti için, kauçuk sektörünü etkileyen haberleri,
TCMB kurlarını ve hammadde göstergelerini hafta içi günde üç kez (07:00, 12:00, 17:00 TR) toplayıp 2-3 yöneticiye
gösteren, fiyat eşikleri aşılınca e-posta ile uyaran statik site.
Sahibi tek kişi, Python bilgisi orta/az. **Maliyet sıfır olmalı, bakım en az olmalı.**

## Mimari
- `scripts/topla.py`: ince giriş noktası (iş akışı bunu çağırır). Kod `kg/` paketinde:
  - `kg/ortak.py`: çalışma ayarları (`DEMO`, `VERI`, `FIXTURE`, `SIMDI`) ve ortak yardımcılar. Diğer modüller bunlara
    `ortak.DEMO` biçiminde erişir; `from kg.ortak import DEMO` yazma (komut satırı/test değişikliği görünmez).
    Ağ isteği için her zaman `ortak.getir(...)` (testler bunu değiştirir).
  - `kg/ayar.py` (kaynaklar.yaml okuma/doğrulama), `kg/kaynaklar.py` (Google/Bing/RSS/sayfa izleme/manuel),
    `kg/olay.py` (aynı olayı birleştirme), `kg/yz.py` (Gemini, DeepL, anahtar kelime, günün özeti),
    `kg/kurlar.py` (TCMB), `kg/enflasyon.py` (TCMB TÜFE ve Yİ-ÜFE sayfa tablosu), `kg/emtia.py` (FRED), `kg/cikti.py` (kaynak sağlığı, YZ durumu, JSON yazımı),
    `kg/ana.py` (akış ve komut satırı), `kg/ozel.py` (lisanslı fiyatlar: Excel okuma, PBKDF2+AES-GCM şifreleme),
    `kg/kontrol.py` (kontrol modülü: fiyat eşikleri, lisanslı veri eskimesi),
    `kg/posta.py` (müdüre e-posta: akşam özeti + anlık uyarı, Gmail SMTP; lisanslı değerler yalnızca maile girer; salı 17:00 haftalık özeti
    ayrı alıcıya gider: lisanslı son değerler var, `#giris=` yok),
    `kg/puan.py` (haber puanı: `puanlama.yaml` kuralları, `puan_duzeltme.csv` elle/kilitli puan, sektör ve firma etiketi,
    rakip kaynaklarının üretimi, `siklik: gunluk`, robots.txt denetimi). Puanlama tek arayüzden geçer (`Puanlayici.puanla`);
    yapay zekâ puanlamasına geçmek için yeni puanlayıcı yazmak yeter.
- `scripts/fiyat_guncelle.py`: lisanslı fiyat Excel'ini şifreleyip `ozel/fiyatlar.json`'a yazar (yerelde, kullanıcı/Claude çalıştırır;
  parola macOS Anahtar Zinciri'nden ya da `KG_FIYAT_PAROLA`'dan; parolayı asla sohbete/loga/koda yazma). Excel depoya girmez.
- `scripts/kontrol.py`: iş akışında topla.py'den sonra çalışır; uyarı varsa iş akışı GitHub issue açar (sahibe e-posta).
  Issue ve loglar herkese açık: lisanslı değerleri ASLA yazdırma (yalnızca yön/eşik).
- `scripts/posta.py`: kontrolden sonra çalışır (push çalışmalarında değil). Ayarlar `kaynaklar.yaml` > `posta`; Secrets
  `KG_POSTA_KULLANICI`, `KG_POSTA_SIFRE`, `KG_POSTA_ALICI`, `KG_POSTA_HAFTALIK_ALICI` (adresler depoya yazılmaz). Mail içeriği loga yazılmaz.
- `kaynaklar.yaml`: kaynaklar, emtia serileri, izleme listesi, anahtar kelimeler. Kod bilmeyen kullanıcı düzenler.
  Kaynak seçenekleri: `tur` (google_news | rss | sayfa_izle), `dil` (tr | en | de), `gun` (Google arama penceresi; varsayılan TR 7, diğer 2),
  `ozet_goster: false` (telif/abonelik: yalnızca başlık), `yapay_zeka: false` (Gemini'ye gönderme; ör. robots ai-train=no),
  `ilgi_filtresi: true` (sayfa izlemede anahtar kelime filtresi), `desen` (metin ya da liste; listede hepsi geçmeli), url'de `{yil}`,
  `sektor` (sektör kodu), `haric` (başlıkta geçerse alma), `siklik: gunluk` (günde 1 istek).
  `sektorler` (10 sektör: ad + kelimeler), `rakipler` (firma, grup, arama_adlari, web_sitesi, rss_url, basin_sayfasi_url, dil;
  her biri Google Haberler + RSS + basın sayfası kaynağına dönüşür). Rakip adları herkese açık olabilir (kullanıcı onayı, 01.12.2026).
  Emtia: varsayılan FRED; `kaynak: dunya_bankasi` + `sutun` (Pink Sheet), `donusum: cent_lb | usd_kg`; `pink_sheet_url` yedek adres.
- `manuel.csv` (+ isteğe bağlı Google E-Tablo CSV): elle eklenen haberler (LinkedIn).
- `index.html` + `assets/tema.css` + `assets/site.css` + `assets/tema.js` + `assets/ortak.js` + `assets/site.js`: derleme adımı olmayan statik site.
  `tema.css`: iki palet (`[data-tema="acik"|"koyu"]`, WCAG AA; `tests/test_tema.py` ölçer), yazı tipleri (Lexend, Source Sans 3, IBM Plex Mono),
  yazı boyutu (`data-boyut` 1/2/3), üç sayfanın ortak üst menüsü. Tema `<head>` içindeki küçük betikle boyamadan önce uygulanır; seçim
  localStorage'da (`kg_tema`, `kg_boyut`). Renk yazarken sabit hex değil değişken kullan; emoji ikon yok (satır içi SVG, ör. `KILIT_SVG`).
  Ana sayfanın üstünde `ana_gostergeler` (8 kart; lisanslılar parolayla açılır). `fiyatlar.html` + `assets/analiz.js` + `assets/fiyatlar.js`: Fiyatlar sekmesi (`analiz.js`: kütüphanesiz büyük grafik, değişim tablosu, çubuk grafik; lisanslı WDK/tip grafikleri yalnızca kilit açıkken).
  `ortak.js` iki sayfanın ortak kodudur (yardımcılar, grafik, kartlar, WebCrypto şifre çözme); `site.js` yalnızca haberler.
  `haftalik.html` + `assets/haftalik.js` + `assets/haftalik.css`: yazdırılabilir haftalık yönetim özeti (aynı JSON'ları okur). Veriyi `data/*.json`'dan okur.
- `.github/workflows/guncelle.yml`: hafta içi 07:00, 12:00, 17:00 TR (04:00, 09:00, 14:00 UTC) + elle + push tetikleyicisi;
  test → demo → topla → kontrol modülü → müdüre e-posta → data commit → Pages yayını → uyarıları bildir (issue) → sorun kontrolü.
  Hafta sonu çalışma yok: pazartesi Google arama penceresi +2 gün, RSS yaş sınırı 5 gün.
- `tests/test_<modül>.py` + `tests/conftest.py` + `tests/yardimci.py` + `tests/fixtures_uret.py`: internetsiz pytest testleri. Örnek dosyalar her test çalışmasında şimdiki
  zamana göre üretilir (sabit tarihli fixture yazma; testler birkaç gün sonra kırılır).
- `pyproject.toml`: ruff ve pytest ayarları. `requirements-dev.txt`: pytest, ruff (iş akışı da kurar).

## Komutlar
```
pip install -r requirements.txt
python -m pytest -q                              # testler
ruff check .                                     # kod denetimi
python tests/fixtures_uret.py /tmp/fx && python scripts/topla.py --demo --fixture /tmp/fx --veri /tmp/demo  # internetsiz uçtan uca
python scripts/topla.py --veri /tmp/canli         # canlı deneme (data/ klasörünü kirletmez)
python -m http.server                            # site: http://localhost:8000 (data/ gerekir)
```

## Veri sözleşmesi (site bu alanlara güvenir; değiştirirsen site.js'i de güncelle)
- `haberler.json`: `{guncelleme, haberler: [{id, baslik, baslik_ozgun, ozet, etki_notu, url, kaynakAdi, kaynakTuru(haber|web|linkedin), dil, kategori(dogal|sentetik|dolgu|musteri|mevzuat|makro), yon(maliyet_artis|maliyet_dusus|talep_artis|talep_dusus|belirsiz), etki(yuksek|orta|dusuk|""), tarih, eklendi, ai, manuel, izleme[], benzerler[{baslik, url, kaynakAdi, dil, tarih, kaynak_listesi}], kaynak_listesi, ham_baslik, ham_metin, sektor(""|kod), firma, puan{etki, olcek, zaman, kesinlik (0-3), toplam (0-12), karar(kritik|izle|gec), kilitli}}]}`
  `benzerler`: aynı olayı anlatan, bu karta birleştirilmiş diğer haberler (`olay_birlestir`). Etki dengesi yalnızca ana kartları sayar.
- `kurlar.json`: `{guncelleme, tcmb_tarih, hata, kurlar: [{kod, ad, deger, onceki, degisim_yuzde, seri[[tarih,deger]] (son 90 bülten), ay, ay_ort, ay_bulten, onceki_ay, onceki_ay_ort, onceki_ay_bulten}], aylik_ortalamalar{USD|EUR|EURUSD: [[ay, ort, bulten]]}, gecmis{}}`
- `emtia.json`: `{guncelleme, kalemler: [{seri, ad, birim, siklik(günlük|aylık), aciklama, donusum(""|cent_lb|usd_kg), tarih, deger, onceki, degisim_yuzde, seri_verisi, hata}]}`
- `enflasyon.json`: `{guncelleme, kalemler: [{kod(TUFE|UFE), ad, aciklama, kaynak_url, ay, yillik, aylik, onceki_yillik, onceki_aylik, seri[[ay, yillik, aylik]] (son 60 ay), hata}]}`
  Ana göstergelerde `ENFLASYON` kodu tam satır bir kart çizer (TÜFE + Yİ-ÜFE); değişim yüzde puandır.
- `ozet.json`: `{guncelleme, maddeler: [{metin, haber_idleri[]}]}`
- `kaynak_durumu.json`: `{guncelleme, kaynaklar: [{ad, tur, son_deneme, son_basarili, son_hata, son_yeni, haber_7g, uyari, not}], yz: {durum, basarili_cagri, ardisik_sorun, etiketsiz_7g}}`
- Yayında (`_site`) `haberler.json`'dan `ham_baslik` ve `ham_metin` çıkarılır; site bu alanları kullanmamalı.
- Bu sözleşme `tests/test_ana.py::test_veri_sozlesmesi_site_alanlari` ile denetlenir; alan eklersen teste de ekle.
- `site_ayar.json`: `{ana_gostergeler: [kod], ozel_var, ozel_fiyatlar: [{kod, ad, birim, siklik, aciklama}], sektorler{kod: ad}, rakipler: [{firma, grup, web_sitesi}]}` (değer içermez).
- Haftalık Excel (CSV, tarayıcıda üretilir): maliyet etkisi (TL/kg) ve aksiyon sütunları boş gelir; şirket içi bilgi siteye/depoya yazılmaz.
- `ozel/fiyatlar.json` (data/ dışında, elle güncellenir): şifreli zarf surum 2 `{surum, kdf, tur, anahtarlar[{ad(sahip|mudur), tuz, iv, sarili}], iv, veri, guncelleme}`
  (rastgele ana anahtar her parola için ayrı sarılı; surum 1 `{tuz, iv, veri}` hâlâ okunur). Müdür parolası `KG_MUDUR_PAROLA` (Secrets):
  maildeki bağlantıya `#giris=` olarak girer, site okuyup adresten siler. Loga/issue'ya asla yazma.
  Çözülünce `{guncelleme, seriler: [{kod, ad, birim, siklik, aciklama, seri[[tarih,deger]]}]}`. Biçim `kg/ozel.py` ile `assets/ortak.js` arasında aynı kalmalı.
- `gorulen.json`, `uyari_durumu.json`, `posta_durumu.json` (yalnızca anahtar/tarih): iç kullanım, yayınlanmaz.

## Kurallar
- Ücretli servis, kredi kartı isteyen hesap ya da sürekli çalışan sunucu önerme. Sıfır maliyet ana kriter.
- LinkedIn'i otomatik çekme (kullanım koşulları). Elle ekleme yolu kalır.
- Telif: yalnızca başlık + kısa özet + bağlantı. `ozet_goster: false` kaynaklarda metin alınmaz ve gösterilmez.
- Yapay zekâ çıktıları sitede "YZ" ile işaretli kalır. Gemini'ye yalnızca herkese açık haber metni gönderilir.
- Hiçbir koşulda sistem durmamalı: her dış kaynak try/except içinde, hata kaynak durumuna yazılır, önceki veri korunur.
- API anahtarları yalnızca GitHub Secrets'ta. Koda, loglara, `data/`'ya yazılmaz.
- Depo ve site herkese açık: şirket içi bilgi, müşteri adı, fiyat yazma.
- Kod ve arayüz Türkçe (değişken/fonksiyon adları dahil). Yeni kod mevcut adlandırmaya uysun.
- Her değişiklikten sonra testleri ve demo çalıştırmayı çalıştır. Yeni davranışa test ekle.
- Bağımlılık eklemeden önce gerçekten gerekli mi düşün; eklersen `requirements.txt`'e üst sınırla yaz.
- Frontend'e derleme adımı (npm, bundler) ekleme; düz HTML/CSS/JS kalır.
- Geri dönüşü zor işlemlerden önce (depo oluşturma, push, secrets, Pages ayarı) kullanıcıya sor.
- Yeni kaynak eklemeden önce canlı dene ve robots.txt'yi kontrol et. `Disallow: /` olan siteyi açma; bot engelini (403, Cloudflare,
  Akamai) aşmaya çalışma; bunun yerine Google Haberler `site:` sorgusuyla yalnızca başlık + bağlantı al.
- Ücretli/lisanslı fiyat verisini (ICIS, Platts vb.) herkese açık siteye koyma; kullanıcı verse bile önce lisans/gizlilik kararını sor.
- Gemini ücretsiz günlük kotası dar: elle art arda çalıştırma kotayı bitirir. Push çalışmaları zaten YZ'siz; YZ'yi denemek için
  tek bir `workflow_dispatch` yeter.
- Depo: https://github.com/tahamert1/kaucuk-gundemi (kişisel hesap). Bot her çalışmada `data/`'yı commit'ler: yerelde
  değişiklikten önce `git pull --rebase`. `gh` aracı `~/.local/bin/gh` konumunda.
- İş akışındaki "Sorun kontrolü" yalnızca bakımcının müdahale etmesi gereken durumlarda kırmızı bitmeli (e-posta yorgunluğu).
- Push ile tetiklenen çalışmalarda Gemini kapalıdır (kota koruması); bu davranışı koru.
