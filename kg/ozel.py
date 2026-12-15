"""Lisanslı fiyatlar (ICIS, Platts, SICOM vb.): Excel'den okuma ve parolayla şifreleme.

Bu fiyatlar abonelikle gelen lisanslı verilerdir; depo ve site herkese açık olduğu için yalnızca ŞİFRELİ olarak
saklanır (`ozel/fiyatlar.json`). Site, parola girilince tarayıcıda çözer (WebCrypto). Excel'in kendisi depoya girmez.

Şifre biçimi (tarayıcıdaki assets/ortak.js ile aynı olmalı), surum 2:
  Veri rastgele 256 bit ana anahtarla AES-GCM (12 bayt iv). Ana anahtar her parola için ayrı bir yuvada saklanır:
  PBKDF2-HMAC-SHA256 (TUR tekrar, yuvanın 16 bayt tuzu) -> 256 bit anahtar -> AES-GCM ile sarılmış ana anahtar.
  Böylece sahip ve müdür ayrı parolalarla aynı veriyi açar. Hepsi base64. surum 1 (tek parola) hâlâ okunur.
"""
from __future__ import annotations

import base64
import json
import os
import re
from datetime import date, datetime, timedelta
from pathlib import Path

from kg import ortak
from kg.emtia import XL, xlsx_sayfa
from kg.ortak import iso

TUR = 600_000                     # PBKDF2-SHA256 tekrar sayısı (OWASP 2023 önerisi; kısa parolayı deneme-yanılmaya karşı yavaşlatır)
EN_KISA_PAROLA = 8                # şifreli dosya herkese açık: tahmin edilebilir parola deneme-yanılmayla kırılabilir
DOSYA = "ozel/fiyatlar.json"      # depoda şifreli dosya (data/ değil: data/ yalnızca iş akışının)
ANAHTARLIK_SERVIS = "kaucuk-gundemi-fiyat"   # macOS Anahtar Zinciri kaydı (parolayı her seferinde yazmamak için)


# ------------------------------------------------------------------ şifreleme
def _anahtar(parola: str, tuz: bytes, tur: int = TUR) -> bytes:
    import hashlib
    return hashlib.pbkdf2_hmac("sha256", parola.encode("utf-8"), tuz, tur, dklen=32)


def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _sifrele_v1(veri: dict, parola: str) -> dict:
    """Eski biçim (surum 1): parolanın anahtarı veriyi doğrudan şifreler. Yalnızca geriye uyumluluk testi için."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    tuz, iv = os.urandom(16), os.urandom(12)
    metin = json.dumps(veri, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return {"surum": 1, "kdf": "PBKDF2-SHA256", "tur": TUR, "tuz": _b64(tuz), "iv": _b64(iv),
            "veri": _b64(AESGCM(_anahtar(parola, tuz)).encrypt(iv, metin, None)), "guncelleme": veri.get("guncelleme", "")}


def _sar(ana: bytes, parola: str, ad: str) -> dict:
    """Rastgele ana anahtarı bir parolayla sarar (her parola ayrı bir "anahtar yuvası")."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    tuz, iv = os.urandom(16), os.urandom(12)
    return {"ad": ad, "tuz": _b64(tuz), "iv": _b64(iv), "sarili": _b64(AESGCM(_anahtar(parola, tuz)).encrypt(iv, ana, None))}


def _ac(zarf: dict, parola: str) -> tuple[bytes, str | None]:
    """Parolanın açtığı anahtarı ve yuvanın adını döner. surum 1'de yuva yoktur (ad None).
    Hiçbir yuva açılmazsa cryptography.exceptions.InvalidTag yükselir."""
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    tur = int(zarf.get("tur", TUR))
    if int(zarf.get("surum", 1)) < 2:
        return _anahtar(parola, base64.b64decode(zarf["tuz"]), tur), None
    for yuva in zarf.get("anahtarlar", []):
        try:
            k = _anahtar(parola, base64.b64decode(yuva["tuz"]), tur)
            return AESGCM(k).decrypt(base64.b64decode(yuva["iv"]), base64.b64decode(yuva["sarili"]), None), yuva["ad"]
        except InvalidTag:
            continue
    raise InvalidTag()


