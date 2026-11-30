"""Kontrol modülü: fiyat eşikleri ve lisanslı veri eskimesi (kaynaklar.yaml > uyarilar).

Her çalışmada son değer bir öncekiyle karşılaştırılır; eşik aşılırsa uyarı metni üretilir. İş akışı bu metinle
GitHub'da "Fiyat uyarısı" kaydı (issue) açar; GitHub depo sahibine e-posta gönderir.
Aynı uyarı (aynı gösterge, aynı tarih) bir kez gönderilir: data/uyari_durumu.json (yayınlanmaz).
Lisanslı fiyatların (ozel) değeri metne YAZILMAZ: kayıtlar ve iş akışı logları herkese açıktır.
"""
from __future__ import annotations

from datetime import date

from kg import ortak
from kg.ortak import iso, log


def gostergeler(kurlar: dict, emtia: dict, ozel_veri: dict | None) -> dict[str, dict]:
    """{kod: {ad, birim, seri, lisansli}} — kurlar (USD/TRY...), emtia (seri kodu), lisanslı (ozel kod)."""
    g: dict[str, dict] = {}
    for x in (kurlar or {}).get("kurlar", []):
        g[x["kod"]] = {"ad": x["kod"], "birim": "", "seri": x.get("seri") or [], "lisansli": False, "ondalik": 4}
    for e in (emtia or {}).get("kalemler", []):
        g[e["seri"]] = {"ad": e.get("ad", e["seri"]), "birim": e.get("birim", ""), "seri": e.get("seri_verisi") or [],
                        "lisansli": False, "ondalik": 2}
    for s in (ozel_veri or {}).get("seriler", []):
        g[s["kod"]] = {"ad": s.get("ad", s["kod"]), "birim": s.get("birim", ""), "seri": s.get("seri") or [],
                       "lisansli": True, "ondalik": 2}
    return g


def _sayi(v: float, ondalik: int) -> str:
    return f"{v:,.{ondalik}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def kontrol_et(ayar: dict, kurlar: dict, emtia: dict, ozel_veri: dict | None, durum: dict) -> tuple[list[str], dict]:
    """Dönüş: (yeni uyarı satırları, güncel durum). Durum: {"gonderilen": {anahtar: iso_zaman}}."""
    u = ayar.get("uyarilar") or {}
    gonderilen = dict((durum or {}).get("gonderilen", {}))
    g = gostergeler(kurlar, emtia, ozel_veri)
    satirlar: list[str] = []
    for kod, esik in (u.get("esikler") or {}).items():
        x = g.get(str(kod))
        if not x or len(x["seri"]) < 2 or not isinstance(esik, (int, float)):
            continue
        (t0, v0), (t1, v1) = x["seri"][-2], x["seri"][-1]
        if not v0:
            continue
        degisim = (v1 / v0 - 1) * 100
        anahtar = f"{kod}:{t1}"
        if abs(degisim) < esik or anahtar in gonderilen:
            continue
        gonderilen[anahtar] = iso(ortak.SIMDI)
        yon = "artış" if degisim > 0 else "düşüş"
        if x["lisansli"]:
            satirlar.append(f"- **{x['ad']}** ({t1}): önceki değere göre **{yon}**, eşik (%{esik}) aşıldı. "
                            f"Değer için sitede Fiyatlar > lisanslı bölümü parolayla açın.")
        else:
            satirlar.append(f"- **{x['ad']}** ({t1}): {_sayi(v1, x['ondalik'])} {x['birim']} — önceki ({t0}) "
                            f"{_sayi(v0, x['ondalik'])}, **%{'+' if degisim > 0 else '-'}{_sayi(abs(degisim), 2)}** ({yon}; eşik %{esik})")
    bugun = ortak.SIMDI.date()
    for kod, gun in (u.get("eskime_gun") or {}).items():
        x = g.get(str(kod))
        if not x or not x["seri"] or not isinstance(gun, (int, float)):
            continue
        son = x["seri"][-1][0]
        yas = (bugun - date.fromisoformat(son[:10])).days
        anahtar = f"{kod}:eskime:{son}"
        if yas > gun and anahtar not in gonderilen:
            gonderilen[anahtar] = iso(ortak.SIMDI)
            satirlar.append(f"- **{x['ad']}** verisi {yas} gündür güncellenmedi (son tarih {son}). "
                            f"Yeni Excel'i gönder ya da `python scripts/fiyat_guncelle.py dosya.xlsx` çalıştır.")
    # en yeni 500 kaydı tut
    gonderilen = dict(sorted(gonderilen.items(), key=lambda kv: kv[1])[-500:])
    return satirlar, {"guncelleme": iso(ortak.SIMDI), "gonderilen": gonderilen}


def calistir(cikti_yolu: str | None) -> list[str]:
    """data/*.json'u okur, uyarıları bulur, durumu kaydeder, varsa uyarı metnini dosyaya yazar. Hiçbir koşulda hata fırlatmaz."""
    from kg import ozel
    from kg.ayar import ayar_oku
    try:
        ayar = ayar_oku()
        if (ayar.get("uyarilar") or {}).get("bildirim", True) is False:
            return []
        ozel_veri = None
        try:
            ozel_veri = ozel.oku_sifreli(ozel.parola_bul())
        except Exception as e:  # yanlış parola ya da bozuk dosya: lisanslı kontroller atlanır
            log(f"UYARI: lisanslı fiyatlar çözülemedi ({type(e).__name__}); bu seriler kontrol edilmedi")
        satirlar, durum = kontrol_et(ayar, ortak.oku_json("kurlar.json", {}), ortak.oku_json("emtia.json", {}),
                                     ozel_veri, ortak.oku_json("uyari_durumu.json", {}))
        ortak.yaz_json("uyari_durumu.json", durum)
        if satirlar and cikti_yolu:
            metin = ("Kauçuk Gündemi kontrol modülü şu durumları buldu:\n\n" + "\n".join(satirlar) +
                     "\n\nEşikleri `kaynaklar.yaml` > `uyarilar` bölümünden değiştirebilirsin. "
                     "Bu kayıt otomatik açıldı; okuduktan sonra kapatabilirsin.")
            with open(cikti_yolu, "w", encoding="utf-8") as f:
                f.write(metin)
        log(f"Kontrol modülü: {len(satirlar)} yeni uyarı")
        return satirlar
    except Exception as e:
        log(f"UYARI: kontrol modülü çalışamadı ({type(e).__name__}: {e})")
        return []
