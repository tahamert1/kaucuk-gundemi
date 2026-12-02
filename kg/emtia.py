"""Hammadde göstergeleri (kaynaklar.yaml > emtia): FRED'in anahtarsız CSV'si, Dünya Bankası Pink Sheet (aylık xlsx)
ve "canli: true" olan seride (Brent) haber/finans sitelerinden günün fiyatı (FRED ~1 hafta gecikmeli yayımlar)."""
from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ET
import zipfile

from datetime import timedelta, timezone

from bs4 import BeautifulSoup

from kg import ortak
from kg.ortak import iso, log

TR = timezone(timedelta(hours=3))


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


# ------------------------------------------------------------------ Dünya Bankası Pink Sheet
# Dosya adresi her ay değişir (…/doc/<kimlik>-<sürüm>/related/CMO-Historical-Data-Monthly.xlsx); açılış sayfasından bulunur.
PINK_SAYFA = "https://www.worldbank.org/en/research/commodity-markets"
PINK_DESEN = re.compile(r"""https?://[^"'\s<>]*CMO-Historical-Data-Monthly\.xlsx""")
XL = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "p": "http://schemas.openxmlformats.org/package/2006/relationships"}


def pink_sheet_indir(yedek_url: str = "") -> bytes:
    if ortak.DEMO:
        return ortak.getir("", "pink-sheet.xlsx")
    url = ""
    try:
        m = PINK_DESEN.search(ortak.getir(PINK_SAYFA).decode("utf-8", "replace"))
        url = m.group() if m else ""
    except Exception as e:
        log(f"UYARI: Dünya Bankası sayfası okunamadı ({e})")
    url = url or yedek_url
    if not url:
        raise ValueError("Dünya Bankası sayfasında aylık veri dosyasının bağlantısı bulunamadı; "
                         "kaynaklar.yaml > pink_sheet_url alanına dosya adresini elle yazın")
    return ortak.getir(url)


def xlsx_sayfa(icerik: bytes, sayfa_adi: str) -> list[dict[str, str]]:
    """Ek kütüphane olmadan xlsx sayfası okur. Her satır {sütun harfi: metin} sözlüğü."""
    z = zipfile.ZipFile(io.BytesIO(icerik))
    ortak_metin = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", XL):
            ortak_metin.append("".join(t.text or "" for t in si.iter(f"{{{XL['m']}}}t")))
    rid = next((s.get(f"{{{XL['r']}}}id") for s in ET.fromstring(z.read("xl/workbook.xml")).iter(f"{{{XL['m']}}}sheet")
                if (s.get("name") or "").strip() == sayfa_adi), None)
    if not rid:
        raise ValueError(f"xlsx içinde '{sayfa_adi}' sayfası yok")
    hedef = next(r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")).findall("p:Relationship", XL)
                 if r.get("Id") == rid)
    yol = hedef.lstrip("/") if hedef.startswith("/") else "xl/" + hedef
    satirlar = []
    for satir in ET.fromstring(z.read(yol)).iter(f"{{{XL['m']}}}row"):
        hucreler = {}
        for c in satir.findall("m:c", XL):
            if c.get("t") == "inlineStr":
                deger = "".join(t.text or "" for t in c.iter(f"{{{XL['m']}}}t"))
            else:
                v = c.find("m:v", XL)
                if v is None:
                    continue
                deger = ortak_metin[int(v.text)] if c.get("t") == "s" else (v.text or "")
            hucreler[re.match(r"[A-Z]+", c.get("r", "")).group()] = deger
        satirlar.append(hucreler)
    return satirlar


def _sade(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("*", "")).strip().lower()


def pink_sheet_seri(icerik: bytes, sutun: str) -> list[list]:
    """'Monthly Prices' sayfasından başlığı `sutun` ile başlayan serinin [["2026-10-01", 2.55], ...] listesi."""
    satirlar = xlsx_sayfa(icerik, "Monthly Prices")
    bulunan = [(i, k) for i, s in enumerate(satirlar[:20]) for k, v in s.items() if _sade(v).startswith(_sade(sutun))]
    if not bulunan:
        raise ValueError(f"Dünya Bankası dosyasında '{sutun}' sütunu bulunamadı (dosya biçimi değişmiş olabilir)")
    baslik_satiri, kol = bulunan[0]
    sonuc = []
    for s in satirlar[baslik_satiri + 1:]:
        m = re.fullmatch(r"(\d{4})M(\d{2})", (s.get("A") or "").strip())
        if not m:
            continue
        try:
            sonuc.append([f"{m.group(1)}-{m.group(2)}-01", float(s.get(kol, ""))])
        except ValueError:
            continue  # "…" boş değer
    if not sonuc:
        raise ValueError(f"Dünya Bankası '{sutun}' serisi boş")
    return sonuc


