import json
from unittest import mock
import time

import yaml
from yardimci import KOK, Yanit, calistir_yz, gemini_girdisi, gemini_govde, oku

from kg.yz import anahtar_kategori, dizi_bul


def test_kota_dolunca_hizla_birakir():
    cagri = []
    def post(url, **k):
        cagri.append(url); return Yanit(429)
    bas = time.monotonic()
    veri = calistir_yz(post, {"GEMINI_API_KEY": "x", "DEEPL_API_KEY": "", "GEMINI_MODEL": ""})
    d = oku(veri, "kaynak_durumu.json")
    assert "kota" in d["yz"]["durum"], d["yz"]
    # varsayılan 2 model: her biri için 429 sonrası en fazla 2 deneme, sonra YZ o çalışmada kapanır
    assert len(cagri) == 4, f"429 sonrası model başına en fazla 2 deneme olmalı, {len(cagri)} oldu"
    assert time.monotonic() - bas < 10
    h = oku(veri, "haberler.json")["haberler"]
    assert h and all(not x["ai"] for x in h), "yedek yöntemle yine de haber listelenmeli"


def test_gemini_bozuk_tipler_cokertmez():
    def post(url, **k):
        girdi = gemini_girdisi(k)
        if girdi:
            return Yanit(200, gemini_govde([{"id": g["id"], "ilgili": "true", "baslik_tr": 123, "ozet_tr": None,
                                             "kategori": "sentetik", "yon": "maliyet_artis", "etki": "yuksek", "etki_notu": 5}
                                            for g in girdi] + [{"id": "sahte", "ilgili": False}]))
        return Yanit(200, gemini_govde([{"metin": "Özet maddesi", "haber_idleri": ["yok"]}]))
    veri = calistir_yz(post, {"GEMINI_API_KEY": "x"})
    h = [x for x in oku(veri, "haberler.json")["haberler"] if x["kaynak_listesi"] != "Tyrepress"]  # yapay_zeka: false
    assert h and all(x["ai"] and x["baslik"] == "123" and x["yon"] == "maliyet_artis" for x in h), h[:1]


def test_ilgisiz_string_false_atilir():
    def post(url, **k):
        girdi = gemini_girdisi(k)
        if girdi:
            return Yanit(200, gemini_govde([{"id": g["id"], "ilgili": "false"} for g in girdi]))
        return Yanit(200, gemini_govde([]))
    veri = calistir_yz(post, {"GEMINI_API_KEY": "x"})
    # yalnızca Gemini'ye hiç gönderilmeyen Tyrepress haberi (yapay_zeka: false, anahtar kelimeyle) kalır
    assert {x["kaynak_listesi"] for x in oku(veri, "haberler.json")["haberler"]} <= {"Tyrepress"}


def test_yz_bozuksa_durum_sorunlu():
    """500 hatası ya da JSON olmayan yanıtta durum 'hazır' kalmamalı (sessiz bozulma)."""
    for yanit in (Yanit(500), Yanit(200, {"candidates": [{"content": {"parts": [{"text": "bozuk"}]}}]})):
        veri = calistir_yz(lambda url, _y=yanit, **k: _y, {"GEMINI_API_KEY": "x"})
        yz = oku(veri, "kaynak_durumu.json")["yz"]
        assert not yz["durum"].startswith(("hazır", "çalışıyor")), yz
        assert yz["ardisik_sorun"] == 1


def test_kota_sonrasi_durum_bicim_hatasi_degil():
    """İlk çağrı başarılı, sonra kota dolarsa durum kota olmalı (kalıcı hata sanılıp alarm verilmemeli)."""
    sayac = {"n": 0}
    def post(url, **k):
        sayac["n"] += 1
        if sayac["n"] == 1:
            return Yanit(200, gemini_govde([{"id": g["id"], "ilgili": True, "baslik_tr": "x"} for g in gemini_girdisi(k)]))
        return Yanit(429)
    veri = calistir_yz(post, {"GEMINI_API_KEY": "x", "GEMINI_MODEL": "a,b"})
    yz = oku(veri, "kaynak_durumu.json")["yz"]
    assert yz["durum"].startswith("ücretsiz kota") or yz["durum"].startswith("çalışıyor"), yz


