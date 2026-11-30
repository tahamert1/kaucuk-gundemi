#!/usr/bin/env python3
"""Kontrol modülü: fiyat eşiklerini ve lisanslı veri eskimesini denetler (kaynaklar.yaml > uyarilar).

Kullanım:
  python scripts/kontrol.py --cikti /tmp/uyarilar.md          # iş akışı bunu çalıştırır
  python scripts/kontrol.py --veri /tmp/canli --cikti uyari.md  # deneme (data/ yerine başka klasör)
Uyarı varsa --cikti dosyasına yazılır; iş akışı bu dosyayla GitHub'da "Fiyat uyarısı" kaydı açar (e-posta gelir).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kg import kontrol, ortak  # noqa: E402

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--cikti", help="uyarı metninin yazılacağı dosya (uyarı yoksa dosya oluşmaz)")
    p.add_argument("--veri", help="veri klasörü (varsayılan: data/)")
    a = p.parse_args()
    if a.veri:
        ortak.VERI = Path(a.veri).resolve()
    kontrol.calistir(a.cikti)
