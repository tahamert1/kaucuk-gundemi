"""kaynaklar.yaml okuma ve doğrulama. Hatalı kaynak atlanır, çalışma durmaz (yaml sözdizimi bozuksa durur)."""
from __future__ import annotations

import sys

import yaml

from kg import ortak


def ayar_oku() -> dict:
    try:
        ayar = yaml.safe_load((ortak.KOK / "kaynaklar.yaml").read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        sys.exit(f"HATA: kaynaklar.yaml okunamadı. Girintileri ve tırnakları kontrol edin.\n{e}")
    from kg.puan import rakip_kaynaklari  # döngüsel içe aktarma olmasın
    if not isinstance(ayar.get("rakipler"), list):
        ayar["rakipler"] = []
    gecerli_kaynaklar = []
    for i, k in enumerate((ayar.get("kaynaklar") or []) + rakip_kaynaklari(ayar["rakipler"]), start=1):
        eksik = [a for a in ("ad", "tur") if not isinstance(k, dict) or not k.get(a)]
        if not eksik and k["tur"] == "google_news" and not k.get("sorgu"):
            eksik = ["sorgu"]
        if not eksik and k["tur"] in ("rss", "sayfa_izle") and not k.get("url"):
            eksik = ["url"]
        if eksik:
            ortak.log(f"UYARI: kaynaklar.yaml'daki {i}. kaynak atlandı, eksik alan: {', '.join(eksik)}")
            continue
        gecerli_kaynaklar.append(k)
    ayar["kaynaklar"] = gecerli_kaynaklar
    return ayar
