"""Müdüre e-posta: akşam özeti ve anlık uyarı (kaynaklar.yaml > posta).

- Akşam özeti: hafta içi, TR saatiyle `aksam_saati`nden sonraki ilk çalışmada günde bir kez. Günün özeti (YZ),
  son 24 saatin Kritik haberleri, kurlar + Brent, yeni gelen aylık/lisanslı veri ve enflasyon.
- Anlık uyarı: diğer çalışmalarda kur/Brent büyük hareketi ya da en yüksek puanlı haber. Aynı madde bir kez gider.
- Haftalık özet: haftada bir (salı akşam çalışması) ayrı alıcıya (KG_POSTA_HAFTALIK_ALICI); #giris bağlantısı içermez.
- Gönderim Gmail SMTP ile (Secrets: KG_POSTA_KULLANICI, KG_POSTA_SIFRE, KG_POSTA_ALICI). Ayar yoksa hiçbir şey
  gönderilmez ve "gönderildi" sayılmaz.
Lisanslı değerler YALNIZCA mail gövdesine girer: loga, data/'ya ya da issue'ya yazılmaz (depo ve loglar herkese açık).
Durum: data/posta_durumu.json (yalnızca anahtar ve tarih; yayınlanmaz). Hiçbir koşulda hata fırlatmaz.
"""
from __future__ import annotations

import html
import os
import smtplib
import ssl
from datetime import date, timedelta
from email.message import EmailMessage
from urllib.parse import quote

from kg import ortak
from kg.kontrol import _sayi, gostergeler
from kg.ortak import iso, iso_oku, log

TR = timedelta(hours=3)          # Türkiye yaz saati uygulamıyor: UTC+3
BRENT = "DCOILBRENTEU"
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
VARSAYILAN = {"aktif": True, "site_url": "", "aksam_saati": 16, "ozet_haber_sayisi": 10,
              "ozet_esik": {"kur": 1, "brent": 1, "diger": 1}, "anlik_esik": {"kur": 3, "brent": 5},
              "anlik_haber_puan": 12, "haftalik_gun": 1, "haftalik_haber_sayisi": 10}   # haftalik_gun: 0 pazartesi, 1 salı


def ayarlar(ayar: dict) -> dict:
    p = dict(VARSAYILAN)
    p.update({k: v for k, v in (ayar.get("posta") or {}).items() if v is not None})
    for k in ("ozet_esik", "anlik_esik"):
        p[k] = {**VARSAYILAN[k], **(p.get(k) or {})}
    return p


def _tr_tarih(s: str) -> str:
    """'2026-12-14' -> '14 Aralık 2026'; '2026-11' -> 'Kasım 2026'."""
    parca = s[:10].split("-")
    if len(parca) == 2:
        return f"{AYLAR[int(parca[1]) - 1]} {parca[0]}"
    return f"{int(parca[2])} {AYLAR[int(parca[1]) - 1]} {parca[0]}"


def _degisim(seri: list) -> tuple[str, float, str, float, float | None] | None:
    """(önceki tarih, önceki değer, son tarih, son değer, % değişim) — en az iki nokta gerekir."""
    if not seri or len(seri) < 2:
        return None
    (t0, v0), (t1, v1) = seri[-2], seri[-1]
    if v0 is None or v1 is None:
        return None
    return t0, v0, t1, v1, ((v1 / v0 - 1) * 100 if v0 else None)


def _yuzde(d: float | None) -> str:
    return "—" if d is None else f"%{'+' if d >= 0 else '-'}{_sayi(abs(d), 2)}"


# ------------------------------------------------------------------ içerik
def fiyat_satirlari(p: dict, kurlar: dict, emtia: dict, ozel_veri: dict | None, durum: dict) -> tuple[list[dict], set[str]]:
    """Akşam özetinin fiyat tablosu. Dönüş: (satırlar, raporlanan anahtarlar).

    Kurlar ve Brent her gün listelenir (eşik aşan vurgulu). Aylık hammaddeler yalnızca yeni veri geldiğinde ve değişim
    `diger` eşiğini aşınca listelenir. Lisanslı seriler burada değil, `lisansli_yeni_degerler` ile ayrı bölümde.
    """
    g = gostergeler(kurlar, emtia, ozel_veri)
    kur_kodlari = [x["kod"] for x in (kurlar or {}).get("kurlar", [])]
    raporlanan = set((durum or {}).get("gonderilen", {}))
    satirlar, anahtarlar = [], set()
    for kod in kur_kodlari + [BRENT]:
        x, d = g.get(kod), _degisim((g.get(kod) or {}).get("seri"))
        if not x or not d:
            continue
        esik = p["ozet_esik"]["kur" if kod in kur_kodlari else "brent"]
        satirlar.append({"ad": x["ad"], "birim": x["birim"], "tarih": d[2], "deger": _sayi(d[3], x["ondalik"]),
                         "degisim": _yuzde(d[4]), "vurgu": d[4] is not None and abs(d[4]) >= esik, "lisansli": False})
    for kod, x in g.items():
        if kod in kur_kodlari or kod == BRENT or x["lisansli"]:
            continue
        d = _degisim(x["seri"])
        anahtar = f"ozet:{kod}:{d[2] if d else ''}"
        if not d or anahtar in raporlanan or d[4] is None or abs(d[4]) < p["ozet_esik"]["diger"]:
            continue
        anahtarlar.add(anahtar)
        satirlar.append({"ad": x["ad"], "birim": x["birim"], "tarih": d[2], "deger": _sayi(d[3], x["ondalik"]),
                         "degisim": _yuzde(d[4]), "vurgu": True, "lisansli": x["lisansli"]})
    return satirlar, anahtarlar


