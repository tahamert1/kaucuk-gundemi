"""Çalışma ayarları ve tüm modüllerin kullandığı yardımcılar.

Çalışma ayarları (DEMO, VERI, FIXTURE, SIMDI) burada tek yerde durur; diğer modüller bunlara
`ortak.DEMO` biçiminde erişir. Böylece komut satırı (--demo, --veri) ve testler tek yerden değiştirir.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

import requests
from bs4 import BeautifulSoup

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "data"
FIXTURE = KOK / "tests" / "fixtures"
DEMO = False
SIMDI = datetime.now(timezone.utc)

KATEGORILER = ["dogal", "sentetik", "dolgu", "musteri", "mevzuat", "makro"]
YONLER = ["maliyet_artis", "maliyet_dusus", "talep_artis", "talep_dusus", "belirsiz"]
ETKILER = ["yuksek", "orta", "dusuk"]

UA = {"User-Agent": "Mozilla/5.0 (KaucukGundemi; +https://github.com)"}


def log(*a):
    print("•", *a, flush=True)


def oku_json(ad: str, varsayilan):
    p = VERI / ad
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception as e:  # bozuk dosya sistemi durdurmasın
            log(f"UYARI: {ad} okunamadı ({e}), sıfırdan başlanıyor")
    return varsayilan


def yaz_json(ad: str, veri):
    VERI.mkdir(exist_ok=True)
    tmp = VERI / (ad + ".tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(VERI / ad)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def iso_oku(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


IZLEME_PARAM = re.compile(r"^(utm_.*|oc|fbclid|gclid|mc_cid|mc_eid|ref|ocid|cmpid)$", re.I)


def kimlik(url: str, baslik: str) -> str:
    """Haberin kalıcı kimliği. Sorgu kısmı korunur (haber.php?id=101), yalnızca izleme parametreleri atılır."""
    url = (url or "").strip()
    if url:
        p = urlparse(url)
        sorgu = "&".join(f"{k}={v}" for k, v in sorted(parse_qsl(p.query)) if not IZLEME_PARAM.match(k))
        anahtar = f"{p.netloc.lower()}{p.path.rstrip('/')}" + (f"?{sorgu}" if sorgu else "")
    else:
        anahtar = baslik.strip().lower()
    return hashlib.sha1(anahtar.encode("utf-8")).hexdigest()[:12]


HARF = "a-z0-9çğıöşüâîû"


def kucuk(s: str) -> str:
    """Türkçe güvenli küçük harf: İ/I/ı/i farkını yok sayar (arama için)."""
    return s.replace("İ", "i").replace("I", "i").lower().replace("ı", "i")


def kelime_var(kelime: str, metin_kucuk: str) -> bool:
    """Kelime başında eşleşir (ek alabilir). 6 harften kısa kelimeler (kur, sbr, reach, tire) tam kelime olmalı."""
    k = re.escape(kucuk(kelime))
    sag = rf"(?![{HARF}])" if len(kelime) < 6 else ""
    return re.search(rf"(?<![{HARF}]){k}{sag}", metin_kucuk) is not None


def normal_baslik(s: str) -> str:
    return re.sub(r"[^0-9a-zçğıöşü ]", "", s.lower()).strip()


def metin_al(v) -> str:
    return "" if v is None else str(v).strip()


def ascii_tr(s: str) -> str:
    return kucuk(s).translate(str.maketrans("çğıöşüâîû", "cgiosuaiu")).strip()


def temiz_metin(html: str, sinir: int = 600) -> str:
    if not html:
        return ""
    t = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    t = re.sub(r"\s+", " ", t)
    return t[:sinir]


def getir(url: str, demo_dosya: str | None = None) -> bytes:
    """İnternetten içerik çeker. Demo modda tests/fixtures içindeki dosyayı döner."""
    if DEMO:
        p = FIXTURE / (demo_dosya or "")
        if not demo_dosya or not p.exists():
            raise FileNotFoundError(f"demo dosyası yok: {demo_dosya}")
        return p.read_bytes()
    r = requests.get(url, headers=UA, timeout=25)
    r.raise_for_status()
    return r.content


def slug(s: str) -> str:
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return re.sub(r"[^a-z0-9]+", "-", s.translate(tr).lower()).strip("-")
