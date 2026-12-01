# Arayüz yenileme — tasarım (onaylandı 01.12.2026)

## Amaç ve neden
Site "eski gazete" gibi görünüyor (dar Archivo yazı, gri kâğıt zemin, siyah çizgiler, manşet düzeni). Okurlar 45 yaş üstü
2-3 yönetici; neredeyse yalnızca masaüstünden bakılıyor. İstenen: göz yormayan, okunaklı, modern ve güzel; şirket (Rekor)
renkleriyle uyumlu; açık ve koyu mod.

## Hedefler
- Masaüstü (1280–1920 px) için en verimli düzen; telefonda bozulmasın ama öncelik değil.
- Okunabilirlik: taban yazı 17 px, satır aralığı ~1,55, yazı boyutu düğmesi (17/19/21 px), WCAG AA kontrast (tüm çiftler ölçüldü).
- Açık mod varsayılan; koyu mod düğmesi (seçim hatırlanır; ilk açılışta işletim sistemi ayarı).
- Rekor renkleri: turuncu #FF7600 (vurgu), koyu lacivert-antrasit #161920 / #2C313F (üst menü, özet kutusu, koyu mod).

## Kapsam dışı / yapılmayacaklar
- Veri sözleşmesi, toplayıcı (kg/), iş akışı değişmez. Yalnızca HTML/CSS/JS.
- Derleme adımı, çerçeve (React vb.), ücretli yazı tipi ya da ikon kütüphanesi yok (Google Fonts + satır içi SVG).
- Rekor adı/logosu herkese açık sitede yok (şirket onayı gerekir); yalnızca renkler.
- Emoji ikon yok (🔒 vb. yerine SVG).

## Yaklaşımlar (değerlendirilen)
1. Koyu kontrol paneli (A) — sayılar çok net, ama haber okumak yorucu ve yazdırma zor.
2. Açık kart akışı (B) — sıcak, ama masaüstünde yer israfı.
3. Bento ızgara (C) — özgün, ama telefonda zayıf ve bakım zor.
4. **Seçilen: "Sakin açık" (Çalışma 1) + Rekor renkleri + koyu mod.** Masaüstü panosu düzeni, açık sıcak zemin,
   büyük yazı; koyu mod isteyene düğmeyle.

## Tasarım (onaylanan taslak: `.superpowers/taslak/calisma-3.html`)
- **Renk değişkenleri:** `[data-tema="acik"|"koyu"]` altında taslaktaki palet (zemin #F6F5F2 / #161920, yüzey, çizgi,
  metin #161920 / #E8EAEE, marka #FF7600, marka-çizgi #E95403, marka-yazı #B34A00 / #FFA05C, yön renkleri: maliyet artışı
  kırmızı, maliyet düşüşü yeşil, talep artışı mavi, talep düşüşü **mor**, belirsiz gri).
- **Yazı:** başlık Lexend, metin Source Sans 3, sayılar IBM Plex Mono (eşit genişlik).
- **Üst menü (tüm sayfalarda aynı):** koyu çubuk, altta 3 px turuncu şerit; logo işareti (turuncu kare + SVG), sekmeler
  (Gündem, Fiyatlar, Konular, Tüm haberler, Haftalık özet, Kaynaklar), arama, canlı durum noktası, Açık/Koyu, A/A+/A++.
- **Gündem (index):** selam satırı (tarih, son 24 saatte yeni gelişme sayısı, 30/90 gün) → üst blok: 8 gösterge 4×2
  (büyük rakam, değişim rozeti, kıvılcım grafik; lisanslılar kesik kenarlı kilit kartı) + sağda koyu "Günün özeti" kutusu
  → alt blok: haber listesi (renkli şerit, başlık, "neden önemli", yön/etki/konu/YZ etiketleri, sağda kaynak ve zaman,
  "+N kaynak"), filtre hapları; sağ sütun: Etki dengesi, Gündemdeki kelimeler, Sistem durumu. Altında Konular, Tüm haberler
  (mevcut filtreler yeni görünümde), Kaynak durumu.
- **Fiyatlar:** aynı üst menü; ana göstergeler, kurlar, aylık ortalama tablosu, hammaddeler, lisanslı bölüm (kilit çağrısı,
  kartlar, tablolar) yeni kart ve tablo stiliyle.
- **Haftalık özet:** aynı palet ve yazı; yazdırma için açık tema zorunlu.
- **Hareket:** yalnızca hafif (kart üstüne gelince 2 px kalkma, etki çubuğu dolma, canlı nokta nabzı);
  `prefers-reduced-motion` ile kapanır.
- **Yazdırma:** her zaman açık palet, menü/düğmeler gizli.

## Kurucuya bırakılanlar
- CSS'in dosyalara bölünmesi (ör. `assets/tema.css` ortak değişkenler) ve mevcut sınıf adlarının uyarlanması.
- Konular ve Tüm haberler bölümlerinin taslakta çizilmemiş ayrıntıları (aynı dilde).
- Telefon kırılımları: tek sütuna düşüş, yatay taşma olmaması.

## Kabul ölçütü
- Üç sayfa yeni görünümde; açık/koyu ve yazı boyutu çalışıyor ve hatırlanıyor; konsolda hata yok.
- Mevcut işlevler aynen çalışıyor (filtreler, arama, kilit açma, grafik ipuçları, 30/90 gün, yazdırma).
- Kontrast denetimi (AA) ve klavye ile gezinme geçiyor; testler ve demo geçiyor.
- Son kullanıcı revizyonu bitişten sonra yapılabilir.
