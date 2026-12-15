"""Lisanslı fiyatlar: Excel okuma, birleştirme, şifreleme (tarayıcıdaki çözme ile aynı biçim)."""
import json
import tempfile
from pathlib import Path
from unittest import mock

import fixtures_uret
import pytest

from cryptography.exceptions import InvalidTag

from kg import ortak, ozel

TANIM = [{"kod": "SICOM", "ad": "SICOM", "birim": "US¢/kg", "sutun": ["SICOM TSR20", "SICOM"]},
         {"kod": "ICIS_BDE", "ad": "BDE", "birim": "€/t", "sutun": ["ICIS BDE", "Bütadien"]},
         {"kod": "PLATTS", "sutun": ["Platts"]}]


def _excel(sayfalar) -> Path:
    yol = Path(tempfile.mkdtemp()) / "fiyat.xlsx"
    fixtures_uret.xlsx_yaz(yol, sayfalar)
    return yol


def test_sayi_ve_tarih_bicimleri():
    assert ozel._sayi("1.097") == 1.097 and ozel._sayi("1234.5") == 1234.5      # Excel sayı hücresi (noktalı ondalık)
    assert ozel._sayi("1.234,56") == 1234.56 and ozel._sayi("2,55") == 2.55      # metin olarak Türkçe
    assert ozel._sayi("1,234.56") == 1234.56 and ozel._sayi("") is None and ozel._sayi("n/a") is None
    assert ozel._tarih("46356") == "2026-11-30"                                   # Excel seri tarih
    assert ozel._tarih("27.11.2026") == "2026-11-27" == ozel._tarih("2026-11-27 00:00:00")


def test_excel_oku_baslik_satiri_ve_sutun_eslesmesi():
    yol = _excel({"Notlar": [["Bu sayfada veri yok"]],
                  "Fiyatlar": [["Haftalık fiyatlar"], [], ["Tarih", "SICOM TSR20", "ICIS BDE", "Yorum"],
                               [46353, 168.5, 1210, "x"], ["28.11.2026", "169,1", None, ""], [46356, 170.2, "1.225,00", ""]]})
    v = ozel.excel_oku(yol.read_bytes(), TANIM)
    assert v["SICOM"] == [["2026-11-27", 168.5], ["2026-11-28", 169.1], ["2026-11-30", 170.2]]
    assert v["ICIS_BDE"] == [["2026-11-27", 1210.0], ["2026-11-30", 1225.0]] and "PLATTS" not in v


def test_sifrele_coz_ve_yanlis_parola():
    zarf = ozel.sifrele({"guncelleme": "x", "seriler": [{"kod": "A", "seri": [["2026-11-30", 1.5]]}]}, "dogru-parola-123")
    assert "1.5" not in json.dumps(zarf) and zarf["tur"] == ozel.TUR
    assert ozel.coz(zarf, "dogru-parola-123")["seriler"][0]["seri"] == [["2026-11-30", 1.5]]
    from cryptography.exceptions import InvalidTag
    with pytest.raises(InvalidTag):
        ozel.coz(zarf, "yanlis-parola-123")


def test_guncelle_eski_gecmisle_birlestirir_ve_excel_depoya_girmez():
    kok = Path(tempfile.mkdtemp())
    with mock.patch.object(ortak, "KOK", kok):
        ozel.guncelle(_excel({"S": [["Tarih", "SICOM"], [46353, 168.5], [46354, 169.0]]}), TANIM, "parola-123456")
        ozet = ozel.guncelle(_excel({"S": [["Tarih", "SICOM", "Platts"], [46354, 169.4], [46356, 170.0, 812]]}), TANIM, "parola-123456")
        veri = ozel.oku_sifreli("parola-123456")
        with pytest.raises(ValueError, match="8 karakter"):
            ozel.guncelle(_excel({"S": [["Tarih", "SICOM"], [46356, 1]]}), TANIM, "kisa")
        with pytest.raises(ValueError, match="bulunamadı"):
            ozel.guncelle(_excel({"S": [["Tarih", "Başka"], [46356, 1]]}), TANIM, "parola-123456")
    sicom = next(s for s in veri["seriler"] if s["kod"] == "SICOM")["seri"]
    assert sicom == [["2026-11-27", 168.5], ["2026-11-28", 169.4], ["2026-11-30", 170.0]]  # aynı tarihte yeni değer geçerli
    s = {x["kod"]: x for x in veri["seriler"]}
    assert s["SICOM"]["degisen"] == ["2026-11-28", "2026-11-30"] and s["PLATTS"]["degisen"] == ["2026-11-30"]  # akşam maili için
    assert ozet["PLATTS"]["kayit"] == 1 and [p.name for p in (kok / "ozel").iterdir()] == ["fiyatlar.json"]


