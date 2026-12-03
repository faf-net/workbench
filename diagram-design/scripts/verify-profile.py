#!/usr/bin/env python3
"""Prüft eine HTML-Datei gegen das Workbench-Profil für diagram-design.

Aufruf:
  python3 -I verify-profile.py <datei.html> [--profile workbench.md] [--modus diagramm|seite]
                               [--tokens tokens.json] [--ohne-render]

Je Verstoß eine Zeile mit Fundstelle, am Ende „bestanden“ (Exit 0) oder „FEHLER“ (Exit 1).

Prüfpunkte:
  1  Farben     jeder Hex- und rgb()-Wert in <style>, style- und Farbattributen steht in einer
                Tokentabelle des Profils (hell, dunkel, Terminal, Status, Reihen); benannte
                CSS-Farben sind ein Verstoß. Ausnahmen: AUSNAHMEN unten.
  2  Schriften  nur Instrument Serif, Atkinson Hyperlegible Next, JetBrains Mono und die
                Fallbacks aus dem Profil. Geist ist ein Fehler.
  3  Fokus      höchstens zwei Fokus-Einheiten mit Akzentfüllung oder -kontur. Eine Einheit ist die
                nächste Gruppe mit id oder data-*; ungruppierte Teile, die im Rahmen eines
                Akzentknotens liegen (Typ-Schildchen), zählen zu ihm. Legendenfelder bis 16 px zählen nicht.
  4  Raster     x, y, width, height von <rect> und x1, y1, x2, y2 von <line> durch 4 teilbar; ausgenommen
                alles in einer projizierten Figur (g[data-exploded], g[data-axo-plan]), deren Punkte und
                Führungslinien der Projektion und verify-exploded.py folgen.
  5  Schatten   kein box-shadow, text-shadow, filter, drop-shadow, <filter>.
  6  Statuswort Formen in Salbei, Gold oder Rosé tragen ein Statuswort (Heuristik).
  7  Emoji      keine Emoji. Erlaubt bleiben die Statuszeichen ● ✗ ▸ ⚠ ✔ ⏸ ◐.

--modus seite prüft nur 1, 2, 5 und 7 (für Seiten wie Beispiele und Bausteine). Dort zählen
zusätzlich alle Werte aus tokens.json (--tokens, sonst neben dem Repository oder im
installierten Skill gesucht), und der Token schatten-schwebend ist als Schatten erlaubt.
Lokal verlinkte Stylesheets (<link rel="stylesheet" href="…">) werden mitgeprüft.

Rendercheck: Ist google-chrome vorhanden, entstehen Bildschirmfotos bei 390 und 1280 px Breite,
hell und dunkel, in einem Temp-Ordner. Fehlt Chrome oder scheitert der Aufruf, steht
„übersprungen“ in der Ausgabe; das ist kein Fehler.

Nur Standardbibliothek. MIT-Lizenz wie das Repository faf-net/workbench.
"""
import argparse, html.parser, io, json, os, re, shutil, subprocess, sys, tempfile

HIER = os.path.dirname(os.path.abspath(__file__))

# Farben, die nicht in einer Tabelle stehen, aber vom Profil vorgegeben sind.
AUSNAHMEN = {
    "1e1d1c": "Maske auf Zonenfläche dunkel (Profil, Workbench overrides 6)",
    "ebe6dd": "Maske auf Zonenfläche hell (Profil, Workbench overrides 6)",
}
# Generische Schriftnamen und CSS-Schlüsselwörter, die immer erlaubt sind.
SCHRIFT_FREI = {"serif", "sans-serif", "monospace", "system-ui", "ui-monospace", "ui-sans-serif",
                "ui-serif", "inherit", "initial", "unset", "revert"}
STATUSZEICHEN = set("●✗▸⚠✔⏸◐✓")
STATUSWORT = re.compile(r"\b(OK|GUT|LÄUFT|BEREIT|FERTIG|GESICHERT|ERLEDIGT|AKTIV|FREI|AN|AUS|"
                        r"ACHTUNG|WARNUNG|OFFEN|GESCHÄTZT|PRÜFEN|VOLL|"
                        r"FEHLER|KRITISCH|GESTÖRT|AUSGEFALLEN|GESPERRT|"
                        r"PASS|FAIL|WARN|ERROR|DONE|RUNNING|SKIPPED)\b|[●✗⚠✔✓]")