def lisansli_yeni_degerler(ozel_veri: dict | None, durum: dict) -> tuple[list[dict], set[str]]:
    """Lisanslı fiyat dosyası elle güncellendiyse (fiyat_guncelle.py) o güncellemede eklenen/değişen değerler.
    Eşik yok, artış/düşüş uyarısı yok: akşam özetinde bir kez "yeni değerler" olarak gider. Değişim bir önceki noktaya göre."""
    guncelleme = (ozel_veri or {}).get("guncelleme", "")
    anahtar = f"ozet:ozel:{guncelleme}"
    if not guncelleme or anahtar in set((durum or {}).get("gonderilen", {})):
        return [], set()
    satirlar = []
    for s in ozel_veri.get("seriler", []):
        seri = s.get("seri") or []
        for tarih in s.get("degisen") or []:
            i = next((j for j, (t, _) in enumerate(seri) if t == tarih), None)
            if i is None:
                continue
            v1, v0 = seri[i][1], (seri[i - 1][1] if i > 0 else None)
            satirlar.append({"ad": s.get("ad", s["kod"]), "birim": s.get("birim", ""),
                             "donem": _tr_tarih(tarih[:7] if s.get("siklik") == "aylık" else tarih),
                             "deger": _sayi(v1, 2), "degisim": _yuzde((v1 / v0 - 1) * 100 if v0 else None)})
    return satirlar, ({anahtar} if satirlar else set())


def enflasyon_satirlari(enf: dict, durum: dict) -> tuple[list[str], set[str]]:
    """Yeni ay enflasyon verisi geldiyse (daha önce raporlanmadıysa) satırlar."""
    raporlanan = set((durum or {}).get("gonderilen", {}))
    satirlar, anahtarlar = [], set()
    for k in (enf or {}).get("kalemler", []):
        if not k.get("ay") or k.get("yillik") is None:
            continue
        anahtar = f"ozet:ENF:{k['kod']}:{k['ay']}"
        if anahtar in raporlanan:
            continue
        anahtarlar.add(anahtar)
        satirlar.append(f"{k['ad']} {_tr_tarih(k['ay'])}: yıllık %{_sayi(k['yillik'], 2)}"
                        + (f" (önceki ay %{_sayi(k['onceki_yillik'], 2)})" if k.get("onceki_yillik") is not None else "")
                        + (f", aylık %{_sayi(k['aylik'], 2)}" if k.get("aylik") is not None else ""))
    return satirlar, anahtarlar


def kritik_haberler(haberler: dict, saat: int = 24) -> list[dict]:
    sinir = ortak.SIMDI - timedelta(hours=saat)
    secilen = [h for h in (haberler or {}).get("haberler", [])
               if (h.get("puan") or {}).get("karar") == "kritik" and iso_oku(h.get("eklendi") or h["tarih"]) > sinir]
    return sorted(secilen, key=lambda h: (-(h.get("puan") or {}).get("toplam", 0), h.get("eklendi", "")))


def anlik_maddeler(p: dict, kurlar: dict, emtia: dict, haberler: dict, durum: dict) -> tuple[list[str], list[dict], set[str]]:
    """Anlık uyarı: (fiyat satırları, haberler, anahtarlar). Daha önce gönderilenler atlanır."""
    g = gostergeler(kurlar, emtia, None)
    kur_kodlari = [x["kod"] for x in (kurlar or {}).get("kurlar", [])]
    gonderilen = set((durum or {}).get("gonderilen", {}))
    fiyatlar, anahtarlar = [], set()
    for kod in kur_kodlari + [BRENT]:
        x, d = g.get(kod), _degisim((g.get(kod) or {}).get("seri"))
        esik = p["anlik_esik"]["kur" if kod in kur_kodlari else "brent"]
        if not x or not d or d[4] is None or abs(d[4]) < esik:
            continue
        anahtar = f"anlik:{kod}:{d[2]}"
        if anahtar in gonderilen:
            continue
        anahtarlar.add(anahtar)
        fiyatlar.append(f"{x['ad']} {_tr_tarih(d[2])}: {_sayi(d[3], x['ondalik'])} {x['birim']} — önceki "
                        f"{_sayi(d[1], x['ondalik'])}, {_yuzde(d[4])}".replace("  ", " "))
    secilen = []
    sinir = ortak.SIMDI - timedelta(hours=24)
    for h in (haberler or {}).get("haberler", []):
        anahtar = f"anlik:haber:{h.get('id')}"
        if ((h.get("puan") or {}).get("toplam", 0) >= p["anlik_haber_puan"] and anahtar not in gonderilen
                and iso_oku(h.get("eklendi") or h["tarih"]) > sinir):
            anahtarlar.add(anahtar)
            secilen.append(h)
    return fiyatlar, secilen, anahtarlar


