# Kauçuk Gündemi

Kauçuk sektörünü etkileyen haberleri ve TCMB kurlarını her gün iki kez kendiliğinden toplayan,
İngilizce haberleri Türkçeye çeviren ve tek sayfada gösteren site.

Maliyeti yok: GitHub (ücretsiz hesap) + Google Gemini API (ücretsiz katman) kullanır. Sunucu gerekmez.

---

## Kaynaklar neyi karşılıyor?

| İstenen | Durum |
|---|---|
| Doğal/sentetik kauçuk, karbon siyahı, EUDR, otomotiv (OSD/OİB), lastik üreticileri haberleri (TR + EN) | Otomatik (Google Haberler aramaları; Google erişilemezse aynı arama Bing Haberler'de yapılır) |
| Sektör yayınları: European Rubber Journal, Rubber World, Tyrepress, Tire Technology International | Otomatik (kendi RSS'leri). ERJ yalnızca başlık + bağlantı (abonelik). Tyrepress haberleri yapay zekâya gönderilmez (sitenin isteği) |
| Rubber News, Argus Media (bütadien, stiren, kraker), Turkchem | Otomatik, başlıklar Google Haberler'den (siteleri bot engelli ya da içerik ücretli); yalnızca başlık + bağlantı |
| Resmi kaynaklar: ANRPC (aylık doğal kauçuk istatistikleri, piyasa haberleri), IRSG (aylık kauçuk bülteni), İKMİB (kauçuk sektör raporları, duyurular), Kauçuk Derneği (duyurular, eğitimler, Kauçuk Dergisi sayıları), AB Komisyonu (EUDR haberleri) | Otomatik (sayfa izleme): sayfada yeni bir duyuru ya da rapor çıkınca sitede haber olarak görünür |
| TCMB kurları ve EUR/USD paritesi | Otomatik (TCMB), aylık ortalamalarla (eksik günler TCMB arşivinden tamamlanır) |
| Dünya, Ekonomim, SunSirs | Otomatik, yalnızca başlık + bağlantı (telif) |
| LinkedIn, giriş gerektiren forumlar | Elle (`manuel.csv` ya da Google Form); kullanım koşulları otomatik çekmeye izin vermiyor |
| WDK (Alman Kauçuk Sanayii Birliği) | Basın bültenleri otomatik (Almanca, Türkçeye çevrilir). Konjonktür raporları ve hammadde bilgileri yalnızca üyelere açık |
| SICOM | Aylık: sitedeki TSR20 ve RSS3, SGX/SICOM en yakın vade kontratının aylık ortalamasıdır. Günlük fiyat ücretsiz ve izinli bir kaynaktan alınamıyor; günlük yön ANRPC piyasa haberlerinden izlenir |
| ICIS (bütadien, stiren), Platts | **Yok.** Ücretli lisanslı fiyat verisi; siteleri otomatik erişimi engelliyor ve herkese açık bir sitede yayımlanmaları lisansa aykırı olur. Bütadien arzını etkileyen gelişmeler Argus başlıklarından ve haberlerden izlenir |
| Bilerek eklenmeyenler | Rubber Journal Asia (robots.txt tüm otomatik erişimi yasaklıyor), Tire Business, Tire Review, ECHA (bot engeli), ICIS (Google'daki başlıkları çoğunlukla ücretli rapor sayfaları), TÜİK ve Eurostat (haber değil, sorguyla çalışan veri portalları; aylık elle bakılır), Malezya Kauçuk Kurulu (sayfa JavaScript ile yükleniyor) |
| Hammadde göstergeleri | **Kısmen.** Doğal kauçuk TSR20 ve RSS3 (Dünya Bankası, aylık, $/kg ve TL/kg), Brent (günlük), doğal kauçuk (IMF, aylık) ve ABD sentetik kauçuk üretici fiyat endeksi (aylık) FRED'den anahtarsız alınır; gecikmeli yayımlanır. Butadien ve günlük doğal kauçuk vadeli fiyatı için ücretsiz kaynak yok; bunlar haberlerden izlenir |

## Başlamadan önce

- **BT / yönetici onayı al.** Site herkese açık bir adreste yayınlanır ve kişisel bir GitHub hesabında çalışır. Şirket kuralları için bir kez sor.
- **Kişisel değil şirkete ait hesap önerilir.** GitHub'da ücretsiz bir **Organization** aç (şirket e-postanla), depoyu orada oluştur ve bir yöneticini ikinci sahip yap. Sen ayrılsan da site çalışmaya devam eder.
- **Devir notu:** GitHub, zamanlanmış iş akışı hata verdiğinde e-postayı `guncelle.yml` içindeki `cron` satırını en son değiştiren kişiye gönderir. Bakımı devralan kişi bu satırı bir kez düzenleyip kaydetmeli (örneğin dakikayı 0'dan 1'e alıp geri almak).

## Kurulum (bir kez, yaklaşık 20 dakika)

### 1. GitHub deposu aç
1. https://github.com adresinde ücretsiz bir hesap aç (varsa giriş yap).
2. Sağ üstteki **+** düğmesi > **New repository**.
3. Repository name: `kaucuk-gundemi`. Görünürlük: **Public** (ücretsiz planda site yalnızca herkese açık depoda yayınlanabilir).
4. **Create repository**.

### 2. Dosyaları yükle
1. Depo sayfasında **uploading an existing file** bağlantısına tıkla.
2. Bu klasördeki tüm dosya ve klasörleri sürükleyip bırak: `index.html`, `assets/`, `kaynaklar.yaml`, `manuel.csv`,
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

Bundan sonra site her gün **07:00** ve **17:15** civarında kendiliğinden güncellenir. `manuel.csv` ya da
`kaynaklar.yaml` dosyasını değiştirdiğinde de birkaç dakika içinde güncellenir (bu çalışmalar yapay zekâ kotası harcamaz;
o haberler sonraki zamanlanmış çalışmada Türkçeye çevrilir).
GitHub zamanlanmış işleri bazen 5–30 dakika gecikmeli çalıştırır; bu normaldir.

Ciddi bir sorun olursa çalıştırma kırmızı biter ve GitHub sana e-posta gönderir: bir kaynaktan 48 saattir veri gelmiyorsa,
yapay zekâ anahtarı/modeli reddedildiyse ya da kota sorunu iki çalışma üst üste sürdüyse, TCMB kurları 7 günden eskiyse
veya veri depoya kaydedilemediyse. Site yine de son verilerle yayınlanır. Tek bir kaynaktaki sorun yöneticilere gösterilmez,
yalnızca sitenin altındaki **Kaynak durumu** bölümünde görünür.

---

## Günlük kullanım

Hiçbir şey yapman gerekmez. İstersen:

| İş | Nasıl |
|---|---|
| Hemen güncelle | Actions > Haberleri güncelle > Run workflow |
| LinkedIn'de ya da bir forumda gördüğün haberi ekle | Telefondan Google Form (en kolayı, aşağıda) ya da depoda `manuel.csv` > kalem simgesi > yeni satır > Commit |
| Haftalık toplantı için özet | Sitede **Haftalık özet** > **Yazdır / PDF** (son 7 günün öne çıkanları, kur ve hammadde haftalık değişimi) |
| Kaynak ekle / çıkar / kapat | `kaynaklar.yaml` dosyasını düzenle (dosyanın içinde açıklama var) |
| İzlenen kelimeleri değiştir | `kaynaklar.yaml` > `izleme_listesi` |
| Bir kaynak bozuldu mu? | Sitenin en altındaki **Kaynak durumu** bölümü; sorun varsa sitenin en üstünde de uyarı çıkar |

### `manuel.csv` örnek satırı
```
tarih,baslik,url,ozet,kaynak,kategori,yon,etki
2026-11-27,Bir karbon siyahı üreticisi bakım duruşu duyurdu,https://www.linkedin.com/posts/...,Teslimatlarda iki haftalık gecikme olabilir.,LinkedIn - Örnek Şirket,dolgu,maliyet_artis,orta
```
- `kategori`: dogal, sentetik, dolgu, musteri, mevzuat, makro
- `yon`: maliyet_artis, maliyet_dusus, talep_artis, talep_dusus, belirsiz
- `etki`: yuksek, orta, dusuk
- Metinde virgül varsa o alanı tırnak içine al: `"Fiyat, iki hafta içinde artacak."`
- Dosyayı Excel'de açıp kaydetmek yerine GitHub'da düzenle (Excel noktalı virgülle kaydedebilir; betik bunu da okur ama en güvenlisi budur).
- **Depo herkese açık.** Bu dosyaya şirket içi yorum ya da gizli bilgi yazma; sadece haberin kendisini ekle.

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

Elle eklenen bir haberi kaldırmak için satırı sil. 30 günden eski satırlar sitede görünmez; dosyayı arada bir temizleyebilirsin.

---

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| Sitede "Haber verisi yüklenemedi" | Actions'ta iş akışını bir kez çalıştır. Site dosyadan açıldıysa GitHub Pages adresinden aç. |
| Actions kırmızı (başarısız) | Kırmızı çalıştırmaya tıkla, hatalı adımın çıktısını oku. "Permission denied" ise Kurulum 4.1'i kontrol et. |
| Haberler İngilizce ve "Etiketlenmedi" yazıyor | Gemini anahtarı eksik ya da ücretsiz kota doldu (sitenin altında "Kaynak durumu" bölümünde yazar). Anahtarı Settings > Secrets'ta kontrol et. Kota sorunuysa sonraki çalışmalarda son 3 günün etiketsiz haberleri kendiliğinden yeniden işlenir. |
| Gemini "model bulunamadı" hatası | Settings > Secrets and variables > Actions > **Variables** > `GEMINI_MODEL` adıyla güncel model adlarını virgülle ekle (ör. aistudio.google.com'da görünen iki Flash modeli; ilki çalışmazsa ikincisi denenir). |
| Logda "GenerateRequestsPerDay…FreeTier" | Gemini'nin günlük ücretsiz hakkı doldu. Bir şey yapma: yedek model denenir, etiketlenemeyen haberler sonraki çalışmalarda yeniden gönderilir. |
| Bir kaynaktan haber gelmiyor | `kaynaklar.yaml`'da sorguyu sadeleştir ya da `aktif: false` yap. |

### Kendi bilgisayarında denemek
```
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q                   # otomatik testler
python tests/fixtures_uret.py /tmp/fx                                   # güncel tarihli örnek dosyalar
python scripts/topla.py --demo --fixture /tmp/fx --veri data            # internet ve anahtar olmadan
python -m http.server                 # sonra tarayıcıda http://localhost:8000
```

---

## Bilinmesi gerekenler

- **Site herkese açık.** Adresi bilen herkes görebilir (arama motorlarına "dizine ekleme" denir ama garanti değildir).
  Sitede yalnızca herkese açık haberler ve TCMB kurları vardır; şirkete ait bilgi ekleme.
  Depo herkese açık olduğu için `kaynaklar.yaml` (hangi konuları izlediğin) ve `manuel.csv` de herkese açıktır.
  Gizli yapmanın yolları ve bedelleri için aşağıdaki **Gizlilik rehberi**ne bak.
- **Telif:** Haberin tamamı alınmaz; başlık, kısa özet ve bağlantı gösterilir. Dünya, Ekonomim, ERJ ve SunSirs için
  yalnızca başlık ve bağlantı gösterilir.
- **Yapay zekâ:** Çeviri, özet, etki yönü ve "Neden önemli" notu yapay zekâ ile üretilir ve "YZ" ile işaretlidir.
  Hatalı olabilir; karar vermeden önce kaynağa bak. Gemini'nin ücretsiz katmanında gönderilen metinler Google'ın
  ürünlerini geliştirmesinde kullanılabilir; sisteme yalnızca herkese açık haber başlıkları ve özetleri gönderilir.
- **Ücretsiz kotalar** sağlayıcılar tarafından değiştirilebilir. Gemini çalışmazsa sistem durmaz: DeepL ile çevirir,
  o da yoksa haberi özgün dilinde ve anahtar kelimeyle konusunu belirleyerek listeler.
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
| `assets/site.css`, `assets/site.js` | Sitenin görünümü ve çalışması |
| `kaynaklar.yaml` | Kaynak listesi, hammadde göstergeleri, izleme listesi, anahtar kelimeler |
| `manuel.csv` | Elle eklenen haberler |
| `scripts/topla.py` | Toplayıcıyı başlatan kısa betik |
| `kg/` | Toplayıcının kodu, modüllere bölünmüş (listesi ve görevleri: `kg/__init__.py`) |
| `.github/workflows/guncelle.yml` | Günde iki kez çalıştırma ve yayınlama |
| `data/` | Betiğin ürettiği veriler (elle düzenleme) |
| `tests/test_*.py` | Otomatik testler (her modülün kendi test dosyası var) |
| `tests/fixtures_uret.py`, `tests/fixtures/` | İnternetsiz deneme için örnek dosyalar (tarihler çalışma anında üretilir) |
| `CLAUDE.md` | Claude Code ile geliştirme için proje notları ve kurallar |
| `pyproject.toml`, `requirements-dev.txt` | Geliştirici araçları (pytest, ruff) |
