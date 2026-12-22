"""Posta modülü: akşam özeti zamanı ve içeriği, anlık uyarı eşikleri, tekrar göndermeme, ayar yoksa göndermeme."""
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from kg import ortak, posta

AKSAM = datetime(2026, 12, 14, 14, 30, tzinfo=timezone.utc)    # pazartesi 17:30 TR
SABAH = datetime(2026, 12, 15, 4, 30, tzinfo=timezone.utc)     # salı 07:30 TR
CUMARTESI = datetime(2026, 12, 19, 14, 30, tzinfo=timezone.utc)
AYAR = {"posta": {"site_url": "https://ornek.test/", "ozet_esik": {"kur": 1, "brent": 1, "diger": 1},
                  "anlik_esik": {"kur": 3, "brent": 5}, "anlik_haber_puan": 12, "ozet_haber_sayisi": 2}}
HESAP_ENV = {"KG_POSTA_KULLANICI": "gonderen@ornek.test", "KG_POSTA_SIFRE": "abcd efgh", "KG_POSTA_ALICI": "mudur@ornek.test"}


def _haber(i, toplam, karar, eklendi):
    return {"id": f"h{i}", "baslik": f"Haber {i}", "url": f"https://ornek.test/{i}", "kaynakAdi": "Kaynak",
            "etki_notu": "Maliyet etkisi", "ai": True, "tarih": eklendi, "eklendi": eklendi,
            "puan": {"toplam": toplam, "karar": karar}}


def _veri(usd_son=51.0, brent_son=92.0):
    return {
        "kurlar": {"kurlar": [{"kod": "USD/TRY", "seri": [["2026-12-11", 50.0], ["2026-12-14", usd_son]]},
                              {"kod": "EUR/TRY", "seri": [["2026-12-11", 55.0], ["2026-12-14", 55.1]]}]},
        "emtia": {"kalemler": [{"seri": "DCOILBRENTEU", "ad": "Brent petrol", "birim": "$/varil",
                                "seri_verisi": [["2026-12-11", 90.0], ["2026-12-12", brent_son]]},
                               {"seri": "TSR20", "ad": "TSR20", "birim": "$/kg",
                                "seri_verisi": [["2026-10-01", 2.0], ["2026-11-01", 2.1]]}]},
        "enflasyon": {"kalemler": [{"kod": "TUFE", "ad": "TÜFE", "ay": "2026-11", "yillik": 30.08, "aylik": 1.11,
                                    "onceki_yillik": 29.77}]},
        "ozet": {"maddeler": [{"metin": "Doğal kauçuk yükseldi.", "haber_idleri": []}]},
        "haberler": {"haberler": [_haber(1, 10, "kritik", "2026-12-14T09:00:00Z"),
                                  _haber(2, 9, "kritik", "2026-12-14T05:00:00Z"),
                                  _haber(3, 11, "kritik", "2026-12-14T12:00:00Z"),
                                  _haber(4, 12, "kritik", "2026-12-12T09:00:00Z"),   # 24 saatten eski
                                  _haber(5, 7, "izle", "2026-12-14T09:00:00Z")]},
    }


OZEL = {"guncelleme": "2026-12-14T10:00:00Z",
        "seriler": [{"kod": "SICOM", "ad": "SICOM TSR20", "birim": "¢/kg", "siklik": "aylık",
                     "seri": [["2026-10-01", 170.0], ["2026-11-01", 175.0]], "degisen": ["2026-11-01"]},   # +%2,9
                    {"kod": "PLATTS", "ad": "Platts", "birim": "$/t", "siklik": "aylık",
                     "seri": [["2026-09-01", 90.0], ["2026-10-01", 100.0]], "degisen": []}]}            # bu güncellemede yok


def _kur(veri_klasoru: Path, veri: dict):
    for ad, icerik in veri.items():
        (veri_klasoru / f"{ad}.json").write_text(json.dumps(icerik), encoding="utf-8")


