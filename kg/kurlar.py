"""TCMB döviz kurları (today.xml). Geçmiş data/kurlar.json içinde saklanır; aylık ortalama buradan hesaplanır."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta

import requests

from kg import ortak
from kg.ortak import iso, log

TCMB_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"
KURLAR = [("USD", "ABD doları"), ("EUR", "Euro"), ("GBP", "İngiliz sterlini"), ("CNY", "Çin yuanı"), ("JPY", "Japon yeni")]


ARSIV_URL = "https://www.tcmb.gov.tr/kurlar/{ay}/{gun}.xml"  # ör. 202611/27112026.xml (30.11.2026 canlı doğrulandı)
ARSIV_SINIR = 50  # bir çalışmada arşivden en fazla bu kadar gün çekilir (ilk kurulumda bir kez dolar)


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


def arsivden_tamamla(gecmis: dict, son_tarih: str) -> int:
    """Bu ay ve geçen ayın eksik iş günlerini TCMB arşivinden ekler (aylık ortalama tam ayı yansıtsın).
    Tatil günleri 404 döner ve atlanır. Dönüş: eklenen bülten sayısı."""
    if ortak.DEMO or not son_tarih:
        return 0
    son = date.fromisoformat(son_tarih)
    bas = (son.replace(day=1) - timedelta(days=1)).replace(day=1)
    var = {t for t, _ in gecmis.get("USD", [])}
    eksik = [bas + timedelta(days=i) for i in range((son - bas).days)]
    eksik = [g for g in eksik if g.weekday() < 5 and g.isoformat() not in var][-ARSIV_SINIR:]
    eklenen = 0
    for g in eksik:
        try:
            tarih, degerler = bulten_oku(ortak.getir(ARSIV_URL.format(ay=g.strftime("%Y%m"), gun=g.strftime("%d%m%Y"))))
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 404:
                continue  # resmi tatil: bülten yok
            log(f"UYARI: TCMB arşivi okunamadı ({e}); kalan günler sonraki çalışmada denenecek")
            break
        except Exception as e:
            log(f"UYARI: TCMB arşivi okunamadı ({e}); kalan günler sonraki çalışmada denenecek")
            break
        gecmise_ekle(gecmis, tarih, degerler)
        eklenen += 1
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
    return {"guncelleme": iso(ortak.SIMDI), "tcmb_tarih": tcmb_tarih, "hata": hata, "kurlar": gosterim, "gecmis": gecmis}
