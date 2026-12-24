#!/usr/bin/env python3
"""Testet die erzeugte Fensterdekoration src/aurorae/Luna<Variante>/.

Prüft: aktuell gegenüber tokens/luna.json, metadata.desktop (ohne lädt Aurorae das Theme
nicht), rc-Schlüssel, die Aurorae v6.8.4 kennt, alle Rahmen- und Knopf-Elemente, die
Aurorae anfragt (Namen aus v2/decorationtheme.cpp und decorationbutton.cpp), passende
Teilgrößen, keine SVG-Funktionen, die Qt SVG nicht kann, lesbare Titel und – wenn PySide6
da ist – dass Qt SVG jede Datei ohne Warnung zeichnet und die Knöpfe richtig aussehen.

Aufruf: python3 tests/test-aurorae.py   (QT_PYTHON=… für die Qt-Prüfungen)
"""
import configparser
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VARIANT = os.environ.get("XP_VARIANT", "blue")      # nur für die Qt-Prüfung im Unterprozess
THEME = ROOT / "src" / "aurorae" / f"Luna{VARIANT.capitalize()}"
sys.path.insert(0, str(ROOT / "tools"))
from luna_tokens import VARIANTS, load_variant  # noqa: E402

NS = "{http://www.w3.org/2000/svg}"
PIECES = ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright")
BUTTON_STATES = ("active", "hover", "pressed", "inactive", "hover-inactive", "pressed-inactive",
                 "deactivated", "deactivated-inactive")
BUTTONS = ("minimize", "maximize", "restore", "close")
FORBIDDEN = ("clipPath", "feComponentTransfer", "mask", "text", "image", "foreignObject", "filter")
# Schlüssel, die aurorae v6.8.4 v2/decorationtheme.cpp liest
KNOWN_GENERAL = {"ActiveTextColor", "InactiveTextColor", "TitleAlignment", "TitleVerticalAlignment",
                 "Animation", "DecorationPosition", "ButtonGroupHover"}
KNOWN_LAYOUT = {
    "BorderLeft", "BorderRight", "BorderBottom", "BorderTop",
    "TitleEdgeTop", "TitleEdgeBottom", "TitleEdgeLeft", "TitleEdgeRight",
    "TitleEdgeTopMaximized", "TitleEdgeBottomMaximized", "TitleEdgeLeftMaximized", "TitleEdgeRightMaximized",
    "TitleBorderLeft", "TitleBorderRight", "TitleHeight",
    "ButtonWidth", "ButtonWidthMinimize", "ButtonWidthMaximizeRestore", "ButtonWidthClose",
    "ButtonWidthAlldesktops", "ButtonWidthKeepabove", "ButtonWidthKeepbelow", "ButtonWidthShade",
    "ButtonWidthHelp", "ButtonWidthMenu", "ButtonWidthAppMenu",
    "ButtonHeight", "ButtonSpacing", "ButtonMarginTop", "ButtonMarginTopMaximized", "ExplicitButtonSpacer",
    "PaddingLeft", "PaddingRight", "PaddingTop", "PaddingBottom",
}

passed = failed = 0


def ok(cond, msg):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print("  FAIL  " + msg)


def luminance(rgb):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def svg_ids(path):
    root = ET.parse(path).getroot()
    out = {}
    for el in root.iter():
        if el.get("id"):
            out[el.get("id")] = el
    return root, out


def rect_of(el):
    """Maße eines Elements: svgframe schreibt Gruppen, deren erstes Kind ein unsichtbares
    Rechteck in voller Elementgröße ist (danach richtet sich boundsOnElement)."""
    if el.tag == NS + "g":
        el = list(el)[0]
    return tuple(float(el.get(k, 0)) for k in ("x", "y", "width", "height"))


def visible_children(el):
    return [c for c in el if c.get("fill-opacity") != "0"]


def rc():
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    cp.read(THEME / f"{THEME.name}rc", encoding="utf-8")
    return cp


