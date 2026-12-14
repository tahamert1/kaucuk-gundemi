#!/usr/bin/env python3
"""
Lisanslı fiyat Excel'ini (ICIS, Platts, SICOM vb.) şifreleyip siteye hazırlar.

Kullanım:
  python scripts/fiyat_guncelle.py fiyatlar.xlsx            # Excel'i oku, eski veriyle birleştir, ozel/fiyatlar.json'u yaz
  python scripts/fiyat_guncelle.py --parola-kaydet          # parolayı bu Mac'in Anahtar Zinciri'ne bir kez kaydet
  python scripts/fiyat_guncelle.py --kontrol                # şifreli dosyadaki serileri ve son tarihleri göster (değer yazmaz)
  python scripts/fiyat_guncelle.py --parola-degistir        # geçmişi koruyarak parolayı değiştir
  python scripts/fiyat_guncelle.py --json veri.json         # elle hazırlanmış veri (seriler + tablolar) ile güncelle
  python scripts/fiyat_guncelle.py --mudur-parolasi         # müdüre ayrı parola üret (Anahtar Zinciri + GitHub KG_MUDUR_PAROLA)
  python scripts/fiyat_guncelle.py --mudur-parolasi --kendim # müdür parolasını kendiniz yazın (ekranda görünmez)
  python scripts/fiyat_guncelle.py --mudur-kaldir           # müdürün parolasını (ve maildeki hızlı girişi) iptal et

Sonra: git add ozel/fiyatlar.json && git commit -m "Fiyat verisi" && git push
Excel'in kendisi depoya GİRMEZ (lisanslı veri). Hangi sütunların okunacağı kaynaklar.yaml > ozel_fiyatlar içindedir.
"""
import argparse
import getpass
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kg import ozel  # noqa: E402
from kg.ayar import ayar_oku  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("excel", nargs="?", help="fiyat Excel dosyası (.xlsx)")
    p.add_argument("--parola-kaydet", action="store_true", help="parolayı macOS Anahtar Zinciri'ne kaydet")
    p.add_argument("--kontrol", action="store_true", help="şifreli dosyanın içeriğini özetle (değerleri yazmaz)")
    p.add_argument("--parola-degistir", action="store_true", help="geçmişi koruyarak parolayı değiştir")
    p.add_argument("--json", help="elle hazırlanmış veri dosyası (seriler + tablolar); iş bitince silin")
    p.add_argument("--mudur-parolasi", action="store_true", help="müdüre ayrı, rastgele parola üret ve kaydet")
    p.add_argument("--kendim", action="store_true", help="--mudur-parolasi ile: parolayı rastgele üretme, kendim yazayım")
    p.add_argument("--mudur-kaldir", action="store_true", help="müdürün parolasını iptal et")
    a = p.parse_args()

    if a.mudur_parolasi or a.mudur_kaldir:
        return mudur(a.mudur_kaldir, a.kendim)

    if a.parola_kaydet:
        print("Şifreli dosya herkese açık depoda duracak. Tahmin edilemeyen bir parola seçin: büyük/küçük harf, rakam ve "
              "işaret karışık (ör. biçim: Kx7#mQ2v). Firma adı, yıl ya da sözlükteki kelimeler kolay kırılır. Parola ekranda görünmez.")
        p1 = getpass.getpass(f"Yeni fiyat parolası (en az {ozel.EN_KISA_PAROLA} karakter): ")
        if len(p1) < ozel.EN_KISA_PAROLA or p1 != getpass.getpass("Tekrar: "):
            sys.exit(f"Parolalar uyuşmuyor ya da {ozel.EN_KISA_PAROLA} karakterden kısa.")
        subprocess.run(["security", "add-generic-password", "-U", "-a", "kaucuk-gundemi", "-s", ozel.ANAHTARLIK_SERVIS,
                        "-w", p1], check=True)
        print("Parola Anahtar Zinciri'ne kaydedildi. Aynı parolayı GitHub > Settings > Secrets > Actions içine "
              "KG_FIYAT_PAROLA adıyla da ekleyin (uyarı kontrolü için).")
        return

    if a.parola_degistir:
        eski = getpass.getpass("Eski parola: ")
        yeni = getpass.getpass(f"Yeni parola (en az {ozel.EN_KISA_PAROLA} karakter): ")
        if yeni != getpass.getpass("Yeni parola tekrar: "):
            sys.exit("Yeni parolalar uyuşmuyor.")
        n = ozel.parola_degistir(eski, yeni)
        print(f"{n} seri yeni parolayla şifrelendi. Anahtar Zinciri'ni (--parola-kaydet) ve GitHub'daki KG_FIYAT_PAROLA'yı "
              "da güncelleyin, sonra ozel/fiyatlar.json'u gönderin. Yöneticilere yeni parolayı iletin.")
        return

    parola = ozel.parola_bul(sor=True)
    if a.kontrol:
        veri = ozel.oku_sifreli(parola)
        if not veri:
            sys.exit("Şifreli dosya yok ya da parola boş.")
        print(f"Son güncelleme: {veri['guncelleme']}")
        for s in veri["seriler"]:
            print(f"  {s['kod']:10} {s['ad']:35} {len(s['seri']):5} kayıt, son tarih {s['seri'][-1][0]}")
        for tb in veri.get("tablolar", []):
            print(f"  {tb['kod']:10} tablo: {tb.get('ad', '')} ({len(tb.get('satirlar', []))} satır)")
        return
    if not a.excel and not a.json:
        p.error("Excel dosyası verin ya da --json / --parola-kaydet / --kontrol kullanın")
    tanimlar = ayar_oku().get("ozel_fiyatlar") or []
    if not tanimlar:
        sys.exit("kaynaklar.yaml > ozel_fiyatlar boş: hangi sütunların okunacağı tanımlanmamış.")
    ozet = ozel.guncelle_json(Path(a.json), tanimlar, parola) if a.json else ozel.guncelle(Path(a.excel), tanimlar, parola)
    print(f"Yazıldı: {ozel.DOSYA}")
    for kod, o in ozet.items():
        if "tablo" in o:
            print(f"  {kod:10} tablo: {o['tablo']} ({o['satir']} satır)")
        else:
            print(f"  {kod:10} {o['kayit']:5} kayıt (bu dosyadan {o['yeni']}), son tarih {o['son_tarih']}")
    eksik = [t["kod"] for t in tanimlar if t["kod"] not in ozet]
    if eksik:
        print(f"UYARI: Excel'de bulunamayan seriler: {', '.join(eksik)} (sütun adlarını kaynaklar.yaml > ozel_fiyatlar'da kontrol edin)")


