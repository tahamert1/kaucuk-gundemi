"""TCMB döviz kurları (today.xml). Geçmiş data/kurlar.json içinde saklanır; aylık ortalama buradan hesaplanır."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

from kg import ortak
from kg.ortak import iso, log

TCMB_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"
KURLAR = [("USD", "ABD doları"), ("EUR", "Euro"), ("GBP", "İngiliz sterlini"), ("CNY", "Çin yuanı"), ("JPY", "Japon yeni")]


def kurlari_guncelle(eski: dict) -> dict:
    gecmis: dict = eski.get("gecmis", {})
    try:
        kok = ET.fromstring(ortak.getir(TCMB_URL, "tcmb.xml"))
        tarih_tr = kok.attrib.get("Tarih", "")  # 27.11.2026
        tarih = datetime.strptime(tarih_tr, "%d.%m.%Y").strftime("%Y-%m-%d")
        degerler = {}
        for c in kok.findall("Currency"):
            kod = c.attrib.get("CurrencyCode")
            if kod not in dict(KURLAR):
                continue
            birim = float(c.findtext("Unit") or 1)
            satis = c.findtext("ForexSelling")
            if satis:
                degerler[kod] = round(float(satis) / birim, 6)
        if "USD" in degerler and "EUR" in degerler:
            degerler["EURUSD"] = round(degerler["EUR"] / degerler["USD"], 6)
        for kod, deger in degerler.items():
            seri = [n for n in gecmis.get(kod, []) if n[0] != tarih]
            seri.append([tarih, deger])
            seri.sort()
            gecmis[kod] = seri[-400:]
        tcmb_tarih = tarih
        hata = ""
    except Exception as e:
        log(f"UYARI: TCMB kurları alınamadı ({e}); önceki değerler korunuyor")
        tcmb_tarih = eski.get("tcmb_tarih", "")
        hata = str(e)[:200]

    adlar = dict(KURLAR) | {"EURUSD": "Euro / Dolar paritesi"}
    gosterim = []
    for kod in ["USD", "EUR", "EURUSD", "GBP", "CNY", "JPY"]:
        seri = gecmis.get(kod, [])
        if not seri:
            continue
        carpan = 100 if kod == "JPY" else 1  # yen 100 birim üzerinden gösterilir
        seri = [[t, round(v * carpan, 6)] for t, v in seri]
        bu_ay = seri[-1][0][:7]
        onceki_ay = (datetime.strptime(bu_ay + "-01", "%Y-%m-%d") - timedelta(days=1)).strftime("%Y-%m")
        def ort(ay, seri=seri):
            v = [d for t, d in seri if t.startswith(ay)]
            return (round(sum(v) / len(v), 4) if v else None), len(v)
        son, onceki = seri[-1][1], (seri[-2][1] if len(seri) > 1 else None)
        gosterim.append({
            "kod": "EUR/USD" if kod == "EURUSD" else ("100 JPY/TRY" if kod == "JPY" else f"{kod}/TRY"),
            "ad": adlar[kod], "deger": son, "onceki": onceki,
            "degisim_yuzde": round((son / onceki - 1) * 100, 2) if onceki else None,
            "seri": seri[-30:],
            "ay": bu_ay, "ay_ort": ort(bu_ay)[0], "ay_bulten": ort(bu_ay)[1],
            "onceki_ay": onceki_ay, "onceki_ay_ort": ort(onceki_ay)[0], "onceki_ay_bulten": ort(onceki_ay)[1],
        })
    return {"guncelleme": iso(ortak.SIMDI), "tcmb_tarih": tcmb_tarih, "hata": hata, "kurlar": gosterim, "gecmis": gecmis}
