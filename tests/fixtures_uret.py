"""Test ve demo için örnek dosyaları ÜRETİR. Tarihler çalışma anına göre hesaplanır,
böylece testler zamanla eskiyip kırılmaz.

Kullanım: python tests/fixtures_uret.py [hedef_klasör]   (varsayılan: tests/fixtures)
"""
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path


def uret(hedef: Path) -> Path:
    hedef.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)

    def gn(items):
        govde = "".join(
            f"<item><title>{t} - {pub}</title><link>{u}</link><pubDate>{format_datetime(now - timedelta(hours=h))}</pubDate>"
            f"<description>&lt;a href=\"{u}\"&gt;{t}&lt;/a&gt;</description>"
            f"<source url=\"https://{pub.lower().replace(' ', '')}.com\">{pub}</source></item>" for t, pub, u, h in items)
        return f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>Google News</title>{govde}</channel></rss>'

    (hedef / "google-haberler-dogal-kaucuk.xml").write_text(gn([
        ("Doğal kauçuk fiyatları Tayland'daki yağışlarla yükseldi", "Örnek Ekonomi", "https://ornek-ekonomi.example/dogal-kaucuk-1", 3),
        ("Kauçuk fiyat endeksi haftayı yatay kapattı", "Örnek Piyasa", "https://ornek-piyasa.example/endeks", 8),
        ("Doğal kauçuk fiyatları Tayland'daki yağışlar ile yükseldi", "Başka Site", "https://baska.example/kopya", 4),
        ("Futbolda transfer dönemi başladı", "Örnek Spor", "https://spor.example/x", 2),
        ("Kauçuk sektöründe yeni yatırım duyuruldu", "Örnek Portal", "https://portal.example/haber.php?id=101&utm_source=x", 5),
        ("Lastik sektörü ikinci haber farklı id", "Örnek Portal", "https://portal.example/haber.php?id=202", 6),
        ("Doğal kauçuk ithalatı beş gün önce açıklanan verilerle arttı", "Örnek Ekonomi", "https://ornek-ekonomi.example/ithalat", 24 * 5),
    ]), encoding="utf-8")
    (hedef / "google-news-natural-rubber.xml").write_text(gn([
        ("Natural rubber futures climb as Thai supply tightens", "Example Wire", "https://wire.example/nr-1", 5),
        ("Synthetic rubber makers face butadiene squeeze", "Example Chem", "https://chem.example/br-1", 6),
        ("Old natural rubber story", "Example Wire", "https://wire.example/old", 24 * 6),
    ]), encoding="utf-8")
    (hedef / "dunya-gazetesi.xml").write_text(gn([
        ("Otomotiv üretiminde ekim ayında düşüş", "Dünya", "https://www.dunya.com/ornek-otomotiv", 7),
        # Aynı olay, farklı kaynak ve farklı başlık: "Doğal kauçuk fiyatları Tayland'daki yağışlarla yükseldi" ile birleşmeli
        ("Tayland'da yağışlar doğal kauçuğu yükseltti", "Dünya", "https://www.dunya.com/ornek-tayland", 4),
    ]), encoding="utf-8")

    # WordPress RSS biçimi (Tyrepress, Rubber Journal Asia canlı yanıtlarından sadeleştirildi, 30.11.2026)
    wp = "".join(
        f"<item><title>{t}</title><link>{u}</link><dc:creator><![CDATA[Editor]]></dc:creator>"
        f"<pubDate>{format_datetime(now - timedelta(hours=h))}</pubDate><category><![CDATA[News]]></category>"
        f"<guid isPermaLink=\"false\">{u}?p=1</guid><description><![CDATA[<p>{d}</p>\n<p>The post <a href=\"{u}\">{t}</a> "
        f"appeared first on Example.</p>]]></description></item>" for t, u, d, h in [
            ("Tyre maker raises prices on rubber cost pressure", "https://tyres.example/2026/price-rise",
             "A tyre maker said natural rubber and carbon black costs pushed prices up.", 10),
            ("Old tyre plant story", "https://tyres.example/2026/old", "Natural rubber plant story from last week.", 24 * 5)])
    (hedef / "tyrepress.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        f'<channel><title>News Archives - Example</title>{wp}</channel></rss>', encoding="utf-8")

    bing = "".join(
        f"<item><title>{t}</title><link>http://www.bing.com/news/apiclick.aspx?ref=FexRss&amp;aid=&amp;tid=1&amp;url={u}&amp;c=1</link>"
        f"<description>{d}</description><pubDate>{format_datetime(now - timedelta(hours=h))}</pubDate><News:Source>{s}</News:Source></item>"
        for t, u, d, s, h in [
            ("Carbon black producer announces price increase for Europe", "https%3a%2f%2fchem.example%2fcb-1",
             "The producer said prices for rubber grades will rise from January.", "Example Chem", 4),
            ("Silica capacity expansion in Asia", "https%3a%2f%2fchem.example%2fsi-1", "New precipitated silica line for tire makers.", "Example Chem", 9)])
    (hedef / "google-news-carbon-black-silica-bing.xml").write_text(
        f'<?xml version="1.0" encoding="utf-8"?><rss version="2.0" xmlns:News="https://www.bing.com/news/search?q=example&amp;format=rss">'
        f'<channel><title>Bing</title>{bing}</channel></rss>', encoding="utf-8")

    (hedef / "tcmb.xml").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<Tarih_Date Tarih="{now:%d.%m.%Y}" Date="{now:%m/%d/%Y}" Bulten_No="2026/230">
<Currency CrossOrder="0" Kod="USD" CurrencyCode="USD"><Unit>1</Unit><Isim>ABD DOLARI</Isim><ForexBuying>50.1691</ForexBuying><ForexSelling>50.2595</ForexSelling></Currency>
<Currency CrossOrder="9" Kod="EUR" CurrencyCode="EUR"><Unit>1</Unit><Isim>EURO</Isim><ForexBuying>56.10</ForexBuying><ForexSelling>56.2155</ForexSelling></Currency>
<Currency CrossOrder="10" Kod="GBP" CurrencyCode="GBP"><Unit>1</Unit><Isim>INGILIZ STERLINI</Isim><ForexBuying>64.70</ForexBuying><ForexSelling>65.04</ForexSelling></Currency>
<Currency CrossOrder="12" Kod="JPY" CurrencyCode="JPY"><Unit>100</Unit><Isim>JAPON YENI</Isim><ForexBuying>32.10</ForexBuying><ForexSelling>32.31</ForexSelling></Currency>
<Currency CrossOrder="17" Kod="CNY" CurrencyCode="CNY"><Unit>1</Unit><Isim>CIN YUANI</Isim><ForexBuying>6.95</ForexBuying><ForexSelling>7.01</ForexSelling></Currency>
</Tarih_Date>""", encoding="utf-8")

    def fred(ad, n, taban, aylik=False):
        satir = ["observation_date," + ad]
        for i in range(n, 0, -1):
            if aylik:
                d = now - timedelta(days=30 * i)
                satir.append(f"{d:%Y-%m}-01,{taban + (i % 5) * 1.3:.2f}")
            else:
                d = now - timedelta(days=i)
                satir.append(f"{d:%Y-%m-%d}," + ("." if i % 7 == 0 else f"{taban + (i % 9) * 0.8:.2f}"))
        (hedef / f"fred-{ad}.csv").write_text("\n".join(satir) + "\n", encoding="utf-8")
    pink_sheet(hedef / "pink-sheet.xlsx", now)
    # Güncel Brent: haber/finans sitelerinin sayfa metni (01.12.2026 canlı sayfalardan kısaltıldı)
    (hedef / "canli-bloomberght.html").write_text(
        f"<html><body><h1>BRENT PETROL (CO1:COM)</h1><div>91,65</div><div>%1,34</div>"
        f"<span>Güncelleme: {now:%d/%m/%Y} 14:49:47</span></body></html>", encoding="utf-8")
    (hedef / "canli-doviz.html").write_text(
        "<html><body><div>Brent Petrol Son ( 14:50 ) $91,88 %1,59 ( $1,44 ) Önceki Kapanış $90,44</div></body></html>", encoding="utf-8")
    enflasyon(hedef, now)
    fred("DCOILBRENTEU", 100, 80)
    fred("PRUBBUSDM", 30, 95, True)
    fred("WPU07110224", 30, 240, True)
    return hedef


def enflasyon(hedef: Path, now: datetime) -> None:
    """TCMB enflasyon tabloları (07.12.2026 canlı sayfanın yapısı): son ay geçen ay, yeniden eskiye 30 ay."""
    yil, ay = now.year, now.month
    aylar = []
    for _ in range(30):
        ay -= 1
        if ay == 0:
            yil, ay = yil - 1, 12
        aylar.append(f"{ay:02d}-{yil}")
    td = '<td style="height: 20px">{}</td>'
    tufe = "".join(f"<tr>{td.format(a)}{td.format(f'{30 + i / 10:.2f}')}{td.format(f'{1 + i / 100:.2f}')}</tr>"
                   for i, a in enumerate(aylar))
    (hedef / "tcmb-tufe.html").write_text(
        "<html><body><table><tr><th>Ay-Yıl</th><th>TÜFE (Yıllık % Değişim)</th><th>TÜFE (Aylık % Değişim)</th></tr>"
        f"{tufe}</table></body></html>", encoding="utf-8")
    ufe = "".join(f"<tr>{td.format(a)}{td.format('&nbsp;')}{td.format(f'{28 + i / 10:.2f}')}"
                  f"{td.format('&nbsp;')}{td.format(f'{1.5 + i / 100:.2f}')}</tr>" for i, a in enumerate(aylar))
    (hedef / "tcmb-ufe.html").write_text(
        "<html><body><table><tr><td>Ay-Yıl</td><td colspan=2>Yıllık Değişim</td><td colspan=2>Aylık Değişim</td></tr>"
        "<tr><td></td><td>ÜFE</td><td>Yİ-ÜFE</td><td>ÜFE</td><td>Yİ-ÜFE</td></tr>"
        f"{ufe}<tr>{td.format('12-2013')}{td.format('6.97')}{td.format('')}{td.format('1.11')}{td.format('')}</tr>"
        "</table></body></html>", encoding="utf-8")


def pink_sheet(yol: Path, now: datetime) -> None:
    """Dünya Bankası CMO-Historical-Data-Monthly.xlsx yapısının küçük kopyası (30.11.2026 canlı dosyadan):
    'Monthly Prices' 2. sayfa, 5. satır başlık ("Rubber, TSR20 **"), 6. satır birim, A sütunu "2026M10", boş değer "…"."""
    metinler = ["World Bank Commodity Price Data (The Pink Sheet)", "Crude oil, average", "Rubber, TSR20 **", "Rubber, RSS3",
                "($/bbl)", "($/kg)", "…", "Natural gas, Europe", "Zinc", "($/mmbtu)", "($/mt)"]
    def h(ref, i):
        return f'<c r="{ref}" t="s"><v>{i}</v></c>'
    satirlar = [f'<row r="1">{h("A1", 0)}</row>',
                f'<row r="5">{h("B5", 1)}{h("L5", 7)}{h("BD5", 2)}{h("BE5", 3)}{h("BV5", 8)}</row>',
                f'<row r="6">{h("B6", 4)}{h("L6", 9)}{h("BD6", 5)}{h("BE6", 5)}{h("BV6", 10)}</row>']
    for i in range(14, 0, -1):
        ay = (now.replace(day=15) - timedelta(days=30 * (i + 1)))
        r = 21 - i
        tsr = h(f"BD{r}", 6) if i == 9 else f'<c r="BD{r}"><v>{2.0 + (14 - i) * 0.05:.2f}</v></c>'
        satirlar.append(f'<row r="{r}"><c r="A{r}" t="s"><v>{len(metinler)}</v></c><c r="B{r}"><v>70</v></c>'
                        f'<c r="L{r}"><v>{25 + i * 0.3:.2f}</v></c>{tsr}'
                        f'<c r="BE{r}"><v>{2.6 + (14 - i) * 0.02:.2f}</v></c><c r="BV{r}"><v>{3800 + i * 10}</v></c></row>')
        metinler.append(f"{ay:%Y}M{ay:%m}")
    m = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(yol, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{m}" xmlns:r="{r_ns}"><sheets><sheet name="Mismatch Details" sheetId="1" r:id="rId1"/>'
                                      f'<sheet name="Monthly Prices" sheetId="2" r:id="rId2"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Target="worksheets/sheet2.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{m}">' + "".join(f"<si><t>{t}</t></si>" for t in metinler) + "</sst>")
        z.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{m}"><sheetData/></worksheet>')
        z.writestr("xl/worksheets/sheet2.xml", f'<worksheet xmlns="{m}"><sheetData>{"".join(satirlar)}</sheetData></worksheet>')


def xlsx_yaz(yol: Path, sayfalar: dict) -> None:
    """Testler için en küçük geçerli xlsx: {sayfa_adı: [[hücre, ...], ...]}. Metinler paylaşılan metin, sayılar sayı hücresi."""
    m = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    metinler: list[str] = []
    def kol(i):
        s = ""
        i += 1
        while i:
            i, k = divmod(i - 1, 26)
            s = chr(65 + k) + s
        return s
    with zipfile.ZipFile(yol, "w") as z:
        sheets, rels = [], []
        for no, (ad, satirlar) in enumerate(sayfalar.items(), start=1):
            xml = []
            for r, satir in enumerate(satirlar, start=1):
                hucre = []
                for c, v in enumerate(satir):
                    ref = f"{kol(c)}{r}"
                    if v is None:
                        continue
                    if isinstance(v, (int, float)):
                        hucre.append(f'<c r="{ref}"><v>{v}</v></c>')
                    else:
                        metinler.append(str(v))
                        hucre.append(f'<c r="{ref}" t="s"><v>{len(metinler) - 1}</v></c>')
                xml.append(f'<row r="{r}">{"".join(hucre)}</row>')
            z.writestr(f"xl/worksheets/sheet{no}.xml", f'<worksheet xmlns="{m}"><sheetData>{"".join(xml)}</sheetData></worksheet>')
            sheets.append(f'<sheet name="{ad}" sheetId="{no}" r:id="rId{no}"/>')
            rels.append(f'<Relationship Id="rId{no}" Target="worksheets/sheet{no}.xml"/>')
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{m}" xmlns:r="{r_ns}"><sheets>{"".join(sheets)}</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{"".join(rels)}</Relationships>')
        z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{m}">' + "".join(f"<si><t>{t}</t></si>" for t in metinler) + "</sst>")


if __name__ == "__main__":
    print(uret(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "fixtures"))
