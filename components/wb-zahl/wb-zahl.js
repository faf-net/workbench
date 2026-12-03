/* wb-zahl — weicher Zahlenwechsel ohne Abhängigkeit. wbZahl.setze(element, wert). MIT-Lizenz. */
(function () {
  const DAUER = 400, ruhig = window.matchMedia("(prefers-reduced-motion: reduce)");
  const PFEIL = { steigt: "↑", faellt: "↓", gleich: "→" }, WORT = { steigt: "steigend", faellt: "fallend", gleich: "unverändert" };
  function text(el, wert) {
    const s = Number(el.dataset.stellen || 0);
    return new Intl.NumberFormat("de-DE", { minimumFractionDigits: s, maximumFractionDigits: s }).format(wert);
  }
  function setze(el, neu) {
    const alt = parseFloat(el.dataset.wert), wertEl = el.querySelector(".wb-zahl__wert"), trendEl = el.querySelector(".wb-zahl__trend");
    neu = Number(neu);
    el.dataset.wert = String(neu);
    const trend = isNaN(alt) ? el.dataset.trend : neu > alt ? "steigt" : neu < alt ? "faellt" : "gleich";
    if (trendEl && trend) { el.dataset.trend = trend; trendEl.textContent = PFEIL[trend]; }
    const einheit = el.dataset.einheit ? " " + el.dataset.einheit : "";
    el.setAttribute("aria-label", (el.dataset.name ? el.dataset.name + ": " : "") + text(el, neu) + einheit + (trendEl && trend ? ", " + WORT[trend] : ""));
    cancelAnimationFrame(el.wbZahlBild); clearTimeout(el.wbZahlEnde);
    const ende = () => { cancelAnimationFrame(el.wbZahlBild); wertEl.textContent = text(el, neu); };
    if (ruhig.matches || document.hidden || isNaN(alt) || alt === neu) return ende();
    const start = performance.now();
    const schritt = (jetzt) => {
      const p = Math.min(1, (jetzt - start) / DAUER), weich = 1 - Math.pow(1 - p, 3);
      wertEl.textContent = text(el, alt + (neu - alt) * weich);
      if (p < 1) el.wbZahlBild = requestAnimationFrame(schritt);
    };
    el.wbZahlBild = requestAnimationFrame(schritt);
    el.wbZahlEnde = setTimeout(ende, DAUER);   // Endwert auch, wenn keine Bilder laufen (Hintergrund-Tab)
  }
  function start() {
    document.querySelectorAll(".wb-zahl[data-wert]").forEach((el) => { const w = el.dataset.wert; delete el.dataset.wert; setze(el, w); });
  }
  window.wbZahl = { setze };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