def test_aksam_ozeti_icerigi():
    p = posta.ayarlar(AYAR)
    with mock.patch.object(ortak, "SIMDI", AKSAM):
        konu, metin, govde, anahtarlar = posta.ozet_hazirla(p, _veri(), OZEL, {})
    assert "14 Aralık 2026 akşam özeti" in konu and "3 kritik haber" in konu
    assert metin.index("Haber 3") < metin.index("Haber 1")               # puana göre sıralı
    assert "Haber 2" not in metin and "Sitede 1 kritik haber daha" in govde   # en fazla 2
    assert "Haber 4" not in metin and "Haber 5" not in metin             # eski ve Kritik olmayan girmez
    assert "USD/TRY: 51,0000" in metin and "%+2,00" in metin and "EUR/TRY" in metin
    assert "Brent petrol: 92,00" in metin
    assert "LİSANSLI FİYATLAR: YENİ DEĞERLER" in metin and "Lisanslı fiyatlar: yeni değerler" in govde
    assert "SICOM TSR20 Kasım 2026: 175,00 ¢/kg (%+2,94)" in metin      # eşik yok, yalnızca yeni/değişen değerler
    assert "Platts" not in metin and "Büyük fiyat hareketi" not in govde
    assert "TSR20: 2,10" in metin                                       # yeni aylık veri, %5
    assert "TÜFE Kasım 2026: yıllık %30,08" in metin and "(YZ)" in govde
    assert "ozet:ozel:2026-12-14T10:00:00Z" in anahtarlar and "ozet:ENF:TUFE:2026-11" in anahtarlar
    # ikinci gün aynı aylık veri ve enflasyon tekrar listelenmez
    with mock.patch.object(ortak, "SIMDI", AKSAM):
        _, metin2, _, _ = posta.ozet_hazirla(p, _veri(), OZEL, {"gonderilen": {a: "x" for a in anahtarlar}})
    assert "SICOM" not in metin2 and "TÜFE" not in metin2 and "USD/TRY" in metin2


def test_aksam_zamani():
    p = posta.ayarlar(AYAR)
    with mock.patch.object(ortak, "SIMDI", AKSAM):
        assert posta.aksam_zamani(p, {})
        assert not posta.aksam_zamani(p, {"son_ozet": "2026-12-14"})
    with mock.patch.object(ortak, "SIMDI", SABAH):
        assert not posta.aksam_zamani(p, {})
    with mock.patch.object(ortak, "SIMDI", CUMARTESI):
        assert not posta.aksam_zamani(p, {})


def test_anlik_esikler():
    p = posta.ayarlar(AYAR)
    v = _veri(usd_son=51.6, brent_son=94.0)                             # USD +%3,2, Brent +%4,4
    with mock.patch.object(ortak, "SIMDI", datetime(2026, 12, 14, 13, tzinfo=timezone.utc)):
        fiyat, haber, anahtar = posta.anlik_maddeler(p, v["kurlar"], v["emtia"], v["haberler"], {})
        assert len(fiyat) == 1 and "USD/TRY" in fiyat[0] and "%+3,20" in fiyat[0]
        assert haber == []                                              # 12 puanlı haber 24 saatten eski
        v["haberler"]["haberler"].append(_haber(9, 12, "kritik", "2026-12-14T08:00:00Z"))
        _, haber, anahtar = posta.anlik_maddeler(p, v["kurlar"], v["emtia"], v["haberler"], {})
        assert [h["id"] for h in haber] == ["h9"]
        assert posta.anlik_maddeler(p, v["kurlar"], v["emtia"], v["haberler"], {"gonderilen": {a: "x" for a in anahtar}}) \
            == ([], [], set())


def test_calistir_gonderir_tekrar_gondermez_ayar_yoksa_saymaz():
    veri = Path(tempfile.mkdtemp())
    _kur(veri, _veri(usd_son=51.6))
    giden = []
    with mock.patch.object(ortak, "VERI", veri), mock.patch("kg.ayar.ayar_oku", lambda: AYAR), \
         mock.patch("kg.ozel.parola_bul", lambda sor=False: ""):
        with mock.patch.object(ortak, "SIMDI", AKSAM), mock.patch.dict("os.environ", {}, clear=True):
            assert posta.calistir(lambda *a: giden.append(a)) == ""      # Secrets yok: gönderilmez, sayılmaz
            assert giden == [] and "son_ozet" not in json.loads((veri / "posta_durumu.json").read_text())
        with mock.patch.dict("os.environ", HESAP_ENV, clear=True):
            with mock.patch.object(ortak, "SIMDI", AKSAM):
                assert posta.calistir(lambda *a: giden.append(a)) == "ozet"
                assert "Büyük fiyat hareketi" in giden[0][2] and giden[0][3][2] == ["mudur@ornek.test"]
                assert giden[0][3][1] == "abcdefgh"                     # Google'ın boşluklu gösterimi temizlenir
                assert posta.calistir(lambda *a: giden.append(a)) == ""  # aynı akşam ikinci kez yok
            with mock.patch.object(ortak, "SIMDI", SABAH):
                assert posta.calistir(lambda *a: giden.append(a)) == ""  # akşam bildirilen hareket sabah tekrar gitmez
    assert len(giden) == 1