# ------------------------------------------------------------------ biçimleme
STIL_TD = "padding:6px 10px;border-bottom:1px solid #d9dedb;"
LISANS_ETIKET = " <span style='color:#5b6b63;font-size:12px'>(lisanslı)</span>"


def _haber_baslik(h: dict) -> str:
    """Tek satır başlık; elle eklenen LinkedIn gönderilerinde başlık çok uzun olabiliyor."""
    b = " ".join((h.get("baslik") or h.get("baslik_ozgun") or "").split())
    return b if len(b) <= 180 else b[:177].rstrip() + "…"


def _haber_html(h: dict) -> str:
    not_ = (h.get("etki_notu") or h.get("ozet") or "").strip()
    if len(not_) > 240:
        not_ = not_[:237].rstrip() + "…"
    yz = " <span style='color:#5b6b63;font-size:12px'>(YZ)</span>" if h.get("ai") and h.get("etki_notu") else ""
    puan = (h.get("puan") or {}).get("toplam")
    return (f"<li style='margin:0 0 10px'><a href='{html.escape(h.get('url', ''))}' style='color:#14532d;font-weight:600'>"
            f"{html.escape(_haber_baslik(h))}</a>"
            f"<br><span style='color:#5b6b63;font-size:13px'>{html.escape(h.get('kaynakAdi', ''))}"
            f"{f' · {puan}/12 puan' if puan is not None else ''}</span>"
            + (f"<br>{html.escape(not_)}{yz}" if not_ else "") + "</li>")


def _haber_metin(h: dict) -> str:
    not_ = (h.get("etki_notu") or h.get("ozet") or "").strip()[:240]
    satir = f"- {_haber_baslik(h)} ({h.get('kaynakAdi', '')})\n  {h.get('url', '')}"
    return satir + (f"\n  {not_}" if not_ else "")


def site_baglantisi(p: dict) -> str:
    """Site adresi; KG_MUDUR_PAROLA (Secrets) varsa hızlı giriş: "#giris=..." ile açılınca lisanslı fiyatlar kilitsiz gelir.
    "#" sonrası sunucuya gitmez, site okuyunca adres çubuğundan siler. Bu bağlantı yalnızca maile girer, loga asla."""
    site = p.get("site_url", "")
    parola = os.getenv("KG_MUDUR_PAROLA", "").strip()
    return f"{site}#giris={quote(parola, safe='')}" if site and parola else site


def _sarmal(baslik: str, govde: str, site: str) -> str:
    yazi = "Kauçuk Gündemi'ni aç (lisanslı fiyatlar açık)" if "#giris=" in site else "Kauçuk Gündemi'ni aç"
    alt = (f"<p style='margin-top:24px'><a href='{html.escape(site)}' style='color:#14532d'>{yazi} →</a></p>"
           if site else "")
    return ("<!DOCTYPE html><html lang='tr'><body style='margin:0;background:#f4f6f5'>"
            "<div style='max-width:680px;margin:0 auto;padding:20px;font-family:Arial,Helvetica,sans-serif;"
            "font-size:15px;line-height:1.5;color:#1d2421;background:#ffffff'>"
            f"<h1 style='font-size:20px;margin:0 0 4px'>{html.escape(baslik)}</h1>{govde}{alt}"
            "<p style='color:#5b6b63;font-size:12px;margin-top:20px'>Bu mail Kauçuk Gündemi tarafından otomatik "
            "gönderildi. YZ işaretli metinler yapay zekâ ile üretilmiştir.</p></div></body></html>")


