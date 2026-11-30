#!/usr/bin/env python3
"""
Kauçuk Gündemi — haber ve kur toplayıcı (giriş noktası).

Ne yapar:
  1. kaynaklar.yaml'daki kaynaklardan yeni haberleri çeker.
  2. Tekrarları ayıklar, aynı olayı anlatan haberleri birleştirir, eski haberleri (arsiv_gun) siler.
  3. Gemini (ücretsiz katman) ile Türkçeye çevirir, özetler, konu/etki etiketler.
     Gemini yoksa ya da hata verirse: DeepL Free ile başlık çevirisi + anahtar kelime ile konu.
     O da yoksa haber özgün dilinde listelenir. Sistem hiçbir durumda durmaz.
  4. TCMB kurlarını ve FRED hammadde serilerini çeker, geçmişi saklar.
  5. Sonuçları data/*.json dosyalarına yazar. Site bu dosyaları okur.

Kodun kendisi kg/ klasöründedir (modüllerin listesi: kg/__init__.py).

Kullanım:
  python scripts/topla.py            # normal çalışma
  python scripts/topla.py --demo     # internet ve API olmadan, tests/fixtures ile deneme
  python scripts/topla.py --veri /tmp/canli   # canlı deneme (data/ klasörünü kirletmez)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kg.ana import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
