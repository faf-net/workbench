# React mit shadcn/ui

Workbench liefert Optik: Farben, Schrift, Raster, Ecken. Verhalten liefert es nicht. Für React-Oberflächen gilt deshalb: **shadcn/ui auf Radix als Fundament, Workbench als Theme darüber.** Radix bringt Tastaturbedienung, Fokusführung und ARIA mit; shadcn legt die Komponenten als Quelltext ins Projekt; `css/workbench-shadcn.css` gibt ihnen die Workbench-Farben.

`css/workbench-shadcn.css` wird aus `tokens/tokens.json` erzeugt. Nicht von Hand ändern: Weichen Datei und Tokens ab, gewinnen die Tokens.

## Einrichten

1. Projekt mit shadcn/ui und Tailwind CSS v4 anlegen, wie es die shadcn-Dokumentation beschreibt.
2. In der globalen CSS-Datei (meist `app/globals.css` oder `src/index.css`) die Blöcke `:root`, `.dark` und `@theme inline`, die `shadcn init` erzeugt hat, durch den Inhalt von `css/workbench-shadcn.css` ersetzen. Die Zeilen `@import "tailwindcss";` und `@import "tw-animate-css";` bleiben davor stehen.
3. Die Schriften laden, zum Beispiel im `<head>`:

```html
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Atkinson+Hyperlegible+Next:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap">
```

4. Den Knopf `destructive` anpassen: shadcn setzt dort fest `text-white`, Workbench braucht `text-destructive-foreground`. In `components/ui/button.tsx` die eine Klasse tauschen.

Themen: Dunkel ist der Standard. Hell kommt über `prefers-color-scheme`, über `data-theme="light"` oder über die Klasse `.light` am `<html>`. `next-themes` funktioniert mit `attribute="class"` und mit `attribute="data-theme"`, weil die Datei beide Kennungen versteht.

## Zuordnung

| shadcn | Workbench dunkel | Workbench hell | Warum |
|---|---|---|---|
| `background` | `grund` | `grund` | Der Grund ist warm. |
| `foreground` | `schrift` | `schrift` | Fließtext. |
| `card`, `popover` | `panel` | `panel` | Zweite Flächenebene. Karten ohne Schatten, Popover mit `schatten-schwebend`. |
| `card-foreground`, `popover-foreground` | `schrift` | `schrift` | |
| `primary` | `bernstein` | `bernstein` | Der eine laute Akzent: der Hauptknopf, höchstens einer je Bereich. |
| `primary-foreground` | `on-bernstein` | `on-bernstein` | Text auf voller Bernsteinfläche, 6,53 : 1 dunkel, 4,92 : 1 hell. |
| `secondary` | `panel-2` | `panel-2` | Zweitknopf wie `.wb-knopf`. |
| `secondary-foreground` | `schrift` | `schrift` | |
| `muted` | `panel-2` | `panel-2` | Zurückgenommene Flächen (Reiterleiste, Platzhalter). |
| `muted-foreground` | `gedaempft` | `gedaempft` | Nebentext und Beschriftungen. Nie `schwach`, das ist kein Text. |
| `accent` | `marker-bernstein` | `marker-bernstein` | In shadcn ist `accent` die Fläche unter einem überfahrenen oder fokussierten Menüeintrag, nicht der Markenakzent. Workbench färbt diese Fläche im Baustein „Schwebend“ schon mit `marker-bernstein`. |
| `accent-foreground` | `fett` | `fett` | Text auf kräftigem Marker. |
| `destructive` | `rose` | `rose` | Kritisch. Als Text auf `background` und `card` mindestens 4,94 : 1. |
| `destructive-foreground` | `grund` | `panel` | Text auf voller Rosé-Fläche (shadcn v4 kennt die Variable nicht mehr, siehe Einrichten, Schritt 4). |
| `border` | `linie` | `linie` | Trennlinien. Rein schmückend, darum ohne Mindestkontrast. |
| `input` | `rand-bedien` | `rand-bedien` | Rahmen von Feldern. Muss als Bedienelement mindestens 3 : 1 erreichen, `linie` schafft das nicht. |
| `ring` | `fokus` (Stahl) | `fokus` (Stahl) | Fokusring 2 px. Nie Bernstein: Der Akzent gehört dem Inhalt. |
| `chart-1` bis `chart-4` | `diagramm-1` bis `diagramm-4` | ebenso | Bernstein · Stahl · Petrol · Gold. Höchstens vier Reihen, Beschriftung direkt an der Reihe. |
| `chart-5` | `gedaempft` | `gedaempft` | shadcn verlangt fünf. Eine fünfte Reihe nur, wenn es nicht anders geht. Nie Malve, weil Petrol schon belegt ist. |
| `sidebar` | `rille` | `panel-2` | Seitenleiste eine Stufe unter dem Grund, wie im Obsidian-Theme. |
| `sidebar-foreground` | `schrift` | `schrift` | |
| `sidebar-primary`, `-foreground` | `bernstein`, `on-bernstein` | ebenso | Der aktive Eintrag. |
| `sidebar-accent`, `-foreground` | `panel-2`, `fett` | `rille`, `fett` | Überfahrener Eintrag, neutral. |
| `sidebar-border`, `sidebar-ring` | `linie`, `fokus` | ebenso | |
| `radius` | `ecke-karte` 6 px | | Karten, Dialoge, Popover. |
| `radius-sm`, `radius-md` | `ecke-marker` 3 px | | Knöpfe, Felder, Marker. shadcn würde aus `radius` 2 und 4 px ableiten, die es in Workbench nicht gibt. |
| `radius-lg`, `radius-xl` | `ecke-karte` 6 px | | Workbench hat keine größere Ecke. |
| `shadow-2xs` bis `shadow-sm` | keiner | | Karten, Knöpfe und Felder haben keinen Schatten. Tiefe kommt aus den Flächenebenen. |
| `shadow-md` bis `shadow-2xl` | `schatten-schwebend` | | Nur was über dem Inhalt schwebt: Popover, Menü, Dialog, Meldung. |
| `font-sans`, `font-mono`, `font-serif` | Atkinson Hyperlegible Next, JetBrains Mono, Instrument Serif | | Titel in Serif, Text und Bedienung in Sans, Zahlen und Technisches in Mono mit `tabular-nums`. |

