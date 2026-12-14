# Müdüre e-posta: akşam özeti ve anlık uyarı — kısa tasarım

**Tarih:** 14.12.2026 · **Durum:** kullanıcı onayladı ("tasarım notu yazıp yapmaya başla")

## Amaç
Müdür siteye girmeden günün önemli haberlerini ve fiyat hareketlerini e-postayla alsın. Mail az ve anlamlı olmalı
(e-posta yorgunluğu olursa okunmaz). Alıcı yalnızca müdür; lisanslı değerleri görmesinde sakınca yok (kullanıcı, 14.12.2026).

## Kararlar
- **Akşam özeti:** hafta içi, TR 16:00'dan sonraki ilk çalışmada (17:00 çalışması) günde en fazla bir mail.
  - Günün özeti maddeleri (YZ, "YZ" etiketiyle).
  - Son 24 saatte eklenen **Kritik** haberler, puana göre, en fazla 10 (fazlası "sitede N haber daha").
  - Fiyatlar: USD/TRY, EUR/TRY, EUR/USD ve Brent her zaman; değişim eşiği (%1) aşanlar vurgulu.
    Lisanslı seriler ve aylık hammaddeler yeni veri geldiğinde ve değişim %1'i aşınca; yeni ay enflasyonu geldiğinde.
- **Anlık uyarı:** 07:00 ve 12:00 çalışmalarında; kur ±%3, Brent ±%5 ya da puanı 12/12 olan haber. 17:00 çalışmasında
  ayrı mail atılmaz, bu maddeler akşam özetine girer. Aynı madde iki kez gönderilmez.
- Eşikler `kaynaklar.yaml` > `posta` bölümünde (kod bilmeyen kullanıcı değiştirir).
- **Gönderim:** Gmail SMTP (uygulama şifresi). Secrets: `KG_POSTA_KULLANICI`, `KG_POSTA_SIFRE`, `KG_POSTA_ALICI`.
  Alıcı adresi depoya yazılmaz (depo herkese açık). Secrets yoksa hiçbir şey gönderilmez, "gönderildi" de sayılmaz.
- Lisanslı değerler yalnızca maile girer; loglara, issue'lara, `data/`'ya yazılmaz. Durum dosyası
  `data/posta_durumu.json` yalnızca anahtar/tarih tutar, yayınlanmaz.
- Gönderim hatası çalışmayı durdurmaz; üst üste 2 hata "Sorun kontrolü"nü kırmızı yapar (şifre iptali gibi bakım gerektirir).

## Yaklaşımlar
1. **İş akışında Python + Gmail SMTP (seçilen):** tek yerde, testli, mevcut veri ve şifre çözme kodunu kullanır.
2. Google Apps Script ile JSON okuyup MailApp: GitHub'a şifre koymaz ama kod ikiye bölünür, lisanslı değerleri çözemez.
3. Müdüre GitHub hesabı açıp issue izletmek: issue herkese açık (lisanslı değer yazılamaz), müdür için zahmetli.

## Kapsam dışı
Gün içi serbest piyasa kuru (sürekli çalışan sistem ve ücretli/ek kaynak gerektirir; TCMB kuru maliyet referansı).