# ------------------------------------------------------------------ Güncel Brent (haber/finans siteleri)
# FRED (EIA) Brent'i haftalık toplu yayımlar; son günler bu sayfalardan alınır. robots.txt izin vermezse sayfa istenmez.
# 01.12.2026: Yahoo ve Stooq robots.txt ile botlara kapalı; API Ninjas / Oil Price API ücretsiz planı ticari kullanıma kapalı.
CANLI_BRENT = [
    ("BloombergHT", "https://www.bloomberght.com/emtia/brent-petrol", "canli-bloomberght.html"),
    ("Döviz.com", "https://www.doviz.com/emtia/brent-petrol", "canli-doviz.html"),
]
BRENT_ARALIK = (10, 400)   # $/varil: bunun dışı ayrıştırma hatası sayılır


def _sayi_tr(m: str) -> float:
    return float(m.replace(".", "").replace(",", "."))


def _metin(html: str) -> str:
    return re.sub(r"\s+", " ", BeautifulSoup(html, "html.parser").get_text(" "))


def bloomberght_ayristir(html: str) -> tuple[str, float] | None:
    """'BRENT PETROL (CO1:COM) 91,65 %1,34 Güncelleme: 01/12/2026 14:49:47' -> ("2026-12-01", 91.65)"""
    m = re.search(r"BRENT PETROL(?: \([^)]*\))? ([\d.]+,\d+) .{0,80}?Güncelleme: (\d{2})/(\d{2})/(\d{4})", _metin(html))
    if not m:
        return None
    deger = _sayi_tr(m.group(1))
    return (f"{m.group(4)}-{m.group(3)}-{m.group(2)}", deger) if BRENT_ARALIK[0] < deger < BRENT_ARALIK[1] else None


def doviz_ayristir(html: str, bugun: str) -> tuple[str, float] | None:
    """'Brent Petrol Son ( 14:50 ) $91,88' -> (bugün, 91.88). Sayfada tarih yok; çalışma günü (TR) kullanılır."""
    m = re.search(r"Brent Petrol Son \( ?\d{1,2}:\d{2} ?\) \$([\d.]+,\d+)", _metin(html))
    if not m:
        return None
    deger = _sayi_tr(m.group(1))
    return (bugun, deger) if BRENT_ARALIK[0] < deger < BRENT_ARALIK[1] else None


def onceki_is_gunu(gun: str) -> str:
    from datetime import date
    d = date.fromisoformat(gun) - timedelta(days=1)
    while d.weekday() >= 5:      # cumartesi/pazar işlem yok
        d -= timedelta(days=1)
    return d.isoformat()


def doviz_onceki_kapanis(html: str, bugun: str) -> tuple[str, float] | None:
    """'Önceki Kapanış $90,44' -> (bir önceki iş günü, 90.44). Günlük değişimin doğru hesaplanması için."""
    m = re.search(r"Önceki Kapanış \$([\d.]+,\d+)", _metin(html))
    if not m:
        return None
    deger = _sayi_tr(m.group(1))
    return (onceki_is_gunu(bugun), deger) if BRENT_ARALIK[0] < deger < BRENT_ARALIK[1] else None


def canli_brent() -> tuple[tuple[str, float] | None, str]:
    """Sırayla kaynakları dener. Dönüş: ((tarih, değer) ya da None, kaynak adı / hata özeti)."""
    from kg.puan import robots_izin  # döngüsel içe aktarma olmasın
    bugun = ortak.SIMDI.astimezone(TR).strftime("%Y-%m-%d")
    hatalar = []
    for ad, url, demo in CANLI_BRENT:
        try:
            if not robots_izin(url):
                hatalar.append(f"{ad}: robots.txt izin vermiyor")
                continue
            html = ortak.getir(url, demo).decode("utf-8", errors="replace")
            nokta = bloomberght_ayristir(html) if ad == "BloombergHT" else doviz_ayristir(html, bugun)
            if nokta:
                return nokta, ad
            hatalar.append(f"{ad}: fiyat bulunamadı (sayfa değişmiş olabilir)")
        except Exception as e:
            hatalar.append(f"{ad}: {type(e).__name__}")
    return None, "; ".join(hatalar)


def onceki_kapanis_brent() -> tuple[str, float] | None:
    """Döviz.com'dan bir önceki iş gününün kapanışı (robots.txt izin verirse); alınamazsa None."""
    from kg.puan import robots_izin
    ad, url, demo = CANLI_BRENT[1]
    try:
        if not robots_izin(url):
            return None
        return doviz_onceki_kapanis(ortak.getir(url, demo).decode("utf-8", errors="replace"),
                                    ortak.SIMDI.astimezone(TR).strftime("%Y-%m-%d"))
    except Exception:
        return None