FARB_ATTR = {"fill", "stroke", "stop-color", "flood-color", "lighting-color", "color", "bgcolor"}
FARB_PROP = re.compile(r"^(color|background(-color)?|fill|stroke|stop-color|flood-color|lighting-color|"
                       r"border(-(top|right|bottom|left))?(-color)?|outline(-color)?|caret-color|"
                       r"text-decoration(-color)?|column-rule(-color)?|accent-color|box-shadow|text-shadow)$")
BENANNT = {"black", "white", "red", "green", "blue", "yellow", "orange", "purple", "gray", "grey",
           "silver", "navy", "teal", "maroon", "olive", "lime", "aqua", "fuchsia", "pink", "brown",
           "gold", "cyan", "magenta", "beige", "ivory", "khaki", "coral", "salmon", "tomato", "violet",
           "indigo", "crimson", "orchid", "plum", "tan", "wheat", "linen", "snow", "azure",
           "lightgray", "lightgrey", "darkgray", "darkgrey", "whitesmoke", "gainsboro", "dimgray",
           "steelblue", "slategray", "darkred", "darkgreen", "darkblue", "orangered", "goldenrod"}
FORMEN = {"rect", "path", "polygon", "polyline", "circle", "ellipse", "line"}
OHNE_ZAEHLUNG = {"defs", "marker", "pattern", "clippath", "mask", "symbol", "lineargradient", "radialgradient"}


def lies(p):
    return io.open(p, encoding="utf-8").read()


def norm_hex(h):
    h = h.lower().lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h[:3])
    return h[:6]


def rgb_hex(m):
    teile = [t.strip() for t in re.split(r"[ ,/]+", m) if t.strip()]
    try:
        r, g, b = (int(round(float(t[:-1]) * 2.55)) if t.endswith("%") else int(round(float(t))) for t in teile[:3])
    except ValueError:
        return None
    return f"{r:02x}{g:02x}{b:02x}"


