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
