"""TCMB enflasyon (kg/enflasyon.py): TÜFE ve Yİ-ÜFE tablosu okuma, hata olursa önceki veri korunur."""
from unittest import mock

from yardimci import demo_modu

from kg import enflasyon, ortak


def test_tufe_ve_yi_ufe_tablosu_okunur():
    with demo_modu():
        d = enflasyon.enflasyon_guncelle({})
    tufe, ufe = d["kalemler"]
    assert (tufe["kod"], tufe["ad"], ufe["kod"], ufe["ad"]) == ("TUFE", "TÜFE", "UFE", "Yİ-ÜFE")
    assert tufe["hata"] == "" and ufe["hata"] == ""
    assert (tufe["yillik"], tufe["aylik"], tufe["onceki_yillik"]) == (30.0, 1.0, 30.1)
    assert (ufe["yillik"], ufe["aylik"]) == (28.0, 1.5)
    assert tufe["seri"] == sorted(tufe["seri"]) and tufe["seri"][-1][0] == tufe["ay"]
    # eski satırda Yİ-ÜFE boş: ÜFE sütunu alınır
    assert ["2013-12", 6.97, 1.11] in ufe["seri"]


def test_sayfa_bozulursa_onceki_veri_korunur():
    eski = {"kalemler": [{"kod": "TUFE", "ay": "2026-10", "yillik": 29.77, "aylik": 2.58, "seri": [["2026-10", 29.77, 2.58]]}]}
    with mock.patch.object(ortak, "getir", lambda u, d=None: b"<html>yeni tasarim</html>"):
        d = enflasyon.enflasyon_guncelle(eski)
    tufe, ufe = d["kalemler"]
    assert tufe["yillik"] == 29.77 and tufe["seri"] == [["2026-10", 29.77, 2.58]] and "ay bulundu" in tufe["hata"]
    assert ufe["yillik"] is None and ufe["seri"] == [] and ufe["hata"]