MUDUR_SERVIS = "kaucuk-gundemi-mudur"
GH = str(Path.home() / ".local/bin/gh")
DEPO = "tahamert1/kaucuk-gundemi"


def mudur(kaldir: bool, kendim: bool = False) -> None:
    """Müdür parolası rastgele üretilir ve ekrana yazılmaz: bu Mac'in Anahtar Zinciri'ne (kaucuk-gundemi-mudur) ve
    GitHub Secrets'a (KG_MUDUR_PAROLA, maildeki hızlı giriş bağlantısı için) kaydedilir."""
    import secrets
    sahip = ozel.parola_bul(sor=True)
    if kaldir:
        ozel.parola_kaldir(sahip, "mudur")
        subprocess.run(["security", "delete-generic-password", "-s", MUDUR_SERVIS], capture_output=True)
        subprocess.run([GH, "secret", "delete", "KG_MUDUR_PAROLA", "--repo", DEPO], check=False)
        print("Müdür parolası iptal edildi. Şimdi ozel/fiyatlar.json'u gönderin (git push).")
        return
    if kendim:
        print("Şifreli dosya herkese açık depoda duruyor: kısa ya da sözlükte geçen parola (ör. isim + rakam) bilgisayarla "
              "deneme-yanılmayla kırılabilir. En az 12 karakter, birkaç kelime + rakam + işaret önerilir. Parola ekranda görünmez.")
        yeni = getpass.getpass(f"Müdür parolası (en az {ozel.EN_KISA_PAROLA} karakter): ").strip()
        if yeni != getpass.getpass("Tekrar: ").strip():
            sys.exit("Parolalar uyuşmuyor; hiçbir şey değişmedi.")
        if len(yeni) < ozel.EN_KISA_PAROLA:
            sys.exit(f"Parola {ozel.EN_KISA_PAROLA} karakterden kısa; hiçbir şey değişmedi.")
        if len(yeni) < 12:
            print("UYARI: parola 12 karakterden kısa; yine de kaydediliyor.")
    else:
        yeni = secrets.token_urlsafe(18)
    ozel.parola_ekle(sahip, yeni, "mudur")
    subprocess.run(["security", "add-generic-password", "-U", "-a", "kaucuk-gundemi", "-s", MUDUR_SERVIS, "-w", yeni], check=True)
    r = subprocess.run([GH, "secret", "set", "KG_MUDUR_PAROLA", "--repo", DEPO], input=yeni, text=True)
    print("Müdür parolası üretildi ve ozel/fiyatlar.json'a eklendi (sizin parolanız değişmedi).")
    print("  Anahtar Zinciri: 'kaucuk-gundemi-mudur' kaydı (elle girmek gerekirse Anahtar Zinciri Erişimi'nden bakın)")
    print("  GitHub: KG_MUDUR_PAROLA " + ("kaydedildi" if r.returncode == 0 else "KAYDEDİLEMEDİ"))
    print("Şimdi ozel/fiyatlar.json'u gönderin (git push); sonraki maillerde hızlı giriş bağlantısı olur.")


if __name__ == "__main__":
    main()
