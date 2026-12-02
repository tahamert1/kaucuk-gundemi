from yardimci import demo_modu

from kg.emtia import fred_seri


def test_fred_csv_nokta_atlanir():
    with demo_modu():
        seri = fred_seri("DCOILBRENTEU")
    assert seri and all(isinstance(v, float) for _, v in seri) and seri == sorted(seri)


def test_pink_sheet_tsr20_okunur():
    """Dünya Bankası xlsx: başlık '**' ile biter, boş değer '…' atlanır, tarih '2026M10' -> '2026-10-01'."""
    from kg import emtia, ortak
    icerik = (ortak.FIXTURE / "pink-sheet.xlsx").read_bytes()
    tsr = emtia.pink_sheet_seri(icerik, "Rubber, TSR20")
    rss = emtia.pink_sheet_seri(icerik, "Rubber, RSS3")
    assert len(tsr) == 13 and len(rss) == 14  # TSR20'de bir ay "…"
    assert all(len(t) == 10 and t.endswith("-01") for t, _ in tsr) and tsr == sorted(tsr)
    assert tsr[-1][1] == 2.65
    import pytest
    with pytest.raises(ValueError, match="bulunamadı"):
        emtia.pink_sheet_seri(icerik, "Rubber, SMR20")


def test_pink_sheet_adresi_sayfadan_bulunur_bozulursa_yedek():
    from unittest import mock

    from kg import emtia, ortak
    istenen = []
    def getir(url, dosya=None):
        istenen.append(url)
        if url == emtia.PINK_SAYFA:
            return b'<a href="https://thedocs.worldbank.org/en/doc/abc-0050012026/related/CMO-Historical-Data-Monthly.xlsx">Monthly prices</a>'
        return b"xlsx"
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(ortak, "DEMO", False):
        assert emtia.pink_sheet_indir() == b"xlsx"
    assert istenen[-1].endswith("abc-0050012026/related/CMO-Historical-Data-Monthly.xlsx")
    # sayfada bağlantı yoksa kaynaklar.yaml'daki yedek adres; o da yoksa açıklayıcı hata
    with mock.patch.object(ortak, "getir", lambda u, d=None: b"<html>yeni tasarim</html>" if u == emtia.PINK_SAYFA else b"x"), \
         mock.patch.object(ortak, "DEMO", False):
        assert emtia.pink_sheet_indir("https://yedek.example/a.xlsx") == b"x"
        import pytest
        with pytest.raises(ValueError, match="pink_sheet_url"):
            emtia.pink_sheet_indir("")


def test_guncel_brent_bloomberght_ve_doviz_ayristirilir():
    from kg import emtia
    assert emtia.bloomberght_ayristir("<p>BRENT PETROL (CO1:COM)</p><b>91,65</b> %1,34 <i>Güncelleme: 01/12/2026 14:49:47</i>") == ("2026-12-01", 91.65)
    assert emtia.bloomberght_ayristir("<p>BRENT PETROL</p> fiyat yok") is None
    assert emtia.doviz_ayristir("Brent Petrol Son ( 14:50 ) $91,88 %1,59", "2026-12-01") == ("2026-12-01", 91.88)
    assert emtia.doviz_ayristir("Brent Petrol Son ( 14:50 ) $9.188,00", "2026-12-01") is None   # makul aralık dışı


def test_onceki_kapanis_bir_onceki_is_gunune():
    from kg import emtia
    html = "Brent Petrol Son ( 14:50 ) $91,88 %1,59 ( $1,44 ) Önceki Kapanış $90,44"
    assert emtia.doviz_onceki_kapanis(html, "2026-12-01") == ("2026-11-30", 90.44)      # salı -> pazartesi
    assert emtia.onceki_is_gunu("2026-11-30") == "2026-11-27"                            # pazartesi -> cuma


def test_guncel_noktalar_fred_sonrasina_eklenir_ayni_gun_guncellenir():
    from kg import emtia
    fred = [["2026-11-21", 85.0], ["2026-11-24", 86.0]]
    canli = emtia.nokta_ekle([["2026-11-24", 99.0], ["2026-11-30", 90.0]], ("2026-12-01", 91.0))
    canli = emtia.nokta_ekle(canli, ("2026-12-01", 91.65))          # aynı gün ikinci çalışma: değer güncellenir
    assert canli[-1] == ["2026-12-01", 91.65] and len([c for c in canli if c[0] == "2026-12-01"]) == 1
    seri = emtia.seri_birlestir(fred, canli)
    assert seri == [["2026-11-21", 85.0], ["2026-11-24", 86.0], ["2026-11-30", 90.0], ["2026-12-01", 91.65]]  # FRED'in günü FRED'den


def test_demo_brent_bugune_kadar_guncel():
    from datetime import timedelta, timezone

    from yardimci import demo_calistir, oku

    from kg import ortak
    e = {k["seri"]: k for k in oku(demo_calistir(), "emtia.json")["kalemler"]}["DCOILBRENTEU"]
    bugun = ortak.SIMDI.astimezone(timezone(timedelta(hours=3))).strftime("%Y-%m-%d")
    assert e["tarih"] == bugun and e["deger"] == 91.65 and e["seri_verisi"][-1] == [bugun, 91.65]
    assert e["hata"] == "" and e["degisim_yuzde"] is not None
    assert e["onceki"] == e["seri_verisi"][-2][1]   # FRED dünü kapsıyorsa FRED, kapsamıyorsa Döviz.com önceki kapanışı
