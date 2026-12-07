"""Uçtan uca (demo) testler: veri sözleşmesi ve akış kuralları."""
from yardimci import demo_calistir, oku


def test_veri_sozlesmesi_site_alanlari():
    """Sitenin (assets/site.js) okuduğu alanlar demo çıktısında var mı? (CLAUDE.md > Veri sözleşmesi)"""
    veri = demo_calistir()
    h = oku(veri, "haberler.json")
    assert {"guncelleme", "haberler"} <= h.keys() and h["haberler"]
    alanlar = {"id", "baslik", "baslik_ozgun", "ozet", "etki_notu", "url", "kaynakAdi", "kaynakTuru", "kategori",
               "yon", "etki", "tarih", "eklendi", "ai", "manuel", "izleme", "benzerler", "sektor", "firma", "puan"}
    for x in h["haberler"]:
        assert alanlar <= x.keys(), alanlar - x.keys()
        assert {"etki", "olcek", "zaman", "kesinlik", "toplam", "karar", "kilitli"} <= x["puan"].keys()
        assert x["puan"]["karar"] in ("kritik", "izle", "gec") and 0 <= x["puan"]["toplam"] <= 12
    k = oku(veri, "kurlar.json")
    assert set(k["aylik_ortalamalar"]) == {"USD", "EUR", "EURUSD"} and len(k["aylik_ortalamalar"]["USD"][0]) == 3
    assert {"kod", "ad", "deger", "degisim_yuzde", "seri", "ay", "ay_ort", "ay_bulten"} <= k["kurlar"][0].keys()
    e = oku(veri, "emtia.json")
    assert {"seri", "ad", "birim", "siklik", "tarih", "deger", "seri_verisi", "donusum"} <= e["kalemler"][0].keys()
    en = oku(veri, "enflasyon.json")
    assert [x["kod"] for x in en["kalemler"]] == ["TUFE", "UFE"]
    assert {"kod", "ad", "aciklama", "ay", "yillik", "aylik", "onceki_yillik", "onceki_aylik", "seri", "hata"} <= en["kalemler"][0].keys()
    d = oku(veri, "kaynak_durumu.json")
    assert {"ad", "son_basarili", "uyari"} <= d["kaynaklar"][0].keys() and "durum" in d["yz"]
    sa = oku(veri, "site_ayar.json")
    assert sa["ana_gostergeler"][:3] == ["USD/TRY", "EUR/TRY", "EUR/USD"] and {"kod", "ad", "birim"} <= sa["ozel_fiyatlar"][0].keys()
    assert all("seri" not in t for t in sa["ozel_fiyatlar"])
    assert len(sa["sektorler"]) == 10 and sa["sektorler"]["madencilik"] == "Madencilik" and isinstance(sa["rakipler"], list)   # lisanslı değerler açık dosyaya girmez
    from kg import ortak
    assert sa["ozel_var"] is (ortak.KOK / "ozel" / "fiyatlar.json").exists()   # site dosyayı yalnızca varsa ister
    # aynı sayfa farklı id'li iki haber ayrı kalmalı
    assert sum("portal.example" in x["url"] for x in h["haberler"]) == 2


def test_turkce_google_5_gunluk_haber_alinir_ingilizce_rss_alinmaz():
    veri = demo_calistir()
    urller = {x["url"] for x in oku(veri, "haberler.json")["haberler"]}
    assert "https://ornek-ekonomi.example/ithalat" in urller
    assert "https://tyres.example/2026/price-rise" in urller
    assert "https://tyres.example/2026/old" not in urller and "https://wire.example/old" not in urller


def test_kurlar_yalnizca_usd_eur_ve_parite():
    veri = demo_calistir()
    assert [k["kod"] for k in oku(veri, "kurlar.json")["kurlar"]] == ["USD/TRY", "EUR/TRY", "EUR/USD"]


def test_lisansli_adlar_kullanicinin_yazimiyla():
    sa = oku(demo_calistir(), "site_ayar.json")
    assert [t["ad"] for t in sa["ozel_fiyatlar"]] == ["SICOM", "ICIS BDE", "ICIS STY", "PLATTS"]
