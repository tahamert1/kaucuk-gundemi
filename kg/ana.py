"""Ana akış: kaynak → aday → birleştirme → YZ → arşiv → JSON.

Kullanım (scripts/topla.py üzerinden):
  python scripts/topla.py            # normal çalışma
  python scripts/topla.py --demo     # internet ve API olmadan, tests/fixtures ile deneme
"""
from __future__ import annotations

import argparse
import difflib
from datetime import timedelta
from pathlib import Path

from kg import ortak
from kg.ayar import ayar_oku
from kg.cikti import hepsini_yaz, kaynak_sagligi, site_ayari
from kg.emtia import emtia_guncelle
from kg.enflasyon import enflasyon_guncelle
from kg.kaynaklar import arama_penceresi, oku_besleme, oku_manuel, oku_sayfa
from kg.kurlar import kurlari_guncelle
from kg.olay import OLAY_GUN, eslesme_coz, olay_birlestir
from kg.ortak import iso, iso_oku, kelime_var, kimlik, kucuk, log, normal_baslik
from kg.puan import gunluk_atla, haric_mi, puanlari_uygula, robots_izin
from kg.yz import YZ, gunun_ozeti, yz_etiketle, yz_istemeyenler, yz_uygula, zenginlestir


def izleme_eslesmeleri(h: dict, liste: list[str]) -> list[str]:
    metin = kucuk(f"{h.get('baslik','')} {h.get('ham_baslik','')} {h.get('ozet','')}")
    bulunan = [k for k in liste if kelime_var(k, metin)]
    # "butadien" ve "butadiene" gibi biri diğerini içeriyorsa uzun olanı tut
    return [k for k in bulunan if not any(k.lower() != o.lower() and k.lower() in o.lower() for o in bulunan)]


def adaylari_topla(kaynaklar: list[dict], arsiv: list[dict], durum_eski: dict, gorulen: set, gorulen_sira: list,
                   gorulen_kayit: dict) -> tuple[list[dict], list[dict]]:
    """Her kaynaktan yeni haberleri okur, tekrarları ve eskileri ayıklar. Dönüş: (adaylar, kaynak durumları)."""
    simdi = ortak.SIMDI
    mevcut_id = {h["id"] for h in arsiv}
    son_basliklar = [normal_baslik(h.get("baslik_ozgun") or h["baslik"]) for h in arsiv
                     if iso_oku(h["tarih"]) > simdi - timedelta(days=4)]
    adaylar, durumlar = [], []
    for k in kaynaklar:
        if k.get("aktif", True) is False:
            continue
        d = dict(durum_eski.get(k["ad"], {}))
        if gunluk_atla(k, d, simdi):      # günde bir kez istenen kaynak (rakip sitesi) bugün zaten okundu
            d.update({"ad": k["ad"], "tur": k["tur"], "son_yeni": 0})
            durumlar.append(d)
            continue
        d.update({"ad": k["ad"], "tur": k["tur"], "son_deneme": iso(simdi)})
        yedek_notu = ""
        try:
            if k.get("robots") and not robots_izin(k["url"]):
                raise PermissionError("robots.txt bu sayfanın otomatik okunmasına izin vermiyor; kaynak atlandı")
            if k["tur"] == "sayfa_izle":
                sayfa_gorulen = set(gorulen_kayit.get("sayfalar", {}).get(k["ad"], []))
                ilk_kez = k["ad"] not in gorulen_kayit.get("sayfalar", {})
                ham, bulunan = oku_sayfa(k, sayfa_gorulen)
                eski_sira = gorulen_kayit.get("sayfalar", {}).get(k["ad"], [])
                yeni_sira = eski_sira + [b for b in dict.fromkeys(bulunan) if b not in sayfa_gorulen]
                gorulen_kayit.setdefault("sayfalar", {})[k["ad"]] = yeni_sira[-3000:]
                if ilk_kez:
                    ham = []  # ilk çalışmada mevcut bağlantıları sadece kaydet, listeyi doldurma
            else:
                ham, yedek_notu = oku_besleme(k)
            yeni = 0
            # Google'da arama penceresi kadar geriye bak (TR 7, EN 2, kaynakta "gun" varsa o; pazartesi +2);
            # diğerlerinde 3 gün (pazartesi 5: cuma 17:00'den sonraki haberler).
            pazartesi = ortak.SIMDI.weekday() == 0
            en_eski_gun = arama_penceresi(k) + 1 if k["tur"] == "google_news" else (5 if pazartesi else 3)
            en_eski_gun = max(en_eski_gun, 3)
            for h in ham:
                hid = kimlik(h["url"], h["baslik_ozgun"])
                if hid in mevcut_id or hid in gorulen:
                    continue
                if h["tarih"] < simdi - timedelta(days=en_eski_gun):
                    continue
                if haric_mi(h["baslik_ozgun"], k.get("haric")):
                    continue
                nb = normal_baslik(h["baslik_ozgun"])
                if any(difflib.SequenceMatcher(None, nb, b).ratio() > 0.85 for b in son_basliklar):
                    gorulen.add(hid)
                    gorulen_sira.append(hid)
                    continue
                son_basliklar.append(nb)
                mevcut_id.add(hid)
                h.update({"id": hid, "dil": k.get("dil", "tr"), "kaynakTuru": k.get("kaynak_turu", "haber"),
                          "kaynak_tur": k["tur"], "kaynak_listesi": k["ad"],
                          "ham_baslik": h.pop("baslik_ozgun"), "ham_metin": h.pop("aciklama")})
                adaylar.append(h)
                yeni += 1
            d.update({"son_basarili": iso(simdi), "son_hata": "", "son_yeni": yeni, "not": yedek_notu})
            log(f"{k['ad']}: {len(ham)} kayıt, {yeni} yeni")
        except Exception as e:
            d.update({"son_hata": f"{type(e).__name__}: {str(e)[:160]}", "son_yeni": 0})
            log(f"HATA {k['ad']}: {e}")
        durumlar.append(d)
    return adaylar, durumlar