def nokta_ekle(canli: list[list], nokta: tuple[str, float] | None, en_fazla: int = 30) -> list[list]:
    """Günlük noktayı ekler; aynı gün varsa günceller (gün içinde 07:00/12:00/17:00 çalışmaları)."""
    sonuc = {t: v for t, v in canli or []}
    if nokta:
        sonuc[nokta[0]] = round(nokta[1], 4)
    return [[t, sonuc[t]] for t in sorted(sonuc)][-en_fazla:]


def seri_birlestir(fred: list[list], canli: list[list]) -> list[list]:
    """FRED geçmişi + FRED'in son gününden sonraki güncel noktalar (FRED o günü yayımlayınca FRED'inki geçerli)."""
    son = fred[-1][0] if fred else ""
    return list(fred) + [list(n) for n in canli or [] if n[0] > son]


def kaynak_seri(a: dict, onbellek: dict, pink_url: str) -> list[list]:
    if a.get("kaynak") == "dunya_bankasi":
        if "pink" not in onbellek:  # iki seri (TSR20, RSS3) aynı dosyadan: bir kez indir
            onbellek["pink"] = pink_sheet_indir(pink_url)
        return pink_sheet_seri(onbellek["pink"], a.get("sutun") or a["seri"])
    return fred_seri(a["seri"])


def emtia_guncelle(ayar_listesi: list, eski: dict, pink_url: str = "") -> dict:
    eski_kalem = {e["seri"]: e for e in eski.get("kalemler", [])}
    kalemler = []
    onbellek: dict = {}
    for a in ayar_listesi or []:
        if not isinstance(a, dict) or not a.get("seri") or a.get("aktif", True) is False:
            continue
        aylik = a.get("siklik") == "aylık"
        canli_veri, canli_not = list(eski_kalem.get(a["seri"], {}).get("canli_veri") or []), ""
        try:
            if a.get("canli"):
                nokta, canli_not = canli_brent()
                onceki = onceki_kapanis_brent()
                if onceki and not any(n[0] == onceki[0] for n in canli_veri):   # kapanış: gün içi değerin üstüne yazmaz
                    canli_veri = nokta_ekle(canli_veri, onceki)
                canli_veri = nokta_ekle(canli_veri, nokta)
                if not nokta:
                    log(f"UYARI: güncel {a['seri']} alınamadı ({canli_not}); FRED verisi kullanılıyor")
                try:
                    tarihce = kaynak_seri(a, onbellek, pink_url)
                except Exception as e:   # FRED yoksa eski geçmişle devam (güncel nokta yine eklenir)
                    log(f"UYARI: emtia {a['seri']} geçmişi alınamadı ({e}); önceki geçmiş kullanılıyor")
                    son_eski = (canli_veri[0][0] if canli_veri else "9999")
                    tarihce = [n for n in eski_kalem.get(a["seri"], {}).get("seri_verisi") or [] if n[0] < son_eski]
                seri = seri_birlestir(tarihce, canli_veri)[-(24 if aylik else 90):]
                if not seri:
                    raise ValueError("geçmiş ve güncel fiyat yok")
            else:
                seri = kaynak_seri(a, onbellek, pink_url)[-(24 if aylik else 90):]
            son, onceki = seri[-1][1], (seri[-2][1] if len(seri) > 1 else None)
            kalem = {"seri": a["seri"], "ad": a.get("ad", a["seri"]), "birim": a.get("birim", ""),
                     "siklik": a.get("siklik", "günlük"), "aciklama": a.get("aciklama", ""),
                     "tarih": seri[-1][0], "deger": round(son, 4), "onceki": onceki,
                     "degisim_yuzde": round((son / onceki - 1) * 100, 2) if onceki else None,
                     "seri_verisi": seri, "hata": "", "donusum": a.get("donusum", "")}
            if a.get("canli"):
                kalem.update({"canli_veri": canli_veri, "canli_kaynak": canli_not})
        except Exception as e:
            log(f"UYARI: emtia {a['seri']} alınamadı ({e}); önceki değer korunuyor")
            kalem = dict(eski_kalem.get(a["seri"], {"seri": a["seri"], "seri_verisi": []}))
            kalem.update({"ad": a.get("ad", a["seri"]), "birim": a.get("birim", ""), "siklik": a.get("siklik", "günlük"),
                          "aciklama": a.get("aciklama", ""), "donusum": a.get("donusum", ""), "hata": str(e)[:160]})
        kalemler.append(kalem)
    return {"guncelleme": iso(ortak.SIMDI), "kalemler": kalemler}
