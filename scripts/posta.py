#!/usr/bin/env python3
"""Müdüre e-posta: akşam özeti ve anlık uyarı (kaynaklar.yaml > posta). İş akışında kontrol modülünden sonra çalışır.

Kullanım:
  python scripts/posta.py                       # iş akışı bunu çalıştırır (Secrets: KG_POSTA_KULLANICI, KG_POSTA_SIFRE, KG_POSTA_ALICI)
  python scripts/posta.py --onizle /tmp/o.html  # göndermeden akşam özetinin görünümünü dosyaya yazar (yerelde deneme)
  python scripts/posta.py --haftalik-onizle /tmp/h.html  # haftalık özetin görünümü (göndermez)
  python scripts/posta.py --deneme              # akşam özetini "[Deneme]" konusuyla hemen gönderir (Actions > Run workflow)
Mail içeriği loga yazılmaz (lisanslı değerler içerebilir).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kg import ortak, ozel, posta  # noqa: E402
from kg.ayar import ayar_oku  # noqa: E402

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--veri", help="veri klasörü (varsayılan: data/)")
    a.add_argument("--onizle", help="göndermeden akşam özetini bu HTML dosyasına yaz")
    a.add_argument("--haftalik-onizle", help="göndermeden haftalık özeti bu HTML dosyasına yaz")
    a.add_argument("--deneme", action="store_true", help="akşam özetini saat beklemeden [Deneme] olarak gönder")
    x = a.parse_args()
    if x.veri:
        ortak.VERI = Path(x.veri).resolve()
    if x.onizle:
        p = posta.ayarlar(ayar_oku())
        veri = {ad: ortak.oku_json(f"{ad}.json", {}) for ad in ("haberler", "kurlar", "emtia", "enflasyon", "ozet")}
        try:
            ozel_veri = ozel.oku_sifreli(ozel.parola_bul())
        except Exception:
            ozel_veri = None
        hazir = posta.ozet_hazirla(p, veri, ozel_veri, {})
        Path(x.onizle).write_text(hazir[2] if hazir else "İçerik yok", encoding="utf-8")
        print(f"Önizleme yazıldı: {x.onizle}")
    elif x.haftalik_onizle:
        veri = {ad: ortak.oku_json(f"{ad}.json", {}) for ad in ("haberler", "kurlar", "emtia", "enflasyon")}
        try:
            ozel_veri = ozel.oku_sifreli(ozel.parola_bul())
        except Exception:
            ozel_veri = None
        hazir = posta.haftalik_hazirla(posta.ayarlar(ayar_oku()), veri, ozel_veri)
        Path(x.haftalik_onizle).write_text(hazir[2] if hazir else "İçerik yok", encoding="utf-8")
        print(f"Önizleme yazıldı: {x.haftalik_onizle}")
    elif x.deneme:
        posta.deneme_gonder()
    else:
        posta.calistir()
        posta.haftalik_calistir()