HEX = re.compile(r"#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
RGB = re.compile(r"rgba?\(([^)]*)\)")


def farben_in(wert):
    """Liefert (roher Text, 6-stelliger Hex) für jede Farbe in einem Wert."""
    for m in HEX.finditer(wert):
        yield m.group(0), norm_hex(m.group(1))
    for m in RGB.finditer(wert):
        h = rgb_hex(m.group(1))
        if h:
            yield m.group(0), h


# --- Profil und Tokens -------------------------------------------------------------------------
class Palette:
    def __init__(self, profil, tokens, seite):
        self.erlaubt, self.quellen = {}, []
        text = lies(profil)
        for z in text.splitlines():
            if z.lstrip().startswith("|"):
                for _, h in farben_in(z):
                    self.erlaubt.setdefault(h, "Profil")
        self.quellen.append(f"Profil {profil} ({len(self.erlaubt)} Werte aus Tabellen)")
        for h, grund in AUSNAHMEN.items():
            self.erlaubt.setdefault(h, "Ausnahme: " + grund)
        # Akzent: Zeile `accent` der Rollentabelle; Status: Tabelle der Statustöne
        self.akzent, self.status = set(), set()
        for z in text.splitlines():
            if re.match(r"\|\s*`accent`\s*\|", z):
                self.akzent |= {h for _, h in farben_in(z)}
            if re.match(r"\|\s*`(salbei|gold|rose)`\s*\|", z):
                self.status |= {h for _, h in farben_in(z)}
        stapel = re.search(r"Font stacks:(.*)", text)
        self.schriften = {"instrument serif", "atkinson hyperlegible next", "jetbrains mono"}
        if stapel:
            for segment in re.findall(r"`([^`]+)`", stapel.group(1)):
                self.schriften |= {s.strip().strip('"\'').lower() for s in segment.split(",")}
        self.schatten_ok = set()
        if tokens:
            tok = json.loads(lies(tokens))
            n = 0
            for t in tok["color"]["tokens"]:
                for v in t["value"].values():
                    for _, h in farben_in(v):
                        if h not in self.erlaubt:
                            self.erlaubt[h] = "tokens.json"; n += 1
            for fam in tok["type"]["families"].values():
                self.schriften |= {s.strip().strip('"').lower() for s in fam.split(",")}
            for t in tok.get("shadow", {}).get("tokens", []):
                for v in t["value"].values():
                    self.schatten_ok.add(re.sub(r"\s+", " ", v.strip().lower()))
                    for _, h in farben_in(v):
                        self.erlaubt.setdefault(h, "tokens.json, " + t["name"])
                self.schatten_ok.add(f"var(--{t['name']})")
            self.quellen.append(f"Tokens {tokens} (+{n} Werte, Schatten {', '.join(t['name'] for t in tok.get('shadow', {}).get('tokens', []))})")
        self.schriften -= {""}


def finde_tokens(datei):
    kandidaten = [os.path.join(HIER, "..", "..", "tokens", "tokens.json"),
                  os.path.join(os.path.dirname(os.path.abspath(datei)), "..", "tokens", "tokens.json"),
                  os.path.expanduser("~/.claude/skills/workbench-design/tokens.json")]
    for k in kandidaten:
        if os.path.exists(k):
            return os.path.normpath(k)
    return None


# --- HTML lesen ---------------------------------------------------------------------------------
class Knoten:
    __slots__ = ("tag", "attr", "zeile", "eltern", "kinder", "text")

    def __init__(self, tag, attr, zeile, eltern):
        self.tag, self.attr, self.zeile, self.eltern, self.kinder, self.text = tag, attr, zeile, eltern, [], []


class Leser(html.parser.HTMLParser):
    LEER = {"meta", "link", "br", "img", "input", "hr", "source", "wbr", "col", "area", "base"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.wurzel = Knoten("#doc", {}, 0, None)
        self.akt = self.wurzel
        self.styles, self.links, self.texte = [], [], []
        self._in = None

    def handle_starttag(self, tag, attrs):
        k = Knoten(tag, {a: (v or "") for a, v in attrs}, self.getpos()[0], self.akt)
        self.akt.kinder.append(k)
        if tag == "link":
            self.links.append(k)
        if tag in ("style", "script"):
            self._in = (tag, self.getpos()[0])
        if tag not in self.LEER:
            self.akt = k

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.LEER and self.akt.tag == tag:
            self.akt = self.akt.eltern

    def handle_endtag(self, tag):
        k = self.akt
        while k is not self.wurzel and k.tag != tag:
            k = k.eltern
        if k is not self.wurzel:
            self.akt = k.eltern
        if self._in and self._in[0] == tag:
            self._in = None

    def handle_data(self, data):
        if self._in and self._in[0] == "style":
            self.styles.append((self._in[1], data))
        elif not self._in or self._in[0] != "script":
            self.akt.text.append(data)
            self.texte.append((self.getpos()[0], data))


def alle(k):
    for c in k.kinder:
        yield c
        yield from alle(c)


def vorfahren(k):
    k = k.eltern
    while k is not None:
        yield k
        k = k.eltern


def text_von(k):
    """Text eines Knotens samt Kindern; Teile mit Leerzeichen getrennt, damit Wortgrenzen bleiben."""
    return " ".join([*k.text, *(text_von(c) for c in k.kinder)])


# --- CSS lesen ----------------------------------------------------------------------------------
def css_deklarationen(css, startzeile):
    """(zeile, selektor, eigenschaft, wert) je Deklaration; Kommentare entfernt, @-Blöcke flach."""
    css = re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), css, flags=re.S)
    aus, stapel, puffer, zeile = [], [], "", startzeile
    pos_zeile = startzeile
    for ch in css:
        if ch == "{":
            stapel.append(puffer.strip()); puffer = ""
        elif ch == "}":
            if puffer.strip():
                aus.extend(_dekl(puffer, stapel, pos_zeile))
            puffer = ""
            if stapel:
                stapel.pop()
        elif ch == ";" and stapel:
            aus.extend(_dekl(puffer, stapel, pos_zeile)); puffer = ""
        else:
            if ch == "\n":
                zeile += 1
            if not puffer.strip():
                pos_zeile = zeile
            puffer += ch
    if puffer.strip() and not stapel:
        for m in re.finditer(r"@import\s+url\(([^)]*)\)", puffer):
            aus.append((pos_zeile, "@import", "@import", m.group(1)))
    return aus


