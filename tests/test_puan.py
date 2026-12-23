"""Haber puanlama (kg/puan.py + puanlama.yaml), sektör/firma etiketi ve rakip kaynakları."""
from datetime import datetime, timezone
from pathlib import Path

from kg import ortak
from kg.puan import (KuralPuanlayici, haric_mi, karar, kurallari_oku, puanlari_uygula, rakip_kaynaklari,
                     sektor_bul, firma_bul, gunluk_atla)

SEKTORLER = {"rayli": {"ad": "Raylı sistemler", "kelimeler": ["hızlı tren", "demiryolu", "railway"]},
             "madencilik": {"ad": "Madencilik", "kelimeler": ["maden", "mining"]}}
RAKIPLER = [{"firma": "Örnek Kauçuk", "grup": "hamur rakibi", "arama_adlari": ["Örnek Kauçuk", "Ornek Rubber"]}]


def _puan(baslik, rakipler=None):
    p = KuralPuanlayici(kurallari_oku(), SEKTORLER, rakipler or [])
    return p.puanla({"baslik": baslik, "ozet": ""})


def test_rehber_ornegi_dogal_kaucuk_12_kritik():
    p = _puan("Doğal kauçuk fiyatı Tayland'daki sel nedeniyle %12 arttı")
    assert (p["etki"], p["olcek"], p["zaman"], p["kesinlik"]) == (3, 3, 3, 3)
    assert p["toplam"] == 12 and p["karar"] == "kritik"


def test_rehber_ornegi_hizli_tren_6_izle():
    p = _puan("Bakanlık 2030'a kadar yeni hızlı tren hatları planlıyor")
    assert (p["etki"], p["olcek"], p["zaman"], p["kesinlik"]) == (2, 2, 1, 1)
    assert p["toplam"] == 6 and p["karar"] == "izle"


def test_firma_gecerse_etki_3_ve_ilgisiz_haber_gec():
    assert _puan("Ornek Rubber opens new plant", RAKIPLER)["etki"] == 3
    p = _puan("Yerel belediye park açtı")
    assert p["etki"] == 1 and p["karar"] == "gec"


def test_unsuz_yumusamasi_ve_gecisli_fiil():
    p = _puan("Tayland'da yağışlar doğal kauçuğu yükseltti")
    assert (p["etki"], p["olcek"], p["zaman"], p["kesinlik"]) == (3, 3, 3, 3)


def test_karar_esikleri():
    e = {"kritik": 9, "izle": 6}
    assert [karar(t, e) for t in (12, 9, 8, 6, 5, 0)] == ["kritik", "kritik", "izle", "izle", "gec", "gec"]
    e = {"kritik": 9, "izle": 6, "kritik_en_az_etki": 2}
    assert karar(9, e, etki=1) == "izle" and karar(9, e, etki=2) == "kritik"


def test_bizi_dogrudan_ilgilendirmeyen_haber_kritik_olmaz():
    # canlı örnekler (02.12.2026): banka büyüme tahmini, borsa hissesi, tüketici kış lastiği haberi
    assert _puan("Garanti BBVA, Türkiye'nin büyüme tahminini düşürdü")["karar"] == "izle"
    p = KuralPuanlayici(kurallari_oku(), {"lastik": {"ad": "Lastik", "kelimeler": ["lastik"]}}, [])
    for b in ("Petrol artışıyla lastik hisseleri de geriledi", "Kar yağışıyla lastikçi esnafında yoğunluk başladı",
              "Kış lastiğinde mesele sadece yasal zorunluluk değil"):
        assert p.puanla({"baslik": b, "ozet": ""})["etki"] == 0, b
    assert p.puanla({"baslik": "Lastik üreticileri fiyat artırdı", "ozet": ""})["etki"] == 2


