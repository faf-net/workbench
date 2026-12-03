# Zahl (`wb-zahl`)

Eine Zahl für Dauerbildschirme, die sich ändert, ohne zu springen. Sie wechselt in 400 ms weich zum neuen Wert, behält dabei ihre Breite und sagt mit einem Pfeil, in welche Richtung sie sich bewegt hat.

> Ergänzung zu Workbench 1.0, noch nicht Teil des Design Systems. Keine Abhängigkeit: `wb-zahl.css` und `wb-zahl.js` (rund 30 Zeilen) genügen, dazu `css/workbench.css`.

**Was du lieferst:** den Wert als Zahl (`data-wert`, Punkt als Dezimaltrenner), die Nachkommastellen (`data-stellen`), die Einheit (`data-einheit`), eine Breite in `ch`, die den längsten erwarteten Wert fasst, und einen Namen für Bildschirmleser (`data-name`).

```html
<link rel="stylesheet" href="css/workbench.css">
<link rel="stylesheet" href="components/wb-zahl/wb-zahl.css">
<script src="components/wb-zahl/wb-zahl.js" defer></script>

<span class="wb-zahl wb-zahl--gross" role="img" data-name="Belegt" data-wert="1740" data-stellen="0" data-einheit="GB"
      data-gut="tief" style="--wb-zahl-breite: 6ch">
  <span class="wb-zahl__wert">1.740</span><span class="wb-zahl__einheit">GB</span><span class="wb-zahl__trend" aria-hidden="true"></span>
</span>
```

Ändern: `wbZahl.setze(element, 1752)`. Der Baustein formatiert deutsch (`1.740`, `4,5`), rechnet den Übergang und setzt `aria-label` auf den Endwert samt Einheit und Richtung, zum Beispiel „Belegt: 1.752 GB, steigend“.

- **Ziffern** in JetBrains Mono mit `tabular-nums`. Normal `mono-text` 13 px, mit `--gross` `zahl-gross` 34 px in 800. Farbe `fett`, Einheit `gedaempft`.
- **Feste Breite:** `--wb-zahl-breite` in `ch`. In einer Monospace-Schrift ist jede Ziffer, jeder Punkt und jedes Komma genau 1 ch breit, deshalb verschiebt sich beim Wechsel nichts. Für `1.740` reichen 5 ch, für `12,5` 4 ch.
- **Übergang:** höchstens 400 ms, `cubic-bezier(.2, 0, 0, 1)` bzw. dieselbe Kurve im Skript: schnell los, weich angekommen, kein Überschwingen. Derselbe Takt wie die Bewegung in Diagrammen.
- **Ohne Bewegung:** Bei `prefers-reduced-motion: reduce` springt der Wert sofort, und der Pfeil wechselt ohne Übergang.
- **Farbe entscheidet nie allein.** Die Richtung trägt der Pfeil `↑ ↓ →`, für Bildschirmleser das Wort im `aria-label`. `data-gut="hoch"` oder `"tief"` färbt den Pfeil zusätzlich in `salbei` (gut) oder `rose` (schlecht). Ohne `data-gut` bleibt er `gedaempft`.
- **Bildschirmleser:** `role="img"` mit `aria-label` liest den Endwert einmal vor, nicht die Zwischenwerte. Kein `aria-live`: Ein Dauerbildschirm, der alle paar Sekunden spricht, ist nicht zu benutzen.
- Sagt die Zahl etwas Geschätztes, gehört „geschätzt“ daneben, wie bei jeder Zahl in Workbench.
