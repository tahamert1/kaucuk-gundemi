"""Kontrol modülü: eşik aşımı, tekrar göndermeme, lisanslı değerleri yazmama, eskime hatırlatması."""
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from kg import kontrol, ortak

AYAR = {"uyarilar": {"esikler": {"USD/TRY": 1.5, "DCOILBRENTEU": 4, "ICIS_BDE": 5, "YOK": 1}, "eskime_gun": {"ICIS_BDE": 10}}}
KUR = {"kurlar": [{"kod": "USD/TRY", "seri": [["2026-11-27", 50.0], ["2026-11-30", 51.0]]}]}            # +%2
EMTIA = {"kalemler": [{"seri": "DCOILBRENTEU", "ad": "Brent petrol", "birim": "$/varil",
                       "seri_verisi": [["2026-11-24", 91.8], ["2026-11-25", 90.0]]}]}                     # -%1,96: eşik altı
OZEL = {"seriler": [{"kod": "ICIS_BDE", "ad": "Bütadien Avrupa (ICIS)", "birim": "€/t",
                     "seri": [["2026-11-13", 1000.0], ["2026-11-14", 1080.0]]}]}                          # +%8, 16 gün eski
SIMDI = datetime(2026, 11, 30, 9, tzinfo=timezone.utc)


def test_esik_asimi_ve_tekrar_gondermeme():
    with mock.patch.object(ortak, "SIMDI", SIMDI):
        satirlar, durum = kontrol.kontrol_et(AYAR, KUR, EMTIA, OZEL, {})
        metin = "\n".join(satirlar)
        assert "USD/TRY" in metin and "51,0000" in metin and "%+2,00" in metin
        assert "Brent" not in metin                                    # eşik altında
        assert "Bütadien" in metin and "artış" in metin
        assert "1080" not in metin and "1.080" not in metin           # lisanslı değer yazılmaz
        assert "16 gündür güncellenmedi" in metin
        ikinci, _ = kontrol.kontrol_et(AYAR, KUR, EMTIA, OZEL, durum)
    assert len(satirlar) == 3 and ikinci == []                        # aynı uyarı ikinci kez gelmez


def test_lisansli_veri_yoksa_yalnizca_acik_veriler():
    with mock.patch.object(ortak, "SIMDI", SIMDI):
        satirlar, _ = kontrol.kontrol_et(AYAR, KUR, EMTIA, None, {})
    assert len(satirlar) == 1 and "USD/TRY" in satirlar[0]


def test_calistir_dosya_yazar_ve_hata_firlatmaz():
    veri = Path(tempfile.mkdtemp())
    (veri / "kurlar.json").write_text(json.dumps(KUR))
    (veri / "emtia.json").write_text(json.dumps(EMTIA))
    cikti = veri / "uyari.md"
    with mock.patch.object(ortak, "VERI", veri), mock.patch.object(ortak, "SIMDI", SIMDI), \
         mock.patch("kg.ayar.ayar_oku", lambda: AYAR), mock.patch("kg.ozel.parola_bul", lambda sor=False: ""):
        assert len(kontrol.calistir(str(cikti))) == 1
        assert "USD/TRY" in cikti.read_text() and (veri / "uyari_durumu.json").exists()
        cikti.unlink()
        assert kontrol.calistir(str(cikti)) == [] and not cikti.exists()   # tekrar yok, dosya da yok
    with mock.patch("kg.ayar.ayar_oku", side_effect=RuntimeError("bozuk")):
        assert kontrol.calistir(str(cikti)) == []                           # hata çalışmayı durdurmaz
