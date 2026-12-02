"""Haber puanlama (etki, ölçek, zaman, kesinlik; her biri 0-3), sektör ve firma etiketi, rakip kaynakları.

Kurallar puanlama.yaml'da (kod bilmeden düzenlenir). Elle düzeltme puan_duzeltme.csv'de; oradaki puan kilitlenir.
Puanlama tek bir arayüzden geçer (Puanlayici.puanla): ileride yapay zekâ ile puanlamaya geçmek için yalnızca
yeni bir puanlayıcı yazmak yeter; akış ve site değişmez.
"""
from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
from typing import Protocol
from urllib import robotparser
from urllib.parse import urlparse

import yaml

from kg import ortak
from kg.ortak import iso_oku, kelime_var, kucuk, log, metin_al

OLCUTLER = ("etki", "olcek", "zaman", "kesinlik")
TR = timezone(timedelta(hours=3))
RAKIP_KELIMELERI = "(fabrika OR fiyat OR kapasite OR yatırım OR plant OR price OR capacity OR acquisition)"


def kurallari_oku() -> dict:
    """puanlama.yaml. Dosya yok ya da bozuksa boş kural (her ölçüt varsayılan 1) döner; çalışma durmaz."""
    try:
        return yaml.safe_load((ortak.KOK / "puanlama.yaml").read_text(encoding="utf-8")) or {}
    except Exception as e:
        log(f"UYARI: puanlama.yaml okunamadı ({e}); varsayılan puanlar kullanılıyor")
        return {}


def karar(toplam: int, esikler: dict, etki: int = 3) -> str:
    """kritik_en_az_etki: bizi doğrudan ilgilendirmeyen (etki düşük) haber toplamı yüksek olsa da Kritik olmaz."""
    if toplam >= int(esikler.get("kritik", 9)) and etki >= int(esikler.get("kritik_en_az_etki", 0)):
        return "kritik"
    return "izle" if toplam >= int(esikler.get("izle", 6)) else "gec"


def _metin(h: dict) -> str:
    return kucuk(" ".join(str(h.get(a) or "") for a in ("baslik", "baslik_ozgun", "ham_baslik", "ozet")))


def _firma_adlari(r: dict) -> list[str]:
    return [str(a) for a in (r.get("arama_adlari") or [r.get("firma")]) if a]


class Puanlayici(Protocol):
    def puanla(self, haber: dict) -> dict: ...


class KuralPuanlayici:
    """Kelime kurallarıyla puanlar (puanlama.yaml)."""

    def __init__(self, kurallar: dict, sektorler: dict, rakipler: list[dict]):
        self.kurallar = kurallar or {}
        self.sektor_kelimeleri = [str(w) for s in (sektorler or {}).values() for w in (s or {}).get("kelimeler") or []]
        self.firmalar = [a for r in rakipler or [] for a in _firma_adlari(r)]

    def _genislet(self, liste) -> list[str]:
        kelimeler = []
        for w in liste or []:
            w = str(w)
            kelimeler += self.firmalar if w == "@firmalar" else self.sektor_kelimeleri if w == "@sektor" else [w]
        return [w for w in kelimeler if w.strip()]

    def _olcut(self, ad: str, metin: str) -> int:
        tanim = self.kurallar.get(ad) or {}
        for kural in tanim.get("kurallar") or []:
            # "ve": kural yalnızca bu listeden de bir kelime geçerse tutar (ör. sektör kelimesi + "fabrika")
            if any(kelime_var(w, metin) for w in self._genislet(kural.get("kelimeler"))) and (
                    not kural.get("ve") or any(kelime_var(w, metin) for w in self._genislet(kural["ve"]))):
                return max(0, min(3, int(kural.get("puan", 0))))
        return max(0, min(3, int(tanim.get("varsayilan", 1))))

    def puanla(self, haber: dict) -> dict:
        metin = _metin(haber)
        p = {o: self._olcut(o, metin) for o in OLCUTLER}
        p["toplam"] = sum(p[o] for o in OLCUTLER)
        p["karar"] = karar(p["toplam"], self.kurallar.get("esikler") or {}, p["etki"])
        return p


def duzeltmeleri_oku() -> dict[str, dict]:
    """puan_duzeltme.csv: url,etki,olcek,zaman,kesinlik. Hatalı satır atlanır."""
    p = ortak.KOK / "puan_duzeltme.csv"
    if not p.exists():
        return {}
    sonuc = {}
    metin = p.read_bytes().decode("utf-8-sig", errors="replace")
    ilk = metin.splitlines()[:1]
    ayirici = ";" if ilk and ilk[0].count(";") > ilk[0].count(",") else ","
    for i, s in enumerate(csv.DictReader(metin.splitlines(), delimiter=ayirici), start=2):
        s = {metin_al(k).lower(): metin_al(v) for k, v in s.items() if k}
        try:
            puanlar = {o: max(0, min(3, int(s[o]))) for o in OLCUTLER}
        except (KeyError, ValueError):
            log(f"UYARI: puan_duzeltme.csv satır {i} atlandı (url ve 0-3 arası dört puan gerekli)")
            continue
        if s.get("url"):
            sonuc[s["url"]] = puanlar
    return sonuc


