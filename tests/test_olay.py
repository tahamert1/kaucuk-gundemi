from datetime import timedelta

from yardimci import demo_calistir, oku

from kg import ortak
from kg.olay import eslesme_coz, olay_birlestir
from kg.ortak import kucuk


def _olay(hid, baslik, saat=1, **ek):
    return {"id": hid, "baslik": baslik, "url": f"https://x.example/{hid}", "kaynakAdi": "K" + hid,
            "dil": "tr", "tarih": ortak.SIMDI - timedelta(hours=saat), **ek}


def test_ayni_olay_birlesir_zit_olay_ayri_kalir():
    """30.11.2026 canlı verisinden başlıklar: aynı açılış farklı başlıklarla; zıt yönlü fiyat haberleri ayrı kalmalı."""
    h = [_olay("a", "Tatneft'ten Türkiye'ye 330 milyon dolarlık petrokimya tesisi"),
         _olay("b", "GEBKİM OSB’de 330 Milyon Dolarlık Petrokimya Tesisi Açıldı", ai=True, etki="orta"),
         _olay("c", "Rusya'dan Türkiye'ye 330 milyon dolarlık petrokimya yatırımı"),
         _olay("d", "Natural rubber prices rise on supply fears", dil="en"),
         _olay("e", "Natural rubber prices fall on weak demand", dil="en"),
         _olay("f", "Car sales in Europe in October: who's up and who's down", dil="en"),
         _olay("g", "The Skoda Elroq leads electric car sales in Europe in October", dil="en")]
    e = olay_birlestir(h)
    assert e == {"a": "b", "c": "b"}, e  # YZ etiketli olan ana kart
    assert [x["url"] for x in h[1]["benzerler"]] == ["https://x.example/a", "https://x.example/c"]


def test_olay_birlestirme_sinirlari():
    # 3 günden uzak aralık ve elle eklenen haber birleşmez
    h = [_olay("a", "OSD'den AB'nin hibrit otomobil kotasına tepki"),
         _olay("b", "OSD'den AB'nin hibrit tedbirine tepki", saat=24 * 5),
         _olay("c", "OSD'den AB'nin hibrit otomobil kotasına tepki geldi", manuel=True)]
    assert olay_birlestir(h) == {}
    # sitede yayımlanmış haber, daha "iyi" görünen yeni adayın altına girmez (yeni aday sonra atılabilir)
    eski = _olay("eski", "Kocaeli'de 17 milyar liralık petrokimya tesisi üretime başladı", saat=10,
                 eklendi="2026-01-01T00:00:00Z", dil="en")
    yeni = _olay("yeni", "Dilovası'nda 17 milyar liralık petrokimya tesisi üretime başladı", ham_metin="uzun metin")
    assert olay_birlestir([yeni, eski]) == {"yeni": "eski"}
    assert eslesme_coz({"a": "b", "b": "c"}, "a") == "c" and eslesme_coz({"a": "b", "b": "a"}, "a") in ("a", "b")


def test_birlesen_haber_tek_kart_ve_kaynak_sayaci():
    veri = demo_calistir()
    h = oku(veri, "haberler.json")["haberler"]
    tayland = [x for x in h if "tayland" in kucuk(x["baslik"])]
    assert len(tayland) == 1, [x["baslik"] for x in tayland]
    urller = {tayland[0]["url"]} | {b["url"] for b in tayland[0]["benzerler"]}
    assert urller == {"https://www.dunya.com/ornek-tayland", "https://ornek-ekonomi.example/dogal-kaucuk-1"}, urller
    d = {k["ad"]: k for k in oku(veri, "kaynak_durumu.json")["kaynaklar"]}
    assert d["Dünya Gazetesi"]["haber_7g"] == 2 and not d["Dünya Gazetesi"]["uyari"]


def test_akaryakit_otv_karari_tek_kartta_yuksek_puanli_ana_kart():
    """17.12.2026: aynı ÖTV kararı çok farklı başlıklarla 10 kart olmuştu; otomobil ÖTV'si ayrı kalmalı."""
    h = [_olay("a", "Akaryakıtta yeni vergi artışı ve yeni zam kapıda: Motorinde ÖTV artışı", puan={"toplam": 6}),
         _olay("b", "Resmi Gazete'de yayımlandı: Benzin ve motorinin ÖTV tutarları yeniden belirlendi", puan={"toplam": 10}),
         _olay("c", "Akaryakıtta ÖTV tarihi zirveye çıktı!", puan={"toplam": 6}),
         _olay("d", "Otomobilde ÖTV matrahları güncellendi", puan={"toplam": 8})]
    assert olay_birlestir(h) == {"a": "b", "c": "b"}


def test_asgari_ucret_karari_haftalar_sonra_da_ayni_kart():
    """Yeni yazı yeni kart olursa müdüre her seferinde yeniden anlık mail gider."""
    h = [_olay("a", "Asgari ücret 2027 yılı için net 36 bin 521 lira olarak belirlendi", saat=20 * 24, eklendi="x", puan={"toplam": 12}),
         _olay("b", "Patronun hesabı değişti: asgari ücretin işverene maliyeti belli oldu"),
         _olay("c", "Asgari ücret görüşmelerinde ikinci toplantı yarın")]
    assert olay_birlestir(h) == {"b": "a"}


def test_asgari_ucret_karari_arsivdeki_tahmin_haberinin_altina_girmez():
    """23.12.2026 canlı denemesi: karar haberi, yayımlanmış banka tahmininin "benzerler"ine düşüyordu."""
    h = [_olay("a", "Deutsche Bank’tan 2027 Türkiye öngörüsü: Dolar, faiz ve asgari ücret beklentisini açıkladı", eklendi="x", puan={"toplam": 8}),
         _olay("b", "2027 yılında asgari ücret 36.521 TL olarak belirlendi"),
         _olay("c", "Bakan Işıkhan yeni asgari ücreti açıkladı", saat=2)]
    assert olay_birlestir(h) == {"b": "c"}


def test_asgari_ucret_kelimeleri_puan_kuraliyla_ayni():
    from kg.olay import KONULAR
    from kg.puan import kurallari_oku
    assert KONULAR["asgari_ucret"][1] == kurallari_oku()["etki"]["kurallar"][0]["ve"]
