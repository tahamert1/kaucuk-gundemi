import time
from unittest import mock

import requests
from yardimci import Yanit, demo_modu

from kg import kaynaklar, ortak
from kg.kaynaklar import ETKI_ETIKET, KATEGORI_ETIKET, YON_ETIKET, etiket_coz, tarih_coz


def test_bing_yedegi_ve_baglanti_temizligi():
    k = {"ad": "Google News: carbon black & silica", "tur": "google_news", "sorgu": "carbon black", "dil": "en"}
    with demo_modu():
        haberler, notu = kaynaklar.oku_besleme(k)
    assert notu and "Bing" in notu
    assert haberler[0]["url"] == "https://chem.example/cb-1", haberler[0]["url"]
    assert haberler[0]["kaynakAdi"] in ("Example Chem", "chem.example") and haberler[0]["aciklama"]


def test_google_pencere_turkce_7_gun():
    assert "when%3A7d" in kaynaklar.google_news_url("kauçuk", "tr")
    assert "when%3A2d" in kaynaklar.google_news_url("rubber", "en")


def test_google_429_bekler_ve_yeniden_dener():
    """Art arda isteklerde arada beklenmeli; 429 gelince bir kez beklenip yeniden denenmeli."""
    hata = requests.HTTPError(response=Yanit(429))
    cagri, uykular = [], []
    def getir(url, dosya=None):
        cagri.append(url)
        if len(cagri) == 1:
            raise hata
        return b"ok"
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(time, "sleep", uykular.append):
        assert kaynaklar.google_getir("u1", "x") == b"ok"
        assert kaynaklar.google_getir("u2", "x") == b"ok"
    assert cagri == ["u1", "u1", "u2"], cagri
    assert kaynaklar.GOOGLE_429_BEKLE in uykular and len(uykular) >= 2, uykular
    # 429 dışındaki hatalar beklemeden Bing yedeğine düşsün
    def getir_503(url, dosya=None):
        raise requests.HTTPError(response=Yanit(503))
    yukseldi = False
    with mock.patch.object(ortak, "getir", getir_503), mock.patch.object(time, "sleep", lambda s: None):
        try:
            kaynaklar.google_getir("u3", "x")
        except requests.HTTPError:
            yukseldi = True
    assert yukseldi


def test_rss_wordpress_bicimi():
    k = {"ad": "Tyrepress", "tur": "rss", "url": "https://x.example/feed/", "dil": "en"}
    with demo_modu():
        haberler, notu = kaynaklar.oku_besleme(k)
    assert not notu and len(haberler) == 2
    h = haberler[0]
    assert h["url"] == "https://tyres.example/2026/price-rise" and h["kaynakAdi"] == "Tyrepress"
    assert h["aciklama"].startswith("A tyre maker said") and "<" not in h["aciklama"]


def test_manuel_turkce_etiket_ve_tarih():
    assert etiket_coz("Maliyet artışı", YON_ETIKET) == "maliyet_artis"
    assert etiket_coz("maliyet_artis", YON_ETIKET) == "maliyet_artis"
    assert etiket_coz("Dolgu ve kimyasallar", KATEGORI_ETIKET) == "dolgu"
    assert etiket_coz("Yüksek", ETKI_ETIKET) == "yuksek"
    assert tarih_coz("27.11.2026").day == 27 and tarih_coz("2026-11-27 10:15:00").month == 11
    assert tarih_coz("dün") is None


def _sayfa(html: str, kaynak: dict, gorulen=frozenset()):
    with mock.patch.object(ortak, "getir", lambda url, dosya=None: html.encode("utf-8")):
        return kaynaklar.oku_sayfa(kaynak, set(gorulen))