def _dekl(puffer, stapel, zeile):
    s = puffer.strip()
    if s.startswith("@import"):
        return [(zeile, "@import", "@import", s)]
    if ":" not in s or not stapel:
        return []
    p, w = s.split(":", 1)
    return [(zeile, stapel[-1], p.strip().lower(), w.strip())]


def attr_deklarationen(style):
    for teil in style.split(";"):
        if ":" in teil:
            p, w = teil.split(":", 1)
            yield p.strip().lower(), w.strip()


def familien(prop, wert):
    w = re.sub(r"var\([^)]*\)", "", wert)
    teile = [t.strip() for t in w.split(",")]
    if prop == "font" and teile:
        erstes = teile[0].split()
        while erstes and (re.match(r"^[\d.]", erstes[0]) or erstes[0].lower() in
                          {"italic", "normal", "bold", "oblique", "small-caps", "lighter", "bolder"}):
            erstes.pop(0)
        teile[0] = " ".join(erstes)
    return [t.strip("'\" ").lower() for t in teile if t.strip("'\" ")]


# --- Prüfung ------------------------------------------------------------------------------------
class Pruefung:
    def __init__(self, datei, palette, modus):
        self.datei, self.pal, self.modus = datei, palette, modus
        self.befunde = []

    def melde(self, punkt, ort, text):
        self.befunde.append(f"[{punkt}] {ort}: {text}")

    # 1 Farben, 2 Schriften, 5 Schatten aus CSS-Deklarationen
    def css(self, ort_datei, dekl):
        for zeile, sel, prop, wert in dekl:
            ort = f"{ort_datei}:{zeile}"
            if prop == "@import":
                self.google(ort, wert)
                continue
            if prop.startswith("--") or FARB_PROP.match(prop) or prop in ("background-image", "border-image"):
                self.farbwert(ort, prop, wert)
            if prop in ("font-family", "font"):
                self.schrift(ort, prop, wert)
            if prop in ("box-shadow", "text-shadow", "filter", "-webkit-filter", "backdrop-filter"):
                self.schatten(ort, prop, wert)

    def farbwert(self, ort, prop, wert):
        for roh, h in farben_in(wert):
            if h not in self.pal.erlaubt:
                self.melde("1 Farbe", ort, f"{prop}: {roh} steht in keiner Tokentabelle")
        if not prop.startswith("--"):
            ohne = re.sub(r"var\([^)]*\)|url\([^)]*\)|#[0-9a-fA-F]+|rgba?\([^)]*\)", " ", wert.lower())
            for wort in re.findall(r"[a-z]+", ohne):
                if wort in BENANNT:
                    self.melde("1 Farbe", ort, f"{prop}: benannte Farbe „{wort}“")

    def schrift(self, ort, prop, wert):
        for f in familien(prop, wert):
            if f in SCHRIFT_FREI or f in self.pal.schriften:
                continue
            self.melde("2 Schrift", ort, f"{prop}: „{f}“ ist keine Workbench-Schrift" + (" (Geist ist ausgeschlossen)" if "geist" in f else ""))

    def google(self, ort, url):
        for fam in re.findall(r"family=([^&:;\"')]+)", url):
            f = fam.replace("+", " ").lower()
            if f not in self.pal.schriften:
                self.melde("2 Schrift", ort, f"Google Fonts lädt „{fam.replace('+', ' ')}“" + (" (Geist ist ausgeschlossen)" if "geist" in f else ""))

    def schatten(self, ort, prop, wert):
        w = re.sub(r"\s+", " ", re.sub(r"!\s*important\s*$", "", wert.strip().lower()).strip())
        if w in ("none", "initial", "unset", "inherit", ""):
            return
        if self.modus == "seite" and prop == "box-shadow" and w in self.pal.schatten_ok:
            return
        self.melde("5 Schatten", ort, f"{prop}: {wert}")

    def html(self, leser):
        d = os.path.basename(self.datei)
        for start, css in leser.styles:
            self.css(d, css_deklarationen(css, start))
        for l in leser.links:
            href = l.attr.get("href", "")
            if "stylesheet" in l.attr.get("rel", ""):
                if "fonts.googleapis.com" in href:
                    self.google(f"{d}:{l.zeile}", href)
                elif not re.match(r"^[a-z]+:", href):
                    p = os.path.normpath(os.path.join(os.path.dirname(self.datei), href))
                    if os.path.exists(p):
                        self.css(os.path.relpath(p, os.path.dirname(self.datei)), css_deklarationen(lies(p), 1))
        for k in alle(leser.wurzel):
            ort = f"{d}:{k.zeile}"
            for a, v in k.attr.items():
                if a in FARB_ATTR:
                    self.farbwert(ort, a, v)
                elif a == "style":
                    for p, w in attr_deklarationen(v):
                        self.css(d, [(k.zeile, "style", p, w)])
                elif a == "font-family":
                    self.schrift(ort, "font-family", v)
                elif a == "filter" and v.strip() not in ("", "none"):
                    self.melde("5 Schatten", ort, f"filter=\"{v}\"")
            if k.tag in ("filter", "fedropshadow", "fegaussianblur"):
                self.melde("5 Schatten", ort, f"<{k.tag}> im SVG")
        for zeile, t in leser.texte:
            for ch in t:
                if ist_emoji(ch):
                    self.melde("7 Emoji", f"{d}:{zeile}", f"„{ch}“ (U+{ord(ch):04X})")
                    break

    # 3 Fokus, 4 Raster, 6 Statuswort: nur im SVG
    def svg(self, leser, klassen):
        d = os.path.basename(self.datei)
        fokus = {}
        for k in alle(leser.wurzel):
            if k.tag not in FORMEN or any(v.tag in OHNE_ZAEHLUNG for v in vorfahren(k)):
                continue
            if not any(v.tag == "svg" for v in vorfahren(k)):
                continue
            ort = f"{d}:{k.zeile}"
            werte = self.farben_von(k, klassen)
            if werte & self.pal.akzent:
                box = rahmen(k)
                if not (box and box[2] <= LEGENDENFELD and box[3] <= LEGENDENFELD):
                    einheit = self.einheit(k)
                    fokus.setdefault(id(einheit), (einheit, []))[1].append(k)
            if werte & self.pal.status:
                einheit = self.einheit(k, eng=True)
                if not STATUSWORT.search(text_von(einheit).upper()) and not self.wort_in_rechteck(k, leser):
                    self.melde("6 Statuswort", ort, f"<{k.tag}> im Statuston ohne Statuswort in der Gruppe (Heuristik)")
            attrs = ("x", "y", "width", "height") if k.tag == "rect" else ("x1", "y1", "x2", "y2") if k.tag == "line" else ()
            if any(set(v.attr) & PROJEKTION for v in vorfahren(k)):
                attrs = ()   # projizierte Figur: Punkte folgen der Projektion, nicht dem Raster (Profil § Axonometric faces)
            for a in attrs:
                v = k.attr.get(a, "").strip()
                if re.fullmatch(r"-?\d+(\.\d+)?(px)?", v):
                    zahl = float(v.replace("px", ""))
                    if zahl % 4:
                        self.melde("4 Raster", ort, f"<{k.tag} {a}=\"{v}\"> nicht durch 4 teilbar")
        # Ungruppierte Teile (Typ-Schildchen) gehören zum Akzentknoten, in dessen Rahmen sie liegen
        for schluessel, (einheit, teile) in list(fokus.items()):
            b = rahmen(einheit)
            if einheit.tag == "g" or not b:
                continue
            for anderer, (e2, _) in fokus.items():
                b2 = rahmen(e2)
                if anderer != schluessel and e2.tag != "g" and b2 and b2 != b and enthalten(b, b2):
                    fokus.pop(schluessel)
                    break
        if len(fokus) > 2:
            orte = ", ".join(f"Zeile {e.zeile} <{e.tag}{' ' + self.kennung(e) if self.kennung(e) else ''}>" for e, _ in fokus.values())
            self.melde("3 Fokus", d, f"{len(fokus)} Einheiten mit Akzentfarbe, erlaubt sind 2: {orte}")

    def farben_von(self, k, klassen):
        werte = set()
        quellen = [k.attr.get(a, "") for a in ("fill", "stroke")]
        quellen += [w for p, w in attr_deklarationen(k.attr.get("style", "")) if p in ("fill", "stroke")]
        for c in k.attr.get("class", "").split():
            quellen += klassen.get(c, [])
        for q in quellen:
            werte |= {h for _, h in farben_in(q)}
            for var in re.findall(r"var\(\s*(--[\w-]+)", q):
                werte |= self.vars.get(var, set())
        return werte

    @staticmethod
    def kennung(k):
        for a in ("id", "data-part", "data-name", "data-box", "class"):
            if a in k.attr:
                return f'{a}="{k.attr[a]}"' if k.attr[a] else a
        return next((a for a in k.attr if a.startswith("data-")), "")

    def einheit(self, k, eng=False):
        """Fokus-Einheit: nächste Gruppe mit id oder data-*; sonst das Element selbst (eng: die Elterngruppe)."""
        for v in vorfahren(k):
            if v.tag == "svg":
                break
            if v.tag == "g" and ("id" in v.attr or any(a.startswith("data-") for a in v.attr)):
                return v
        if eng and k.eltern is not None and k.eltern.tag == "g":
            return k.eltern
        return k

    @staticmethod
    def wort_in_rechteck(k, leser):
        if k.tag != "rect":
            return False
        try:
            x, y, w, h = (float(k.attr.get(a, "0")) for a in ("x", "y", "width", "height"))
        except ValueError:
            return False
        for t in alle(leser.wurzel):
            if t.tag == "text":
                try:
                    tx, ty = float(t.attr.get("x", "nan")), float(t.attr.get("y", "nan"))
                except ValueError:
                    continue
                if x <= tx <= x + w and y <= ty <= y + h and STATUSWORT.search(text_von(t).upper()):
                    return True
        return False