def ozet_hazirla(p: dict, veri: dict, ozel_veri: dict | None, durum: dict,
                 anlik: tuple[list[str], list[dict]] = ([], [])) -> tuple[str, str, str, set[str]] | None:
    """Akşam özeti: (konu, düz metin, html, raporlanan anahtarlar). İçerik yoksa None."""
    fiyatlar, a1 = fiyat_satirlari(p, veri["kurlar"], veri["emtia"], ozel_veri, durum)
    enf, a2 = enflasyon_satirlari(veri["enflasyon"], durum)
    lisansli, a3 = lisansli_yeni_degerler(ozel_veri, durum)
    haberler = kritik_haberler(veri["haberler"])
    maddeler = [m.get("metin", "") for m in (veri["ozet"] or {}).get("maddeler", []) if m.get("metin")]
    if not (fiyatlar or enf or lisansli or haberler or maddeler or anlik[0]):
        return None
    gun = _tr_tarih((ortak.SIMDI + TR).date().isoformat())
    konu = f"Kauçuk Gündemi · {gun} akşam özeti" + (f" · {len(haberler)} kritik haber" if haberler else "")
    sayi = p["ozet_haber_sayisi"]
    h, m = [], [konu, ""]
    if anlik[0]:
        h.append("<h2 style='font-size:17px;margin:20px 0 6px;color:#9a1c1c'>Büyük fiyat hareketi</h2><ul>"
                 + "".join(f"<li><b>{html.escape(s)}</b></li>" for s in anlik[0]) + "</ul>")
        m += ["BÜYÜK FİYAT HAREKETİ", *[f"- {s}" for s in anlik[0]], ""]
    if maddeler:
        h.append("<h2 style='font-size:17px;margin:20px 0 6px'>Günün özeti <span style='color:#5b6b63;font-size:12px'>(YZ)</span>"
                 "</h2><ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in maddeler) + "</ul>")
        m += ["GÜNÜN ÖZETİ (YZ)", *[f"- {x}" for x in maddeler], ""]
    if haberler:
        h.append(f"<h2 style='font-size:17px;margin:20px 0 6px'>Günün kritik haberleri ({len(haberler)})</h2>"
                 "<ul style='padding-left:18px'>" + "".join(_haber_html(x) for x in haberler[:sayi]) + "</ul>"
                 + (f"<p>Sitede {len(haberler) - sayi} kritik haber daha var.</p>" if len(haberler) > sayi else ""))
        m += [f"GÜNÜN KRİTİK HABERLERİ ({len(haberler)})", *[_haber_metin(x) for x in haberler[:sayi]], ""]
    if fiyatlar:
        satir = "".join(
            f"<tr><td style='{STIL_TD}'>{html.escape(f['ad'])}{LISANS_ETIKET if f['lisansli'] else ''}</td>"
            f"<td style='{STIL_TD}text-align:right;white-space:nowrap'>{f['deger']} {html.escape(f['birim'])}</td>"
            f"<td style='{STIL_TD}text-align:right;white-space:nowrap;{'font-weight:700;color:#9a1c1c' if f['vurgu'] else ''}'>"
            f"{f['degisim']}</td><td style='{STIL_TD}color:#5b6b63;white-space:nowrap'>{_tr_tarih(f['tarih'])}</td></tr>"
            for f in fiyatlar)
        h.append("<h2 style='font-size:17px;margin:20px 0 6px'>Fiyatlar</h2>"
                 "<table style='border-collapse:collapse;width:100%;font-size:14px'>"
                 f"<tr style='color:#5b6b63;text-align:left'><th style='{STIL_TD}'>Gösterge</th>"
                 f"<th style='{STIL_TD}text-align:right'>Değer</th>"
                 f"<th style='{STIL_TD}text-align:right'>Değişim</th><th style='{STIL_TD}'>Tarih</th></tr>{satir}</table>"
                 "<p style='color:#5b6b63;font-size:12px'>Değişim bir önceki veriye göredir; kalın olanlar eşiği aştı. "
                 "Lisanslı veriler yalnızca şirket içi kullanım içindir.</p>")
        m += ["FİYATLAR", *[f"- {f['ad']}: {f['deger']} {f['birim']} ({f['degisim']}, {_tr_tarih(f['tarih'])})" for f in fiyatlar], ""]
    if lisansli:
        satir = "".join(
            f"<tr><td style='{STIL_TD}'>{html.escape(f['ad'])}</td><td style='{STIL_TD}white-space:nowrap'>{f['donem']}</td>"
            f"<td style='{STIL_TD}text-align:right;white-space:nowrap'>{f['deger']} {html.escape(f['birim'])}</td>"
            f"<td style='{STIL_TD}text-align:right;white-space:nowrap'>{f['degisim']}</td></tr>" for f in lisansli)
        h.append("<h2 style='font-size:17px;margin:20px 0 6px'>Lisanslı fiyatlar: yeni değerler</h2>"
                 "<table style='border-collapse:collapse;width:100%;font-size:14px'>"
                 f"<tr style='color:#5b6b63;text-align:left'><th style='{STIL_TD}'>Gösterge</th><th style='{STIL_TD}'>Dönem</th>"
                 f"<th style='{STIL_TD}text-align:right'>Değer</th><th style='{STIL_TD}text-align:right'>Önceki döneme göre</th>"
                 f"</tr>{satir}</table><p style='color:#5b6b63;font-size:12px'>Yalnızca şirket içi kullanım içindir.</p>")
        m += ["LİSANSLI FİYATLAR: YENİ DEĞERLER",
              *[f"- {f['ad']} {f['donem']}: {f['deger']} {f['birim']} ({f['degisim']})" for f in lisansli], ""]
    if enf:
        h.append("<h2 style='font-size:17px;margin:20px 0 6px'>Enflasyon (yeni veri)</h2><ul>"
                 + "".join(f"<li>{html.escape(x)}</li>" for x in enf) + "</ul>")
        m += ["ENFLASYON (YENİ VERİ)", *[f"- {x}" for x in enf], ""]
    if p.get("site_url"):
        m.append(f"Site: {site_baglantisi(p)}")
    return konu, "\n".join(m), _sarmal(konu, "".join(h), site_baglantisi(p)), a1 | a2 | a3


def anlik_hazirla(p: dict, fiyatlar: list[str], haberler: list[dict]) -> tuple[str, str, str]:
    parcalar = []
    if fiyatlar:
        parcalar.append("büyük fiyat hareketi")
    if haberler:
        parcalar.append(f"{len(haberler)} çok önemli haber")
    konu = "Kauçuk Gündemi uyarısı: " + " ve ".join(parcalar)
    h, m = [], [konu, ""]
    if fiyatlar:
        h.append("<h2 style='font-size:17px;margin:20px 0 6px;color:#9a1c1c'>Büyük fiyat hareketi</h2><ul>"
                 + "".join(f"<li><b>{html.escape(s)}</b></li>" for s in fiyatlar) + "</ul>")
        m += [*[f"- {s}" for s in fiyatlar], ""]
    if haberler:
        h.append("<h2 style='font-size:17px;margin:20px 0 6px'>Çok önemli haber</h2><ul style='padding-left:18px'>"
                 + "".join(_haber_html(x) for x in haberler) + "</ul>")
        m += [*[_haber_metin(x) for x in haberler], ""]
    if p.get("site_url"):
        m.append(f"Site: {site_baglantisi(p)}")
    return konu, "\n".join(m), _sarmal(konu, "".join(h), site_baglantisi(p))


# ------------------------------------------------------------------ gönderim
def posta_ayari(alici_degiskeni: str = "KG_POSTA_ALICI") -> tuple[str, str, list[str]] | None:
    k, s = os.getenv("KG_POSTA_KULLANICI", "").strip(), os.getenv("KG_POSTA_SIFRE", "").replace(" ", "").strip()
    alici = [a.strip() for a in os.getenv(alici_degiskeni, "").replace(";", ",").split(",") if a.strip()]
    if s and not s.isascii():
        log("UYARI: KG_POSTA_SIFRE içinde İngilizce harf olmayan karakter var (Google uygulama şifresi yalnızca a-z "
            "harflerinden oluşur); şifreyi yeniden girin")
    return (k, s, alici) if k and s and alici else None


def _giris(s, kullanici: str, sifre: str) -> None:
    """Gmail, smtplib'in varsayılan tek adımlı AUTH PLAIN girişinde bağlantıyı kesiyor (14.12.2026 denendi);
    adım adım AUTH LOGIN normal yanıt veriyor."""
    s.ehlo_or_helo_if_needed()
    s.user, s.password = kullanici, sifre
    s.auth("LOGIN", s.auth_login, initial_response_ok=False)


def gonder(konu: str, metin: str, html_govde: str, ayar: tuple[str, str, list[str]]) -> None:
    kullanici, sifre, alici = ayar
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = konu, f"Kauçuk Gündemi <{kullanici}>", ", ".join(alici)
    msg.set_content(metin)
    msg.add_alternative(html_govde, subtype="html")
    # Önce 465 (SSL); bağlantı koparsa 587 (STARTTLS). Hata mesajı aşamayı söyler, şifreyi asla içermez.
    hatalar = []
    for port in (465, 587):
        asama = "bağlantı"
        try:
            if port == 465:
                sunucu = smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30)
            else:
                sunucu = smtplib.SMTP("smtp.gmail.com", 587, timeout=30)
            with sunucu as s:
                if port == 587:
                    s.ehlo()
                    s.starttls(context=ssl.create_default_context())
                    s.ehlo()
                asama = "giriş"
                _giris(s, kullanici, sifre)
                asama = "gönderim"
                s.send_message(msg)
            return
        except smtplib.SMTPAuthenticationError as e:
            raise RuntimeError(f"{port} {asama}: Gmail kullanıcı/uygulama şifresini kabul etmedi ({e.smtp_code})") from None
        except (smtplib.SMTPException, OSError) as e:
            hatalar.append(f"{port} {asama}: {type(e).__name__}: {str(e)[:80]}")
    raise RuntimeError("; ".join(hatalar))