def test_parola_degistir_ve_yanlis_parolada_anlasilir_hata():
    kok = Path(tempfile.mkdtemp())
    with mock.patch.object(ortak, "KOK", kok):
        ozel.guncelle(_excel({"S": [["Tarih", "SICOM"], [46353, 168.5]]}), TANIM, "eski-parola-1234")
        with pytest.raises(ValueError, match="parola-degistir"):
            ozel.guncelle(_excel({"S": [["Tarih", "SICOM"], [46354, 169.0]]}), TANIM, "baska-parola-1234")
        assert ozel.parola_degistir("eski-parola-1234", "yeni-parola-4567") == 1
        assert ozel.oku_sifreli("yeni-parola-4567")["seriler"][0]["seri"] == [["2026-11-27", 168.5]]


def test_guncelle_json_seri_ve_tablo():
    kok = Path(tempfile.mkdtemp())
    girdi = {"seriler": {"SICOM": [["2026-09-01", 2431.23], ["2026-10-01", 2570.91]]},
             "tablolar": [{"kod": "WDK", "ad": "WDK", "sutunlar": ["Kalem", "Q1"], "satirlar": [["SBR", 101]]}]}
    yol = kok / "veri.json"
    yol.write_text(json.dumps(girdi))
    with mock.patch.object(ortak, "KOK", kok):
        ozet = ozel.guncelle_json(yol, TANIM, "parola-123456")
        assert ozet["SICOM"]["kayit"] == 2 and ozet["WDK"]["satir"] == 1
        # aynı kodlu tablo yenisiyle değişir, seri geçmişi korunur
        yol.write_text(json.dumps({"seriler": {"SICOM": [["2026-11-01", 2600]]},
                                   "tablolar": [{"kod": "WDK", "sutunlar": ["Kalem", "Q1"], "satirlar": [["SBR", 102], ["NBR", 99]]}]}))
        ozel.guncelle_json(yol, TANIM, "parola-123456")
        v = ozel.oku_sifreli("parola-123456")
        assert len(v["seriler"][0]["seri"]) == 3 and v["tablolar"][0]["satirlar"] == [["SBR", 102], ["NBR", 99]]
        yol.write_text(json.dumps({"seriler": {"BILINMEYEN": [["2026-11-01", 1]]}}))
        with pytest.raises(ValueError, match="tanımlı olmayan"):
            ozel.guncelle_json(yol, TANIM, "parola-123456")
        yol.write_text(json.dumps({"tablolar": [{"kod": "X", "sutunlar": ["a", "b"], "satirlar": [["tek"]]}]}))
        with pytest.raises(ValueError, match="Tablo biçimi"):
            ozel.guncelle_json(yol, TANIM, "parola-123456")


def test_ikinci_parola_ekle_guncellemede_korunur_ve_kaldirilir():
    kok = Path(tempfile.mkdtemp())
    with mock.patch.object(ortak, "KOK", kok):
        ozel.guncelle(_excel({"S": [["Tarih", "SICOM"], [46353, 168.5]]}), TANIM, "sahip-parola-1234")
        ozel.parola_ekle("sahip-parola-1234", "mudur-parola-5678", "mudur")
        assert ozel.oku_sifreli("mudur-parola-5678")["seriler"][0]["seri"] == [["2026-11-27", 168.5]]
        # sahip yeni veri yükler: müdür parolası hâlâ açar (müdür parolası gerekmeden)
        ozel.guncelle(_excel({"S": [["Tarih", "SICOM"], [46354, 169.0]]}), TANIM, "sahip-parola-1234")
        assert len(ozel.oku_sifreli("mudur-parola-5678")["seriler"][0]["seri"]) == 2
        zarf = json.loads((kok / ozel.DOSYA).read_text())
        assert zarf["surum"] == 2 and [a["ad"] for a in zarf["anahtarlar"]] == ["sahip", "mudur"]
        # sahip parolasını değiştirmek müdürünkini bozmaz
        ozel.parola_degistir("sahip-parola-1234", "sahip-yeni-9999")
        assert ozel.oku_sifreli("mudur-parola-5678") and ozel.oku_sifreli("sahip-yeni-9999")
        ozel.parola_kaldir("sahip-yeni-9999", "mudur")
        with pytest.raises(InvalidTag):
            ozel.oku_sifreli("mudur-parola-5678")
        with pytest.raises(ValueError):
            ozel.parola_kaldir("sahip-yeni-9999", "sahip")       # sahibin kendi anahtarı kaldırılamaz


def test_surum1_zarf_hala_acilir_ve_ekleyince_surum2_olur():
    kok = Path(tempfile.mkdtemp())
    (kok / "ozel").mkdir()
    eski = ozel._sifrele_v1({"guncelleme": "x", "seriler": []}, "sahip-parola-1234")
    (kok / ozel.DOSYA).write_text(json.dumps(eski))
    with mock.patch.object(ortak, "KOK", kok):
        assert ozel.oku_sifreli("sahip-parola-1234")["guncelleme"] == "x"
        ozel.parola_ekle("sahip-parola-1234", "mudur-parola-5678", "mudur")
        assert ozel.oku_sifreli("mudur-parola-5678")["guncelleme"] == "x"