def test_sayfa_izle_genel_baglanti_metni_yerine_basligi_alir():
    """30.11.2026 canlı yapılardan sadeleştirildi: İKMİB (h4 başlık + h5 etiket, "Devamını Oku"),
    ANRPC (Wix, başlık 5 kat yukarıda, "View more"), Kauçuk Derneği (title="Get Started")."""
    ikmib = """<div class="duyurular">
      <div class="duyuru-item"><h4 class="title">AB Korunma Önlemi Soruşturması</h4><h5>Duyurular</h5>
        <a href="https://ikmib.org.tr/duyuru/ab-korunma">Devamını Oku</a></div>
      <div class="duyuru-item"><h4 class="title">Tarife Kontenjanı Duyurusu</h4><h5>Duyurular</h5>
        <a href="https://ikmib.org.tr/duyuru/tarife">Devamını Oku</a></div></div>"""
    h, bulunan = _sayfa(ikmib, {"ad": "İKMİB", "url": "https://ikmib.org.tr/duyurular", "desen": "/duyuru/"})
    assert [x["baslik_ozgun"] for x in h] == ["AB Korunma Önlemi Soruşturması", "Tarife Kontenjanı Duyurusu"] and len(bulunan) == 2
    anrpc = """<div class="item"><h2>ANRPC releases Monthly NR Statistical Report</h2><div><div><div><div>
      <a href="/newsla/report-oct" aria-label="View more"><span>View more</span></a></div></div></div></div></div>"""
    h, _ = _sayfa(anrpc, {"ad": "ANRPC", "url": "https://www.anrpc.org/media/x", "desen": "/newsla/"})
    assert h[0]["baslik_ozgun"] == "ANRPC releases Monthly NR Statistical Report" and h[0]["url"] == "https://www.anrpc.org/newsla/report-oct"
    dernek = """<ul><li><div class="caption"><h2>ELASTOMER TEKNOLOJİSİ 2 EĞİTİMİ</h2><p></p>
      <a href="haberoku.asp?id=59" title="Get Started" class="get-started">Devamı</a></div></li></ul>"""
    h, _ = _sayfa(dernek, {"ad": "KD", "url": "https://kaucukdernegi.org.tr/", "desen": "haberoku.asp?id="})
    assert h[0]["baslik_ozgun"] == "ELASTOMER TEKNOLOJİSİ 2 EĞİTİMİ"


def test_sayfa_izle_oznitelikteki_baglanti_ve_gorulenler():
    """IRSG kartları: adres data-sharelink, başlık data-graytitle özniteliğinde (a href yok)."""
    irsg = """<div class="card" data-graytitle="IRSG Monthly Rubber Bulletin for November 2026"
      data-sharelink="https://www.rubberstudy.org/content/123"></div>
      <div class="card" data-graytitle="Latest Rubber Industry Report" data-sharelink="https://www.rubberstudy.org/content/122"></div>"""
    k = {"ad": "IRSG", "url": "https://www.rubberstudy.org/news", "desen": "/content/"}
    h, bulunan = _sayfa(irsg, k)
    assert [x["baslik_ozgun"] for x in h] == ["IRSG Monthly Rubber Bulletin for November 2026", "Latest Rubber Industry Report"]
    h2, _ = _sayfa(irsg, k, gorulen={bulunan[1]})
    assert [x["url"] for x in h2] == ["https://www.rubberstudy.org/content/123"]


def test_sayfa_izle_coklu_haber_kapsayicisinda_yanlis_baslik_almaz():
    html = """<div><h3>Birinci haber</h3><h3>İkinci haber</h3><p><a href="/rapor/2026-ozet.pdf">İndir</a></p></div>"""
    h, _ = _sayfa(html, {"ad": "X", "url": "https://x.example/", "desen": "/rapor/"})
    assert h[0]["baslik_ozgun"] == "2026 ozet"  # başlık bulunamadı: adresten türetildi, yanlış haberin başlığı alınmadı