def test_elle_duzeltme_kilitlenir_ve_otomatik_hesap_ezmez(tmp_path, monkeypatch):
    monkeypatch.setattr(ortak, "KOK", tmp_path)
    (tmp_path / "puanlama.yaml").write_text((Path(__file__).resolve().parent.parent / "puanlama.yaml").read_text(encoding="utf-8"),
                                            encoding="utf-8")
    (tmp_path / "puan_duzeltme.csv").write_text("url,etki,olcek,zaman,kesinlik\nhttps://a.example/x,1,1,1,1\n", encoding="utf-8")
    haberler = [{"url": "https://a.example/x", "baslik": "Doğal kauçuk fiyatı Tayland'da %12 arttı", "ozet": ""},
                {"url": "https://b.example/y", "baslik": "Doğal kauçuk fiyatı Tayland'da %12 arttı", "ozet": ""}]
    ayar = {"sektorler": SEKTORLER, "rakipler": [], "kaynaklar": []}
    puanlari_uygula(haberler, ayar)
    assert haberler[0]["puan"] == {"etki": 1, "olcek": 1, "zaman": 1, "kesinlik": 1, "toplam": 4, "karar": "gec", "kilitli": True}
    assert haberler[1]["puan"]["toplam"] == 12 and haberler[1]["puan"]["kilitli"] is False
    puanlari_uygula(haberler, ayar)       # ikinci çalışma da kilitli puanı korur
    assert haberler[0]["puan"]["toplam"] == 4


def test_sektor_kaynak_varsayilani_once_sonra_kelime():
    assert sektor_bul({"baslik": "Yeni saha açıldı", "kaynak_listesi": "K"}, SEKTORLER, {"K": "rayli"}) == "rayli"
    assert sektor_bul({"baslik": "Demiryolu için maden", "kaynak_listesi": "K"}, SEKTORLER, {"K": "rayli"}) == "rayli"
    # haber başka sektörün kelimesini içeriyor, kaynağın sektörünü hiç anmıyor: kelime kazanır
    # (canlı örnek: "ağır ticari" aramasından gelen "Otomobil satışları geriledi" otomotive yazılmalı)
    assert sektor_bul({"baslik": "Yeni maden sahası", "kaynak_listesi": "K"}, SEKTORLER, {"K": "rayli"}) == "madencilik"
    assert sektor_bul({"baslik": "Mining output rises", "kaynak_listesi": "X"}, SEKTORLER, {}) == "madencilik"
    assert sektor_bul({"baslik": "Belediye parkı", "kaynak_listesi": "X"}, SEKTORLER, {}) == ""
    assert sektor_bul({"baslik": "x", "sektor_elle": "Madencilik"}, SEKTORLER, {}) == "madencilik"   # manuel.csv adıyla


def test_firma_bul_arama_adlariyla():
    assert firma_bul({"baslik": "Örnek Kauçuk'tan yeni yatırım", "ozet": ""}, RAKIPLER) == "Örnek Kauçuk"
    assert firma_bul({"baslik": "Başka bir haber", "ozet": ""}, RAKIPLER) == ""


def test_haric_kelime():
    assert haric_mi("Kauçuk ağacı dikimi festivali", ["festival"]) is True
    assert haric_mi("Kauçuk fiyatları arttı", ["festival"]) is False
    assert haric_mi("Herhangi", []) is False


def test_rakip_kaynaklari_uretilir():
    r = [{"firma": "Örnek Kauçuk", "grup": "hamur rakibi", "arama_adlari": ["Örnek Kauçuk", "Ornek Rubber"],
          "rss_url": "https://ornek.example/feed", "basin_sayfasi_url": "https://ornek.example/haberler"}]
    k = rakip_kaynaklari(r)
    g = [x for x in k if x["tur"] == "google_news"][0]
    assert '"Örnek Kauçuk" OR "Ornek Rubber"' in g["sorgu"] and "kapasite" in g["sorgu"] and "acquisition" in g["sorgu"]
    assert g["firma"] == "Örnek Kauçuk" and g["kaynak_turu"] == "haber"
    assert {x["tur"] for x in k} == {"google_news", "rss", "sayfa_izle"}
    s = [x for x in k if x["tur"] == "sayfa_izle"][0]
    assert s["siklik"] == "gunluk" and s["robots"] is True
    assert rakip_kaynaklari([{"firma": ""}]) == []      # eksik kayıt atlanır


def test_gunluk_kaynak_gunde_bir_kez():
    simdi = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)      # 12:00 TR
    k = {"siklik": "gunluk"}
    assert gunluk_atla(k, {"son_basarili": "2026-12-01T04:05:00+00:00"}, simdi) is True    # bugün 07:05 TR çalıştı
    assert gunluk_atla(k, {"son_basarili": "2026-11-30T14:00:00+00:00"}, simdi) is False
    assert gunluk_atla({}, {"son_basarili": "2026-12-01T04:05:00+00:00"}, simdi) is False