def calistir():
    simdi = ortak.SIMDI
    ayar = ayar_oku()
    arsiv_gun = int(ayar.get("arsiv_gun", 30))
    izleme = [str(x) for x in ayar.get("izleme_listesi", [])]

    arsiv = ortak.oku_json("haberler.json", {}).get("haberler", [])
    durum_eski = {k["ad"]: k for k in ortak.oku_json("kaynak_durumu.json", {}).get("kaynaklar", [])}
    gorulen_kayit = ortak.oku_json("gorulen.json", {"idler": [], "sayfalar": {}})
    gorulen_sira = list(gorulen_kayit.get("idler", []))  # eskiden yeniye
    gorulen = set(gorulen_sira)
    sinir = simdi - timedelta(days=arsiv_gun)

    # eski haberleri at, manuel kayıtlar her çalışmada csv'den yeniden okunur
    arsiv = [h for h in arsiv if not h.get("manuel") and iso_oku(h["tarih"]) > sinir]
    adaylar, durumlar = adaylari_topla(ayar.get("kaynaklar", []), arsiv, durum_eski, gorulen, gorulen_sira, gorulen_kayit)

    # Aynı olayı anlatan haberleri birleştir (YZ kotası tekrarlara harcanmasın)
    son_arsiv = [h for h in arsiv if iso_oku(h["tarih"]) > simdi - timedelta(days=OLAY_GUN + 1)]
    emilen = olay_birlestir(adaylar + son_arsiv)
    if emilen:
        for h in adaylar:
            if h["id"] in emilen and h["id"] not in gorulen:
                gorulen.add(h["id"])
                gorulen_sira.append(h["id"])
        adaylar = [h for h in adaylar if h["id"] not in emilen]
        arsiv = [h for h in arsiv if h["id"] not in emilen]
        log(f"Aynı olay: {len(emilen)} haber başka bir haberin altına alındı")

    yz = YZ()
    islenen = zenginlestir(adaylar, ayar, yz)

    # daha önce YZ olmadan etiketlenmiş son 3 günün haberlerini (en fazla 30) yeniden dene
    if not yz.kapali:
        yz_yok = yz_istemeyenler(ayar)
        bekleyen = [h for h in arsiv if not h.get("ai") and h.get("ham_baslik") and h.get("kaynak_listesi") not in yz_yok
                    and iso_oku(h["tarih"]) > simdi - timedelta(days=3)][:30]
        sonuclar = yz_etiketle(bekleyen, yz)
        silinecek = set()
        for h in bekleyen:
            if h["id"] in sonuclar and not yz_uygula(h, sonuclar[h["id"]]):
                silinecek.add(h["id"])
        arsiv = [h for h in arsiv if h["id"] not in silinecek]
        if sonuclar:
            log(f"Önceden etiketlenemeyen {len(sonuclar)} haber YZ ile yeniden işlendi")
    tutulan = {h["id"] for h in islenen}
    for h in adaylar:
        # YZ'nin değerlendirmediği (anahtar yok, kota, 503) ve anahtar kelimeye takılıp atılan haber "görüldü" sayılmaz;
        # sonraki çalışmada yapay zekâ ile yeniden değerlendirilir. YZ "ilgisiz" dediyse görüldü sayılır.
        if h["id"] not in tutulan and h["id"] not in yz.degerlendirilen:
            continue
        if h["id"] not in gorulen:
            gorulen.add(h["id"])
            gorulen_sira.append(h["id"])

    for h in islenen:
        h["tarih"] = iso(h["tarih"])
        h["eklendi"] = iso(simdi)
        h["manuel"] = False
        h.pop("kaynak_tur", None)
    elle = {m["id"]: m for m in oku_manuel(str(ayar.get("manuel_csv_url") or "").strip())}  # aynı satır iki kez gelirse tek say
    haberler = islenen + arsiv + [m for m in elle.values() if iso_oku(m["tarih"]) > sinir]
    # İkinci tur: YZ Türkçe başlık verdikten sonra Türkçe-İngilizce eşleri de yakalanır
    emilen2 = olay_birlestir(haberler)
    if emilen2:
        haberler = [h for h in haberler if h["id"] not in emilen2]
        log(f"Aynı olay (2. tur): {len(emilen2)} haber birleştirildi")
    emilen.update(emilen2)
    for h in haberler:
        h["izleme"] = izleme_eslesmeleri(h, izleme)
        h.setdefault("benzerler", [])
    puanlari_uygula(haberler, ayar)   # sektör, firma, 4 ölçütlü puan (elle düzeltilenler kilitli)
    haberler.sort(key=lambda h: h["tarih"], reverse=True)

    kaynak_sagligi(durumlar, haberler)
    kurlar = kurlari_guncelle(ortak.oku_json("kurlar.json", {}))
    emtia = emtia_guncelle(ayar.get("emtia", []), ortak.oku_json("emtia.json", {}), str(ayar.get("pink_sheet_url") or ""))
    ozet = gunun_ozeti(haberler, ortak.oku_json("ozet.json", {}), yz)
    for m in ozet.get("maddeler", []):  # birleşen haberlerin id'leri ana karta yönlensin
        m["haber_idleri"] = list(dict.fromkeys(eslesme_coz(emilen, i) for i in m.get("haber_idleri") or []))

    hepsini_yaz(haberler, kurlar, emtia, ozet, durumlar, yz, gorulen_sira, gorulen_kayit.get("sayfalar", {}))
    ortak.yaz_json("enflasyon.json", enflasyon_guncelle(ortak.oku_json("enflasyon.json", {})))   # TÜFE, Yİ-ÜFE (TCMB)
    ortak.yaz_json("site_ayar.json", site_ayari(ayar))
    log(f"Bitti: {len(islenen)} yeni haber, toplam {len(haberler)}")


def main():
    p = argparse.ArgumentParser(description="Kauçuk Gündemi — haber ve kur toplayıcı.\n\n" + (__doc__ or ""),
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--demo", action="store_true", help="internet/API olmadan tests/fixtures ile çalıştır")
    p.add_argument("--veri", help="çıktı klasörü (varsayılan: data/)")
    p.add_argument("--fixture", help="demo modda örnek dosyaların klasörü (varsayılan: tests/fixtures)")
    a = p.parse_args()
    ortak.DEMO = a.demo
    if a.fixture:
        ortak.FIXTURE = Path(a.fixture).resolve()
    if a.veri:
        ortak.VERI = Path(a.veri).resolve()
    calistir()