def test_gemini_nesne_icinde_dizi():
    assert dizi_bul({"haberler": [{"id": "a"}]}) == [{"id": "a"}] and dizi_bul([1]) == [1] and dizi_bul("x") == []


def test_yeni_sektor_kelimeleri_konu_atar():
    """kaynaklar.yaml'daki gerçek anahtar kelimelerle: kısaltmalar (OSD, OİB) ve yeni terimler doğru konuya düşmeli."""
    a = yaml.safe_load((KOK / "kaynaklar.yaml").read_text(encoding="utf-8"))
    kat = lambda b: anahtar_kategori(b, a["anahtar_kelimeler"], a["genel_kelimeler"])  # noqa: E731
    assert kat("OİB verilerine göre ihracat arttı") == "musteri"
    assert kat("OSD'den hibrit kota uyarısı") == "musteri"
    assert kat("Japanese rubber futures post weekly gain") == "dogal"
    assert kat("Car sales in Europe rose in October") == "musteri"
    assert kat("Futbolda transfer dönemi") is None


def test_gemini_cokunce_ilgisiz_sayilan_haber_gorulmedi_kalir():
    """Gemini 503 verirse anahtar kelimeye takılan haber "görüldü" sayılmaz; sonraki çalışmada YZ'ye gider.
    YZ gerçekten "ilgisiz" derse görüldü sayılır (her çalışmada tekrar gönderilip kota harcanmasın)."""
    from kg.ortak import kimlik
    spor = kimlik("https://spor.example/x", "")
    veri = calistir_yz(lambda url, **k: Yanit(503), {"GEMINI_API_KEY": "x", "GEMINI_MODEL": "a"})
    assert spor not in oku(veri, "gorulen.json")["idler"]
    def post(url, **k):
        return Yanit(200, gemini_govde([{"id": g["id"], "ilgili": False} for g in gemini_girdisi(k)]))
    veri = calistir_yz(post, {"GEMINI_API_KEY": "x"})
    assert spor in oku(veri, "gorulen.json")["idler"]


def test_503_veren_modelden_siradakine_gecer():
    cagrilan = []
    def post(url, **k):
        cagrilan.append(url.split("/models/")[1].split(":")[0])
        if "/models/a:" in url:
            return Yanit(503)
        return Yanit(200, gemini_govde([{"id": g["id"], "ilgili": True, "baslik_tr": "Türkçe"} for g in gemini_girdisi(k)]))
    veri = calistir_yz(post, {"GEMINI_API_KEY": "x", "GEMINI_MODEL": "a,b"})
    h = [x for x in oku(veri, "haberler.json")["haberler"] if x["kaynak_listesi"] != "Tyrepress"]
    assert "b" in cagrilan and h and all(x["ai"] for x in h), cagrilan


