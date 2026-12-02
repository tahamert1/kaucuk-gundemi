"""Arayüz: tema paletleri (WCAG AA kontrast), sayfaların ortak tema bağlantıları, ikon kuralları."""
import re
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SAYFALAR = ["index.html", "fiyatlar.html", "haftalik.html"]


def _palet(tema: str) -> dict[str, str]:
    css = (KOK / "assets" / "tema.css").read_text(encoding="utf-8")
    m = re.search(r'\[data-tema="%s"\]\s*\{(.*?)\}' % tema, css, re.S)
    assert m, f"{tema} paleti yok"
    return dict(re.findall(r"--([a-z0-9-]+)\s*:\s*(#[0-9A-Fa-f]{6})", m.group(1)))


def _oran(a: str, b: str) -> float:
    def L(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    return (max(L(a), L(b)) + .05) / (min(L(a), L(b)) + .05)


METIN_CIFTLERI = [("metin", "zemin"), ("metin2", "yuzey"), ("soluk", "zemin"), ("soluk", "kilit-zemin"),
                  ("marka-yazi", "yuzey"), ("marka-yazi", "marka-zemin"), ("ust-yazi", "ust"), ("ust-soluk", "ust"),
                  ("ozet-yazi", "ozet-zemin"), ("ozet-etiket", "ozet-zemin"), ("m-art", "yuzey"), ("m-dus", "yuzey"),
                  ("t-art", "yuzey"), ("t-dus", "yuzey"), ("art", "art-zemin"), ("dus", "dus-zemin")]


def test_tema_paletleri_aa_kontrast():
    for tema in ("acik", "koyu"):
        p = _palet(tema)
        for a, b in METIN_CIFTLERI:
            assert _oran(p[a], p[b]) >= 4.5, (tema, a, b, round(_oran(p[a], p[b]), 2))
        assert _oran(p["marka-cizgi"], p["yuzey"]) >= 3, (tema, "marka-cizgi")


def test_sayfalar_tema_baglantilari():
    for s in SAYFALAR:
        html = (KOK / s).read_text(encoding="utf-8")
        bas = html.split("</head>")[0]
        assert "assets/tema.css?v=SURUM" in bas and "assets/tema.js?v=SURUM" in html, s
        assert "kg_tema" in bas and "prefers-color-scheme" in bas, s   # boyamadan önce tema
        assert re.search(r'class="tema"[^>]*aria-label=', html) and re.search(r'class="boyut"[^>]*aria-label=', html), s


def test_emoji_ikon_yok():
    for p in list((KOK / "assets").glob("*.js")) + [KOK / s for s in SAYFALAR]:
        assert "🔒" not in p.read_text(encoding="utf-8"), p.name


def test_gundem_yapisi():
    html = (KOK / "index.html").read_text(encoding="utf-8")
    kimlikler = ["anaGostergeler", "ozetKutu", "ozetListesi", "haberGundem", "gundemFiltre", "dengeDikey", "kelimeler",
                 "sistemDurumu", "konuIzgara", "tum", "filtreDonem", "filtreYon", "filtreKategori", "filtreKaynak",
                 "filtreKarar", "filtreSektor", "filtreFirma", "rakipIzgara", "rakipler", "arama", "izlemeFiltre", "siralama", "haberler", "dahaFazla", "kaynakDurumu", "selamBilgi"]
    for k in kimlikler:
        assert f'id="{k}"' in html, k
    for eski in ("manset", "ikincil", "digerKap"):
        assert f'id="{eski}"' not in html, eski
    css = (KOK / "assets" / "site.css").read_text(encoding="utf-8")
    assert "Archivo" not in css and "font-stretch" not in css
    js = (KOK / "assets" / "site.js").read_text(encoding="utf-8")
    assert "function sistemDurumuCiz(" in js and "function haberSatiri(" in js
    assert 'searchParams.get("q")' in js or "URLSearchParams" in js   # üst menü araması ?q= ile gelir
    assert ".map(haberSatiri)" not in js   # map sıra numarasını kisa parametresine geçirir


def test_fiyatlar_yapisi():
    html = (KOK / "fiyatlar.html").read_text(encoding="utf-8")
    for k in ["anaGostergeler", "kurlar", "kurIzgara", "aylikOrtalama", "hammaddeler", "hammaddeIzgara", "lisansli",
              "ozelKilit", "ozelDurum", "ozelIzgara", "ozelTablolar", "yazdir"]:
        assert f'id="{k}"' in html, k
    assert '<header class="ust">' in html
    assert re.search(r'<a href="fiyatlar\.html" aria-current="page">Fiyatlar</a>', html)
    assert 'class="kpi" id="anaGostergeler"' in html
    css = (KOK / "assets" / "site.css").read_text(encoding="utf-8")
    assert re.search(r"min-width:\s*1440px\)\s*\{\s*\.piyasa-izgara\s*\{\s*grid-template-columns:\s*repeat\(4", css)
    assert re.search(r"\.kilit-formu input \{[^}]*min-height:\s*44px", css)


def test_yazdirma_acik_palet():
    css = (KOK / "assets" / "tema.css").read_text(encoding="utf-8")
    yazdir = css.split("@media print", 1)[1]
    m = re.search(r'\[data-tema(?:="koyu")?\][^{]*\{([^}]*)\}', yazdir)
    assert m, "yazdırmada palet yeniden tanımlanmalı"
    acik = _palet("acik")
    blok = dict(re.findall(r"--([a-z0-9-]+)\s*:\s*(#[0-9A-Fa-f]{6})", m.group(1)))
    assert blok["metin"] == acik["metin"] and blok["zemin"].upper() in ("#FFFFFF", acik["zemin"].upper())
    h = (KOK / "assets" / "haftalik.css").read_text(encoding="utf-8")
    assert "Archivo" not in h and "font-stretch" not in h and "#1D2421" not in h and "#000" not in h


def test_analiz_yapisi():
    js = (KOK / "assets" / "analiz.js").read_text(encoding="utf-8")
    for f in ("function buyukGrafik(", "function degisimTablosu(", "function cubukGrafik(", "function analizOlaylari("):
        assert f in js, f
    html = (KOK / "fiyatlar.html").read_text(encoding="utf-8")
    for k in ("analiz", "analizSeriler", "analizGrafik", "analizTablo", "analizEndeks", "wdkGrafik", "tipGrafik"):
        assert f'id="{k}"' in html, k
    assert html.index("assets/ortak.js?v=SURUM") < html.index("assets/analiz.js?v=SURUM") < html.index("assets/fiyatlar.js?v=SURUM")
    for tema in ("acik", "koyu"):                       # grafik serisi renkleri yüzeyde en az 3:1 (çizgi/işaret)
        p = _palet(tema)
        for i in range(1, 9):
            assert _oran(p[f"g{i}"], p["yuzey"]) >= 3, (tema, i, round(_oran(p[f"g{i}"], p["yuzey"]), 2))


def test_gozden_gecirme_duzeltmeleri():
    css = (KOK / "assets" / "tema.css").read_text(encoding="utf-8")
    # 1) üst menü dar masaüstünde iki satıra iner (yatay taşma yok)
    assert re.search(r"max-width:\s*1600px\)\s*\{[^@]*\.ust-ic\s*\{[^}]*flex-wrap:\s*wrap", css)
    # 2) boş uyarı şeridi görünmez
    assert ".uyari-serit:has(> span:empty)" in css
    # 5) tema/boyut düğmelerinde odak çizgisi kırpılmaz
    assert not re.search(r"\.tema, \.boyut \{[^}]*overflow:\s*hidden", css)
    # 4) şirket adı herkese açık dosyalarda yok
    for p in list((KOK / "assets").glob("*")) + [KOK / s for s in SAYFALAR]:
        assert "Rekor" not in p.read_text(encoding="utf-8"), p.name
    # 8) kayıtlı tema/boyut değeri doğrulanır
    for s in SAYFALAR:
        bas = (KOK / s).read_text(encoding="utf-8").split("</head>")[0]
        assert "t==='koyu'||t==='acik'" in bas and "/^[123]$/" in bas, s
    # 3) menü vurgusu veri çizildikten sonra başlar
    js = (KOK / "assets" / "site.js").read_text(encoding="utf-8")
    assert "function bolumIzle(" in js and js.rindex("bolumIzle();") > js.index("listeyiYenile();\n  const q")


def test_lisansli_kartta_ad_yanina_ek_yazi_yok():
    js = (KOK / "assets" / "ortak.js").read_text(encoding="utf-8")
    assert "function ozelAd(" in js            # gösterilen ad site_ayar tanımından (şifreli dosyadaki eski ad değil)
    f = (KOK / "assets" / "fiyatlar.js").read_text(encoding="utf-8")
    assert "ozelAd(" in f