LEGENDENFELD = 16   # Akzentfelder bis 16 × 16 px sind Legendenmuster, kein Fokus
PROJEKTION = {"data-exploded", "data-axo-plan"}   # Wurzeln projizierter Figuren: dort kein Rastertest


def rahmen(k):
    """(x, y, breite, höhe) für rect, line, circle, ellipse; sonst None."""
    try:
        f = lambda a, d="0": float(k.attr.get(a, d).replace("px", ""))
        if k.tag == "rect":
            return (f("x"), f("y"), f("width"), f("height"))
        if k.tag == "line":
            x1, y1, x2, y2 = f("x1"), f("y1"), f("x2"), f("y2")
            return (min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))
        if k.tag in ("circle", "ellipse"):
            rx, ry = f("r", k.attr.get("rx", "0")), f("r", k.attr.get("ry", "0"))
            return (f("cx") - rx, f("cy") - ry, 2 * rx, 2 * ry)
    except ValueError:
        return None
    return None


def enthalten(innen, aussen):
    return (aussen[0] <= innen[0] and aussen[1] <= innen[1]
            and innen[0] + innen[2] <= aussen[0] + aussen[2] and innen[1] + innen[3] <= aussen[1] + aussen[3])


def ist_emoji(ch):
    o = ord(ch)
    if ch in STATUSZEICHEN:
        return False
    return (0x1F000 <= o <= 0x1FAFF or o == 0xFE0F or 0x2600 <= o <= 0x27BF or 0x2B00 <= o <= 0x2BFF
            or o in (0x231A, 0x231B, 0x2328, 0x23CF) or 0x23E9 <= o <= 0x23FA)