def test_hata_ayrintisi_kota_adini_okur():
    from kg.yz import hata_ayrintisi
    govde = {"error": {"code": 429, "message": "You exceeded your current quota.", "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
         "violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}}
    a = hata_ayrintisi(Yanit(429, govde))
    assert "PerDay" in a and "exceeded" in a
    assert hata_ayrintisi(Yanit(503, None)) == "" and hata_ayrintisi(Yanit(503, {"error": "metin"})) == ""


def test_ozette_kaynakta_olmayan_rakam_gosterilmez():
    from kg.yz import rakamlar_kaynakta_var
    k = [{"baslik": "Doğal kauçuk fiyatı %4,5 arttı", "ham_baslik": "Natural rubber up 4.5% to $1,820 a tonne"}]
    assert rakamlar_kaynakta_var("Doğal kauçuk ton başına 1.820 dolara, %4.5 yükseldi.", k)
    assert rakamlar_kaynakta_var("Üç büyük üretici fiyat artırdı.", k)          # sayı yok / tek hane denetlenmez
    assert not rakamlar_kaynakta_var("Doğal kauçuk %7,2 yükseldi.", k)           # uydurma oran
    assert not rakamlar_kaynakta_var("Fiyat ton başına 2.000 dolar oldu.", k)    # uydurma tutar


def test_gunun_ozeti_uydurma_maddeyi_atar():
    def post(url, **k):
        girdi = gemini_girdisi(k)
        if girdi:
            return Yanit(200, gemini_govde([{"id": g["id"], "ilgili": True, "baslik_tr": g["baslik"], "etki": "orta"}
                                            for g in girdi]))
        metin = k["json"]["contents"][0]["parts"][0]["text"]
        idler = [x["id"] for x in json.loads(metin.rsplit("\n\n", 1)[1])]
        return Yanit(200, gemini_govde([{"metin": "Kauçuk fiyatları %37 yükseldi.", "haber_idleri": idler[:1]},
                                        {"metin": "Lastik üreticileri zam yaptı.", "haber_idleri": idler[:1]},
                                        {"metin": "Sektörde yeni gelişmeler var.", "haber_idleri": []}]))
    veri = calistir_yz(post, {"GEMINI_API_KEY": "x", "GEMINI_MODEL": "a"})
    metinler = [m["metin"] for m in oku(veri, "ozet.json")["maddeler"]]
    assert metinler == ["Lastik üreticileri zam yaptı.", "Sektörde yeni gelişmeler var."], metinler


def test_yapay_zeka_false_kaynak_gemini_ye_gitmez_ilgi_filtresi_eler():
    from datetime import timedelta

    from kg import ortak
    from kg.yz import YZ, zenginlestir
    ayar = {"kaynaklar": [{"ad": "Tyrepress", "yapay_zeka": False}, {"ad": "İKMİB duyuruları", "ilgi_filtresi": True},
                          {"ad": "Kauçuk Derneği"}],
            "anahtar_kelimeler": {"musteri": ["lastik", "tyre"]}, "genel_kelimeler": ["kauçuk"]}
    def h(hid, kaynak, baslik, tur="rss"):
        return {"id": hid, "kaynak_listesi": kaynak, "kaynak_tur": tur, "ham_baslik": baslik, "ham_metin": "", "dil": "tr",
                "tarih": ortak.SIMDI - timedelta(hours=1)}
    haberler = [h("t", "Tyrepress", "New tyre plant"), h("i1", "İKMİB duyuruları", "PET soruşturması", "sayfa_izle"),
                h("i2", "İKMİB duyuruları", "Kauçuk ihracatı arttı", "sayfa_izle"), h("k", "Kauçuk Derneği", "Elastomer eğitimi", "sayfa_izle")]
    gonderilen = []
    yz = YZ()
    yz.kapali = False
    with mock.patch("kg.yz.yz_etiketle", lambda hs, y: gonderilen.extend(x["id"] for x in hs) or {}):
        sonuc = {x["id"] for x in zenginlestir(haberler, ayar, yz)}
    assert "t" not in gonderilen and {"i1", "i2", "k"} <= set(gonderilen)
    assert sonuc == {"t", "i2", "k"}  # İKMİB'in ilgisiz duyurusu elendi; filtresiz sayfa izleme (Kauçuk Derneği) kaldı


def test_gunluk_kota_dolan_model_beklemeden_ve_kalici_atlanir():
    from kg.yz import YZ
    govde_kota = {"error": {"message": "quota", "details": [{"violations": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}}
    cagrilan, uykular = [], []
    def post(url, **k):
        model = url.split("/models/")[1].split(":")[0]
        cagrilan.append(model)
        return Yanit(429, govde_kota) if model == "a" else Yanit(200, gemini_govde([{"id": "x"}]))
    with mock.patch("requests.post", post), mock.patch("time.sleep", uykular.append), \
         mock.patch.dict("os.environ", {"GEMINI_API_KEY": "k", "GEMINI_MODEL": "a,b"}):
        yz = YZ()
        yz.cagir("1")
        yz.cagir("2")
    assert cagrilan == ["a", "b", "b"], cagrilan   # ikinci çağrıda kotası dolan model hiç denenmez
    assert 30 not in uykular                        # günlük kotada 30 sn beklenmez