def main():
    global VARIANT, THEME
    r = subprocess.run([sys.executable, str(ROOT / "tools/make-aurorae.py"), "--check"],
                       capture_output=True, text=True)
    ok(r.returncode == 0, "Fensterdekoration aktuell (tools/make-aurorae.py --check)\n" + r.stdout)
    for VARIANT, name in VARIANTS.items():
        THEME = ROOT / "src" / "aurorae" / f"Luna{name}"
        before = failed
        check_theme(load_variant(VARIANT))
        if failed > before:
            print(f"  ^ in {THEME.name}")
    print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
    return 1 if failed else 0


def check_theme(t):
    # metadata.desktop
    md = configparser.ConfigParser(interpolation=None)
    md.optionxform = str
    md.read(THEME / "metadata.desktop", encoding="utf-8")
    ok(md.has_section("Desktop Entry"), "metadata.desktop: [Desktop Entry]")
    entry = md["Desktop Entry"] if md.has_section("Desktop Entry") else {}
    ok(entry.get("Name", "") != "", "metadata.desktop: Name")
    ok(entry.get("X-KDE-PluginInfo-Name") == THEME.name, "metadata.desktop: Name = Ordnername (Theme-Id)")
    ok(entry.get("X-KDE-PluginInfo-License") == "CC-BY-SA-4.0", "metadata.desktop: Lizenz")

    # rc
    cp = rc()
    ok(cp.has_section("General") and cp.has_section("Layout"), "rc: [General] und [Layout]")
    unknown = (set(cp["General"]) - KNOWN_GENERAL) | (set(cp["Layout"]) - KNOWN_LAYOUT)
    ok(not unknown, f"rc: nur bekannte Schlüssel (unbekannt: {sorted(unknown)})")
    lay = {k: int(v) for k, v in cp["Layout"].items()}
    title_h = lay["TitleEdgeTop"] + lay["TitleHeight"] + lay["TitleEdgeBottom"]
    ok(title_h == t.metric("titlebar.height"), f"Titelleiste {title_h} px = Token titlebar.height")
    ok(lay["BorderLeft"] == lay["BorderRight"] == lay["BorderBottom"] == t.metric("window.border.width"),
       "Rahmenbreite = Token window.border.width")
    ok(lay["ButtonWidth"] == lay["ButtonHeight"] == t.metric("titlebutton.size"), "Knöpfe quadratisch, Token-Größe")
    ok(lay["ButtonSpacing"] == t.metric("titlebutton.spacing"), "Knopfabstand = Token")
    ok(lay["ButtonHeight"] <= lay["TitleHeight"], "Knöpfe passen in die Titelzeile")
    ok(all(lay[f"Padding{s}"] == 0 for s in ("Left", "Right", "Top", "Bottom")), "kein Schatten (XP hatte keinen)")
    gen = cp["General"]
    ok(gen.get("TitleAlignment") == "Left", "Titel links wie XP")
    text_rgb = tuple(int(v) for v in gen["ActiveTextColor"].split(","))
    inact_rgb = tuple(int(v) for v in gen["InactiveTextColor"].split(","))

    # Rahmen
    root, ids = svg_ids(THEME / "decoration.svg")
    for tag in FORBIDDEN:
        ok(not list(root.iter(NS + tag)), f"decoration.svg: kein <{tag}>")
    for prefix in ("decoration", "decoration-inactive"):
        for piece in PIECES:
            ok(f"{prefix}-{piece}" in ids, f"decoration.svg: {prefix}-{piece}")
        if f"{prefix}-top" in ids:
            top_h = rect_of(ids[f"{prefix}-top"])[3]
            ok(top_h == title_h, f"{prefix}-top hoch wie die Titelleiste ({top_h} ≠ {title_h})")
            ok(rect_of(ids[f"{prefix}-topleft"])[2] >= 8, f"{prefix}: Eckstück fasst die Rundung (8 px)")
            bottom_h = rect_of(ids[f"{prefix}-bottom"])[3]
            ok(bottom_h >= 4, f"{prefix}-bottom mind. 4 px (KWin hebt bei „Normal“ auf 4 an, sonst Lücke)")
            # keine 1-px-Streifen in den Seitenteilen: alles dort reicht über die volle Höhe
            for side in ("left", "right"):
                sx, sy, sw, sh = rect_of(ids[f"{prefix}-{side}"])
                ys = {float(v) for c in visible_children(ids[f"{prefix}-{side}"])
                      for v in re.findall(r"[ ,L](-?[\d.]+)(?= |Z|$)", " " + c.get("d", ""))}
                ok(ys <= {sy, sy + sh}, f"{prefix}-{side}: nur durchgehende Streifen ({sorted(ys)})")
        c = ids.get(f"{prefix}-center")
        ok(c is not None and not visible_children(c), f"{prefix}-center leer (Fensterinhalt darunter)")
    for prefix in ("decoration-maximized", "decoration-maximized-inactive"):
        ok(f"{prefix}-center" in ids, f"decoration.svg: {prefix}-center (Aurorae malt maximiert nur die Mitte)")
        ok(f"{prefix}-hint-tile-center" in ids, f"decoration.svg: {prefix}-hint-tile-center")
        if f"{prefix}-center" in ids:
            ok(rect_of(ids[f"{prefix}-center"])[3] >= 2 * title_h,
               f"{prefix}-center hoch genug, dass sich bis 200 % nichts wiederholt")

    # Lesbarkeit des Titels (Mitte des Verlaufs, wo die Schrift steht)
    # Oliv: XP legte einen Schatten unter die weiße Schrift, das kann Aurorae nicht; fett und groß → Grenze 3
    minimum = 3.0 if VARIANT == "olive" else 4.5
    mid = hex_rgb(t.gradient_at("titlebar.active", 0.5))
    ok(contrast(text_rgb, mid) >= minimum, f"aktiver Titel lesbar ({contrast(text_rgb, mid):.2f} ≥ {minimum})")
    sys.path.insert(0, str(ROOT / "tools"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("mk", ROOT / "tools" / "make-aurorae.py")
    mk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mk)
    inactive_mid = hex_rgb(dict(mk.palette(t, True)["title"])[0.4])
    ok(contrast(inact_rgb, inactive_mid) >= 1.25,
       f"inaktiver Titel vom Hintergrund unterscheidbar ({contrast(inact_rgb, inactive_mid):.2f})")
    ok(contrast(text_rgb, mid) > contrast(inact_rgb, inactive_mid), "aktiver Titel kräftiger als inaktiver")

    # Knöpfe
    for b in BUTTONS:
        path = THEME / f"{b}.svg"
        ok(path.exists(), f"{b}.svg vorhanden")
        if not path.exists():
            continue
        root, ids = svg_ids(path)
        for tag in FORBIDDEN:
            ok(not list(root.iter(NS + tag)), f"{b}.svg: kein <{tag}>")
        for st in BUTTON_STATES:
            el = ids.get(f"{st}-center")
            ok(el is not None, f"{b}.svg: {st}-center")
            if el is not None:
                ok(rect_of(el)[2:] == (lay["ButtonWidth"], lay["ButtonHeight"]), f"{b}.svg: {st}-center 21 × 21")

    for path in THEME.iterdir():
        if path.suffix in (".svg", ".desktop") or path.name.endswith("rc"):
            text = path.read_text(encoding="utf-8")
            ok(not re.search(r"Microsoft|Windows|Tahoma|Trebuchet|Bliss", text), f"keine fremden Namen in {path.name}")

    # Qt-Prüfungen, wenn PySide6 vorhanden
    python = os.environ.get("QT_PYTHON", sys.executable)
    svgs = [str(p) for p in sorted(THEME.glob("*.svg"))]
    r = subprocess.run([python, str(ROOT / "tools/qt-svg-check.py"), *svgs], capture_output=True, text=True)
    if r.returncode == 2:
        print("  (übersprungen: Qt-Prüfungen – PySide6 fehlt; QT_PYTHON=… setzen)")
    else:
        ok(r.returncode == 0, "Qt SVG zeichnet alle Dateien ohne Warnung\n" + r.stdout + r.stderr)
        r = subprocess.run([python, str(Path(__file__).resolve()), "--qt-pixels"], capture_output=True, text=True,
                           env={**os.environ, "XP_VARIANT": VARIANT})
        for line in r.stdout.splitlines():
            if line.startswith("FAIL "):
                ok(False, line[5:])
            elif line.startswith("OK "):
                ok(True, line[3:])
        ok(r.returncode == 0, "Qt-Pixelprüfung lief durch\n" + r.stderr[-2000:])


def qt_pixels():
    """Zeichnet die Knöpfe mit Qt und prüft Pixel: weißer Rand, Zeichen weiß, Zustände verschieden."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    QGuiApplication(sys.argv[:1])
    t = load_variant(VARIANT)

    def render(name, el):
        r = QSvgRenderer(str(THEME / f"{name}.svg"))
        img = QImage(21, 21, QImage.Format_ARGB32)
        img.fill(QColor(0, 0, 0, 0))
        p = QPainter(img)
        r.render(p, el, QRectF(0, 0, 21, 21))
        p.end()
        return img

    def px(img, x, y):
        c = img.pixelColor(x, y)
        return c.red(), c.green(), c.blue(), c.alpha()

    def report(cond, msg):
        print(("OK " if cond else "FAIL ") + msg)

    glyph_points = {"minimize": (8, 14), "maximize": (10, 6), "restore": (12, 4), "close": (10, 10)}
    for name in BUTTONS:
        imgs = {st: render(name, f"{st}-center") for st in BUTTON_STATES}
        a = imgs["active"]
        report(px(a, 0, 0)[3] < 128, f"{name}: Ecke abgerundet (durchsichtig)")
        family = "closebutton" if name == "close" else "titlebutton"

        def near(c, token):
            return all(abs(v - w) <= 15 for v, w in zip(c, t.rgb(token)))
        report(near(px(a, 10, 0), f"{family}.border") and near(px(a, 0, 10), f"{family}.border"), f"{name}: Rand oben/links")
        gx, gy = glyph_points[name]
        report(all(abs(v - w) <= 30 for v, w in zip(px(a, gx, gy), t.rgb(f"{family}.glyph"))), f"{name}: Zeichen bei {gx},{gy}")
        body = px(a, 18, 4) if name != "close" else px(a, 10, 3)
        report(body[3] == 255 and max(body[:3]) < 250, f"{name}: Fläche farbig deckend")
        report(px(imgs["hover"], 17, 17) != px(a, 17, 17), f"{name}: Hover anders als normal")
        y = 3 if t.metric("titlebutton.gradient") == 2 else 18       # Silber: gedrückt liegt der Schatten oben
        report(sum(px(imgs["pressed"], 3, y)[:3]) < sum(px(a, 3, y)[:3]), f"{name}: gedrückt dunkler")
        report(px(imgs["inactive"], 17, 17) != px(a, 17, 17), f"{name}: inaktiv anders als aktiv")
        body = t.rgb(f"{family}.normal.mid")

        def gap(img):
            return sum(abs(v - w) for v, w in zip(px(img, gx, gy), body))
        report(gap(imgs["deactivated"]) < gap(a), f"{name}: abgeschaltet Zeichen blasser")
    close = render("close", "active-center")
    mn = render("minimize", "active-center")
    cr, cg, cb, _ = px(close, 17, 17)
    report(cr > cb + 80, "Schließen-Knopf rot")
    mr, mg, mb, _ = px(mn, 17, 17)
    right = {"blue": mb > mr + 80, "olive": mg > mb + 30, "silver": abs(mr - mg) < 20 and mb > mr}[VARIANT]
    report(right, "Minimieren-Knopf in der Variantenfarbe")
    return 0


if __name__ == "__main__":
    if "--qt-pixels" in sys.argv:
        sys.exit(qt_pixels())
    sys.exit(main())