def test_gonderim_hatasi_sayilir_ve_firlatilmaz():
    veri = Path(tempfile.mkdtemp())
    _kur(veri, _veri())

    def bozuk(*a):
        raise OSError("bağlantı yok")
    with mock.patch.object(ortak, "VERI", veri), mock.patch("kg.ayar.ayar_oku", lambda: AYAR), \
         mock.patch("kg.ozel.parola_bul", lambda sor=False: ""), mock.patch.object(ortak, "SIMDI", AKSAM), \
         mock.patch.dict("os.environ", HESAP_ENV, clear=True):
        assert posta.calistir(bozuk) == "" and posta.calistir(bozuk) == ""
    d = json.loads((veri / "posta_durumu.json").read_text())
    assert d["ardisik_hata"] == 2 and "OSError" in d["son_hata"] and "son_ozet" not in d


def test_lisansli_deger_loga_ve_duruma_yazilmaz(capsys):
    veri = Path(tempfile.mkdtemp())
    _kur(veri, _veri())
    with mock.patch.object(ortak, "VERI", veri), mock.patch("kg.ayar.ayar_oku", lambda: AYAR), \
         mock.patch("kg.ozel.parola_bul", lambda sor=False: "x"), mock.patch("kg.ozel.oku_sifreli", lambda p: OZEL), \
         mock.patch.object(ortak, "SIMDI", AKSAM), mock.patch.dict("os.environ", HESAP_ENV, clear=True):
        giden = []
        assert posta.calistir(lambda *a: giden.append(a)) == "ozet"
    assert "175,00" in giden[0][1]                                      # mailde var
    cikti = capsys.readouterr()
    durum = (veri / "posta_durumu.json").read_text()
    for metin in (cikti.out, cikti.err, durum):
        assert "175" not in metin and "mudur@" not in metin


def test_deneme_maili_saat_ve_durumdan_bagimsiz():
    veri = Path(tempfile.mkdtemp())
    _kur(veri, _veri())
    (veri / "posta_durumu.json").write_text(json.dumps({"son_ozet": "2026-12-15"}))
    giden = []
    with mock.patch.object(ortak, "VERI", veri), mock.patch("kg.ayar.ayar_oku", lambda: AYAR), \
         mock.patch("kg.ozel.parola_bul", lambda sor=False: ""), mock.patch.object(ortak, "SIMDI", SABAH):
        with mock.patch.dict("os.environ", {}, clear=True):
            assert posta.deneme_gonder(lambda *a: giden.append(a)) is False
        with mock.patch.dict("os.environ", HESAP_ENV, clear=True):
            assert posta.deneme_gonder(lambda *a: giden.append(a)) is True
    assert len(giden) == 1 and giden[0][0].startswith("[Deneme] Kauçuk Gündemi")
    assert json.loads((veri / "posta_durumu.json").read_text()) == {"son_ozet": "2026-12-15"}   # durum değişmez


def test_ascii_olmayan_sifre_uyarisi(capsys):
    with mock.patch.dict("os.environ", {**HESAP_ENV, "KG_POSTA_SIFRE": "abcdefghijklmnoą"}, clear=True):
        assert posta.posta_ayari() is not None
    cikti = capsys.readouterr()
    assert "İngilizce harf olmayan" in cikti.out + cikti.err and "abcdefgh" not in cikti.out + cikti.err


