"""Hammadde göstergeleri: FRED'in anahtarsız CSV indirme adresinden (kaynaklar.yaml > emtia)."""
from __future__ import annotations

import csv

from kg import ortak
from kg.ortak import iso, log


def fred_seri(seri_id: str) -> list[list]:
    """FRED'in anahtar gerektirmeyen CSV indirme adresinden [tarih, değer] listesi döner."""
    metin = ortak.getir(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={seri_id}", f"fred-{seri_id}.csv").decode("utf-8-sig")
    satirlar = list(csv.reader(metin.splitlines()))
    if not satirlar or len(satirlar[0]) < 2:
        raise ValueError("beklenmeyen FRED biçimi")
    sonuc = []
    for r in satirlar[1:]:
        if len(r) < 2 or r[1].strip() in ("", "."):
            continue  # FRED tatil günlerini "." ile gösterir
        try:
            sonuc.append([r[0][:10], float(r[1])])
        except ValueError:
            continue
    if not sonuc:
        raise ValueError("FRED serisi boş")
    return sonuc


def emtia_guncelle(ayar_listesi: list, eski: dict) -> dict:
    eski_kalem = {e["seri"]: e for e in eski.get("kalemler", [])}
    kalemler = []
    for a in ayar_listesi or []:
        if not isinstance(a, dict) or not a.get("seri") or a.get("aktif", True) is False:
            continue
        aylik = a.get("siklik") == "aylık"
        try:
            seri = fred_seri(a["seri"])[-(24 if aylik else 90):]
            son, onceki = seri[-1][1], (seri[-2][1] if len(seri) > 1 else None)
            kalem = {"seri": a["seri"], "ad": a.get("ad", a["seri"]), "birim": a.get("birim", ""),
                     "siklik": a.get("siklik", "günlük"), "aciklama": a.get("aciklama", ""),
                     "tarih": seri[-1][0], "deger": round(son, 4), "onceki": onceki,
                     "degisim_yuzde": round((son / onceki - 1) * 100, 2) if onceki else None,
                     "seri_verisi": seri, "hata": "", "donusum": a.get("donusum", "")}
        except Exception as e:
            log(f"UYARI: emtia {a['seri']} alınamadı ({e}); önceki değer korunuyor")
            kalem = dict(eski_kalem.get(a["seri"], {"seri": a["seri"], "seri_verisi": []}))
            kalem.update({"ad": a.get("ad", a["seri"]), "birim": a.get("birim", ""), "siklik": a.get("siklik", "günlük"),
                          "aciklama": a.get("aciklama", ""), "donusum": a.get("donusum", ""), "hata": str(e)[:160]})
        kalemler.append(kalem)
    return {"guncelleme": iso(ortak.SIMDI), "kalemler": kalemler}
