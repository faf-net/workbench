# Diagramme mit diagram-design

Schaubilder (Architektur, Abläufe, Sequenzen, Zeitleisten, Explosionszeichnungen, Grundrisse und rund 45 weitere Typen) zeichne ich mit dem Claude-Code-Plugin [diagram-design](https://github.com/cathrynlavery/diagram-design) von Cathryn Lavery (MIT). Es erzeugt eine eigenständige HTML-Datei mit eingebettetem SVG und holt Farben und Schriften aus einem austauschbaren Profil. Das Profil `workbench.md` in diesem Ordner gibt ihm die Workbench-Farben und -Schriften. Ich nutze es auf allen Rechnern, auf denen Claude Code läuft.

## Einrichten

```
bash diagram-design/install.sh                          # Linux, macOS, Git Bash
pwsh -File diagram-design/Install-DiagramDesign.ps1     # Windows
```

Beide Skripte installieren das Plugin über die Kommandozeile von Claude Code (`claude plugin install`), sichern die Werksfassung als `~/.diagram-design/profiles/default.md` und setzen `workbench` als Profil und als Standard der Installation, und zwar in jeder Fassung des Plugins, die im Cache liegt. Den Prüfer `scripts/verify-profile.py` legen sie nach `~/.diagram-design/scripts/`. Achtung: `claude plugin install` holt dabei die neueste Fassung des Plugins. Danach in Claude Code `/reload-plugins` eingeben. **Nach jedem Update des Plugins erneut ausführen**, weil das Update die mitgelieferte Stilvorlage ersetzt.

Statt des Skripts geht es auch von Hand:

```
/plugin marketplace add cathrynlavery/diagram-design
/plugin install diagram-design@diagram-design
```

und danach `workbench.md` nach `~/.diagram-design/profiles/workbench.md` kopieren. Eine Datei `.diagram-design` mit der Zeile `profile: workbench` im Projektordner wählt das Profil für dieses Projekt.

## Was das Profil festlegt

| Rolle im Plugin | Workbench | dunkel / hell |
|---|---|---|
| paper · paper-2 | grund · panel | `#1a1918` `#232120` / `#efeae1` `#f7f3ec` |
| ink · muted | schrift · gedämpft | `#e9e3d8` `#a49c90` / `#2a2724` `#6a6258` |
| accent · accent-tint | Bernstein · dezent | `#cc9166` `#3e3128` / `#975b34` `#ddcdbe` |
| link | Stahl | `#7d97ab` / `#456579` |
| Reihen | Stahl · Petrol · Gold | höchstens vier zusammen mit Bernstein |
| Schrift | Instrument Serif · Atkinson Hyperlegible Next · JetBrains Mono | Titel · Namen · Technisches |

Dunkel ist das Hauptthema, gedruckt wird hell. Bernstein steht nur auf ein bis zwei Elementen, dem Fokus.

**Explosionszeichnung und Grundriss** (Typen *exploded axonometric* und *axonometric plan*): Die drei Seiten eines Körpers sind die drei Workbench-Flächen, oben `panel-2`, links `panel`, rechts `rille` (hell `panel`, `panel-2`, `rille`), deckend und ohne Schatten. Nur das Teil im Fokus trägt Bernstein, in den festen Tönungen `band`, `marker` und `dezent`.

**Bewegung:** ein Takt von 400 ms mit `cubic-bezier(.2,0,0,1)`, schnell los und weich angekommen, ohne Überschwingen. Halten 800 ms je Schritt. Bernstein trägt nur, was sich bewegt. Das Standbild enthält die ganze Aussage und erscheint bei `prefers-reduced-motion`, im Druck und ohne JavaScript. Ein Abschnitt „Workbench overrides“ am Anfang des Profils ersetzt Geist durch Atkinson und Geist Mono durch JetBrains Mono. Die Checkliste des Plugins verbietet JetBrains Mono, weil generische Diagramme sie für alles verwenden. Hier steht sie nur bei Technischem, also dort, wo das Plugin Monospace vorsieht.

## Prüfen

```
python3 diagram-design/scripts/verify-profile.py diagramm.html                 # Diagramm, alle sieben Punkte
python3 diagram-design/scripts/verify-profile.py seite.html --modus seite      # Seite: Farben, Schriften, Schatten, Emoji
```

Der Prüfer ergänzt die Prüfskripte des Plugins um das, was nur dieses Profil verlangt. Er meldet jeden Verstoß mit Fundstelle und endet mit „bestanden“ (Exit 0) oder „FEHLER“ (Exit 1):

1. Jede Farbe steht in einer Tabelle des Profils (im Modus `seite` zusätzlich in `tokens/tokens.json`).
2. Nur Instrument Serif, Atkinson Hyperlegible Next und JetBrains Mono, kein Geist.
3. Höchstens zwei Fokus-Einheiten in Bernstein.
4. Rechtecke und Linien auf dem 4er-Raster, außer in projizierten Figuren.
5. Keine Schatten (im Modus `seite` ist `schatten-schwebend` erlaubt).
6. Flächen in Salbei, Gold oder Rosé tragen ein Statuswort. Diese Prüfung ist eine Heuristik.
7. Keine Emoji.

Ist `google-chrome` vorhanden, legt er Bildschirmfotos bei 390 und 1280 px, hell und dunkel, in einen Temp-Ordner. Nur Standardbibliothek, kein Playwright. `scripts/fixtures/` enthält ein Beispiel, das besteht, und eines, das an jedem Punkt scheitert.

## Was ich beim Testen gelernt habe

- **Masken auf Zonen:** Die Masken hinter Beschriftungen brauchen die Farbe der Zonenfläche (`#1e1d1c` dunkel, `#ebe6dd` hell), sonst stehen dunkle Flecken im Bild. Steht im Profil.
- **Kontrast:** Die Kontrastprüfung des Plugins (`verify-contrast.py`) meldet einen Befund: Helle Schrift auf halbdurchsichtigem Bernstein erreicht im hellen Modus 3,77 : 1. Deshalb sind Bernsteinflächen mit Text im hellen Modus deckend (4,92 : 1).
- **Raster in der Legende:** Das Plugin legt die Größe der Legendenfelder nicht fest. Ohne Vorgabe entstanden Felder von 14 × 10 px neben dem 4er-Raster. Das Profil nennt deshalb 16 × 12 px.
- **Raster in der Explosionszeichnung:** Die Prüfung des Plugins verlangt Führungslinien 6 px neben dem Teil. Innerhalb der projizierten Figur gilt das 4er-Raster deshalb nicht, außerhalb schon.
- **Für Seiten mit Hell und Dunkel** (eingebettet in eine Webseite oder ein Artefakt) laufen die Farben im SVG über CSS-Variablen statt fester Werte. Ports und Adressen bleiben in solchen Ausgaben draußen.
