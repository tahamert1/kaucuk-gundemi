from unittest import mock

import requests
from yardimci import Yanit

from kg import kurlar, ortak


def _bulten(tarih_tr: str, usd: str) -> bytes:
    return (f'<Tarih_Date Tarih="{tarih_tr}"><Currency CurrencyCode="USD"><Unit>1</Unit><ForexSelling>{usd}</ForexSelling>'
            f'</Currency><Currency CurrencyCode="EUR"><Unit>1</Unit><ForexSelling>55</ForexSelling></Currency></Tarih_Date>').encode()


def test_arsivden_eksik_is_gunleri_tamamlanir():
    """Geçen ayın başından son bültene kadar eksik hafta içi günler arşivden çekilir; tatil (404) atlanır."""
    istenen = []
    def getir(url, dosya=None):
        istenen.append(url)
        gun = url.rsplit("/", 1)[1][:8]                       # 03112026
        if gun == "03112026":
            raise requests.HTTPError(response=Yanit(404))     # tatil
        return _bulten(f"{gun[:2]}.{gun[2:4]}.{gun[4:]}", "50.0")
    gecmis = {"USD": [["2026-11-27", 50.6]]}
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(ortak, "DEMO", False):
        eklenen = kurlar.arsivden_tamamla(gecmis, "2026-11-27")
    tarihler = [t for t, _ in gecmis["USD"]]
    assert "2026-10-01" in tarihler and "2026-11-26" in tarihler and "2026-11-03" not in tarihler
    assert not any(u.endswith(("31102026.xml", "01112026.xml")) for u in istenen)  # hafta sonu istenmez
    assert eklenen == len(tarihler) - 1 and len(istenen) <= kurlar.ARSIV_SINIR
    assert all(gecmis["EURUSD"][i][0] <= gecmis["EURUSD"][i + 1][0] for i in range(len(gecmis["EURUSD"]) - 1))
    # ikinci çalışmada yalnızca tatil günü yeniden denenir
    istenen.clear()
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(ortak, "DEMO", False):
        kurlar.arsivden_tamamla(gecmis, "2026-11-27")
    assert [u.rsplit("/", 1)[1] for u in istenen] == ["03112026.xml"]


def test_arsiv_hatasinda_durur_ve_cokmez():
    def getir(url, dosya=None):
        raise requests.ConnectionError("bağlantı yok")
    gecmis = {}
    with mock.patch.object(ortak, "getir", getir), mock.patch.object(ortak, "DEMO", False):
        assert kurlar.arsivden_tamamla(gecmis, "2026-11-27") == 0
