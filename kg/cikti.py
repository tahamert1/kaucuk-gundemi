"""Çıktı: kaynak sağlığı uyarıları, YZ durumu ve data/*.json dosyalarının yazımı."""
from __future__ import annotations

from datetime import timedelta

from kg import ortak
from kg.ortak import iso, iso_oku


def kaynak_sagligi(durumlar: list[dict], haberler: list[dict]) -> None:
    """48 saattir başarılı çekim yoksa ya da 7 gündür hiç haber gelmediyse uyarı yazar (durumlar yerinde güncellenir)."""
    simdi = ortak.SIMDI
    sayac: dict[str, int] = {}
    for h in haberler:
        if iso_oku(h["tarih"]) > simdi - timedelta(days=7):
            # birleştirilen haberler de kendi kaynağına sayılır (yoksa "haber gelmedi" yanlış alarmı)
            for ad in {h.get("kaynak_listesi", "")} | {b.get("kaynak_listesi", "") for b in h.get("benzerler") or []}:
                sayac[ad] = sayac.get(ad, 0) + 1
    for d in durumlar:
        d["haber_7g"] = sayac.get(d["ad"], 0)
        sb = d.get("son_basarili")
        if not sb or iso_oku(sb) < simdi - timedelta(hours=48):
            d["uyari"] = "48 saattir bu kaynaktan veri alınamıyor"
        elif d["tur"] != "sayfa_izle" and d["haber_7g"] == 0:
            d["uyari"] = "7 gündür bu kaynaktan ilgili haber gelmedi; sorguyu kontrol edin"
        else:
            d["uyari"] = ""


def yz_durumu(yz, eski_yz: dict, haberler: list[dict]) -> dict:
    """kaynak_durumu.json'daki "yz" bölümü. ardisik_sorun, iş akışındaki "Sorun kontrolü" adımının alarm ölçütüdür."""
    yz.durum = yz.sonuc_durumu()
    yz_sorunlu = not yz.durum.startswith(("çalışıyor", "hazır", "anahtar yok", "demo"))
    if yz.durum == "anahtar yok":  # push çalışmasında anahtar bilerek kapalı: sayaç korunur
        ardisik = int(eski_yz.get("ardisik_sorun", 0))
    else:
        ardisik = (int(eski_yz.get("ardisik_sorun", 0)) + 1) if yz_sorunlu else 0
    return {"durum": yz.durum, "basarili_cagri": yz.basarili, "ardisik_sorun": ardisik,
            "etiketsiz_7g": sum(1 for h in haberler if not h.get("ai") and not h.get("manuel")
                                and iso_oku(h["tarih"]) > ortak.SIMDI - timedelta(days=7))}


def site_ayari(ayar: dict) -> dict:
    """Sitenin kod bilmeden ayarlanan kısmı: ana sayfa göstergeleri ve lisanslı serilerin adları (DEĞERLERİ değil)."""
    return {"ana_gostergeler": [str(x) for x in ayar.get("ana_gostergeler") or []],
            "ozel_var": (ortak.KOK / "ozel" / "fiyatlar.json").exists(),   # site dosya yokken boşuna istemesin
            "ozel_fiyatlar": [{k: t.get(k, "") for k in ("kod", "ad", "birim", "siklik", "aciklama")}
                              for t in ayar.get("ozel_fiyatlar") or [] if isinstance(t, dict) and t.get("kod")],
            "sektorler": {k: str((v or {}).get("ad") or k) for k, v in (ayar.get("sektorler") or {}).items()},
            "rakipler": [{a: str(r.get(a) or "") for a in ("firma", "grup", "web_sitesi")}
                         for r in ayar.get("rakipler") or [] if isinstance(r, dict) and r.get("firma")]}


def hepsini_yaz(haberler: list[dict], kurlar: dict, emtia: dict, ozet: dict, durumlar: list[dict], yz,
                gorulen_sira: list[str], sayfalar: dict) -> None:
    simdi = iso(ortak.SIMDI)
    ortak.yaz_json("haberler.json", {"guncelleme": simdi, "haberler": haberler})
    ortak.yaz_json("kurlar.json", kurlar)
    ortak.yaz_json("emtia.json", emtia)
    ortak.yaz_json("ozet.json", ozet)
    eski_yz = ortak.oku_json("kaynak_durumu.json", {}).get("yz", {})
    ortak.yaz_json("kaynak_durumu.json", {"guncelleme": simdi, "kaynaklar": durumlar,
                                          "yz": yz_durumu(yz, eski_yz, haberler)})
    ortak.yaz_json("gorulen.json", {"idler": gorulen_sira[-20000:], "sayfalar": sayfalar})