def variablen_und_klassen(leser, datei):
    """CSS-Variablen (Name → Hex-Werte über alle Themen) und Klassen → fill/stroke-Werte."""
    vars_, klassen = {}, {}
    quellen = [(s, z) for z, s in leser.styles]
    for l in leser.links:
        href = l.attr.get("href", "")
        if "stylesheet" in l.attr.get("rel", "") and not re.match(r"^[a-z]+:", href):
            p = os.path.normpath(os.path.join(os.path.dirname(datei), href))
            if os.path.exists(p):
                quellen.append((lies(p), 1))
    roh = {}
    for css, z in quellen:
        for _, sel, prop, wert in css_deklarationen(css, z):
            if prop.startswith("--"):
                roh.setdefault(prop, []).append(wert)
            elif prop in ("fill", "stroke"):
                for teil in sel.split(","):
                    m = re.findall(r"\.([\w-]+)", teil.strip().split()[-1] if teil.strip() else "")
                    for c in m[-1:]:
                        klassen.setdefault(c, []).append(wert)
    def aufloesen(name, tiefe=0):
        if tiefe > 8:
            return set()
        aus = set()
        for w in roh.get(name, []):
            aus |= {h for _, h in farben_in(w)}
            for v in re.findall(r"var\(\s*(--[\w-]+)", w):
                aus |= aufloesen(v, tiefe + 1)
        return aus
    for n in roh:
        vars_[n] = aufloesen(n)
    return vars_, klassen