def test_sayfa_izle_yil_yer_tutucusu_onceki_yila_duser():
    istenen = []
    def getir(url, dosya=None):
        istenen.append(url)
        if f"/{ortak.SIMDI.year}/" in url:
            raise requests.HTTPError(response=Yanit(404))
        return b'<a href="/uploads/sub-sector-reports/r.pdf" aria-label="Dosya \xc4\xb0ndir Ocak - Haziran Kau\xc3\xa7uk Raporu">PDF</a>'
    k = {"ad": "İKMİB rapor", "url": "https://ikmib.org.tr/alt-sektor-raporlari/{yil}/kaucuk", "desen": "/uploads/sub-sector-reports/"}
    with mock.patch.object(ortak, "getir", getir):
        h, _ = kaynaklar.oku_sayfa(k, set())
    assert istenen == [f"https://ikmib.org.tr/alt-sektor-raporlari/{y}/kaucuk" for y in (ortak.SIMDI.year, ortak.SIMDI.year - 1)]
    assert h[0]["baslik_ozgun"] == "Ocak - Haziran Kauçuk Raporu"


def test_kaynak_basina_arama_penceresi():
    assert "when%3A7d" in kaynaklar.google_news_url("site:rubbernews.com", "en", 7)
    assert "when%3A2d" in kaynaklar.google_news_url("site:rubbernews.com", "en")


def test_sayfa_izle_coklu_desen_ve_zayif_baslik():
    """AB EUDR sayfası: desen listesindeki her parça geçmeli; dil bağlantıları ve sayfa içi çapalar alınmaz.
    Kauçuk Derneği yayınları: aynı adresin ilk bağlantısı resim (metinsiz), sonraki bağlantıda gerçek başlık var."""
    eudr = """<a href="#main-content">Skip to main content</a><a href="/topics/forests/eudr_bg">bg български</a>
      <a href="/news/commission-updates-eudr-tools_en">Commission updates EUDR tools</a><a href="/news/cop17-targets_en">COP17</a>"""
    h, _ = _sayfa(eudr, {"ad": "AB", "url": "https://environment.ec.europa.eu/topics/forests/eudr_en", "desen": ["/news/", "eudr"]})
    assert [x["baslik_ozgun"] for x in h] == ["Commission updates EUDR tools"]
    dergi = """<div><a href="yayindetay.asp?id=108"><img src="k88.jpg"></a></div>
      <div><a href="yayindetay.asp?id=108">Kauçuk Dergisi Sayı 88</a></div>"""
    h, _ = _sayfa(dergi, {"ad": "KD", "url": "https://www.kaucukdernegi.org.tr/yayinlar.asp", "desen": "yayindetay.asp?id="})
    assert [x["baslik_ozgun"] for x in h] == ["Kauçuk Dergisi Sayı 88"]


def test_sayfa_izle_almanca_weiterlesen():
    """WDK basın bültenleri (30.11.2026 yapısı): bağlantı metni "weiterlesen...", başlık yanındaki h2'de."""
    wdk = """<article><h2>Kautschukindustrie schlägt Alarm</h2><p>Kurztext</p>
      <a href="https://wdk.de/pressemitteilungen/alarm/">weiterlesen...</a></article>
      <article><h2>Geschäftsführungswechsel</h2><a href="https://wdk.de/pressemitteilungen/wechsel/">weiterlesen...</a></article>"""
    h, _ = _sayfa(wdk, {"ad": "WDK", "url": "https://wdk.de/pressemitteilungen/", "desen": "/pressemitteilungen/"})
    assert [x["baslik_ozgun"] for x in h] == ["Kautschukindustrie schlägt Alarm", "Geschäftsführungswechsel"]


def test_pazartesi_arama_penceresi_hafta_sonunu_kapsar():
    from datetime import datetime, timezone
    pazartesi, sali = datetime(2026, 11, 30, 4, tzinfo=timezone.utc), datetime(2026, 12, 1, 4, tzinfo=timezone.utc)
    with mock.patch.object(ortak, "SIMDI", pazartesi):
        assert kaynaklar.arama_penceresi({"dil": "en"}) == 4 and kaynaklar.arama_penceresi({"dil": "tr"}) == 9
    with mock.patch.object(ortak, "SIMDI", sali):
        assert kaynaklar.arama_penceresi({"dil": "en"}) == 2 and kaynaklar.arama_penceresi({"dil": "en", "gun": 7}) == 7