# ------------------------------------------------------------------ haftalık özet
def _haftalik_degisim(seri: list, aylik: bool) -> tuple[str, float, str, float, float | None] | None:
    """Son değer ile en az 7 gün önceki son değer; aylık seride bir önceki ay."""
    if aylik or not seri:
        return _degisim(seri)
    sinir = (date.fromisoformat(seri[-1][0]) - timedelta(days=7)).isoformat()
    once = next((x for x in reversed(seri) if x[0] <= sinir), None)
    return _degisim([once, seri[-1]]) if once else None


def haftalik_hazirla(p: dict, veri: dict, ozel_veri: dict | None = None) -> tuple[str, str, str] | None:
    """Haftalık özet: (konu, düz metin, html). Son 7 günün kritik haberleri ve fiyatların haftalık değişimi.
    Lisanslı serilerin son değerleri de girer (kullanıcı kararı 22.12.2026). Hızlı giriş bağlantısı (#giris) GİRMEZ:
    içinde günlük özetin alıcısına ait parola var."""
    sinir = ortak.SIMDI - timedelta(days=7)
    son7 = [h for h in (veri["haberler"] or {}).get("haberler", []) if iso_oku(h["tarih"]) > sinir]
    kritik = sorted((h for h in son7 if (h.get("puan") or {}).get("karar") == "kritik"), key=lambda h: h["tarih"], reverse=True)
    kritik.sort(key=lambda h: (-h["puan"].get("toplam", 0), -len(h.get("benzerler") or [])))   # eşitlikte yeni olan önce
    izle = sum((h.get("puan") or {}).get("karar") == "izle" for h in son7)
    aylik = {e["seri"] for e in (veri["emtia"] or {}).get("kalemler", []) if e.get("siklik") == "aylık"}
    aylik |= {s["kod"] for s in (ozel_veri or {}).get("seriler", []) if s.get("siklik") == "aylık"}
    fiyatlar = []
    for kod, x in gostergeler(veri["kurlar"], veri["emtia"], ozel_veri).items():
        d = _haftalik_degisim(x["seri"], kod in aylik)
        if d:
            fiyatlar.append({"ad": x["ad"], "birim": x["birim"], "deger": _sayi(d[3], x["ondalik"]), "degisim": _yuzde(d[4]),
                             "tarih": _tr_tarih(d[2][:7] if kod in aylik else d[2]),
                             "bolum": "lisansli" if x["lisansli"] else "aylik" if kod in aylik else "gunluk"})
    enf, _ = enflasyon_satirlari(veri["enflasyon"], {})
    if not (kritik or fiyatlar):
        return None
    bas, son = (_tr_tarih((t + TR).date().isoformat()) for t in (sinir, ortak.SIMDI))
    konu = f"Kauçuk Gündemi · {son} haftalık özet" + (f" · {len(kritik)} kritik haber" if kritik else "")
    giris = f"{bas} – {son} arasında {len(son7)} haber izlendi: {len(kritik)} kritik, {izle} izlenecek."
    secilen = kritik[:p["haftalik_haber_sayisi"]]
    h, m = [f"<p style='margin:6px 0 0;color:#5b6b63'>{giris}</p>"], [konu, "", giris, ""]
    if secilen:
        ek = f"Bu haftanın kritik haberlerinin en yüksek puanlı {len(secilen)} tanesi." if len(kritik) > len(secilen) else ""
        h.append("<h2 style='font-size:17px;margin:20px 0 6px'>Haftanın kritik haberleri</h2>" + (f"<p>{ek}</p>" if ek else "")
                 + "<ul style='padding-left:18px'>" + "".join(_haber_html(x) for x in secilen) + "</ul>")
        m += ["HAFTANIN KRİTİK HABERLERİ", *([ek] if ek else []), *[_haber_metin(x) for x in secilen], ""]
    for baslik, sutun, secim in (("Kurlar ve petrol: haftalık değişim", "7 gün öncesine göre", "gunluk"),
                                 ("Hammadde göstergeleri: aylık", "Önceki aya göre", "aylik"),
                                 ("Lisanslı fiyatlar", "Önceki döneme göre", "lisansli")):
        satirlar = [f for f in fiyatlar if f["bolum"] == secim]
        if not satirlar:
            continue
        h.append(f"<h2 style='font-size:17px;margin:20px 0 6px'>{baslik}</h2>"
                 "<table style='border-collapse:collapse;width:100%;font-size:14px'>"
                 f"<tr style='color:#5b6b63;text-align:left'><th style='{STIL_TD}'>Gösterge</th><th style='{STIL_TD}text-align:right'>"
                 f"Değer</th><th style='{STIL_TD}text-align:right'>{sutun}</th><th style='{STIL_TD}'>Tarih</th></tr>"
                 + "".join(f"<tr><td style='{STIL_TD}'>{html.escape(f['ad'])}</td>"
                           f"<td style='{STIL_TD}text-align:right;white-space:nowrap'>{f['deger']} {html.escape(f['birim'])}</td>"
                           f"<td style='{STIL_TD}text-align:right;white-space:nowrap'>{f['degisim']}</td>"
                           f"<td style='{STIL_TD}color:#5b6b63;white-space:nowrap'>{f['tarih']}</td></tr>" for f in satirlar)
                 + "</table>" + ("<p style='color:#5b6b63;font-size:12px'>Her göstergenin elimizdeki son değeridir. Yalnızca şirket içi "
                                 "kullanım içindir.</p>" if secim == "lisansli" else ""))
        m += [f"{baslik} ({sutun.lower()})",
              *[f"- {f['ad']}: {f['deger']} {f['birim']} ({f['degisim']}, {f['tarih']})" for f in satirlar], ""]
    if enf:
        h.append("<h2 style='font-size:17px;margin:20px 0 6px'>Enflasyon (son açıklanan)</h2><ul>"
                 + "".join(f"<li>{html.escape(x)}</li>" for x in enf) + "</ul>")
        m += ["ENFLASYON (SON AÇIKLANAN)", *[f"- {x}" for x in enf], ""]
    if p.get("site_url"):
        m.append(f"Site: {p['site_url']}")
    return konu, "\n".join(m), _sarmal(konu, "".join(h), p.get("site_url", ""))


