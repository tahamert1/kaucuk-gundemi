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