Geprüft nach WCAG: alle Text-Paare mindestens 4,5 : 1, Rahmen von Bedienelementen, Fokusring und Diagrammreihen mindestens 3 : 1, in beiden Themen. Knappste Werte (gemessen): hell `sidebar-ring` auf `sidebar-accent` 4,50 : 1 und `chart-3` auf `background` 4,50 : 1, dunkel `input` auf `card` 3,37 : 1.

## Regeln für React-Oberflächen

- **Komponenten aus shadcn/ui, nicht von Grund auf.** Knopf, Feld, Auswahl, Dialog, Menü, Reiter, Tabelle: zuerst die shadcn-Komponente nehmen und nur über die Variablen färben. Eigene Komponenten nur für das, was es dort nicht gibt.
- **Verhalten kommt von Radix.** Tastatur, Fokusfalle, Rückgabe des Fokus, ARIA-Rollen nicht nachbauen.
- **Spezialisten nur mit Workbench-Tokens.** Sonner für Meldungen und cmdk für die Befehlspalette passen, weil shadcn sie schon einbindet. Sie bekommen keine eigenen Farben, sondern lesen dieselben Variablen.
- **Ausgeschlossen** sind Leucht-, Verlaufs- und Animationseffekte aus Sammlungen wie Aceternity UI und Magic UI (Glühen, Funken, Lichtstrahlen, wandernde Ränder). Sie widersprechen der Grundregel „Instrumententafel, keine Leuchtreklame“.
- **Ausgeschlossen** sind auch Werkzeuge und Skills, die je Thema eigene Farben wählen oder Paletten erzeugen. Die Farben stehen in `tokens/tokens.json`.
- Statuswerte tragen immer ein Wort, Zahlen stehen in JetBrains Mono. Für sich ändernde Zahlen auf Dauerbildschirmen gibt es den Baustein `components/wb-zahl/`.

## Ohne Tailwind

Die Variablen funktionieren auch in reinem HTML. `examples/shadcn-theme.html` zeigt Knopf, Karte, Feld und Meldung nur mit `css/workbench-shadcn.css`, ohne npm.