def haftalik_zamani(p: dict, durum: dict) -> bool:
    """Haftalık günün (varsayılan salı) akşam çalışması. O çalışma atlanır ya da gönderim hata verirse ertesi gün telafi edilir
    (yalnızca daha önce en az bir haftalık özet gittiyse; ilk kurulumda yanlış günde gitmesin)."""
    yerel, son = ortak.SIMDI + TR, (durum or {}).get("son_haftalik", "")
    gecen = (yerel.weekday() - int(p["haftalik_gun"])) % 7
    if gecen == 0:
        return yerel.hour >= int(p["aksam_saati"]) and son != yerel.date().isoformat()
    return gecen == 1 and bool(son) and son < (yerel.date() - timedelta(days=1)).isoformat()


def haftalik_calistir(gonderici=gonder) -> bool:
    """Haftalık özeti ayrı alıcıya (Secrets: KG_POSTA_HAFTALIK_ALICI) gönderir. Günlük maillerden bağımsızdır; hata fırlatmaz."""
    from kg import ozel
    from kg.ayar import ayar_oku
    durum = ortak.oku_json("posta_durumu.json", {})
    try:
        p = ayarlar(ayar_oku())
        if p.get("aktif") is False or not haftalik_zamani(p, durum):
            return False
        hesap = posta_ayari("KG_POSTA_HAFTALIK_ALICI")
        if not hesap:
            log("Haftalık özet: KG_POSTA_HAFTALIK_ALICI ya da gönderen hesabı ayarlı değil; gönderilmedi")
            return False
        try:
            ozel_veri = ozel.oku_sifreli(ozel.parola_bul())
        except Exception as e:
            log(f"UYARI: lisanslı fiyatlar çözülemedi ({type(e).__name__}); haftalık özete girmedi")
            ozel_veri = None
        veri = {ad: ortak.oku_json(f"{ad}.json", {}) for ad in ("haberler", "kurlar", "emtia", "enflasyon")}
        hazir = haftalik_hazirla(p, veri, ozel_veri)
        if not hazir:
            log("Haftalık özet: içerik yok")
            return False
        durum["haftalik_deneme"] = iso(ortak.SIMDI)
        try:
            gonderici(*hazir, hesap)
        except Exception as e:
            durum["haftalik_hata"] = f"{type(e).__name__}: {str(e)[:150]}"
            log(f"UYARI: haftalık özet gönderilemedi ({durum['haftalik_hata']})")
        else:
            durum.update({"haftalik_hata": "", "son_haftalik": (ortak.SIMDI + TR).date().isoformat()})
            log("Haftalık özet gönderildi")
        ortak.yaz_json("posta_durumu.json", durum)
        return not durum["haftalik_hata"]
    except Exception as e:
        log(f"UYARI: haftalık özet çalışamadı ({type(e).__name__}: {str(e)[:150]})")
        return False