class _SahteSMTP:
    """smtplib yerine: 465 bağlantısı login'de kopar, 587 STARTTLS çalışır."""
    olaylar: list = []

    def __init__(self, sunucu, port, **_):
        self.port = port

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def ehlo(self):
        pass

    def starttls(self, context=None):
        _SahteSMTP.olaylar.append(("starttls", self.port))

    def ehlo_or_helo_if_needed(self):
        pass

    def auth_login(self, challenge=None):
        return ""

    def auth(self, yontem, nesne, initial_response_ok=True):
        assert yontem == "LOGIN" and not initial_response_ok
        if self.port == 465:
            raise posta.smtplib.SMTPServerDisconnected("Connection unexpectedly closed")
        _SahteSMTP.olaylar.append(("login", self.port))

    def send_message(self, msg):
        _SahteSMTP.olaylar.append(("gonder", self.port))


def test_gonder_465_koparsa_587_starttls_dener():
    _SahteSMTP.olaylar = []
    with mock.patch.object(posta.smtplib, "SMTP_SSL", _SahteSMTP), mock.patch.object(posta.smtplib, "SMTP", _SahteSMTP):
        posta.gonder("Konu", "metin", "<p>x</p>", ("a@ornek.test", "abcdefghabcdefgh", ["b@ornek.test"]))
    assert _SahteSMTP.olaylar == [("starttls", 587), ("login", 587), ("gonder", 587)]


def test_gonder_hata_asamayi_soyler_sifreyi_soylemez():
    class Hep(_SahteSMTP):
        def auth(self, yontem, nesne, initial_response_ok=True):
            raise posta.smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
    with mock.patch.object(posta.smtplib, "SMTP_SSL", Hep), mock.patch.object(posta.smtplib, "SMTP", Hep):
        try:
            posta.gonder("Konu", "metin", "<p>x</p>", ("a@ornek.test", "gizligizligizlig", ["b@ornek.test"]))
            raise AssertionError("hata bekleniyordu")
        except RuntimeError as e:
            assert "giriş" in str(e) and "gizligizligizlig" not in str(e)


def test_hizli_giris_baglantisi_yalnizca_parola_varsa():
    p = {"site_url": "https://ornek.test/"}
    with mock.patch.dict("os.environ", {"KG_MUDUR_PAROLA": ""}):
        assert posta.site_baglantisi(p) == "https://ornek.test/"
    with mock.patch.dict("os.environ", {"KG_MUDUR_PAROLA": "Gizli+Parola/9"}):
        b = posta.site_baglantisi(p)
        assert b == "https://ornek.test/#giris=Gizli%2BParola%2F9"
        assert "lisanslı fiyatlar açık" in posta._sarmal("K", "", b)


def test_lisansli_kucuk_degisim_de_yeni_deger_olarak_gider_eski_dosyada_bolum_yok():
    kucuk = {"guncelleme": "g1", "seriler": [{"kod": "PLATTS", "ad": "Platts", "birim": "$/t", "siklik": "aylık",
                                             "seri": [["2026-10-01", 100.0], ["2026-11-01", 100.2]], "degisen": ["2026-11-01"]}]}
    satir, anahtar = posta.lisansli_yeni_degerler(kucuk, {})
    assert [(x["donem"], x["deger"], x["degisim"]) for x in satir] == [("Kasım 2026", "100,20", "%+0,20")] and anahtar == {"ozet:ozel:g1"}
    assert posta.lisansli_yeni_degerler(kucuk, {"gonderilen": {"ozet:ozel:g1": "x"}}) == ([], set())
    eski = {"guncelleme": "g0", "seriler": [{"kod": "PLATTS", "seri": [["2026-10-01", 100.0]]}]}   # degisen alanı yok
    assert posta.lisansli_yeni_degerler(eski, {}) == ([], set())


SALI = datetime(2026, 12, 15, 14, 30, tzinfo=timezone.utc)      # salı 17:30 TR
HAFTALIK_ENV = {**HESAP_ENV, "KG_POSTA_HAFTALIK_ALICI": "haftalik@ornek.test", "KG_MUDUR_PAROLA": "gizli123", "KG_FIYAT_PAROLA": "x"}


