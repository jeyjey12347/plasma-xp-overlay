#!/usr/bin/env python3
"""Testet den erzeugten Plasma-Style in src/plasma-style/.

Prüft: aktuell gegenüber tokens/luna.json, Paketaufbau, alle Rahmen-Elemente, die
Plasma 6.8.4 anfragt (Namen aus dem Quelltext), passende Teilgrößen, keine SVG-
Funktionen, die Qt SVG nicht kann, lesbare Kontraste, und – wenn PySide6 da ist –
dass Qt SVG jede Datei ohne Warnung zeichnet.

Aufruf: python3 tests/test-plasma-style.py
"""
import configparser
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from luna_tokens import VARIANTS, load_variant  # noqa: E402

NS = "{http://www.w3.org/2000/svg}"
PIECES = ("topleft", "top", "topright", "left", "center", "right", "bottomleft", "bottom", "bottomright")
EDGE_PIECES = tuple(p for p in PIECES if p != "center")
TASK_STATES = ("normal", "hover", "focus", "attention", "minimized")

# Datei -> {Präfix: verlangte Teile}; "" = ohne Präfix
REQUIRED = {
    "widgets/panel-background.svg": {"": PIECES},
    "solid/widgets/panel-background.svg": {"": PIECES},
    "widgets/tasks.svg": {**{s: PIECES for s in TASK_STATES}, "progress": PIECES},
    "dialogs/background.svg": {"": PIECES, "shadow": EDGE_PIECES},
    "solid/dialogs/background.svg": {"": PIECES, "shadow": EDGE_PIECES},
    "widgets/tooltip.svg": {"": PIECES, "shadow": EDGE_PIECES},
    "solid/widgets/tooltip.svg": {"": PIECES, "shadow": EDGE_PIECES},
    "widgets/viewitem.svg": {s: PIECES for s in ("normal", "hover", "selected", "selected+hover")},
    # eigene Datei für org.xpoverlay.panel (Hintergrund hinter Systemabschnitt und Uhr)
    "widgets/xp-tray.svg": {"horizontal": PIECES, "vertical": PIECES},
}
# Einzelbilder (keine Rahmen): Datei -> Elemente, die gleich groß sein müssen (je Gruppe)
PLAIN = {
    "widgets/xp-startbutton.svg": (("normal", "hover", "pressed"),
                                   ("compact-normal", "compact-hover", "compact-pressed")),
}
FORBIDDEN = ("clipPath", "feComponentTransfer", "mask", "text", "image", "foreignObject")

failed = 0
passed = 0


def ok(cond, msg):
    global failed, passed
    if cond:
        passed += 1
    else:
        failed += 1
        print(f"  FAIL  {msg}")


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


def kde_rgb(v):
    return tuple(int(x) for x in v.split(","))


def piece_box(group):
    """Größe eines Teils = das unsichtbare Rahmenrechteck (erstes Kind)."""
    rect = group.find(f"{NS}rect")
    return float(rect.get("width")), float(rect.get("height"))


def check_svg(rel, path):
    try:
        tree = ET.parse(path)
    except ET.ParseError as e:
        ok(False, f"{rel}: kein gültiges XML ({e})")
        return
    root = tree.getroot()
    ids = [el.get("id") for el in root.iter() if el.get("id")]
    ok(len(ids) == len(set(ids)), f"{rel}: ids eindeutig")
    by_id = {el.get("id"): el for el in root.iter() if el.get("id")}
    for tag in FORBIDDEN:
        ok(root.find(f".//{NS}{tag}") is None, f"{rel}: kein <{tag}> (Qt SVG / Plasma)")
    ok("hint-stretch-borders" in by_id, f"{rel}: hint-stretch-borders (Verläufe dürfen nicht gekachelt werden)")
    for prefix, pieces in REQUIRED[rel].items():
        pre = f"{prefix}-" if prefix else ""
        missing = [p for p in pieces if pre + p not in by_id]
        ok(not missing, f"{rel}: Präfix '{prefix}' vollständig (fehlt: {missing})")
        if missing:
            continue
        size = {p: piece_box(by_id[pre + p]) for p in pieces}
        # Ecken müssen zu den Rändern passen, sonst verrutscht der Rahmen
        ok(size["topleft"][1] == size["top"][1] == size["topright"][1], f"{rel}: {pre}obere Reihe gleich hoch")
        ok(size["bottomleft"][1] == size["bottom"][1] == size["bottomright"][1], f"{rel}: {pre}untere Reihe gleich hoch")
        ok(size["topleft"][0] == size["left"][0] == size["bottomleft"][0], f"{rel}: {pre}linke Spalte gleich breit")
        ok(size["topright"][0] == size["right"][0] == size["bottomright"][0], f"{rel}: {pre}rechte Spalte gleich breit")
    # Inhaltsabstände (hint-*-margin) gibt es entweder für alle vier Seiten oder gar nicht
    for prefix in REQUIRED[rel]:
        pre = f"{prefix}-" if prefix else ""
        hints = [f"{pre}hint-{s}-margin" in by_id for s in ("top", "right", "bottom", "left")]
        ok(all(hints) or not any(hints), f"{rel}: {pre}hint-*-margin vollständig oder keine")


