from kg.ortak import kelime_var, kimlik, kucuk


def test_kelime_siniri():
    m = kucuk("Kurban bayramı öncesi otobüs sektörü reached a record")
    assert not kelime_var("kur", m) and not kelime_var("reach", m)
    assert kelime_var("kur", kucuk("Dolar kur farkı")) and kelime_var("natural rubber", kucuk("NATURAL RUBBER prices"))
    assert kelime_var("İKMİB", kucuk("ikmib raporu"))


def test_kimlik_sorguyu_korur_izlemeyi_atar():
    assert kimlik("https://a.example/haber.php?id=101", "") != kimlik("https://a.example/haber.php?id=202", "")
    assert kimlik("https://a.example/x?utm_source=g&id=5", "") == kimlik("https://a.example/x?id=5", "")
