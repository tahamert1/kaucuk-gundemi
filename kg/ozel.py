"""Lisanslı fiyatlar (ICIS, Platts, SICOM vb.): Excel'den okuma ve parolayla şifreleme.

Bu fiyatlar abonelikle gelen lisanslı verilerdir; depo ve site herkese açık olduğu için yalnızca ŞİFRELİ olarak
saklanır (`ozel/fiyatlar.json`). Site, parola girilince tarayıcıda çözer (WebCrypto). Excel'in kendisi depoya girmez.

Şifre biçimi (tarayıcıdaki assets/ortak.js ile aynı olmalı):
  PBKDF2-HMAC-SHA256 (TUR tekrar, 16 bayt tuz) -> 256 bit anahtar -> AES-GCM (12 bayt iv). Hepsi base64.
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

TUR = 310_000                     # PBKDF2 tekrar sayısı (OWASP 2023 önerisi)
DOSYA = "ozel/fiyatlar.json"      # depoda şifreli dosya (data/ değil: data/ yalnızca iş akışının)
ANAHTARLIK_SERVIS = "kaucuk-gundemi-fiyat"   # macOS Anahtar Zinciri kaydı (parolayı her seferinde yazmamak için)


# ------------------------------------------------------------------ şifreleme
def _anahtar(parola: str, tuz: bytes, tur: int = TUR) -> bytes:
    import hashlib
    return hashlib.pbkdf2_hmac("sha256", parola.encode("utf-8"), tuz, tur, dklen=32)


def sifrele(veri: dict, parola: str) -> dict:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    tuz, iv = os.urandom(16), os.urandom(12)
    metin = json.dumps(veri, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    sifreli = AESGCM(_anahtar(parola, tuz)).encrypt(iv, metin, None)
    b64 = lambda b: base64.b64encode(b).decode("ascii")  # noqa: E731
    return {"surum": 1, "kdf": "PBKDF2-SHA256", "tur": TUR, "tuz": b64(tuz), "iv": b64(iv), "veri": b64(sifreli),
            "guncelleme": veri.get("guncelleme", "")}


def coz(zarf: dict, parola: str) -> dict:
    """Yanlış parolada cryptography.exceptions.InvalidTag yükselir."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    tuz, iv, veri = (base64.b64decode(zarf[k]) for k in ("tuz", "iv", "veri"))
    metin = AESGCM(_anahtar(parola, tuz, int(zarf.get("tur", TUR)))).decrypt(iv, veri, None)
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


def birlestir(eski: dict | None, yeni: dict[str, list[list]], tanimlar: list[dict]) -> dict:
    """Önceki şifreli verinin geçmişine yeni Excel'deki değerleri ekler (aynı tarih varsa yenisi geçerli)."""
    eski_seri = {s["kod"]: s.get("seri", []) for s in (eski or {}).get("seriler", [])}
    seriler = []
    for t in tanimlar:
        d = {tarih: v for tarih, v in eski_seri.get(t["kod"], [])}
        d.update({tarih: v for tarih, v in yeni.get(t["kod"], [])})
        if not d:
            continue
        seriler.append({"kod": t["kod"], "ad": t.get("ad", t["kod"]), "birim": t.get("birim", ""),
                        "siklik": t.get("siklik", "günlük"), "aciklama": t.get("aciklama", ""),
                        "seri": sorted([k, v] for k, v in d.items())[-1000:]})
    return {"guncelleme": iso(ortak.SIMDI), "seriler": seriler}


def parola_degistir(eski_parola: str, yeni_parola: str) -> int:
    """Geçmişi koruyarak şifreli dosyayı yeni parolayla yeniden şifreler. Dönüş: seri sayısı."""
    if len(yeni_parola) < 10:
        raise ValueError("Yeni parola en az 10 karakter olmalı")
    veri = oku_sifreli(eski_parola)          # yanlış eski parolada InvalidTag
    if veri is None:
        raise ValueError("Şifreli dosya yok")
    p = ortak.KOK / DOSYA
    p.write_text(json.dumps(sifrele(veri, yeni_parola), ensure_ascii=False, indent=1), encoding="utf-8")
    return len(veri.get("seriler", []))


def guncelle(excel_yolu: Path, tanimlar: list[dict], parola: str) -> dict:
    """Excel'i okur, eski şifreli veriyle birleştirir, yeniden şifreleyip ozel/fiyatlar.json'a yazar. Özet döner."""
    if len(parola) < 10:
        raise ValueError("Parola en az 10 karakter olmalı")
    yeni = excel_oku(Path(excel_yolu).read_bytes(), tanimlar)
    if not yeni:
        adlar = ", ".join(str(a) for t in tanimlar for a in (t.get("sutun") or [t["kod"]]))
        raise ValueError(f"Excel'de 'Tarih' sütunu ve şu başlıklardan hiçbiri bulunamadı: {adlar}")
    try:
        eski = oku_sifreli(parola)
    except Exception as e:
        raise ValueError("Mevcut ozel/fiyatlar.json bu parolayla açılmıyor. Parola yanlış olabilir; parolayı değiştirmek "
                         "için: python scripts/fiyat_guncelle.py --parola-degistir") from e
    veri = birlestir(eski, yeni, tanimlar)
    p = ortak.KOK / DOSYA
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(sifrele(veri, parola), ensure_ascii=False, indent=1), encoding="utf-8")
    return {s["kod"]: {"son_tarih": s["seri"][-1][0], "kayit": len(s["seri"]), "yeni": len(yeni.get(s["kod"], []))}
            for s in veri["seriler"]}
