"""Kauçuk Gündemi toplayıcı paketi.

Modüller (veri akışı sırasıyla):
  ortak.py     çalışma ayarları (demo, veri klasörü, şimdiki zaman) ve ortak yardımcılar
  ayar.py      kaynaklar.yaml okuma ve doğrulama
  kaynaklar.py Google Haberler / Bing / RSS / sayfa izleme / elle eklenen haberler
  olay.py      aynı olayı anlatan haberleri tek kartta birleştirme
  yz.py        Gemini, DeepL ve anahtar kelime ile çeviri/etiketleme, günün özeti
  kurlar.py    TCMB kurları
  emtia.py     FRED hammadde serileri
  cikti.py     kaynak sağlığı, YZ durumu, data/*.json yazımı
  ana.py       akış: hepsini sırayla çalıştırır (scripts/topla.py buradan başlar)
  kontrol.py   fiyat eşikleri ve lisanslı veri eskimesi (scripts/kontrol.py)
  posta.py     müdüre e-posta: akşam özeti ve anlık uyarı (scripts/posta.py)
"""