def aksam_zamani(p: dict, durum: dict) -> bool:
    yerel = ortak.SIMDI + TR
    return (yerel.weekday() < 5 and yerel.hour >= int(p["aksam_saati"])
            and (durum or {}).get("son_ozet") != yerel.date().isoformat())


def deneme_gonder(gonderici=gonder) -> bool:
    """Saat ve "gönderildi" kaydına bakmadan akşam özetini "[Deneme]" konusuyla hemen gönderir; durumu değiştirmez."""
    from kg import ozel
    from kg.ayar import ayar_oku
    try:
        p = ayarlar(ayar_oku())
        hesap = posta_ayari()
        if not hesap:
            log("Posta denemesi: KG_POSTA_KULLANICI / KG_POSTA_SIFRE / KG_POSTA_ALICI ayarlı değil")
            return False
        veri = {ad: ortak.oku_json(f"{ad}.json", {}) for ad in ("haberler", "kurlar", "emtia", "enflasyon", "ozet")}
        try:
            ozel_veri = ozel.oku_sifreli(ozel.parola_bul())
        except Exception as e:
            log(f"UYARI: lisanslı fiyatlar çözülemedi ({type(e).__name__}); denemeye girmedi")
            ozel_veri = None
        hazir = ozet_hazirla(p, veri, ozel_veri, {})
        if not hazir:
            log("Posta denemesi: içerik yok")
            return False
        konu, metin, govde, _ = hazir
        gonderici("[Deneme] " + konu, metin, govde, hesap)
        log("Posta denemesi gönderildi")
        return True
    except Exception as e:
        log(f"UYARI: posta denemesi gönderilemedi ({type(e).__name__}: {str(e)[:150]})")
        return False


