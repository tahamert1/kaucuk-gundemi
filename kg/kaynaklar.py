"""Kaynak okuyucular: Google Haberler (yedek Bing Haberler), sitenin kendi RSS'i, sayfa izleme, elle eklenenler."""
from __future__ import annotations

import csv
import re
import time
from datetime import datetime, timezone
from urllib.parse import parse_qsl, quote, urljoin, urlparse

import feedparser
import requests
from bs4 import BeautifulSoup

from kg import ortak
from kg.ortak import ETKILER, KATEGORILER, YONLER, ascii_tr, iso, kimlik, log, metin_al, slug, temiz_metin

GOOGLE_ARALIK = 6      # sn: Google Haberler istekleri arasında bekleme (3 sn'de 429 görüldü, 30.11.2026)
GOOGLE_429_BEKLE = 30  # sn: 429 gelince bir kez daha denemeden önce bekleme
_son_google = 0.0


def pencere_gun(dil: str) -> int:
    """Google Haberler arama penceresi. Türkçe kauçuk haberi az olduğu için 2 günde sonuç boş dönebiliyor."""
    return 7 if dil == "tr" else 2


def google_news_url(sorgu: str, dil: str) -> str:
    q = quote(f"{sorgu} when:{pencere_gun(dil)}d")
    if dil == "tr":
        return f"https://news.google.com/rss/search?q={q}&hl=tr&gl=TR&ceid=TR:tr"
    return f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"


def bing_news_url(sorgu: str, dil: str) -> str:
    q = quote(sorgu)
    bolge = "&cc=TR&setlang=tr" if dil == "tr" else "&cc=US&setlang=en"
    return f"https://www.bing.com/news/search?q={q}&qft=interval%3d%228%22&format=rss{bolge}"


def bing_link_temizle(link: str) -> str:
    """Bing bağlantıları apiclick.aspx üzerinden yönlenir; asıl adresi çıkarır."""
    p = urlparse(link)
    if p.netloc.endswith("bing.com") and "apiclick" in p.path:
        return dict(parse_qsl(p.query)).get("url", link)
    return link


def google_getir(url: str, demo_dosya: str) -> bytes:
    """Google Haberler isteği: istekler arasında GOOGLE_ARALIK bekler, 429 gelirse bir kez daha dener."""
    global _son_google
    if ortak.DEMO:
        return ortak.getir(url, demo_dosya)
    for deneme in range(2):
        bekle = GOOGLE_ARALIK - (time.monotonic() - _son_google)
        if bekle > 0:
            time.sleep(bekle)
        try:
            return ortak.getir(url, demo_dosya)
        except requests.HTTPError as e:
            if deneme == 0 and e.response is not None and e.response.status_code == 429:
                log(f"Google Haberler 429 (çok sık istek), {GOOGLE_429_BEKLE} sn bekleniyor")
                time.sleep(GOOGLE_429_BEKLE)
                continue
            raise
        finally:
            _son_google = time.monotonic()
    raise RuntimeError("ulaşılmaz")


def oku_besleme(kaynak: dict) -> tuple[list[dict], str]:
    """Beslemeyi okur. Google Haberler erişilemezse aynı sorguyu Bing Haberler'de dener.
    Dönüş: (haberler, not). not boş değilse yedek kullanılmıştır."""
    tur = kaynak["tur"]
    if tur != "google_news":
        return besleme_ayristir(ortak.getir(kaynak["url"], slug(kaynak["ad"]) + ".xml"), kaynak, "rss"), ""
    try:
        icerik = google_getir(google_news_url(kaynak["sorgu"], kaynak.get("dil", "tr")), slug(kaynak["ad"]) + ".xml")
        return besleme_ayristir(icerik, kaynak, "google"), ""
    except Exception as e:
        log(f"Google Haberler erişilemedi ({kaynak['ad']}: {e}); Bing deneniyor")
        icerik = ortak.getir(bing_news_url(kaynak["sorgu"], kaynak.get("dil", "tr")), slug(kaynak["ad"]) + "-bing.xml")
        return besleme_ayristir(icerik, kaynak, "bing"), "Google Haberler erişilemedi, Bing Haberler kullanıldı"


def besleme_ayristir(icerik: bytes, kaynak: dict, bicim: str) -> list[dict]:
    akis = feedparser.parse(icerik)
    if akis.bozo and not akis.entries:
        raise ValueError(f"besleme okunamadı: {akis.bozo_exception}")
    sonuc = []
    for e in akis.entries[:40]:
        baslik = (e.get("title") or "").strip()
        link = (e.get("link") or "").strip()
        if bicim == "bing":
            link = bing_link_temizle(link)
        if not baslik or not link:
            continue
        yayinci = kaynak["ad"]
        aciklama = temiz_metin(e.get("summary", ""))
        if bicim == "google":
            # Google Haberler başlığı "Başlık - Yayıncı" biçimindedir; açıklama sadece başlığı tekrarlar.
            kaynak_bilgi = e.get("source") or {}
            yayinci = (kaynak_bilgi.get("title") if hasattr(kaynak_bilgi, "get") else None) or yayinci
            if " - " in baslik:
                bas, son = baslik.rsplit(" - ", 1)
                if not kaynak_bilgi or son.strip() == yayinci:
                    yayinci = son.strip()
                baslik = bas.strip()
            aciklama = ""
        elif bicim == "bing":
            yayinci = e.get("news_source") or urlparse(link).netloc.replace("www.", "") or yayinci
        t = e.get("published_parsed") or e.get("updated_parsed")
        tarih = datetime(*t[:6], tzinfo=timezone.utc) if t else ortak.SIMDI
        if not kaynak.get("ozet_goster", True):
            aciklama = ""
        sonuc.append({
            "baslik_ozgun": baslik, "url": link, "aciklama": aciklama,
            "kaynakAdi": yayinci, "tarih": tarih,
        })
    return sonuc