def sifrele(veri: dict, parola: str, onceki: dict | None = None) -> dict:
    """surum 2: veri rastgele bir ana anahtarla şifrelenir; ana anahtar her parola için ayrı sarılır (sahip, müdür...).
    `onceki` verilirse (ve parola onu açıyorsa) ana anahtar ve diğer parolaların yuvaları korunur."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    ana, yuvalar = None, None
    if onceki and int(onceki.get("surum", 1)) >= 2:
        ana, _ = _ac(onceki, parola)
        yuvalar = onceki["anahtarlar"]
    if ana is None:
        ana = AESGCM.generate_key(bit_length=256)
        yuvalar = [_sar(ana, parola, "sahip")]
    iv = os.urandom(12)
    metin = json.dumps(veri, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return {"surum": 2, "kdf": "PBKDF2-SHA256", "tur": TUR, "anahtarlar": yuvalar, "iv": _b64(iv),
            "veri": _b64(AESGCM(ana).encrypt(iv, metin, None)), "guncelleme": veri.get("guncelleme", "")}


def coz(zarf: dict, parola: str) -> dict:
    """Yanlış parolada cryptography.exceptions.InvalidTag yükselir."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    ana, _ = _ac(zarf, parola)
    metin = AESGCM(ana).decrypt(base64.b64decode(zarf["iv"]), base64.b64decode(zarf["veri"]), None)
    return json.loads(metin.decode("utf-8"))