def check_plain(rel, path):
    root = ET.parse(path).getroot()
    by_id = {el.get("id"): el for el in root.iter() if el.get("id")}
    for tag in FORBIDDEN:
        ok(root.find(f".//{NS}{tag}") is None, f"{rel}: kein <{tag}> (Qt SVG / Plasma)")
    for group in PLAIN[rel]:
        missing = [e for e in group if e not in by_id]
        ok(not missing, f"{rel}: Elemente vollständig (fehlt: {missing})")
        if not missing:
            sizes = {piece_box(by_id[e]) for e in group}
            ok(len(sizes) == 1, f"{rel}: {group[0]}… gleich groß ({sizes})")


def check_colors(path, t, variant):
    cp = configparser.ConfigParser(interpolation=None, strict=True)
    cp.optionxform = str
    cp.read(path, encoding="utf-8")
    for group in ("Window", "View", "Header", "Button", "Selection", "Complementary"):
        sec = cp[f"Colors:{group}"]
        bg, fg = kde_rgb(sec["BackgroundNormal"]), kde_rgb(sec["ForegroundNormal"])
        # Oliv: weiße Schrift auf #93A070 ist das XP-Original (2,8), siehe DECISIONS
        marked = group == "Selection" and variant == "olive"
        ok(contrast(fg, bg) >= (2.7 if marked else 4.5), f"colors [{group}] Text lesbar ({contrast(fg, bg):.1f})")
        for key in ("ForegroundLink", "ForegroundNegative", "ForegroundNeutral", "ForegroundPositive"):
            c = contrast(kde_rgb(sec[key]), bg)
            ok(c >= (2.7 if marked else 3), f"colors [{group}] {key} lesbar ({c:.1f})")
    tip = cp["Colors:Tooltip"]
    ok(contrast(kde_rgb(tip["ForegroundNormal"]), kde_rgb(tip["BackgroundNormal"])) >= 4.5, "colors [Tooltip] lesbar")
    ok(tip["BackgroundNormal"] == ",".join(str(c) for c in t.rgb("tooltip.background")), "Tooltip-Hintergrund = XP-Gelb")
    # Panel-Text (Window) auf den Task-Knöpfen
    fg = kde_rgb(cp["Colors:Window"]["ForegroundNormal"])
    limits = {"task.normal": 4.5, "task.focus": 4.5, "task.hover": 3.0, "task.attention": 3.0}
    for name, minimum in limits.items():
        worst = min(contrast(fg, hex_rgb(t.gradient_at(name, pos))) for pos in (0.3, 0.5, 0.7))
        ok(worst >= minimum, f"Task-Text auf {name} lesbar ({worst:.1f} ≥ {minimum})")
    # Oliv: die Leiste ist in XP so hell, dass weiße Schrift nur mit Schatten ging; fast aller Text steht
    # auf den dunkleren Task-Knöpfen (oben: 4,5) → für die Leiste selbst Grenze 3
    bar = 3.0 if variant == "olive" else 4.5
    for pos in (0.3, 0.5, 0.8):
        c = contrast(fg, hex_rgb(t.gradient_at("taskbar.background", pos)))
        ok(c >= bar, f"Uhr/Text auf Taskleiste bei {pos} lesbar ({c:.1f} ≥ {bar})")
        c = contrast(fg, hex_rgb(t.gradient_at("dialog.background", pos)))
        ok(c >= 4.5, f"Text in Popups bei {pos} lesbar ({c:.1f})")
        # Systemabschnitt: bewusst XP-hell (Wunsch „1:1“, siehe DECISIONS) → nur Mindestgrenze 3
        c = contrast(fg, hex_rgb(t.gradient_at("tray.background", pos)))
        ok(c >= 3.0, f"Uhr auf Systemabschnitt bei {pos} lesbar ({c:.1f} ≥ 3)")
    # Schriftzug „start“: groß, fett und mit dunklem Schatten. Die Grüntöne sind aus dem
    # XP-Referenzbild gemessen und geben dort selbst nur ≈ 3,0 → Grenze bewusst 2,5
    # (XP-Treue auf Wunsch, DECISIONS 2026-12-22); der Schatten wird extra geprüft.
    white = hex_rgb(t.color("startbutton.text"))
    shadow = hex_rgb(t.color("startbutton.text.shadow"))
    for name in ("startbutton.background", "startbutton.hover", "startbutton.pressed"):
        worst = min(contrast(white, hex_rgb(t.gradient_at(name, pos))) for pos in (0.4, 0.6, 0.8))
        ok(worst >= 2.5, f"„start“ auf {name} lesbar ({worst:.1f} ≥ 2,5)")
        ok(contrast(white, shadow) >= 7, f"„start“-Schatten hebt Schrift ab ({contrast(white, shadow):.1f} ≥ 7)")


