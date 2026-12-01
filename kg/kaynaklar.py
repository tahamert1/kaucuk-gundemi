"""Kaynak okuyucular: Google Haberler (yedek Bing Haberler), sitenin kendi RSS'i, sayfa izleme, elle eklenenler."""
from __future__ import annotations

import csv
import re
import time
from datetime import datetime, timezone
from urllib.parse import parse_qsl, quote, unquote, urljoin, urlparse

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


def arama_penceresi(kaynak: dict) -> int:
    """Google arama penceresi (gün). Hafta sonu çalışma olmadığı için pazartesi 2 gün eklenir (cuma akşamından beri kaçan haberler)."""
    gun = int(kaynak.get("gun") or pencere_gun(kaynak.get("dil", "tr")))
    return gun + 2 if ortak.SIMDI.weekday() == 0 else gun


def google_news_url(sorgu: str, dil: str, gun: int | None = None) -> str:
    q = quote(f"{sorgu} when:{gun or pencere_gun(dil)}d")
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
        url = google_news_url(kaynak["sorgu"], kaynak.get("dil", "tr"), arama_penceresi(kaynak))
        icerik = google_getir(url, slug(kaynak["ad"]) + ".xml")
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


# "Devamı", "View more" gibi bağlantı metinleri başlık sayılmaz; yakındaki başlık etiketi kullanılır.
GENEL_METIN = {"devami", "devamini oku", "devamini okuyun", "daha fazla", "detay", "detaylar", "incele", "tiklayiniz",
               "view more", "read more", "more", "learn more", "details", "get started", "indir", "download", "dosya indir",
               "weiterlesen", "mehr", "mehr lesen", "mehr erfahren", "zum artikel"}


def _anlamli(metin: str) -> str:
    metin = re.sub(r"\s+", " ", re.sub(r"^\s*(dosya indir|indir|download)\s*[:\-–]?\s*", "", metin or "", flags=re.I)).strip()
    return metin if len(metin) > 3 and ascii_tr(metin).strip(" .…>»") not in GENEL_METIN else ""


def baglanti_basligi(el, url: str) -> str:
    """Bağlantının başlığı: kendi metni > title/aria-label/data-*title öznitelikleri > yakındaki başlık > adresten türetilen.
    Adresten türetilen başlık ADRESTEN_ONEK ile başlar (zayıf başlık; aynı adresin başka bağlantısında daha iyisi aranır)."""
    adaylar = [el.get_text(" ", strip=True), el.get("aria-label", ""), el.get("title", "")]
    adaylar += [v for k, v in el.attrs.items() if "title" in k.lower() and isinstance(v, str)]
    for a in adaylar:
        if _anlamli(a):
            return _anlamli(a)
    # Yukarı doğru başlık içeren en yakın kapsayıcıyı ara. Aynı düzeyde birden çok başlık (iki h4) varsa kapsayıcı
    # birden çok haberi içeriyordur: yanlış başlık almamak için dur. Farklı düzeylerde (h4 başlık + h5 "Duyurular"
    # etiketi) en üst düzeydeki asıl başlıktır.
    ata = el
    for _ in range(7):
        ata = ata.parent
        if ata is None:
            break
        hs = [h for h in ata.find_all(["h1", "h2", "h3", "h4", "h5"]) if _anlamli(h.get_text(" ", strip=True))]
        if not hs:
            continue
        if len({h.name for h in hs}) < len(hs):
            break
        return _anlamli(min(hs, key=lambda h: h.name).get_text(" ", strip=True))
    son = unquote(urlparse(url).path.rstrip("/").rsplit("/", 1)[-1])
    return ADRESTEN_ONEK + (re.sub(r"\.(html?|aspx?|php|pdf)$", "", re.sub(r"[-_]+", " ", son), flags=re.I).strip() or url)


ADRESTEN_ONEK = "\x00"


def _sayfa_getir(kaynak: dict) -> tuple[bytes, str]:
    """Adresteki {yil} içinde bulunulan yıla çevrilir; o yılın sayfası henüz yoksa (404) önceki yıl denenir."""
    url = kaynak["url"]
    if "{yil}" not in url:
        return ortak.getir(url, slug(kaynak["ad"]) + ".html"), url
    yil = ortak.SIMDI.year
    try:
        adres = url.replace("{yil}", str(yil))
        return ortak.getir(adres, slug(kaynak["ad"]) + ".html"), adres
    except requests.HTTPError as e:
        if e.response is None or e.response.status_code != 404:
            raise
        adres = url.replace("{yil}", str(yil - 1))
        return ortak.getir(adres, slug(kaynak["ad"]) + ".html"), adres


def oku_sayfa(kaynak: dict, gorulen: set) -> tuple[list[dict], list[str]]:
    """Sayfadaki bağlantılardan deseni içerenleri bulur. Yeni olanları haber olarak döner.
    Normal bağlantıların yanında, adresi bir öznitelikte duran kartlar da okunur (ör. IRSG: data-sharelink)."""
    icerik, adres = _sayfa_getir(kaynak)
    soup = BeautifulSoup(icerik, "html.parser")
    # desen tek metin ya da liste olabilir (listede hepsi bağlantıda geçmeli: ["/news/", "eudr"])
    d = kaynak.get("desen") or []
    desenler = [str(x).lower() for x in (d if isinstance(d, list) else [d]) if str(x)]
    desen = desenler[0] if desenler else ""
    basliklar: dict[str, str] = {}
    for el in soup.find_all(True):
        for ad, deger in el.attrs.items():
            if not isinstance(deger, str) or (ad != "href" and not (desen and deger.startswith(("http", "/")))):
                continue
            if ad == "href" and el.name != "a":
                continue
            tam = urljoin(adres, deger).split("#", 1)[0]  # sayfa içi çapa (#main-content) ayrı bağlantı sayılmaz
            if any(x not in tam.lower() for x in desenler) or tam == adres.split("#", 1)[0]:
                continue
            baslik = baglanti_basligi(el, tam)  # aynı adres birden çok bağlantıda olabilir: ilk güçlü başlık kalır
            if tam not in basliklar or (basliklar[tam].startswith(ADRESTEN_ONEK) and not baslik.startswith(ADRESTEN_ONEK)):
                basliklar[tam] = baslik
    bulunan, yeni = [], []
    for tam, baslik in basliklar.items():
        k = kimlik(tam, "")
        bulunan.append(k)
        if k in gorulen:
            continue
        yeni.append({"baslik_ozgun": baslik.lstrip(ADRESTEN_ONEK)[:200], "url": tam, "aciklama": "",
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
                "kaynakAdi": (s.get("kaynak") or ("LinkedIn (manuel)" if "linkedin" in url.lower() or not url else "Elle eklendi")).strip(),
                "kaynakTuru": "linkedin" if "linkedin" in url.lower() or not url else "web",
                "dil": "tr",
                "kategori": kat if kat in KATEGORILER else "musteri",
                "yon": yon if yon in YONLER else "belirsiz",
                "etki": etki if etki in ETKILER else "orta",
                "etki_notu": "", "tarih": iso(tarih), "eklendi": iso(tarih),
                "ai": False, "manuel": True,
                "firma_elle": (s.get("firma") or "").strip(), "sektor_elle": (s.get("sektor") or "").strip(),
            })
    return sonuc