def oku_sayfa(kaynak: dict, gorulen: set) -> tuple[list[dict], list[str]]:
    """Sayfadaki bağlantılardan deseni içerenleri bulur. Yeni olanları haber olarak döner."""
    icerik = ortak.getir(kaynak["url"], slug(kaynak["ad"]) + ".html")
    soup = BeautifulSoup(icerik, "html.parser")
    desen = kaynak.get("desen", "").lower()
    bulunan, yeni = [], []
    for a in soup.find_all("a", href=True):
        tam = urljoin(kaynak["url"], a["href"])
        if desen and desen not in tam.lower():
            continue
        k = kimlik(tam, "")
        bulunan.append(k)
        if k in gorulen:
            continue
        metin = a.get_text(" ", strip=True) or tam.rsplit("/", 1)[-1]
        yeni.append({"baslik_ozgun": metin[:200], "url": tam, "aciklama": "",
                     "kaynakAdi": kaynak["ad"], "tarih": ortak.SIMDI})
    return yeni, bulunan


# ------------------------------------------------------------------ elle eklenen haberler (manuel.csv, Google E-Tablo)
KATEGORI_ETIKET = {"dogal kaucuk": "dogal", "sentetik kaucuk": "sentetik", "sentetik kaucuk ve petrokimya": "sentetik",
                   "petrokimya": "sentetik", "dolgu": "dolgu", "dolgu ve kimyasallar": "dolgu", "kimyasallar": "dolgu",
                   "musteri sektorleri": "musteri", "musteri": "musteri", "mevzuat": "mevzuat", "mevzuat ve ticaret": "mevzuat",
                   "kur, enerji ve lojistik": "makro", "kur": "makro", "enerji": "makro", "lojistik": "makro"}
YON_ETIKET = {"maliyet artisi": "maliyet_artis", "maliyet dususu": "maliyet_dusus", "talep artisi": "talep_artis",
              "talep dususu": "talep_dusus", "yonu belirsiz": "belirsiz", "belirsiz": "belirsiz"}
ETKI_ETIKET = {"yuksek": "yuksek", "orta": "orta", "dusuk": "dusuk"}


def etiket_coz(deger, sozluk: dict) -> str:
    """'maliyet_artis' gibi kodları da, formdan gelen 'Maliyet artışı' gibi Türkçe etiketleri de kabul eder."""
    d = ascii_tr(metin_al(deger))
    if d.replace(" ", "_") in sozluk.values():
        return d.replace(" ", "_")
    return sozluk.get(d, "")


def tarih_coz(metin: str) -> datetime | None:
    m = metin_al(metin).split(" ")[0]  # Google Form zaman damgasındaki saati at
    if re.fullmatch(r"(\d{1,2})/(\d{1,2})/\d{4}", m) and all(int(x) <= 12 for x in m.split("/")[:2]) and m.split("/")[0] != m.split("/")[1]:
        log(f"UYARI: '{m}' tarihi belirsiz; gün/ay (Türkiye biçimi) olarak okundu. 2026-11-27 biçimi önerilir")
    for bicim in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(m, bicim).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def oku_manuel(url: str = "") -> list[dict]:
    """manuel.csv dosyasını ve (varsa) Google E-Tablolar'da 'web'de yayınla' ile alınan CSV bağlantısını okur."""
    def coz(b: bytes) -> str:
        try:
            return b.decode("utf-8-sig")
        except UnicodeDecodeError:
            return b.decode("cp1254", errors="replace")  # Türkçe Excel ile kaydedilmiş dosya

    metinler = []
    p = ortak.KOK / "manuel.csv"
    if p.exists():
        metinler.append(("manuel.csv", coz(p.read_bytes())))
    if url and not ortak.DEMO:
        try:
            metinler.append(("Google E-Tablo", coz(ortak.getir(url))))
        except Exception as e:
            log(f"UYARI: elle ekleme tablosu okunamadı ({e})")
    sonuc = []
    for kaynak_ad, metin in metinler:
        ayirici = ";" if metin.splitlines()[:1] and metin.splitlines()[0].count(";") > metin.splitlines()[0].count(",") else ","
        for i, s in enumerate(csv.DictReader(metin.splitlines(), delimiter=ayirici), start=2):
            s = {metin_al(k).lower(): v for k, v in s.items() if k}
            baslik = (s.get("baslik") or "").strip()
            if not baslik:
                continue
            tarih = tarih_coz(s.get("tarih") or "")
            if tarih is None:
                log(f"UYARI: {kaynak_ad} satır {i} atlandı: tarih okunamadı (2026-11-27 ya da 27.11.2026 yazın)")
                continue
            kat = etiket_coz(s.get("kategori"), KATEGORI_ETIKET)
            yon = etiket_coz(s.get("yon"), YON_ETIKET)
            etki = etiket_coz(s.get("etki"), ETKI_ETIKET)
            url = (s.get("url") or "").strip()
            sonuc.append({
                "id": "m" + kimlik(url, baslik),
                "baslik": baslik, "baslik_ozgun": "", "url": url or "#",
                "ozet": (s.get("ozet") or "").strip(),
                "kaynakAdi": (s.get("kaynak") or "LinkedIn").strip(),
                "kaynakTuru": "linkedin" if "linkedin" in url.lower() or not url else "web",
                "dil": "tr",
                "kategori": kat if kat in KATEGORILER else "musteri",
                "yon": yon if yon in YONLER else "belirsiz",
                "etki": etki if etki in ETKILER else "orta",
                "etki_notu": "", "tarih": iso(tarih), "eklendi": iso(tarih),
                "ai": False, "manuel": True,
            })
    return sonuc