def test_musteri_sektorunde_fabrika_yatirim_kapanma_isten_cikarma_etki_3():
    # canlı örnekler (02.12.2026): Ford Köln kapanışı İzle 7, ABD'de yan sanayi işten çıkarması Geç 5 çıkıyordu
    sek = {"otomotiv": {"ad": "Otomotiv", "kelimeler": ["otomotiv", "otomobil", "automaker", "auto supplier"]}}
    p = KuralPuanlayici(kurallari_oku(), sek, [])
    for b in ("Ford, Köln'de otomobil üretimine son veriyor: 2 bin 300 işçi işini kaybedecek",
              "Hundreds of layoffs planned as auto suppliers close Michigan sites",
              "Otomotiv yan sanayisi Bursa'ya yeni fabrika kuruyor",
              "Automaker to close plant in Germany"):
        assert p.puanla({"baslik": b, "ozet": ""})["etki"] == 3, b
    assert p.puanla({"baslik": "Otomobil satışları kasımda geriledi", "ozet": ""})["etki"] == 2
    assert p.puanla({"baslik": "Belediye yeni fabrika açtı", "ozet": ""})["etki"] == 1   # müşteri sektörü değil
    k = p.puanla({"baslik": "Ford, Köln'de otomobil üretimine son veriyor: 2 bin 300 işçi işini kaybedecek", "ozet": ""})
    assert k["karar"] == "kritik"


def test_kaucuk_fuari_haberi_izle_ilgisiz_fuar_gec():
    p = KuralPuanlayici(kurallari_oku(), {}, [])
    k = p.puanla({"baslik": "Plast Eurasia Fuarı 35'inci kez kapılarını açtı", "ozet": ""})
    assert k["etki"] == 3 and k["karar"] == "izle"
    assert p.puanla({"baslik": "India Rubber Expo 2026 concludes", "ozet": ""})["etki"] == 3
    assert p.puanla({"baslik": "Kitap fuarı başladı", "ozet": ""})["etki"] == 1


def test_akaryakit_otv_karari_kritik_gunluk_fiyat_listesi_alinmaz():
    from kg.ayar import ayar_oku
    p = KuralPuanlayici(kurallari_oku(), {}, [])
    assert p.puanla({"baslik": "Resmi Gazete'de yayımlandı: Akaryakıtta ÖTV artırıldı!", "ozet": ""})["karar"] == "kritik"
    assert p.puanla({"baslik": "Benzin ve motorine ÖTV artışı", "ozet": ""})["karar"] == "izle"
    k = next(x for x in ayar_oku()["kaynaklar"] if x["ad"] == "Google Haberler: akaryakıt, enerji ve vergi")
    assert haric_mi("Akaryakıt fiyatları 17 Aralık: Benzine zam var mı?", k["haric"])
    assert not haric_mi("Bazı akaryakıt ürünlerinin ÖTV tutarı yeniden belirlendi", k["haric"])


def test_asgari_ucret_karari_tam_puan_gorusme_haberi_degil():
    from kg.ayar import ayar_oku
    p = KuralPuanlayici(kurallari_oku(), {}, [])
    for b in ("Asgari ücret 2027 yılı için net 36 bin 521 lira olarak belirlendi", "Asgari ücret 36 bin 521 TL oldu",
              "2027 yılı asgari ücretinin işverene maliyeti belli oldu", "Asgari ücret zammı açıklandı"):
        s = p.puanla({"baslik": b, "ozet": ""})
        assert s["toplam"] == 12 and s["karar"] == "kritik", b
    for b in ("Asgari ücret toplantı tarihi belli oldu", "Asgari ücrette zam maratonu başlıyor: İşte masadaki zam senaryoları"):
        assert p.puanla({"baslik": b, "ozet": ""})["karar"] == "izle", b
    k = next(x for x in ayar_oku()["kaynaklar"] if x["ad"] == "Google Haberler: asgari ücret")
    assert haric_mi("2027 kıdem tazminatı ne kadar? Asgari ücret ile belli oldu!", k["haric"])
    assert not haric_mi("Yeni asgari ücretin işverene maliyeti belli oldu", k["haric"])
