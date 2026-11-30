"""Hammadde göstergeleri (kaynaklar.yaml > emtia): FRED'in anahtarsız CSV'si ve Dünya Bankası Pink Sheet (aylık xlsx)."""
from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ET
import zipfile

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
        try:
            seri = kaynak_seri(a, onbellek, pink_url)[-(24 if aylik else 90):]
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
