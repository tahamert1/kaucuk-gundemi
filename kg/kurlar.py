"""TCMB döviz kurları (today.xml). Geçmiş data/kurlar.json içinde saklanır; aylık ortalama buradan hesaplanır."""
from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta

import requests

from kg import ortak
from kg.ortak import iso, log

TCMB_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"
KURLAR = [("USD", "ABD doları"), ("EUR", "Euro"), ("GBP", "İngiliz sterlini"), ("CNY", "Çin yuanı"), ("JPY", "Japon yeni")]


ARSIV_URL = "https://www.tcmb.gov.tr/kurlar/{ay}/{gun}.xml"  # ör. 202611/27112026.xml (30.11.2026 canlı doğrulandı)
ARSIV_SINIR = 150  # bir çalışmada arşivden en fazla bu kadar gün çekilir (yılbaşından eksikler birkaç çalışmada dolar)
ARSIV_SURE = 120   # sn: arşiv tamamlamaya bir çalışmada ayrılan en uzun süre (TCMB bülten başına birkaç sn sürebiliyor)
ARSIV_PARALEL = 4  # aynı anda en fazla bu kadar istek


def bulten_oku(icerik: bytes) -> tuple[str, dict]:
    """TCMB bülten XML'inden (tarih "2026-11-27", {kod: TL karşılığı}) döner."""
    kok = ET.fromstring(icerik)
    tarih = datetime.strptime(kok.attrib.get("Tarih", ""), "%d.%m.%Y").strftime("%Y-%m-%d")  # 27.11.2026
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
    return tarih, degerler


def gecmise_ekle(gecmis: dict, tarih: str, degerler: dict) -> None:
    for kod, deger in degerler.items():
        seri = [n for n in gecmis.get(kod, []) if n[0] != tarih]
        seri.append([tarih, deger])
        seri.sort()
        gecmis[kod] = seri[-400:]


def _arsivden_cek(g: date):
    """(gün, (tarih, değerler) | None, hata | None). 404 = resmi tatil (hata sayılmaz)."""
    try:
        return g, bulten_oku(ortak.getir(ARSIV_URL.format(ay=g.strftime("%Y%m"), gun=g.strftime("%d%m%Y")))), None
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return g, None, None
        return g, None, e
    except Exception as e:
        return g, None, e


def arsivden_tamamla(gecmis: dict, son_tarih: str) -> int:
    """Yılbaşından (ocakta geçen aydan) bu yana eksik iş günlerini TCMB arşivinden ekler (aylık ortalamalar tam ayı yansıtsın).
    En yeni günlerden başlar; 4'erli paralel ister; ARSIV_SURE dolunca ya da TCMB hata verince kalanı sonraki çalışmaya bırakır.
    Tatil günleri 404 döner ve atlanır. Dönüş: eklenen bülten sayısı."""
    if ortak.DEMO or not son_tarih:
        return 0
    son = date.fromisoformat(son_tarih)
    bas = min(son.replace(month=1, day=1), (son.replace(day=1) - timedelta(days=1)).replace(day=1))
    var = {t for t, _ in gecmis.get("USD", [])}
    eksik = [bas + timedelta(days=i) for i in range((son - bas).days)]
    eksik = sorted((g for g in eksik if g.weekday() < 5 and g.isoformat() not in var), reverse=True)[:ARSIV_SINIR]
    eklenen, bitis = 0, time.monotonic() + ARSIV_SURE
    with ThreadPoolExecutor(ARSIV_PARALEL) as havuz:
        for i in range(0, len(eksik), ARSIV_PARALEL):
            if time.monotonic() > bitis:
                log(f"TCMB arşivi: süre doldu, kalan {len(eksik) - i} gün sonraki çalışmada tamamlanacak")
                break
            hatalar = []
            for _g, sonuc, hata in havuz.map(_arsivden_cek, eksik[i:i + ARSIV_PARALEL]):
                if sonuc:
                    gecmise_ekle(gecmis, *sonuc)
                    eklenen += 1
                elif hata:
                    hatalar.append(hata)
            if hatalar:
                log(f"UYARI: TCMB arşivi okunamadı ({hatalar[0]}); kalan günler sonraki çalışmada denenecek")
                break
    if eklenen:
        log(f"TCMB arşivinden {eklenen} eksik bülten eklendi")
    return eklenen


def kurlari_guncelle(eski: dict) -> dict:
    gecmis: dict = eski.get("gecmis", {})
    try:
        tarih, degerler = bulten_oku(ortak.getir(TCMB_URL, "tcmb.xml"))
        gecmise_ekle(gecmis, tarih, degerler)
        tcmb_tarih = tarih
        hata = ""
    except Exception as e:
        log(f"UYARI: TCMB kurları alınamadı ({e}); önceki değerler korunuyor")
        tcmb_tarih = eski.get("tcmb_tarih", "")
        hata = str(e)[:200]
    arsivden_tamamla(gecmis, tcmb_tarih)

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
            "seri": seri[-90:],  # site 30 ya da 90 bülteni gösterir
            "ay": bu_ay, "ay_ort": ort(bu_ay)[0], "ay_bulten": ort(bu_ay)[1],
            "onceki_ay": onceki_ay, "onceki_ay_ort": ort(onceki_ay)[0], "onceki_ay_bulten": ort(onceki_ay)[1],
        })
    return {"guncelleme": iso(ortak.SIMDI), "tcmb_tarih": tcmb_tarih, "hata": hata, "kurlar": gosterim,
            "aylik_ortalamalar": aylik_ortalamalar(gecmis, tcmb_tarih), "gecmis": gecmis}


def aylik_ortalamalar(gecmis: dict, son_tarih: str) -> dict:
    """Bu yılın her ayı için TCMB satış kuru ortalaması: {kod: [["2026-01", 43.1901, 21], ...]} (USD, EUR, EURUSD)."""
    yil = (son_tarih or iso(ortak.SIMDI))[:4]
    sonuc = {}
    for kod in ("USD", "EUR", "EURUSD"):
        aylar: dict[str, list[float]] = {}
        for t, v in gecmis.get(kod, []):
            if t.startswith(yil):
                aylar.setdefault(t[:7], []).append(v)
        sonuc[kod] = [[ay, round(sum(v) / len(v), 4), len(v)] for ay, v in sorted(aylar.items())]
    return sonuc