def main():
    r = subprocess.run([sys.executable, str(ROOT / "tools/make-plasma-style.py"), "--check"],
                       capture_output=True, text=True)
    ok(r.returncode == 0, "src/plasma-style ist aktuell (tools/make-plasma-style.py --check)\n" + r.stdout)

    svgs = []
    for variant in VARIANTS:
        t = load_variant(variant)
        base = ROOT / "src/plasma-style" / f"luna-{variant}"
        meta = json.loads((base / "metadata.json").read_text(encoding="utf-8"))
        kp = meta.get("KPlugin", {})
        ok(kp.get("Id") == f"luna-{variant}" == base.name, f"{variant}: metadata Id = Ordnername")
        ok(meta.get("KPackageStructure") == "Plasma/Theme", f"{variant}: KPackageStructure Plasma/Theme")
        ok(kp.get("License") == "CC-BY-SA-4.0", f"{variant}: Lizenz CC-BY-SA-4.0")
        ok("Name[de]" in kp, f"{variant}: deutscher Name")
        rc = configparser.ConfigParser()
        rc.read(base / "plasmarc")
        ok(rc.get("BlurBehindEffect", "enabled", fallback="") == "false", f"{variant}: plasmarc ohne Unschärfe")
        for rel in REQUIRED:
            path = base / rel
            ok(path.exists(), f"{variant}: {rel} vorhanden")
            if path.exists():
                check_svg(rel, path)
                svgs.append(str(path))
        for rel in PLAIN:
            path = base / rel
            ok(path.exists(), f"{variant}: {rel} vorhanden")
            if path.exists():
                check_plain(rel, path)
                svgs.append(str(path))
        marks = re.findall(r'id="hint-variant-(\w+)"', (base / "widgets/xp-startbutton.svg").read_text(encoding="utf-8"))
        ok(marks == ([] if variant == "blue" else [variant]), f"{variant}: Marke fürs Startmenü ({marks})")
        check_colors(base / "colors", t, variant)
        for svg in base.rglob("*.svg"):
            text = svg.read_text(encoding="utf-8")
            ok(not re.search(r"Microsoft|Windows|Tahoma|Trebuchet|Bliss", text),
               f"{variant}: keine fremden Namen in {svg.relative_to(base)}")

    # Qt-SVG-Prüfung (wie Plasma rendert), wenn PySide6 vorhanden
    python = os.environ.get("QT_PYTHON", sys.executable)
    r = subprocess.run([python, str(ROOT / "tools/qt-svg-check.py"), *svgs], capture_output=True, text=True)
    if r.returncode == 2:
        print("  (übersprungen: Qt-SVG-Prüfung – PySide6 fehlt; QT_PYTHON=… setzen)")
    else:
        ok(r.returncode == 0, "Qt SVG zeichnet alle Dateien ohne Warnung\n" + r.stdout + r.stderr)

    print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