def parola_bul(sor: bool = False) -> str:
    """Sıra: KG_FIYAT_PAROLA ortam değişkeni (GitHub Secrets'tan) > macOS Anahtar Zinciri > (sor=True ise) terminalden sor."""
    p = os.getenv("KG_FIYAT_PAROLA", "").strip()
    if p:
        return p
    try:
        import subprocess
        r = subprocess.run(["security", "find-generic-password", "-s", ANAHTARLIK_SERVIS, "-w"],
                           capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except Exception:
        pass
    if sor:
        import getpass
        return getpass.getpass("Fiyat parolası: ").strip()
    return ""


def oku_sifreli(parola: str) -> dict | None:
    """Depodaki şifreli dosyayı çözer. Dosya ya da parola yoksa None."""
    p = ortak.KOK / DOSYA
    if not parola or not p.exists():
        return None
    return coz(json.loads(p.read_text(encoding="utf-8")), parola)


# ------------------------------------------------------------------ Excel okuma
def _tarih(deger: str) -> str | None:
    """Excel tarih hücresi: seri sayı (45992) ya da "27.11.2026" / "2026-11-27" / "27/11/2026" metni -> "2026-11-27"."""
    d = (deger or "").strip()
    if re.fullmatch(r"\d{4,5}(\.0+)?", d):
        return (date(1899, 12, 30) + timedelta(days=int(float(d)))).isoformat()
    d = d.split(" ")[0].split("T")[0]
    for bicim in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(d, bicim).date().isoformat()
        except ValueError:
            continue
    return None


def _sayi(deger: str) -> float | None:
    d = (deger or "").strip().replace(" ", "").replace(" ", "")
    if not d:
        return None
    # Excel sayı hücreleri her zaman noktalı ondalıkla saklanır ("1.097", "1234.5"): virgül yoksa olduğu gibi oku.
    if re.fullmatch(r"-?\d+(\.\d+)?([eE]-?\d+)?", d):
        return float(d)
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+,\d+", d) or ("," in d and "." not in d):
        d = d.replace(".", "").replace(",", ".")    # metin olarak yazılmış Türkçe biçim: 1.234,56 ya da 2,55
    else:
        d = d.replace(",", "")                      # metin olarak yazılmış İngilizce biçim: 1,234.56
    try:
        return float(d)
    except ValueError:
        return None


def _sade(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", ortak.ascii_tr(s or "")).strip()


def excel_oku(icerik: bytes, tanimlar: list[dict]) -> dict[str, list[list]]:
    """Excel'in her sayfasında "Tarih"/"Date" başlıklı sütunu ve tanımlardaki `sutun` adlarını arar.
    Dönüş: {kod: [["2026-11-27", 1234.5], ...]} (tarihe göre sıralı, aynı tarihte son değer geçerli)."""
    import io
    import zipfile
    import xml.etree.ElementTree as ET
    z = zipfile.ZipFile(io.BytesIO(icerik))
    sayfalar = [s.get("name") for s in ET.fromstring(z.read("xl/workbook.xml")).iter(f"{{{XL['m']}}}sheet")]
    sonuc: dict[str, dict[str, float]] = {}
    for sayfa in sayfalar:
        satirlar = xlsx_sayfa(icerik, sayfa)
        for i, s in enumerate(satirlar[:30]):
            tarih_kol = next((k for k, v in s.items() if _sade(v) in ("tarih", "date", "tarih date")), None)
            if not tarih_kol:
                continue
            eslesme = {}
            for t in tanimlar:
                adlar = [_sade(a) for a in (t.get("sutun") or [t["kod"]])]
                kol = next((k for k, v in s.items() if k != tarih_kol and _sade(v) in adlar), None)
                if kol:
                    eslesme[t["kod"]] = kol
            for satir in satirlar[i + 1:]:
                tarih = _tarih(satir.get(tarih_kol, ""))
                if not tarih:
                    continue
                for kod, kol in eslesme.items():
                    v = _sayi(satir.get(kol, ""))
                    if v is not None:
                        sonuc.setdefault(kod, {})[tarih] = v
            break
    return {k: sorted([t, v] for t, v in d.items()) for k, d in sonuc.items()}


def birlestir(eski: dict | None, yeni: dict[str, list[list]], tanimlar: list[dict], tablolar: list[dict] | None = None) -> dict:
    """Önceki şifreli verinin geçmişine yeni değerleri ekler (aynı tarih varsa yenisi geçerli).
    Tablolar (WDK endeksi, tip fiyat listeleri) kod bazında: yeni gelen aynı kodlu tablo eskisinin yerine geçer."""
    eski_seri = {s["kod"]: s.get("seri", []) for s in (eski or {}).get("seriler", [])}
    seriler = []
    for t in tanimlar:
        d = {tarih: v for tarih, v in eski_seri.get(t["kod"], [])}
        # bu güncellemede eklenen ya da değeri değişen tarihler: akşam mailinde "yeni değerler" olarak gider
        degisen = sorted(tarih for tarih, v in yeni.get(t["kod"], []) if tarih not in d or abs(d[tarih] - v) > 1e-9)
        d.update({tarih: v for tarih, v in yeni.get(t["kod"], [])})
        if not d:
            continue
        seriler.append({"kod": t["kod"], "ad": t.get("ad", t["kod"]), "birim": t.get("birim", ""),
                        "siklik": t.get("siklik", "günlük"), "aciklama": t.get("aciklama", ""),
                        "seri": sorted([k, v] for k, v in d.items())[-1000:], "degisen": degisen})
    tablo = {t["kod"]: t for t in (eski or {}).get("tablolar", [])}
    tablo.update({t["kod"]: t for t in tablolar or []})
    return {"guncelleme": iso(ortak.SIMDI), "seriler": seriler, "tablolar": list(tablo.values())}


def _zarf_oku() -> dict:
    p = ortak.KOK / DOSYA
    if not p.exists():
        raise ValueError("Şifreli dosya yok")
    return json.loads(p.read_text(encoding="utf-8"))


def _zarf_yaz(zarf: dict) -> None:
    p = ortak.KOK / DOSYA
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(zarf, ensure_ascii=False, indent=1), encoding="utf-8")


def _surum2(parola: str) -> tuple[dict, bytes, str]:
    """Dosyayı (gerekirse surum 2'ye çevirip) açar: (zarf, ana anahtar, parolanın yuva adı)."""
    onceki = _zarf_oku()
    veri = coz(onceki, parola)                 # yanlış parolada InvalidTag
    zarf = onceki if int(onceki.get("surum", 1)) >= 2 else sifrele(veri, parola)
    ana, ad = _ac(zarf, parola)
    return zarf, ana, ad


def parola_degistir(eski_parola: str, yeni_parola: str) -> int:
    """Eski parolanın yuvasını yeni parolayla değiştirir; veri ve diğer parolalar (ör. müdür) aynı kalır. Dönüş: seri sayısı."""
    if len(yeni_parola) < EN_KISA_PAROLA:
        raise ValueError(f"Yeni parola en az {EN_KISA_PAROLA} karakter olmalı")
    zarf, ana, ad = _surum2(eski_parola)
    zarf["anahtarlar"] = [_sar(ana, yeni_parola, ad) if y["ad"] == ad else y for y in zarf["anahtarlar"]]
    _zarf_yaz(zarf)
    return len(coz(zarf, yeni_parola).get("seriler", []))


def parola_ekle(sahip_parola: str, yeni_parola: str, ad: str) -> None:
    """Aynı veriyi açan ikinci bir parola ekler (aynı adlı yuva varsa yenisiyle değişir). Sahip parolası gerekir."""
    if len(yeni_parola) < EN_KISA_PAROLA:
        raise ValueError(f"Yeni parola en az {EN_KISA_PAROLA} karakter olmalı")
    zarf, ana, kendi = _surum2(sahip_parola)
    if ad == kendi:
        raise ValueError(f"'{ad}' bu parolanın kendi yuvası; değiştirmek için --parola-degistir kullanın")
    zarf["anahtarlar"] = [y for y in zarf["anahtarlar"] if y["ad"] != ad] + [_sar(ana, yeni_parola, ad)]
    _zarf_yaz(zarf)


def parola_kaldir(sahip_parola: str, ad: str) -> None:
    """Bir parolanın (ör. müdür) erişimini kaldırır. Veri yeni bir ana anahtarla baştan şifrelenir (eski anahtar tarayıcıda
    hatırlanmış olsa bile işe yaramaz); bu yüzden sahibinkinden başka tüm ek parolalar da düşer, gerekirse yeniden eklenir."""
    zarf, _, kendi = _surum2(sahip_parola)
    if ad == kendi:
        raise ValueError("Kendi parolanızın yuvası kaldırılamaz")
    if ad not in [y["ad"] for y in zarf["anahtarlar"]]:
        raise ValueError(f"'{ad}' adlı parola yok")
    yeni = sifrele(coz(zarf, sahip_parola), sahip_parola)
    yeni["anahtarlar"][0]["ad"] = kendi
    _zarf_yaz(yeni)


def _eski_veri(parola: str) -> dict | None:
    if len(parola) < EN_KISA_PAROLA:
        raise ValueError(f"Parola en az {EN_KISA_PAROLA} karakter olmalı")
    try:
        return oku_sifreli(parola)
    except Exception as e:
        raise ValueError("Mevcut ozel/fiyatlar.json bu parolayla açılmıyor. Parola yanlış olabilir; parolayı değiştirmek "
                         "için: python scripts/fiyat_guncelle.py --parola-degistir") from e


def _yaz(veri: dict, parola: str, yeni: dict[str, list[list]]) -> dict:
    p = ortak.KOK / DOSYA
    onceki = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    _zarf_yaz(sifrele(veri, parola, onceki))      # diğer parolaların (müdür) yuvaları korunur
    ozet = {s["kod"]: {"son_tarih": s["seri"][-1][0], "kayit": len(s["seri"]), "yeni": len(yeni.get(s["kod"], []))}
            for s in veri["seriler"]}
    ozet.update({t["kod"]: {"tablo": t.get("ad", t["kod"]), "satir": len(t.get("satirlar", []))} for t in veri.get("tablolar", [])})
    return ozet


def guncelle(excel_yolu: Path, tanimlar: list[dict], parola: str) -> dict:
    """Excel'i okur, eski şifreli veriyle birleştirir, yeniden şifreleyip ozel/fiyatlar.json'a yazar. Özet döner."""
    eski = _eski_veri(parola)
    yeni = excel_oku(Path(excel_yolu).read_bytes(), tanimlar)
    if not yeni:
        adlar = ", ".join(str(a) for t in tanimlar for a in (t.get("sutun") or [t["kod"]]))
        raise ValueError(f"Excel'de 'Tarih' sütunu ve şu başlıklardan hiçbiri bulunamadı: {adlar}")
    return _yaz(birlestir(eski, yeni, tanimlar), parola, yeni)


def guncelle_json(json_yolu: Path, tanimlar: list[dict], parola: str) -> dict:
    """Elle hazırlanmış veri (ör. ekran görüntüsünden yazıya geçirilmiş) ile günceller. Biçim:
    {"seriler": {kod: [["2026-10-01", 2570.91], ...]},
     "tablolar": [{"kod", "ad", "birim", "not", "sutunlar": [...], "satirlar": [[ad, değer, ...]], "vurgulu": [ad, ...]}]}
    Bu dosya lisanslı veri içerir: depoya koyma, iş bitince sil."""
    eski = _eski_veri(parola)
    girdi = json.loads(Path(json_yolu).read_text(encoding="utf-8"))
    yeni = {k: sorted([str(t)[:10], float(v)] for t, v in seri) for k, seri in (girdi.get("seriler") or {}).items()}
    bilinmeyen = set(yeni) - {t["kod"] for t in tanimlar}
    if bilinmeyen:
        raise ValueError(f"kaynaklar.yaml > ozel_fiyatlar içinde tanımlı olmayan seri: {', '.join(sorted(bilinmeyen))}")
    tablolar = girdi.get("tablolar") or []
    for t in tablolar:
        if not t.get("kod") or not t.get("sutunlar") or any(len(r) != len(t["sutunlar"]) for r in t.get("satirlar", [])):
            raise ValueError(f"Tablo biçimi hatalı: {t.get('kod') or '?'} (her satırda sütun sayısı kadar hücre olmalı)")
    return _yaz(birlestir(eski, yeni, tanimlar, tablolar), parola, yeni)
