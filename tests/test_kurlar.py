from unittest import mock

import requests
from yardimci import Yanit

from kg import kurlar, ortak


def _bulten(tarih_tr: str, usd: str) -> bytes:
    return (f'<Tarih_Date Tarih="{tarih_tr}"><Currency CurrencyCode="USD"><Unit>1</Unit><ForexSelling>{usd}</ForexSelling>'
            f'</Currency><Currency CurrencyCode="EUR"><Unit>1</Unit><ForexSelling>55</ForexSelling></Currency></Tarih_Date>').encode()


def test_arsivden_eksik_is_gunleri_tamamlanir():
    """Yılbaşından son bültene kadar eksik hafta içi günler arşivden çekilir; tatil (404) atlanır."""
    istenen = []
    def getir(url, dosya=None):
        istenen.append(url)
        gun = url.rsplit("/", 1)[1][:8]                       # 03112026
        if gun == "03112026":
            raise requests.HTTPError(response=Yanit(404))     # tatil
        return _bulten(f"{gun[:2]}.{gun[2:4]}.{gun[4:]}", "50.0")
    gecmis = {"USD": [["2026-11-27", 50.6]]}
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(ortak, "DEMO", False), \
         mock.patch.object(kurlar, "ARSIV_SINIR", 1000):
        eklenen = kurlar.arsivden_tamamla(gecmis, "2026-11-27")
    tarihler = [t for t, _ in gecmis["USD"]]
    assert "2026-01-01" in tarihler and "2026-10-01" in tarihler and "2026-11-26" in tarihler and "2026-11-03" not in tarihler
    assert not any(u.endswith(("31102026.xml", "01112026.xml")) for u in istenen)  # hafta sonu istenmez
    assert eklenen == len(tarihler) - 1
    assert all(gecmis["EURUSD"][i][0] <= gecmis["EURUSD"][i + 1][0] for i in range(len(gecmis["EURUSD"]) - 1))
    # ikinci çalışmada yalnızca tatil günü yeniden denenir
    istenen.clear()
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(ortak, "DEMO", False):
        kurlar.arsivden_tamamla(gecmis, "2026-11-27")
    assert [u.rsplit("/", 1)[1] for u in istenen] == ["03112026.xml"]
    # aylık ortalamalar: her ay için [ay, ort, bülten sayısı]
    ao = kurlar.aylik_ortalamalar(gecmis, "2026-11-27")
    assert ao["USD"][0][0] == "2026-01" and ao["USD"][0][1] == 50.0 and ao["USD"][0][2] >= 20


def test_arsiv_siniri_bir_calismada_en_yeni_gunleri_ceker():
    istenen = []
    def getir(url, dosya=None):
        istenen.append(url)
        gun = url.rsplit("/", 1)[1][:8]
        return _bulten(f"{gun[:2]}.{gun[2:4]}.{gun[4:]}", "50.0")
    gecmis = {}
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(ortak, "DEMO", False):
        kurlar.arsivden_tamamla(gecmis, "2026-11-27")
    gunler = sorted(u.rsplit("/", 1)[1][4:8] + u.rsplit("/", 1)[1][2:4] + u.rsplit("/", 1)[1][:2] for u in istenen)
    assert len(istenen) == kurlar.ARSIV_SINIR and gunler[-1] == "20261126"          # en yeni günler önce çekilir


def test_arsiv_sure_butcesi_dolunca_durur():
    def getir(url, dosya=None):
        gun = url.rsplit("/", 1)[1][:8]
        return _bulten(f"{gun[:2]}.{gun[2:4]}.{gun[4:]}", "50.0")
    gecmis = {}
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(ortak, "DEMO", False), \
         mock.patch.object(kurlar, "ARSIV_SURE", -1):
        assert kurlar.arsivden_tamamla(gecmis, "2026-11-27") == 0


def test_arsiv_hatasinda_durur_ve_cokmez():
    def getir(url, dosya=None):
        raise requests.ConnectionError("bağlantı yok")
    gecmis = {}
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(ortak, "DEMO", False):
        assert kurlar.arsivden_tamamla(gecmis, "2026-11-27") == 0
