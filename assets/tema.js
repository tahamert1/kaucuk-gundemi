/* Kauçuk Gündemi — tema ve yazı boyutu düğmeleri (tüm sayfalar).
   İlk değer <head> içindeki küçük betikle boyamadan önce uygulanır (yanıp sönme olmasın).
   Seçimler localStorage'da (kg_tema, kg_boyut); depolama kapalıysa düğmeler yine çalışır, yalnızca hatırlanmaz. */
"use strict";
(function () {
  const kok = document.documentElement;
  const kaydet = (k, v) => { try { localStorage.setItem(k, v); } catch (_) { /* özel pencere / kapalı depolama */ } };
  const isaretle = () => {
    document.querySelectorAll("[data-tema-sec]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.temaSec === kok.dataset.tema)));
    document.querySelectorAll("[data-boyut-sec]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.boyutSec === kok.dataset.boyut)));
  };
  window.temaUygula = t => { kok.dataset.tema = t === "koyu" ? "koyu" : "acik"; kaydet("kg_tema", kok.dataset.tema); isaretle(); };
  window.boyutUygula = n => { kok.dataset.boyut = ["1", "2", "3"].includes(String(n)) ? String(n) : "1"; kaydet("kg_boyut", kok.dataset.boyut); isaretle(); };
  document.addEventListener("click", e => {
    const t = e.target.closest("[data-tema-sec]"), b = e.target.closest("[data-boyut-sec]");
    if (t) temaUygula(t.dataset.temaSec);
    if (b) boyutUygula(b.dataset.boyutSec);
  });
  if (!kok.dataset.tema) kok.dataset.tema = "acik";
  if (!kok.dataset.boyut) kok.dataset.boyut = "1";
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", isaretle); else isaretle();
})();