def render(datei):
    chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable") or shutil.which("chromium")
    if not chrome:
        return ["Rendercheck: übersprungen (google-chrome nicht gefunden)"]
    ziel = tempfile.mkdtemp(prefix="verify-profile-")
    profil = tempfile.mkdtemp(prefix="verify-profile-chrome-")
    zeilen, url = [], "file://" + os.path.abspath(datei)
    try:
        for breite, hoehe in ((390, 1400), (1280, 1000)):
            for thema, zusatz in (("hell", []), ("dunkel", ["--force-dark-mode"])):
                bild = os.path.join(ziel, f"{os.path.splitext(os.path.basename(datei))[0]}-{breite}-{thema}.png")
                cmd = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profil}",
                       "--no-first-run", "--virtual-time-budget=4000", f"--window-size={breite},{hoehe}",
                       f"--screenshot={bild}", *zusatz, url]
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                if r.returncode != 0 or not os.path.exists(bild):
                    return [f"Rendercheck: übersprungen (Chrome-Aufruf scheiterte: {(r.stderr or '').strip().splitlines()[-1:] or r.returncode})"]
                zeilen.append(f"Rendercheck: {breite} px {thema}: {bild}")
    except (OSError, subprocess.TimeoutExpired) as e:
        return [f"Rendercheck: übersprungen ({e.__class__.__name__})"]
    finally:
        shutil.rmtree(profil, ignore_errors=True)
    return zeilen


def main():
    ap = argparse.ArgumentParser(description="Prüft eine HTML-Datei gegen das Workbench-Profil.")
    ap.add_argument("datei")
    ap.add_argument("--profile", default=None, help="Profil, Standard: workbench.md neben scripts/")
    ap.add_argument("--modus", choices=("diagramm", "seite"), default="diagramm")
    ap.add_argument("--tokens", default=None, help="tokens.json (im Modus seite gesucht, sonst nur wenn angegeben)")
    ap.add_argument("--ohne-render", action="store_true", help="keine Bildschirmfotos")
    a = ap.parse_args()

    profil = a.profile or next((p for p in (os.path.join(HIER, "..", "workbench.md"),
                                             os.path.expanduser("~/.diagram-design/profiles/workbench.md")) if os.path.exists(p)), None)
    if not profil or not os.path.exists(profil):
        sys.exit("Profil workbench.md nicht gefunden, bitte mit --profile angeben")
    tokens = a.tokens or (finde_tokens(a.datei) if a.modus == "seite" else None)
    pal = Palette(os.path.normpath(profil), tokens, a.modus == "seite")

    leser = Leser()
    leser.feed(lies(a.datei)); leser.close()
    pr = Pruefung(a.datei, pal, a.modus)
    pr.vars, klassen = variablen_und_klassen(leser, a.datei)
    pr.html(leser)
    if a.modus == "diagramm":
        pr.svg(leser, klassen)

    punkte = "1 2 3 4 5 6 7" if a.modus == "diagramm" else "1 2 5 7"
    print(f"verify-profile · {a.datei} · Modus {a.modus} · Prüfpunkte {punkte}")
    for q in pal.quellen:
        print("  Quelle:", q)
    def reihenfolge(b):
        m = re.match(r"\[(\d)[^\]]*\] (.*?)(?::(\d+))?: ", b)
        return (int(m.group(1)), m.group(2), int(m.group(3) or 0)) if m else (9, "", 0)
    for b in sorted(dict.fromkeys(pr.befunde), key=reihenfolge):
        print(" ", b)
    for z in ([] if a.ohne_render else render(a.datei)):
        print(" ", z)
    if pr.befunde:
        print(f"FEHLER: {len(pr.befunde)} Verstöße")
        return 1
    print("bestanden")
    return 0


if __name__ == "__main__":
    sys.exit(main())
