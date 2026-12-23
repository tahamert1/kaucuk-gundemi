"""Aynı olayı anlatan haberleri tek kartta birleştirme.

Aynı olay farklı sitelerde farklı başlıklarla çıkar ("330 milyon dolarlık petrokimya tesisi açıldı" x 12).
Başlıkların anlamlı kelimeleri (Türkçe ekler için ilk 5 harf) karşılaştırılır. Eşikler 30.11.2026 canlı verisiyle ayarlandı.
Genel sektör kelimeleri sayılmaz: yoksa "rubber prices rise" ile "rubber prices fall" aynı olay sanılır.
"""
from __future__ import annotations

import re
from datetime import datetime

from kg.ortak import HARF, iso, iso_oku, kelime_var, kucuk

OLAY_DURAK = {
    "için", "olan", "olarak", "daha", "yeni", "ilk", "büyük", "gibi", "kadar", "sonra", "oldu", "belli", "nasıl",
    "türkiye", "türk", "with", "from", "that", "this", "after", "over", "into", "says", "will", "have", "their",
    "about", "more", "than", "what", "which", "amid", "year", "week",
    "kauçuk", "kauçuğ", "rubber", "natural", "doğal", "sentetik", "synthetic", "fiyat", "fiyatları", "price", "prices",
    "lastik", "tire", "tires", "tyre", "tyres", "market", "piyasa", "sektör", "sektörü", "sector", "otomotiv",
    "automotive", "industry", "sanayi",
    "asgari", "ücret",   # 23.12.2026: karar haberi, yalnızca bu iki kelime ortak diye bir banka tahmininin altına girmişti
    # aylık rapor kelimeleri: "Europe car sales in October" ile "Skoda leads EV sales in October" aynı olay değil
    "sales", "satış", "satışları", "ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül",
    "ekim", "kasım", "aralık", "january", "february", "march", "april", "june", "july", "august", "september",
    "october", "november", "december",
}
OLAY_DURAK = {kucuk(w) for w in OLAY_DURAK}  # metin de kucuk() ile karşılaştırılıyor (ı→i)
OLAY_DURAK_KOK = {w[:5] for w in OLAY_DURAK if len(w) >= 5}
OLAY_GUN = 3  # en fazla bu kadar gün arayla çıkan haberler aynı olay sayılabilir

# Aynı kararın çok farklı başlıklarla yazıldığı konular: başlıkta her grubun birinden bir kelime geçen haberler
# (OLAY_GUN içinde) aynı olaydır. 17.12.2026: akaryakıt ÖTV kararı 10 ayrı kart olmuştu.
KONULAR = {
    "akaryakit_otv": [["ötv", "özel tüketim vergisi"], ["akaryakıt", "benzin", "motorin", "mazot"]],
    "asgari_ucret": [["asgari ücret"], [   # ikinci liste puanlama.yaml > asgari_ucret_karari ile aynı kalmalı
        "ücret belli oldu", "ücreti belli oldu", "zammı belli oldu", "maliyeti belli oldu",
        "ücret açıklandı", "ücreti açıkladı", "zammı açıklandı", "maliyeti açıklandı", "TL oldu", "lira oldu",
        "TL olarak belirlendi", "lira olarak belirlendi", "TL olarak açıklandı", "lira olarak açıklandı",
        "TL'ye yükseldi", "liraya yükseldi", "TL'ye çıktı", "liraya çıktı", "zam yapıldı"]],
}
# Haftalarca yazılan kararlar: yeni yazı yeni kart (ve yeni anlık mail) olmasın diye daha uzun süre aynı olay sayılır.
KONU_GUN = {"asgari_ucret": 45}


def konu(baslik: str) -> str | None:
    b = kucuk(baslik or "")
    for ad, gruplar in KONULAR.items():
        if all(any(kelime_var(w, b) for w in grup) for grup in gruplar):
            return ad
    return None


def olay_kelimeleri(baslik: str) -> frozenset:
    b = re.sub(r"['’]\w*", "", kucuk(baslik or "").replace("’", "'"))
    sonuc = set()
    for w in re.findall(rf"[0-9{HARF}]+", b):
        if w in OLAY_DURAK or w[:5] in OLAY_DURAK_KOK:
            continue
        if len(w) >= 4 or (w.isdigit() and len(w) >= 2):
            sonuc.add(w[:5])
    return frozenset(sonuc)


