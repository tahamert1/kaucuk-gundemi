from yardimci import demo_modu

from kg.emtia import fred_seri


def test_fred_csv_nokta_atlanir():
    with demo_modu():
        seri = fred_seri("DCOILBRENTEU")
    assert seri and all(isinstance(v, float) for _, v in seri) and seri == sorted(seri)
