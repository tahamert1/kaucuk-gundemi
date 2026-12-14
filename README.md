# Kauçuk Gündemi

Kauçuk sektörünü etkileyen haberleri, TCMB kurlarını ve hammadde göstergelerini **hafta içi her gün 07:00, 12:00 ve 17:00'de**
kendiliğinden toplayan, yabancı haberleri Türkçeye çeviren, maliyet etkisine göre etiketleyen, fiyatları izleyip eşik aşılınca
e-posta gönderen site.

- **Site:** https://tahamert1.github.io/kaucuk-gundemi/ · **Fiyatlar:** `fiyatlar.html` · **Haftalık özet:** `haftalik.html`
- **Depo:** https://github.com/tahamert1/kaucuk-gundemi
- **Maliyet:** Yok. GitHub (ücretsiz hesap) + Google Gemini API (ücretsiz katman). Sunucu, kredi kartı ya da abonelik gerekmez.

**İçindekiler:** [Yapılacaklar tablosu](#yapılacaklar-tablosu) · [Kaynaklar](#kaynaklar-neyi-karşılıyor) ·
[Günlük kullanım](#günlük-kullanım) · [Lisanslı fiyatlar](#lisanslı-fiyatlar-icis-platts-sicom) ·
[Kontrol modülü](#kontrol-modülü-fiyat-uyarıları) · [Müdüre e-posta](#müdüre-e-posta-akşam-özeti-ve-anlık-uyarı) · [Sorun giderme](#sorun-giderme) · [Açık riskler](#açık-riskler-ve-sonraki-adımlar) ·
[Bilinmesi gerekenler](#bilinmesi-gerekenler) · [Sıfırdan kurulum](#sıfırdan-kurulum-başka-bir-hesaba-taşırken) · [Dosyalar](#dosyalar)

---

## Yapılacaklar tablosu

Site kendi kendine çalışır. Senin yapacakların bunlarla sınırlı:

| Ne zaman | Ne yapılır | Nereden | Süre |
|---|---|---|---|
| **Günlük** | Hiçbir şey zorunlu değil. Siteye bak; önemli bir LinkedIn/forum gönderisi gördüysen ekle | Site; Google Form ya da `manuel.csv` | 0–2 dk |
| **Günlük** (gelirse) | "Fiyat uyarısı" e-postası gelirse oku; gerekirse sitede ilgili göstergeye bak. Depodaki kaydı (issue) kapatabilirsin | E-posta, GitHub > Issues | 1 dk |
| **Excel geldikçe** | Lisanslı fiyat Excel'ini (ICIS, Platts, SICOM) şifreleyip gönder ([adımlar](#lisanslı-fiyatlar-icis-platts-sicom)) ya da Claude Code'a "şu Excel'i ekle" de | Terminal | 2 dk |
| **Günlük** (gelirse) | GitHub'dan "Run failed" e-postası gelirse e-postadaki bağlantıyla kırmızı çalıştırmayı aç, en alttaki "Sorun kontrolü" çıktısını oku, [Sorun giderme](#sorun-giderme) tablosuna bak | E-posta, GitHub > Actions | 5 dk |
| **Haftalık** | Yönetim toplantısından önce **Haftalık özet > Yazdır / PDF** | Site > Haftalık özet | 2 dk |
| **Haftalık** | Sitenin en altındaki **Kaynak durumu**na göz at: "7 gündür haber gelmedi" yazan kaynak varsa sorgusunu düzelt ya da kapat | Site > Kaynak durumu; `kaynaklar.yaml` | 5 dk |
| **Aylık** | TÜİK (GTİP 4001–4005 ithalat/ihracat) ve Eurostat dış ticaret verisine elle bak (otomatik alınamıyor) | veriportali.tuik.gov.tr, ec.europa.eu/eurostat | 15 dk |
| **Aylık** | `manuel.csv`'den 90 günden eski satırları sil (isteğe bağlı; sitede zaten görünmezler) | GitHub > `manuel.csv` | 2 dk |
| **Yılda bir** | [Yılda bir bakım](#yılda-bir-bakım-10-dakika) listesi: Actions sürüm uyarıları, Gemini model adı, sorguların gözden geçirilmesi | GitHub | 10–20 dk |
| **Devirde** | Bakımı başkası devralırsa [Sahiplik ve devir](#sahiplik-ve-devir) adımları | GitHub | 15 dk |

---

## Kaynaklar neyi karşılıyor?

| İstenen | Durum |
|---|---|
| Doğal/sentetik kauçuk, karbon siyahı, EUDR, otomotiv (OSD/OİB), lastik üreticileri haberleri (TR + EN) | Otomatik (Google Haberler aramaları; Google erişilemezse aynı arama Bing Haberler'de yapılır) |
| Sektör yayınları: European Rubber Journal, Rubber World, Tyrepress, Tire Technology International | Otomatik (kendi RSS'leri). ERJ yalnızca başlık + bağlantı (abonelik). Tyrepress haberleri yapay zekâya gönderilmez (sitenin isteği) |
| Rubber News, Argus Media (bütadien, stiren, kraker), Turkchem | Otomatik, başlıklar Google Haberler'den (siteleri bot engelli ya da içerik ücretli); yalnızca başlık + bağlantı |
| Resmi kaynaklar: ANRPC (aylık doğal kauçuk istatistikleri, piyasa haberleri), IRSG (aylık kauçuk bülteni), İKMİB (kauçuk sektör raporları, duyurular), Kauçuk Derneği (duyurular, eğitimler, Kauçuk Dergisi sayıları), AB Komisyonu (EUDR haberleri) | Otomatik (sayfa izleme): sayfada yeni bir duyuru ya da rapor çıkınca sitede haber olarak görünür |
| TCMB kurları ve EUR/USD paritesi | Otomatik (TCMB), aylık ortalamalarla (eksik günler TCMB arşivinden tamamlanır) |
| Enflasyon: TÜFE ve Yİ-ÜFE (yıllık ve aylık %) | Otomatik (TCMB enflasyon sayfaları, TÜİK verisi; ayda bir değişir). Ana göstergelerde tam satır, Fiyatlar sayfasında son 12 ay tablosu |
| Dünya, Ekonomim, SunSirs | Otomatik, yalnızca başlık + bağlantı (telif) |
| LinkedIn, giriş gerektiren forumlar | Elle (`manuel.csv` ya da Google Form); kullanım koşulları otomatik çekmeye izin vermiyor |
| WDK (Alman Kauçuk Sanayii Birliği) | Basın bültenleri otomatik (Almanca, Türkçeye çevrilir). Konjonktür raporları ve hammadde bilgileri yalnızca üyelere açık |
| SICOM | Aylık: sitedeki TSR20 ve RSS3, SGX/SICOM en yakın vade kontratının aylık ortalamasıdır. Günlük fiyat ücretsiz ve izinli bir kaynaktan alınamıyor; günlük yön ANRPC piyasa haberlerinden izlenir |
| ICIS (bütadien, stiren), Platts | **Yok.** Ücretli lisanslı fiyat verisi; siteleri otomatik erişimi engelliyor ve herkese açık bir sitede yayımlanmaları lisansa aykırı olur. Bütadien arzını etkileyen gelişmeler Argus başlıklarından ve haberlerden izlenir |
| Bilerek eklenmeyenler | Rubber Journal Asia (robots.txt tüm otomatik erişimi yasaklıyor), Tire Business, Tire Review, ECHA (bot engeli), ICIS (Google'daki başlıkları çoğunlukla ücretli rapor sayfaları), TÜİK ve Eurostat (haber değil, sorguyla çalışan veri portalları; aylık elle bakılır), Malezya Kauçuk Kurulu (sayfa JavaScript ile yükleniyor) |
| Hammadde göstergeleri | **Kısmen.** Doğal kauçuk TSR20 ve RSS3 (Dünya Bankası Pink Sheet, aylık, $/kg ve bugünkü kurla TL/kg), Avrupa doğal gazı ve çinko (Pink Sheet, aylık); Brent (günlük), doğal kauçuk (IMF, aylık) ve ABD sentetik kauçuk üretici fiyat endeksi (aylık) FRED'den. Hepsi anahtarsız ve gecikmeli yayımlanır. Bütadien, stiren ve günlük kauçuk vadeli fiyatı için ücretsiz ve izinli kaynak yok; bunlar haberlerden izlenir |

## Sahiplik ve devir

- Site şu an **kişisel** GitHub hesabında (`tahamert1`) çalışıyor. Sen ayrılırsan ya da hesaba erişemezsen site durmaz ama
  bakımı kimse yapamaz. Önlem olarak ileride depoyu ücretsiz bir GitHub **Organization**'a taşıyıp (Settings > General >
  Transfer ownership) bir yöneticiyi ikinci sahip yapabilirsin; site adresi değişir, veriler aynen taşınır.
- **BT / yönetici onayı:** Site herkese açık bir adreste yayınlanıyor. Şirket kuralları için bir kez sor.
- **Devir notu:** GitHub, zamanlanmış iş akışı hata verdiğinde e-postayı `guncelle.yml` içindeki `cron` satırını en son
  değiştiren kişiye gönderir. Bakımı devralan kişi bu satırı bir kez düzenleyip kaydetmeli (örneğin dakikayı 0'dan 1'e alıp geri almak).
  Gemini anahtarı da devralanın kendi Google hesabından alınıp **Settings > Secrets** içinde yenilenmeli.

## Sıfırdan kurulum (başka bir hesaba taşırken)

> Bu site kurulu ve çalışıyor; bu bölüm yalnızca siteyi başka bir hesapta yeniden kurmak gerekirse içindir.

### 1. GitHub deposu aç
1. https://github.com adresinde ücretsiz bir hesap aç (varsa giriş yap).
2. Sağ üstteki **+** düğmesi > **New repository**.
3. Repository name: `kaucuk-gundemi`. Görünürlük: **Public** (ücretsiz planda site yalnızca herkese açık depoda yayınlanabilir).
4. **Create repository**.

### 2. Dosyaları yükle
1. Depo sayfasında **uploading an existing file** bağlantısına tıkla.
2. Bu klasördeki tüm dosya ve klasörleri sürükleyip bırak: `index.html`, `fiyatlar.html`, `haftalik.html`, `assets/`, `ozel/`, `kaynaklar.yaml`, `manuel.csv`,
   `requirements.txt`, `requirements-dev.txt`, `pyproject.toml`, `README.md`, `scripts/`, `kg/`, `tests/`, `.github/`.
3. **Commit changes**.

> `.github` klasörü gizli olduğu için bazı bilgisayarlarda görünmez. Yüklendiğini kontrol et:
> depoda `.github/workflows/guncelle.yml` dosyası görünmeli. Görünmüyorsa **Add file > Create new file**
> ile dosya adına `.github/workflows/guncelle.yml` yaz ve dosyanın içeriğini yapıştır.

### 3. Gemini API anahtarı al (ücretsiz)
1. https://aistudio.google.com adresine Google hesabınla gir.
2. **Get API key** > **Create API key**. Anahtarı kopyala.
3. GitHub deposunda **Settings > Secrets and variables > Actions > New repository secret**.
4. Name: `GEMINI_API_KEY`, Secret: kopyaladığın anahtar. **Add secret**.

İsteğe bağlı yedek çeviri: https://www.deepl.com/pro-api adresinden **DeepL API Free** anahtarı alıp
aynı yere `DEEPL_API_KEY` adıyla ekle. Gemini çalışmadığında başlıkları DeepL çevirir.

### 4. Ayarları aç
1. **Settings > Actions > General > Workflow permissions**: **Read and write permissions** seç, **Save** (çoğu hesapta gerekmez ama ilk çalıştırmada "Permission denied" hatası alırsan bunu yap).
2. **Settings > Pages > Build and deployment > Source**: **GitHub Actions** seç.

### 5. İlk çalıştırma
1. **Actions** sekmesi > soldan **Haberleri güncelle** > **Run workflow** > **Run workflow**.
2. 2–4 dakika sonra yeşil tik çıkar.
3. Site adresi: `https://KULLANICI-ADIN.github.io/kaucuk-gundemi/`
   (Settings > Pages sayfasında da yazar.) Bu bağlantıyı yöneticilerle paylaş.

Bundan sonra site hafta içi her gün **07:00**, **12:00** ve **17:00** civarında kendiliğinden güncellenir (hafta sonu güncellenmez;
pazartesi sabahı hafta sonunun haberleri de toplanır). `manuel.csv` ya da
`kaynaklar.yaml` dosyasını değiştirdiğinde de birkaç dakika içinde güncellenir (bu çalışmalar yapay zekâ kotası harcamaz;
o haberler sonraki zamanlanmış çalışmada Türkçeye çevrilir).
GitHub zamanlanmış işleri bazen 5–30 dakika gecikmeli çalıştırır; bu normaldir.

Ciddi bir sorun olursa çalıştırma kırmızı biter ve GitHub sana e-posta gönderir: bir kaynaktan 48 saattir veri gelmiyorsa,
yapay zekâ anahtarı/modeli reddedildiyse ya da kota sorunu iki zamanlanmış çalışma üst üste sürdüyse, TCMB kurları 7 günden eskiyse,
bir hammadde göstergesi güncellenemiyor ve verisi eskidiyse (aylık 100, günlük 14 gün) veya veri depoya kaydedilemediyse. Site yine de son verilerle yayınlanır. Tek bir kaynaktaki sorun yöneticilere gösterilmez,
yalnızca sitenin altındaki **Kaynak durumu** bölümünde görünür.

---

## Günlük kullanım

Hiçbir şey yapman gerekmez. İstersen:

| İş | Nasıl |
|---|---|
| Hemen güncelle | Actions > Haberleri güncelle > Run workflow |
| LinkedIn'de ya da bir forumda gördüğün haberi ekle | Telefondan Google Form (en kolayı, aşağıda) ya da depoda `manuel.csv` > kalem simgesi > yeni satır > Commit |
| Haftalık toplantı için özet | Sitede **Haftalık özet** > **Yazdır / PDF** (son 7 günün öne çıkanları, kur ve hammadde haftalık değişimi) |
| Fiyatlara bak | Ana sayfanın üstünde 8 ana gösterge (lisanslılar kilit simgeli, parolayla); tümü için **Fiyatlar** sekmesi (kurlar, hammaddeler, lisanslı fiyatlar, 30/90 gün grafik) |
| Koyu mod / büyük yazı | Üst menünün sağındaki **Açık / Koyu** ve **A / A+ / A++** düğmeleri; seçim o tarayıcıda hatırlanır. Yazdırma her zaman açık renkte çıkar |
| Ana sayfadaki göstergeleri değiştir | `kaynaklar.yaml` > `ana_gostergeler` |
| Uyarı eşiklerini değiştir | `kaynaklar.yaml` > `uyarilar` |
| Kaynak ekle / çıkar / kapat | `kaynaklar.yaml` dosyasını düzenle (dosyanın içinde açıklama var) |
| İzlenen kelimeleri değiştir | `kaynaklar.yaml` > `izleme_listesi` |
| Bir kaynak bozuldu mu? | Ana sayfada sağdaki **Sistem durumu** kutusu ve en alttaki **Kaynak durumu** bölümü; ciddi sorun varsa üst menünün altında kırmızı uyarı şeridi çıkar |

### `manuel.csv` örnek satırı
```
tarih,baslik,url,ozet,kaynak,kategori,yon,etki,firma,sektor
2026-11-27,Bir karbon siyahı üreticisi bakım duruşu duyurdu,https://www.linkedin.com/posts/...,Teslimatlarda iki haftalık gecikme olabilir.,LinkedIn (manuel),dolgu,maliyet_artis,orta,Örnek Karbon,hammadde
```
- `firma` (isteğe bağlı): haber bir rakip, müşteri ya da tedarikçiyle ilgiliyse adı; sitede **Rakipler** bölümünde görünür.
- `sektor` (isteğe bağlı): sektör kodu ya da adı (ör. `madencilik` ya da `Madencilik`); boşsa kelimelerden bulunur.
- `kategori`: dogal, sentetik, dolgu, musteri, mevzuat, makro
- `yon`: maliyet_artis, maliyet_dusus, talep_artis, talep_dusus, belirsiz
- `etki`: yuksek, orta, dusuk
- Metinde virgül varsa o alanı tırnak içine al: `"Fiyat, iki hafta içinde artacak."`
- Dosyayı Excel'de açıp kaydetmek yerine GitHub'da düzenle (Excel noktalı virgülle kaydedebilir; betik bunu da okur ama en güvenlisi budur).
- **Depo herkese açık.** Bu dosyaya şirket içi yorum ya da gizli bilgi yazma; sadece haberin kendisini ekle.

## Haber puanı, sektörler ve rakipler

Her haber dört ölçüte göre 0-3 puan alır; toplam 0-12:

| Ölçüt | 3 | 2 | 1 |
|---|---|---|---|
| Etki | Rakip/müşteri firma ya da ana hammadde (doğal kauçuk, TSR20, karbon siyahı, SBR, EPDM, butadien) | Sektör kelimesi | Diğer |
| Ölçek | AB, Avrupa, global, hammadde üretici ülkeler (Tayland, Endonezya…) | Türkiye, Bakanlık, OSD… | Diğer |
| Zaman | Oldu / şimdi (arttı, başladı, bu hafta) | Önümüzdeki aylar | Uzak vade (2028 sonrası) ya da tarih/olay bildirmeyen haber (varsayılan) |
| Kesinlik | İmzalandı, başladı, arttı | Onaylandı, ihale açıldı, bekleniyor | Planlanıyor, değerlendiriliyor (varsayılan) |

**Karar:** 9-12 **Kritik** (sitede kırmızı), 6-8 **İzle**, 0-5 **Geç**. "Tüm haberler" listesi varsayılan olarak Geç'leri göstermez
(soldaki "Karar" filtresinden "Tümü" seçilerek görülür).
Bizi doğrudan ilgilendirmeyen haber (etki 0-1: genel ekonomi, borsa/hisse, tüketiciye yönelik kış lastiği haberi) toplamı
yüksek olsa da en fazla İzle olur (`puanlama.yaml > esikler > kritik_en_az_etki`). Sektör: haber, geldiği aramanın
sektörünü hiç anmıyor ama başka bir sektörün kelimesini içeriyorsa o sektöre yazılır.
Müşteri sektörlerinde fabrika yatırımı, kapanma, üretim durdurma ve işten çıkarma haberleri en yüksek etkiyi (3) alır;
otomotiv için bu gelişmeleri ayrıca arayan üç kaynak vardır (Türkçe genel, Türkiye'deki üreticiler, İngilizce Avrupa).

| İş | Nasıl |
|---|---|
| Puan kurallarını değiştir | `puanlama.yaml` (kelime listeleri ve eşikler; dosyanın başında açıklama var). Bir sonraki çalışmada tüm haberler yeniden puanlanır |
| Bir haberin puanını elle düzelt | `puan_duzeltme.csv` > yeni satır: `bağlantı,etki,ölçek,zaman,kesinlik` (ör. `https://...,3,2,3,3`). Bu puan kilitlenir, otomatik hesap ezmez |
| Sektörleri / sektör kelimelerini değiştir | `kaynaklar.yaml` > `sektorler` (10 sektör: otomotiv, ağır ticari ve lojistik, lastik ve kaplama, hammadde, madencilik, raylı sistemler, inşaat ve iş makineleri, savunma ve havacılık, endüstriyel hortum, AB regülasyonları) |
| Rakip / müşteri / tedarikçi ekle | `kaynaklar.yaml` > en sondaki `rakipler` (örnek kayıt orada). Her firma için Google Haberler araması, varsa RSS, yoksa basın sayfası (günde bir kez, robots.txt izin veriyorsa) kendiliğinden eklenir |
| Firmanın LinkedIn paylaşımı | Otomatik alınmaz; `manuel.csv`'ye `firma` sütunuyla ekle |
| Haftalık Excel | Sitede **Haftalık özet > Excel'e aktar**: son 7 günün Kritik ve İzle haberleri (tarih, sektör, firma, başlık, link, karar, puan, maliyet etkisi, aksiyon). Maliyet etkisi ve aksiyon sütunları boş gelir; Excel'de doldurursun (bu bilgiler siteye yazılmaz) |
| Haberleri hemen çek | Actions > Haberleri güncelle > Run workflow (zaten hafta içi günde 3 kez kendiliğinden çalışır) |

Puan kelime kurallarıyla hesaplanır (yapay zekâ kotası harcanmaz). Kod, ileride yapay zekâ ile puanlamaya geçilebilecek şekilde
tek bir puanlayıcıdan geçer (`kg/puan.py`).

### LinkedIn ve forum haberleri neden elle?
LinkedIn'in kullanım koşulları gönderilerin otomatik çekilmesine izin vermiyor; giriş gerektiren forumlar da aynı durumda.
Bu yüzden site bunları kendisi toplamaz. Önemli bir gönderi gördüğünde 30 saniyede elle eklersin: telefonda gönderinin
**Paylaş > Bağlantıyı kopyala** seçeneğiyle bağlantıyı al, aşağıdaki Google Form'a yapıştır, bir cümleyle ne olduğunu yaz.
Elle eklenenler sitede "Elle eklendi" rozetiyle görünür ve yapay zekâya gönderilmez (yön ve etkiyi sen seçersin).
Kurumların kendi sitelerindeki duyurular (İKMİB, Kauçuk Derneği vb.) ise `kaynaklar.yaml`'daki sayfa izleme ile kendiliğinden gelir.

### Telefondan eklemek için (isteğe bağlı)
1. Google Formlar'da `tarih, baslik, url, ozet, kaynak, kategori, yon, etki` sorularıyla bir form aç; yanıtları bir E-Tabloya bağla.
2. E-Tabloda sütun başlıklarını bu adlarla düzenle. **Dosya > Paylaş > Web'de yayınla > CSV** ile bağlantıyı al.
   Tarih `27.11.2026` ya da `2026-11-27` olabilir. Kategori, yön ve etki için formda açılır liste kullan; sitedeki
   Türkçe adlar ("Maliyet artışı", "Dolgu ve kimyasallar", "Yüksek") ya da kodlar (`maliyet_artis`) kabul edilir.
3. Bağlantıyı `kaynaklar.yaml` içindeki `manuel_csv_url` satırına yapıştır.

Elle eklenen bir haberi kaldırmak için satırı sil. 90 günden eski satırlar sitede görünmez; dosyayı arada bir temizleyebilirsin.

---

## Lisanslı fiyatlar (ICIS, Platts, SICOM)

Bu fiyatlar şirket aboneliğinden gelen **lisanslı verilerdir**; site herkese açık olduğu için açık yayımlanmazlar.
Depoda yalnızca **şifreli** bir dosya (`ozel/fiyatlar.json`) durur; sitede **parola** girilince tarayıcıda çözülür.
Excel'in kendisi depoya hiçbir zaman girmez (`.gitignore` engeller). Parolayı yalnızca yöneticilerle paylaş.

**İlk kurulum (bir kez):**
1. Tahmin edilemeyen bir parola belirle (en az 8 karakter; büyük/küçük harf, rakam ve işaret karışık; firma adı ya da yıl değil) ve bu Mac'e kaydet: `python scripts/fiyat_guncelle.py --parola-kaydet`
2. Aynı parolayı GitHub'a ekle: depo > **Settings > Secrets and variables > Actions > New repository secret**,
   Name: `KG_FIYAT_PAROLA`. (Kontrol modülü lisanslı fiyatların eşik ve eskime kontrolü için kullanır; değerler hiçbir yere yazılmaz.)
3. Parolayı 2-3 yöneticiye güvenli bir yoldan ilet (şirket içi mesaj; e-posta zincirinde bırakma).

**En kolay yol (ekran görüntüsüyle):** Claude Code'a yeni tabloların ekran görüntüsünü gönder ve "lisanslı fiyatları güncelle" de.
Claude değerleri yazıya geçirir, denetler, şifreleme komutunu terminalinde başlatır (parola Anahtar Zinciri'nden alınır, ekranda görünmez),
yazıya geçirdiği geçici dosyayı siler ve şifreli dosyayı gönderir. Sonra sitede birkaç değeri kendi tablonla karşılaştır.

**Excel geldikçe (elle):**
1. Excel'in bir sayfasında **Tarih** başlıklı bir sütun ve seri başlıkları olsun (ör. `SICOM`, `ICIS BDE`, `ICIS STY`, `Platts`).
   Başlık adları `kaynaklar.yaml` > `ozel_fiyatlar` > `sutun` listesindekilerden biri olmalı; farklıysa oraya ekle.
   Tarih `27.11.2026`, `2026-11-27` ya da Excel tarih hücresi olabilir. Yalnızca yeni satırları içeren bir Excel de yeter:
   eski değerler korunur, aynı tarih varsa yenisi geçerli olur.
2. Proje klasöründe: `python scripts/fiyat_guncelle.py dosya.xlsx` (parola Anahtar Zinciri'nden alınır)
3. Gönder: `git add ozel/fiyatlar.json && git commit -m "Fiyat verisi" && git push`. Birkaç dakika içinde sitede görünür.

Kontrol: `python scripts/fiyat_guncelle.py --kontrol` (seri adları ve son tarihleri gösterir, değer yazmaz).
Parola değiştirmek: `python scripts/fiyat_guncelle.py --parola-degistir`, sonra 1. ve 2. adımı yeni parolayla tekrarla.
**Parola unutulursa** şifreli geçmiş açılamaz: `ozel/fiyatlar.json`'u silip Excel'lerden yeniden oluştur.

## Kontrol modülü (fiyat uyarıları)

Her çalışmada (hafta içi 3 kez) göstergelerin son değeri bir öncekiyle karşılaştırılır. `kaynaklar.yaml` > `uyarilar` >
`esikler` içindeki yüzdeyi aşan değişim olursa GitHub depoda **"Fiyat uyarısı: tarih saat"** başlıklı bir kayıt (issue) açar
ve sana **e-posta** gelir. Örnek: USD/TRY bir bültende %1,5'ten fazla değişti, Brent %4 düştü, ICIS BDE %5'ten fazla arttı.

- Aynı uyarı (aynı gösterge, aynı tarih) bir kez gelir. Kaydı okuduktan sonra **Close issue** ile kapatabilirsin.
- Lisanslı fiyatlarda yalnızca yön ve eşik yazılır, **değer yazılmaz** (depodaki kayıtlar herkese açıktır).
- `eskime_gun`: lisanslı bir seri bu kadar gün güncellenmezse "yeni Excel gönder" hatırlatması gelir.
- Sistem sorunları (kaynak 48 saattir gelmiyor, TCMB kurları eski, hammadde güncellenemiyor, yapay zekâ reddedildi)
  bundan ayrı olarak kırmızı çalışma e-postasıyla bildirilir (bkz. [Sorun giderme](#sorun-giderme)).
- E-posta gelmiyorsa: GitHub > sağ üst profil > **Settings > Notifications** > "Email" açık mı; depo sayfasında **Watch** > "All activity".

---

## Müdüre e-posta (akşam özeti ve anlık uyarı)

İki tür mail gider (ayarlar `kaynaklar.yaml` > `posta`):

- **Akşam özeti:** hafta içi 17:00 çalışmasından sonra (GitHub gecikmesiyle ~17:15–18:00) günde bir kez. Günün özeti (YZ),
  son 24 saatin Kritik haberleri (en fazla 10), kurlar ve Brent (%1'i aşan değişim kalın), yeni gelen aylık hammadde ve
  **lisanslı fiyatlar** (değeriyle; %1'i aşarsa) ve yeni ay enflasyonu.
- **Anlık uyarı:** 07:00 ve 12:00 çalışmalarında kur ±%3, Brent ±%5 ya da 12/12 puanlı haber çıkarsa ayrı mail. Normal günlerde gelmez.
- Aynı madde iki kez gönderilmez. Kod değişikliğiyle (push) tetiklenen çalışmalar mail göndermez.
- Lisanslı değerler yalnızca maile girer; loglara, issue'lara ve `data/`'ya yazılmaz.

**Kurulum (bir kez, 5 dakika):**
1. Gönderen Gmail hesabında iki adımlı doğrulama açık olmalı. https://myaccount.google.com/apppasswords sayfasında
   "Kaucuk Gundemi" adıyla bir **uygulama şifresi** oluştur (16 harf; boşluklarla görünür, olduğu gibi yapıştırabilirsin).
2. Depo > **Settings > Secrets and variables > Actions > New repository secret** ile üç kayıt ekle:
   `KG_POSTA_KULLANICI` (gönderen Gmail adresi), `KG_POSTA_SIFRE` (uygulama şifresi), `KG_POSTA_ALICI` (müdürün adresi;
   birden fazlaysa virgülle). Adresler depoya yazılmaz.
3. İlk akşam maili müdürün gereksiz (spam) klasörüne düşebilir; "spam değil" işaretlenmeli.
4. Göndermeden görünümü denemek için: `python scripts/posta.py --onizle /tmp/ozet.html` (dosyayı tarayıcıda aç).
5. Gerçek gönderimi denemek için: GitHub > **Actions > Haberleri güncelle > Run workflow** > "Akşam özetini hemen [Deneme] olarak gönder" kutusunu işaretle.
6. **Müdüre ayrı parola ve hızlı giriş:** `python scripts/fiyat_guncelle.py --mudur-parolasi` müdür için rastgele bir parola üretir
   (ekrana yazmaz), şifreli fiyat dosyasına ikinci bir kilit olarak ekler, Anahtar Zinciri'ne (`kaucuk-gundemi-mudur`) ve
   GitHub Secrets'a (`KG_MUDUR_PAROLA`) kaydeder. Sonra `ozel/fiyatlar.json`'u gönderin. Maillerdeki site bağlantısı artık
   `#giris=...` içerir: tıklayınca lisanslı fiyatlar parola sorulmadan açılır (bağlantının `#` sonrası sunucuya gitmez, site
   adres çubuğundan siler). Mail iletilirse alan kişi de görür. İptal: `--mudur-kaldir` (sizin parolanız etkilenmez).

Durdurmak için `kaynaklar.yaml` > `posta` > `aktif: false`. Uygulama şifresi iptal edilirse iki başarısız denemeden sonra
"Sorun kontrolü" kırmızı biter.

---

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| Sitede "Haber verisi yüklenemedi" | Actions'ta iş akışını bir kez çalıştır. Site dosyadan açıldıysa GitHub Pages adresinden aç. |
| Actions kırmızı (başarısız) | Kırmızı çalıştırmaya tıkla, hatalı adımın çıktısını oku. "Permission denied" ise Kurulum 4.1'i kontrol et. |
| Haberler İngilizce ve "Etiketlenmedi" yazıyor | Gemini anahtarı eksik ya da ücretsiz kota doldu (sitenin altında "Kaynak durumu" bölümünde yazar). Anahtarı Settings > Secrets'ta kontrol et. Kota sorunuysa sonraki çalışmalarda son 3 günün etiketsiz haberleri kendiliğinden yeniden işlenir. |
| Gemini "model bulunamadı" hatası | Settings > Secrets and variables > Actions > **Variables** > `GEMINI_MODEL` adıyla güncel model adlarını virgülle ekle (ör. aistudio.google.com'da görünen iki Flash modeli; ilki çalışmazsa ikincisi denenir). |
| Logda "GenerateRequestsPerDay…FreeTier" | Gemini'nin günlük ücretsiz hakkı doldu. Bir şey yapma: yedek model denenir, etiketlenemeyen haberler sonraki çalışmalarda yeniden gönderilir. |
| Bir kaynaktan haber gelmiyor | `kaynaklar.yaml`'da sorguyu sadeleştir ya da `aktif: false` yap. Türkçe aramada tırnaklı ifadeleri `OR` ile bağlamak güvenilmez; her ifadeyi ayrı kaynak yap. |
| "Sorun kontrolü": Hammadde 'Doğal kauçuk TSR20' güncellenemiyor | Dünya Bankası sayfası değişmiş olabilir: [Yılda bir bakım](#yılda-bir-bakım-10-dakika) içindeki `pink_sheet_url` adımı. |
| Sayfa izleme kaynağında başlıklar anlamsız ("Devamı" gibi) | Sitenin tasarımı değişmiş olabilir; kaynağı `aktif: false` yapıp Claude Code'a "sayfa izleme başlıklarını düzelt" de. |
| Sitede lisanslı fiyatlar "Veri bekleniyor" | `ozel/fiyatlar.json` henüz yok: [Lisanslı fiyatlar](#lisanslı-fiyatlar-icis-platts-sicom) adımları. |
| Parola doğru ama "Parola yanlış" diyor | Dosya yeni bir parolayla şifrelenmiş olabilir; güncel parolayı kontrol et. Tarayıcı çok eskiyse güncelle. |
| `fiyat_guncelle.py`: "Excel'de 'Tarih' sütunu ... bulunamadı" | Excel'deki başlık adlarını `kaynaklar.yaml` > `ozel_fiyatlar` > `sutun` listesine ekle. |
| "Fiyat uyarısı" e-postası gelmiyor | [Kontrol modülü](#kontrol-modülü-fiyat-uyarıları) son maddesi; Settings > General > Features > **Issues** açık olmalı. |
| GitHub'da "Sorun kontrolü" kırmızı ama site güncel | Site her durumda son verilerle yayınlanır; kırmızı yalnızca bakım gerektiğini söyler. Çıktıdaki tek satırlık açıklamayı oku. |

### Kendi bilgisayarında denemek
```
git pull                                                                 # GitHub'daki son veriyi al (data/ bot tarafından güncellenir)
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q                                                      # otomatik testler
python tests/fixtures_uret.py /tmp/fx && python scripts/topla.py --demo --fixture /tmp/fx --veri /tmp/demo   # internetsiz deneme
python scripts/topla.py --veri /tmp/canli                                # canlı deneme (data/ klasörüne dokunmaz)
python -m http.server                                                    # siteyi aç: http://localhost:8000
```
`data/` klasörünü elle doldurma; onu yalnızca GitHub'daki iş akışı yazar. Bilgisayarında değişiklik yapmadan önce `git pull` yap.

---

## Açık riskler ve sonraki adımlar

| # | Risk / açık konu | Etkisi | Ne yapılabilir |
|---|---|---|---|
| 1 | **Gemini ücretsiz kotası dar.** Ana modelin günlük hakkı ilk gün iki elle çalıştırmada doldu; yedek model devreye girdi | Yoğun günlerde bazı haberler birkaç çalışma boyunca İngilizce/etiketsiz kalabilir | Bir hafta izle. Sürekli etiketsiz haber birikirse `GEMINI_MODEL` değişkenine aistudio.google.com'da görünen üçüncü bir ücretsiz model eklenebilir ya da çalışma başına haber sınırı (60) düşürülebilir |
| 2 | **Site ve depo herkese açık** | Adresi bilen herkes görür; izlenen konular görünür | Gizli bilgi eklenmediği sürece sorun değil. Gizlilik gerekirse [Gizlilik rehberi](#gizlilik-rehberi-isteğe-bağlı-şu-an-uygulanmadı) (Cloudflare kart istiyor) |
| 3 | **Kişisel hesap** | Sen ayrılırsan bakım yapılamaz | [Sahiplik ve devir](#sahiplik-ve-devir): Organization'a taşı, ikinci sahip ekle |
| 4 | **Sayfa izleme kaynakları sitelerin tasarımına bağlı** (ANRPC, IRSG, İKMİB, Kauçuk Derneği, WDK, AB) | Site yeniden tasarlanırsa yeni duyurular yakalanmaz ya da başlıklar bozulur | Kaynak durumu "48 saattir veri alınamıyor" derse ya da başlıklar anlamsızlaşırsa kaynağı kapat, Claude Code ile düzelt |
| 5 | **Google Haberler engeli/429** | GitHub sunucularından çok istek gidince geçici 429 görülüyor | İstekler arası 6 sn bekleme ve yeniden deneme var; olmazsa Bing yedeği devreye girer. Sürekli olursa bekleme artırılabilir |
| 6 | **Türkçe sektör haberi az ve gürültülü** | Türkçe aramalardan gelenlerin bir kısmı dolaylı ilgili | Yapay zekâ ilgisizleri eler; anahtar kelime yedeği daha geniş tutar. Sorgular `kaynaklar.yaml`'da birlikte iyileştirilebilir |
| 7 | **Hammadde verileri gecikmeli ve aylık** (TSR20/RSS3 ~1 ay, IMF 1–2 ay) | Günlük fiyat kararı için kullanılamaz | Yön göstergesi olarak kullan. Günlük SICOM, ICIS bütadien/stiren ve Platts için ücretsiz ve izinli kaynak yok |
| 8 | **Lisanslı fiyatlar parolayla korunuyor, gizli değil** | Parolayı bilen biri değerleri başkasına iletebilir; parola sızarsa şifreli dosya herkes tarafından açılabilir | Parolayı yalnızca yöneticilerle paylaş; sızdığından şüphelenirsen `--parola-degistir`. Aboneliğin şirket içi paylaşıma izin verdiğini teyit et |
| 9 | **Kaynak sağlayıcıların ücretsiz koşulları değişebilir** (GitHub Actions/Pages, Gemini, Dünya Bankası, FRED) | Bir bileşen çalışmayı durdurabilir | Sistem durmaz, ilgili bölüm önceki veriyi gösterir ve "Sorun kontrolü" uyarır |
| 10 | **FRED veri servisi zaman zaman yanıt vermiyor** (30.11.2026'da gözlendi) | Brent, IMF doğal kauçuk ve ABD sentetik kauçuk endeksi güncellenmeyebilir | Önceki değer gösterilir; 14 gün (günlük) / 100 gün (aylık) sürerse "Sorun kontrolü" uyarır |

**Sonraki adım önerileri (öncelik sırasıyla):** (1) Bir hafta boyunca etiketsiz haber sayısını ve Kaynak durumunu izle;
(2) lisanslı fiyat Excel'lerini ilk kez ekle ve parolayı GitHub'a gir; (3) Organization'a taşı ve ikinci sahip ekle; (4) LinkedIn için Google Form'u kur.

---

## Bilinmesi gerekenler

- **Site herkese açık.** Adresi bilen herkes görebilir (arama motorlarına "dizine ekleme" denir ama garanti değildir).
  Sitede yalnızca herkese açık haberler ve TCMB kurları vardır; şirkete ait bilgi ekleme.
  Depo herkese açık olduğu için `kaynaklar.yaml` (hangi konuları izlediğin) ve `manuel.csv` de herkese açıktır.
  Gizli yapmanın yolları ve bedelleri için aşağıdaki **Gizlilik rehberi**ne bak.
- **Telif ve erişim kuralları:** Haberin tamamı alınmaz; başlık, kısa özet ve bağlantı gösterilir. Dünya, Ekonomim, ERJ,
  SunSirs, Rubber News, Argus ve Turkchem için yalnızca başlık ve bağlantı gösterilir. Sitelerin robots.txt kurallarına uyulur
  (Rubber Journal Asia bu yüzden kapalı; Tyrepress haberleri yapay zekâya gönderilmez). Bot engeli aşılmaya çalışılmaz.
- **Ücretli fiyat verisi** (ICIS, Platts vb.) herkese açık bu sitede yayımlanmaz; abonelik sözleşmeleri buna genelde izin vermez.
- **Yapay zekâ:** Çeviri, özet, etki yönü ve "Neden önemli" notu yapay zekâ ile üretilir ve "YZ" ile işaretlidir.
  Hatalı olabilir; karar vermeden önce kaynağa bak. Gemini'nin ücretsiz katmanında gönderilen metinler Google'ın
  ürünlerini geliştirmesinde kullanılabilir; sisteme yalnızca herkese açık haber başlıkları ve özetleri gönderilir.
- **Ücretsiz kotalar** sağlayıcılar tarafından değiştirilebilir. Gemini'nin ücretsiz günlük hakkı düşüktür; varsayılan iki model
  (`gemini-flash-latest`, yedek `gemini-flash-lite-latest`) sırayla denenir. İkisi de çalışmazsa sistem durmaz: DeepL ile çevirir,
  o da yoksa haberi özgün dilinde ve anahtar kelimeyle konusunu belirleyerek listeler; etiketlenemeyenler sonraki çalışmalarda yeniden denenir.
- **Aynı olay tek kartta:** Aynı haberi veren farklı siteler tek kartta birleşir ("Diğer kaynaklar (N)"). Kural temkinlidir:
  emin olmadığında ayrı bırakır; bu yüzden ara sıra aynı olayın iki kartı görünebilir.
- **Günün özeti:** Yapay zekânın yazdığı bir maddedeki sayı dayandığı haberlerde geçmiyorsa o madde gösterilmez.
- **LinkedIn** otomatik çekilmez (LinkedIn'in kullanım koşulları buna izin vermiyor); `manuel.csv` ile eklenir.
- Kurlar TCMB'nin gösterge niteliğindeki **döviz satış** kurlarıdır. Hafta sonu ve tatillerde son iş gününün kuru görünür.

## Gizlilik rehberi (isteğe bağlı; şu an uygulanmadı)

Bugünkü kurulum bilerek herkese açık: tamamen ücretsiz, kart istemiyor, bakım gerektirmiyor. Siteyi yalnızca izin
verilen kişilere açmak istersen seçenekler ve bedelleri şöyle (30.11.2026'da sağlayıcıların kendi belgelerinden kontrol edildi):

| Yol | Ne sağlar | Bedeli |
|---|---|---|
| Bugünkü hâl (herkese açık depo + GitHub Pages) | Sıfır maliyet, sıfır bakım | Adresi bilen herkes görür; depo ve ayarlar herkese açık |
| Depoyu gizli yapmak (GitHub Free) | Kod ve ayarlar gizlenir | **GitHub Pages çalışmaz**: ücretsiz hesapta Pages yalnızca herkese açık depoda çalışıyor. Siteyi başka yerde yayınlamak gerekir |
| Cloudflare Pages + Cloudflare Access (e-posta koduyla giriş) | Yalnızca izin verilen e-postalar girer; depo gizli olabilir | Zero Trust ücretsiz planı **kayıt sırasında ödeme bilgisi istiyor** (ücret alınmıyor ama kart gerekiyor). Bu projenin "kart isteyen hesap yok" kuralına aykırı; yalnızca şirket kartıyla ve bilinçli olarak seçilmeli. Kurulum yaklaşık 1 saat, yanında yeni bir hesap ve ayar bakımı gelir |
| GitHub Enterprise / ücretli plan | Gizli depoda Pages ve erişim kontrolü | Ücretli |

**Öneri:** Sitede gizli bilgi olmadığı sürece bugünkü hâliyle kalsın. Gerçekten gizlilik gerekirse Cloudflare yolunu
seçmeden önce şirket kartıyla açılacak bir hesabın kimde duracağına karar verin; ardından Claude Code ile adım adım taşınabilir
(iş akışındaki "Pages yayını" adımı Cloudflare'e yayınlayacak şekilde değiştirilir, `data/` aynen kalır).

## Yılda bir bakım (10 dakika)

- Actions sayfasında sarı "deprecated" uyarısı görürsen `.github/workflows/guncelle.yml` içindeki `actions/...@vN`
  sürümlerini GitHub'ın önerdiği yeni sürüme yükselt.
- Gemini "model bulunamadı" derse Sorun giderme tablosundaki adımı uygula.
- "Sorun kontrolü" TSR20/RSS3 için uyarı verirse: worldbank.org/en/research/commodity-markets sayfasındaki
  **Monthly prices** bağlantısını kopyalayıp `kaynaklar.yaml` > `pink_sheet_url` satırına yapıştır.
- `kaynaklar.yaml`'daki sorguları gözden geçir: 7 gündür haber getirmeyen kaynaklar sitede uyarıyla işaretlenir.

## Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `index.html` | Sitenin iskeleti |
| `assets/tema.css`, `assets/tema.js` | Renkler (açık/koyu), yazı tipleri, yazı boyutu ve üç sayfanın ortak üst menüsü |
| `assets/site.css`, `assets/site.js` | Sitenin görünümü ve çalışması |
| `fiyatlar.html`, `assets/fiyatlar.js` | Fiyatlar sekmesi (kurlar, hammaddeler, lisanslı fiyatlar) |
| `assets/ortak.js` | Ana sayfa ve Fiyatlar sayfasının ortak kodu (grafik, kartlar, parolayla şifre çözme) |
| `haftalik.html`, `assets/haftalik.js`, `assets/haftalik.css` | Yazdırılabilir haftalık yönetim özeti |
| `ozel/fiyatlar.json` | Lisanslı fiyatlar, **şifreli** (`scripts/fiyat_guncelle.py` üretir) |
| `scripts/fiyat_guncelle.py` | Lisanslı fiyat Excel'ini şifreleyip `ozel/`e yazar |
| `scripts/kontrol.py` | Kontrol modülü (iş akışı her çalışmada çalıştırır) |
| `scripts/posta.py` | Müdüre e-posta: akşam özeti ve anlık uyarı |
| `kaynaklar.yaml` | Kaynak listesi, sektörler, rakipler, hammadde göstergeleri, izleme listesi, anahtar kelimeler |
| `puanlama.yaml` | Haber puanı kuralları (etki, ölçek, zaman, kesinlik) ve Kritik/İzle/Geç eşikleri |
| `puan_duzeltme.csv` | Elle düzeltilen puanlar (kilitli) |
| `manuel.csv` | Elle eklenen haberler (LinkedIn dahil; isteğe bağlı firma ve sektör sütunları) |
| `scripts/topla.py` | Toplayıcıyı başlatan kısa betik |
| `kg/` | Toplayıcının kodu, modüllere bölünmüş (listesi ve görevleri: `kg/__init__.py`) |
| `.github/workflows/guncelle.yml` | Hafta içi günde üç kez çalıştırma ve yayınlama |
| `data/` | Betiğin ürettiği veriler (elle düzenleme) |
| `tests/test_*.py`, `tests/conftest.py`, `tests/yardimci.py` | Otomatik testler (her modülün kendi test dosyası var) |
| `tests/fixtures_uret.py`, `tests/fixtures/` | İnternetsiz deneme için örnek dosyalar (tarihler çalışma anında üretilir) |
| `CLAUDE.md` | Claude Code ile geliştirme için proje notları ve kurallar |
| `pyproject.toml`, `requirements-dev.txt` | Geliştirici araçları (pytest, ruff) |