def sektor_bul(h: dict, sektorler: dict, kaynak_sektor: dict) -> str:
    """Önce elle yazılan, sonra kaynağın sektörü (kaynaklar.yaml > sektor), yoksa en çok kelimesi geçen sektör.
    Haber kaynağın sektörünü hiç anmıyor ama başka bir sektörün kelimesini içeriyorsa o sektör seçilir
    (ör. "ağır ticari araç" aramasından gelen binek otomobil satış haberi otomotive yazılır)."""
    elle = kucuk(metin_al(h.get("sektor_elle")))
    if elle:   # manuel.csv: sektör kodu (madencilik) ya da adı (Madencilik) yazılabilir
        for k, s in (sektorler or {}).items():
            if elle in (kucuk(k), kucuk(str((s or {}).get("ad") or ""))):
                return k
    metin = _metin(h)
    puan = {k: sum(len(str(w)) for w in (s or {}).get("kelimeler") or [] if kelime_var(str(w), metin))
            for k, s in (sektorler or {}).items()}
    en_iyi = max(puan, key=puan.get) if puan and max(puan.values()) > 0 else ""
    kaynak = kaynak_sektor.get(h.get("kaynak_listesi"))
    if kaynak in (sektorler or {}) and (puan.get(kaynak, 0) > 0 or not en_iyi):
        return kaynak
    return en_iyi


def firma_bul(h: dict, rakipler: list[dict]) -> str:
    if h.get("firma_elle"):
        return h["firma_elle"]
    metin = _metin(h)
    for r in rakipler or []:
        if any(kelime_var(a, metin) for a in _firma_adlari(r)):
            return str(r.get("firma", ""))
    return ""


def puanlari_uygula(haberler: list[dict], ayar: dict, puanlayici: Puanlayici | None = None) -> None:
    """Her habere sektor, firma ve puan yazar. Elle düzeltilen puan kilitlidir. Her çalışmada yeniden hesaplanır
    (kurallar değişince eski haberler de güncellenir)."""
    sektorler, rakipler = ayar.get("sektorler") or {}, ayar.get("rakipler") or []
    kurallar = kurallari_oku()
    puanlayici = puanlayici or KuralPuanlayici(kurallar, sektorler, rakipler)
    kaynak_sektor = {k["ad"]: k.get("sektor") for k in ayar.get("kaynaklar", []) if k.get("sektor")}
    kaynak_firma = {k["ad"]: k.get("firma") for k in ayar.get("kaynaklar", []) if k.get("firma")}
    duzeltme = duzeltmeleri_oku()
    for h in haberler:
        h["sektor"] = sektor_bul(h, sektorler, kaynak_sektor)
        h["firma"] = firma_bul(h, rakipler) or kaynak_firma.get(h.get("kaynak_listesi"), "")
        elle = duzeltme.get(h.get("url", ""))
        if elle:
            p = dict(elle)
            p["toplam"] = sum(p[o] for o in OLCUTLER)
            p["karar"] = karar(p["toplam"], kurallar.get("esikler") or {}, p["etki"])
            p["kilitli"] = True
        else:
            p = dict(puanlayici.puanla(h))
            p["kilitli"] = False
        h["puan"] = p


def haric_mi(baslik: str, kelimeler: list) -> bool:
    m = kucuk(baslik or "")
    return any(kelime_var(str(w), m) for w in kelimeler or [] if str(w).strip())


def rakip_kaynaklari(rakipler: list[dict]) -> list[dict]:
    """kaynaklar.yaml > rakipler -> kaynak listesi: Google Haberler sorgusu, varsa RSS, varsa basın sayfası (günde 1)."""
    sonuc = []
    for r in rakipler or []:
        if not isinstance(r, dict) or not metin_al(r.get("firma")):
            continue
        firma, dil = metin_al(r["firma"]), r.get("dil", "tr")
        adlar = " OR ".join(f'"{a}"' for a in _firma_adlari(r))
        ortak_alan = {"firma": firma, "dil": dil, "sektor": r.get("sektor")}
        sonuc.append({"ad": f"Rakip: {firma} (Google Haberler)", "tur": "google_news", "sorgu": f"({adlar}) {RAKIP_KELIMELERI}",
                      "kaynak_turu": "haber", "gun": 7, **ortak_alan})
        if metin_al(r.get("rss_url")):
            sonuc.append({"ad": f"Rakip: {firma} (site RSS)", "tur": "rss", "url": r["rss_url"], "kaynak_turu": "web", **ortak_alan})
        if metin_al(r.get("basin_sayfasi_url")):
            sonuc.append({"ad": f"Rakip: {firma} (basın sayfası)", "tur": "sayfa_izle", "url": r["basin_sayfasi_url"],
                          "kaynak_turu": "web", "siklik": "gunluk", "robots": True, **ortak_alan})
    return sonuc


def gunluk_atla(kaynak: dict, durum: dict, simdi: datetime) -> bool:
    """siklik: gunluk olan kaynak bugün (TR saatiyle) başarıyla çalıştıysa tekrar istenmez (rakip sitesine günde 1 istek)."""
    if kaynak.get("siklik") != "gunluk" or not durum.get("son_basarili"):
        return False
    try:
        return iso_oku(durum["son_basarili"]).astimezone(TR).date() == simdi.astimezone(TR).date()
    except Exception:
        return False


def robots_izin(url: str) -> bool:
    """Sayfanın robots.txt'si botlara izin veriyor mu? robots.txt okunamazsa izinli sayılır (standart davranış)."""
    if ortak.DEMO:
        return True
    p = urlparse(url)
    rp = robotparser.RobotFileParser()
    try:
        rp.parse(ortak.getir(f"{p.scheme}://{p.netloc}/robots.txt").decode("utf-8", errors="replace").splitlines())
    except Exception:
        return True
    return rp.can_fetch(ortak.UA.get("User-Agent", "*"), url)
