"""TCMB enflasyon verileri: TÜFE (tüketici fiyatları) ve Yİ-ÜFE (yurt içi üretici fiyatları), yıllık ve aylık % değişim.

Kaynak TCMB'nin herkese açık "Enflasyon Verileri" sayfalarındaki tablo (API anahtarı gerekmez; robots.txt izin veriyor,
07.12.2026 canlı denendi). Veri ayda bir (her ayın 3'ü civarı, TÜİK açıklamasıyla) değişir. Hata olursa önceki veri korunur.
"""
from __future__ import annotations

import html as html_mod
import re

from kg import ortak
from kg.ortak import iso, log

TABAN = "https://www.tcmb.gov.tr/wps/wcm/connect/TR/TCMB+TR/Main+Menu/Istatistikler/Enflasyon+Verileri/"
KALEMLER = [
    # kod, ad, sayfa, demo dosyası, açıklama
    ("TUFE", "TÜFE", TABAN + "Tuketici+Fiyatlari", "tcmb-tufe.html", "Tüketici fiyat endeksi, TÜİK (TCMB)"),
    ("UFE", "Yİ-ÜFE", TABAN + "Uretici+Fiyatlari", "tcmb-ufe.html", "Yurt içi üretici fiyat endeksi, TÜİK (TCMB)"),
]
SERI_AY = 60   # sitede son 5 yıl


def _sayi(s: str) -> float | None:
    s = (s or "").strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def tablo_ayristir(html: str) -> list[list]:
    """TCMB enflasyon tablosu -> [[ay "2026-11", yıllık %, aylık %], ...] eskiden yeniye.

    TÜFE tablosu: Ay-Yıl | Yıllık | Aylık. ÜFE tablosu: Ay-Yıl | Yıllık ÜFE | Yıllık Yİ-ÜFE | Aylık ÜFE | Aylık Yİ-ÜFE
    (2014'ten beri Yİ-ÜFE dolu, öncesi ÜFE). İki sütunlu grupta Yİ-ÜFE yoksa ÜFE alınır.
    """
    seri = {}
    for satir in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S | re.I):
        h = [html_mod.unescape(re.sub(r"<[^>]+>", "", c)).replace("\xa0", " ").strip()
             for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", satir, re.S | re.I)]
        m = re.fullmatch(r"(\d{2})-(\d{4})", h[0] if h else "")
        if not m:
            continue
        if len(h) >= 5:
            yillik = _sayi(h[2]) if _sayi(h[2]) is not None else _sayi(h[1])
            aylik = _sayi(h[4]) if _sayi(h[4]) is not None else _sayi(h[3])
        elif len(h) >= 3:
            yillik, aylik = _sayi(h[1]), _sayi(h[2])
        else:
            continue
        if yillik is None and aylik is None:
            continue
        seri[f"{m.group(2)}-{m.group(1)}"] = [yillik, aylik]
    return [[ay, *seri[ay]] for ay in sorted(seri)]


def enflasyon_guncelle(eski: dict) -> dict:
    """data/enflasyon.json içeriği. Bir kalem okunamazsa o kalemin önceki verisi ve hata notu kalır."""
    eskiler = {k.get("kod"): k for k in (eski or {}).get("kalemler", [])}
    kalemler = []
    for kod, ad, url, demo, aciklama in KALEMLER:
        k = {"kod": kod, "ad": ad, "aciklama": aciklama, "kaynak_url": url, "hata": ""}
        try:
            seri = tablo_ayristir(ortak.getir(url, demo).decode("utf-8", errors="replace"))
            if len(seri) < 13:
                raise ValueError(f"tabloda yalnızca {len(seri)} ay bulundu (sayfa değişmiş olabilir)")
            son, onceki = seri[-1], seri[-2]
            k.update({"ay": son[0], "yillik": son[1], "aylik": son[2], "onceki_yillik": onceki[1], "onceki_aylik": onceki[2],
                      "seri": seri[-SERI_AY:]})
        except Exception as e:
            log(f"UYARI: {ad} enflasyon verisi alınamadı ({type(e).__name__}: {str(e)[:120]})")
            onceki_k = eskiler.get(kod, {})
            k.update({a: onceki_k.get(a) for a in ("ay", "yillik", "aylik", "onceki_yillik", "onceki_aylik")})
            k["seri"] = onceki_k.get("seri", [])
            k["hata"] = f"{type(e).__name__}: {str(e)[:150]}"
        kalemler.append(k)
    return {"guncelleme": iso(ortak.SIMDI), "kalemler": kalemler}