def calistir(gonderici=gonder) -> str:
    """Dönüş: 'ozet' | 'anlik' | '' (gönderilmedi). Hiçbir koşulda hata fırlatmaz."""
    from kg import ozel
    from kg.ayar import ayar_oku
    durum = ortak.oku_json("posta_durumu.json", {})
    try:
        p = ayarlar(ayar_oku())
        if p.get("aktif") is False:
            log("Posta: kapalı (kaynaklar.yaml > posta > aktif)")
            return ""
        hesap = posta_ayari()
        veri = {ad: ortak.oku_json(f"{ad}.json", {}) for ad in ("haberler", "kurlar", "emtia", "enflasyon", "ozet")}
        anlik_f, anlik_h, anlik_a = anlik_maddeler(p, veri["kurlar"], veri["emtia"], veri["haberler"], durum)
        if aksam_zamani(p, durum):
            ozel_veri = None
            try:
                ozel_veri = ozel.oku_sifreli(ozel.parola_bul())
            except Exception as e:
                log(f"UYARI: lisanslı fiyatlar çözülemedi ({type(e).__name__}); akşam özetine girmedi")
            hazir = ozet_hazirla(p, veri, ozel_veri, durum, (anlik_f, anlik_h))
            if not hazir:
                log("Posta: akşam özeti için içerik yok")
                return ""
            tur, (konu, metin, govde, anahtarlar) = "ozet", hazir
            anahtarlar = anahtarlar | anlik_a          # akşamki büyük hareket ertesi sabah ayrıca gönderilmesin
        elif anlik_f or anlik_h:
            tur, anahtarlar = "anlik", anlik_a
            konu, metin, govde = anlik_hazirla(p, anlik_f, anlik_h)
        else:
            log("Posta: gönderilecek yeni bir şey yok")
            return ""
        if not hesap:
            log("Posta: KG_POSTA_KULLANICI / KG_POSTA_SIFRE / KG_POSTA_ALICI ayarlı değil; mail gönderilmedi")
            return ""
        try:
            gonderici(konu, metin, govde, hesap)
        except Exception as e:
            durum["ardisik_hata"] = int(durum.get("ardisik_hata", 0)) + 1
            durum["son_hata"] = f"{type(e).__name__}: {str(e)[:150]}"
            log(f"UYARI: mail gönderilemedi ({durum['son_hata']})")
            return ""
        simdi = iso(ortak.SIMDI)
        gonderilen = dict(durum.get("gonderilen", {}))
        gonderilen.update({a: simdi for a in anahtarlar})
        durum["gonderilen"] = dict(sorted(gonderilen.items(), key=lambda kv: kv[1])[-1000:])
        durum.update({"ardisik_hata": 0, "son_hata": "", "son_gonderim": simdi})
        if tur == "ozet":
            durum["son_ozet"] = (ortak.SIMDI + TR).date().isoformat()
        log(f"Posta: {'akşam özeti' if tur == 'ozet' else 'anlık uyarı'} gönderildi")   # içerik loga yazılmaz
        return tur
    except Exception as e:
        log(f"UYARI: posta modülü çalışamadı ({type(e).__name__}: {str(e)[:150]})")
        return ""
    finally:
        try:
            durum["guncelleme"] = iso(ortak.SIMDI)
            ortak.yaz_json("posta_durumu.json", durum)
        except Exception:
            pass