def ayni_olay(a: frozenset, b: frozenset) -> bool:
    ortak = len(a & b)
    if ortak < 2:
        return False
    j = ortak / len(a | b)
    return j >= 0.3 or (ortak >= 3 and j >= 0.2 and ortak / min(len(a), len(b)) >= 0.6)


def _tarih(h: dict) -> datetime:
    return h["tarih"] if isinstance(h["tarih"], datetime) else iso_oku(h["tarih"])


def _ana_puani(h: dict) -> tuple:
    """Kümenin ana kartı: sitede zaten yayımlanmış > puanı yüksek > YZ etiketli > etkisi yüksek > özeti olan > Türkçe > ilk yayımlanan.
    Yayımlanmış olan önce gelir: yeni aday ilgisiz bulunup atılırsa arşivdeki haber kaybolmasın. Puan önce gelir:
    Kritik bir karar, aynı olay hakkındaki bir yorum haberinin altında kalıp İzle'ye düşmesin."""
    return (bool(h.get("eklendi")), (h.get("puan") or {}).get("toplam", 0), bool(h.get("ai")),
            {"yuksek": 3, "orta": 2, "dusuk": 1}.get(h.get("etki", ""), 0),
            bool(h.get("ozet") or h.get("ham_metin")), h.get("dil") == "tr", -_tarih(h).timestamp())


def olay_birlestir(haberler: list[dict]) -> dict[str, str]:
    """Aynı olayı anlatan haberleri tek kayıtta toplar: en iyi haber kalır, diğerleri "benzerler" listesine girer.
    Listeyi yerinde değiştirmez; dönüş: {emilen_id: ana_id}. Elle eklenen haberler birleştirilmez."""
    adaylar = [h for h in haberler if not h.get("manuel")]
    kelimeler, konular = [], []
    for h in adaylar:
        basliklar = {h.get("baslik"), h.get("ham_baslik"), h.get("baslik_ozgun")} - {None, ""}
        kelimeler.append([k for k in (olay_kelimeleri(b) for b in basliklar) if k])
        konular.append({k for k in (konu(b) for b in basliklar) if k})
    ust = list(range(len(adaylar)))

    def kok(i):
        while ust[i] != i:
            ust[i] = ust[ust[i]]
            i = ust[i]
        return i

    for i in range(len(adaylar)):
        for j in range(i + 1, len(adaylar)):
            ortak_konu = konular[i] & konular[j]
            sinir = max([OLAY_GUN, *(KONU_GUN.get(k, OLAY_GUN) for k in ortak_konu)])
            if abs((_tarih(adaylar[i]) - _tarih(adaylar[j])).total_seconds()) > sinir * 86400:
                continue
            if bool(konular[i]) != bool(konular[j]):
                continue   # karar haberi, arşivdeki bir yorum ya da tahmin haberinin altına girmesin
            if ortak_konu or any(ayni_olay(a, b) for a in kelimeler[i] for b in kelimeler[j]):
                ust[kok(j)] = kok(i)
    kumeler: dict[int, list[dict]] = {}
    for i, h in enumerate(adaylar):
        kumeler.setdefault(kok(i), []).append(h)
    eslesme: dict[str, str] = {}
    for kume in kumeler.values():
        if len(kume) < 2:
            continue
        kume.sort(key=_ana_puani, reverse=True)
        ana, digerleri = kume[0], kume[1:]
        benzer = list(ana.get("benzerler") or [])
        for h in digerleri:
            benzer.append({"baslik": h.get("baslik") or h.get("ham_baslik") or "", "url": h["url"],
                           "kaynakAdi": h.get("kaynakAdi", ""), "dil": h.get("dil", ""), "tarih": iso(_tarih(h)),
                           "kaynak_listesi": h.get("kaynak_listesi", "")})
            benzer.extend(h.get("benzerler") or [])
            eslesme[h["id"]] = ana["id"]
        gorulen_url, temiz = {ana["url"]}, []
        for b in benzer:
            if b.get("url") and b["url"] not in gorulen_url:
                gorulen_url.add(b["url"])
                temiz.append(b)
        ana["benzerler"] = temiz[:20]
    return eslesme


def eslesme_coz(eslesme: dict[str, str], hid: str) -> str:
    """Zincirleme birleşmede (a→b, b→c) son ana kaydı bulur."""
    gorulen = set()
    while hid in eslesme and hid not in gorulen:
        gorulen.add(hid)
        hid = eslesme[hid]
    return hid
