"""Test ve demo için örnek dosyaları ÜRETİR. Tarihler çalışma anına göre hesaplanır,
böylece testler zamanla eskiyip kırılmaz.

Kullanım: python tests/fixtures_uret.py [hedef_klasör]   (varsayılan: tests/fixtures)
"""
import sys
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
    fred("DCOILBRENTEU", 100, 80)
    fred("PRUBBUSDM", 30, 95, True)
    fred("WPU07110224", 30, 240, True)
    return hedef


if __name__ == "__main__":
    print(uret(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "fixtures"))