def test_haftalik_icerik_giris_baglantisi_yok():
    v = _veri()
    v["kurlar"]["kurlar"][0]["seri"] = [["2026-12-07", 50.0], ["2026-12-11", 40.0], ["2026-12-14", 51.0]]
    v["emtia"]["kalemler"][1]["siklik"] = "aylık"
    v["haberler"]["haberler"] += [_haber(6, 12, "kritik", "2026-12-01T09:00:00Z"), _haber(7, 10, "kritik", "2026-12-10T09:00:00Z")]
    v["haberler"]["haberler"][0]["baslik"] = "Uzun\n\n" + "x" * 400
    with mock.patch.object(ortak, "SIMDI", SALI), mock.patch.dict("os.environ", HAFTALIK_ENV, clear=True):
        konu, metin, govde = posta.haftalik_hazirla(posta.ayarlar(AYAR), v, OZEL)
        _, sifresiz, _ = posta.haftalik_hazirla(posta.ayarlar(AYAR), v)
    assert "isanslı" not in sifresiz                               # çözülemezse bölüm hiç çıkmaz
    assert "SICOM TSR20: 175,00 ¢/kg (%+2,94, Kasım 2026)" in metin and "Platts: 100,00 $/t (%+11,11, Ekim 2026)" in metin
    assert "Lisanslı fiyatlar" in govde and "Yalnızca şirket içi" in govde
    assert "15 Aralık 2026 haftalık özet · 5 kritik haber" in konu
    assert "8 Aralık 2026 – 15 Aralık 2026 arasında 6 haber izlendi: 5 kritik, 1 izlenecek" in metin
    assert metin.index("Haber 4") < metin.index("Haber 3") < metin.index("Haber 7") and "Haber 6" not in metin
    assert "x" * 200 not in metin
    assert "USD/TRY: 51,0000  (%+2,00" in metin                   # 7 gün önceki değere göre, bir önceki güne göre değil
    assert "TSR20: 2,10 $/kg (%+5,00, Kasım 2026)" in metin and "TÜFE Kasım 2026" in metin
    for m in (metin, govde):
        assert "giris" not in m and "gizli123" not in m


def test_haftalik_zamani_sali_aksami_ve_ertesi_gun_telafi():
    p = posta.ayarlar(AYAR)

    def z(gun, saat, durum):
        with mock.patch.object(ortak, "SIMDI", datetime(2026, 12, gun, saat, 30, tzinfo=timezone.utc)):
            return posta.haftalik_zamani(p, durum)
    assert z(15, 14, {}) and not z(15, 14, {"son_haftalik": "2026-12-15"})
    assert not z(15, 9, {}) and not z(14, 14, {}) and not z(17, 14, {"son_haftalik": "2026-12-01"})
    assert not z(16, 4, {})                                        # ilk kurulum çarşamba: bekler
    assert z(16, 4, {"son_haftalik": "2026-12-08"})                # salı kaçtıysa çarşamba telafi
    assert not z(16, 4, {"son_haftalik": "2026-12-15"})
    assert z(22, 14, {"son_haftalik": "2026-12-16"})               # telafi sonraki salıyı engellemez


def test_haftalik_yalnizca_kendi_alicisina_bir_kez_gider(capsys):
    veri = Path(tempfile.mkdtemp())
    _kur(veri, _veri())
    giden = []

    def bozuk(*a):
        raise OSError("bağlantı yok")
    with mock.patch.object(ortak, "VERI", veri), mock.patch("kg.ayar.ayar_oku", lambda: AYAR), mock.patch.object(ortak, "SIMDI", SALI), \
         mock.patch("kg.ozel.parola_bul", lambda sor=False: "x"), mock.patch("kg.ozel.oku_sifreli", lambda p: OZEL):
        with mock.patch.dict("os.environ", HESAP_ENV, clear=True):
            assert posta.haftalik_calistir(lambda *a: giden.append(a)) is False      # alıcı yok: gönderilmez, sayılmaz
        with mock.patch.dict("os.environ", HAFTALIK_ENV, clear=True):
            assert posta.haftalik_calistir(bozuk) is False
            assert "OSError" in json.loads((veri / "posta_durumu.json").read_text())["haftalik_hata"]
            assert posta.haftalik_calistir(lambda *a: giden.append(a)) is True
            assert posta.haftalik_calistir(lambda *a: giden.append(a)) is False
    assert len(giden) == 1 and giden[0][3][2] == ["haftalik@ornek.test"]
    durum = (veri / "posta_durumu.json").read_text()
    assert json.loads(durum)["son_haftalik"] == "2026-12-15" and json.loads(durum)["haftalik_hata"] == "" and "@" not in durum
    cikti = capsys.readouterr()
    assert "175,00" in giden[0][1] and "175" not in durum + cikti.out + cikti.err   # lisanslı değer yalnızca mailde
