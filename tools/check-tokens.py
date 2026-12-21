#!/usr/bin/env python3
"""Prüft tokens/luna.json auf Form und Vollständigkeit.

Aufruf:  python3 tools/check-tokens.py [pfad/zu/luna.json]
Exit-Code 0 = in Ordnung, 1 = Fehler gefunden.

Geprüft wird nur die Struktur (Hex-Format, Verlaufsstopps, Pflicht-Tokens),
nicht, ob die Farben "richtig" aussehen.
"""
import json
import re
import sys
from pathlib import Path

HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")

REQUIRED = {
    "colors": [
        "window.background", "window.text", "selection.background",
        "selection.text", "titlebar.text", "window.border",
        "tooltip.background", "tooltip.border", "startbutton.text",
        "startmenu.right.background",
    ],
    "gradients": [
        "titlebar.active", "titlebar.inactive", "taskbar.background",
        "startbutton.background", "tray.background",
    ],
    "metrics": [
        "titlebar.height", "window.radius.top", "window.border.width",
        "taskbar.height",
    ],
    "fonts": ["font.ui", "font.title"],
}


VARIANT_SECTIONS = ("colors", "gradients", "metrics", "fonts")


def check_values(data, prefix=""):
    """Prüft Werte in colors/gradients/metrics/fonts. prefix z. B. 'variants.olive.'"""
    errors = []
    for name, tok in data.get("colors", {}).items():
        if name.startswith("_"):
            continue
        value = tok.get("value") if isinstance(tok, dict) else None
        if not isinstance(value, str) or not HEX.match(value):
            errors.append(f"{prefix}colors.{name}: kein Hexwert der Form #RRGGBB: {value!r}")

    for name, grad in data.get("gradients", {}).items():
        if name.startswith("_"):
            continue
        stops = grad.get("stops") if isinstance(grad, dict) else None
        if not isinstance(stops, list) or len(stops) < 2:
            errors.append(f"{prefix}gradients.{name}: braucht mindestens 2 Stopps")
            continue
        if grad.get("direction") not in ("vertical", "horizontal"):
            errors.append(f"{prefix}gradients.{name}: direction muss vertical oder horizontal sein")
        last = -1.0
        for i, stop in enumerate(stops):
            off, col = stop.get("offset"), stop.get("color")
            if not isinstance(off, (int, float)) or not 0.0 <= off <= 1.0:
                errors.append(f"{prefix}gradients.{name}[{i}]: offset außerhalb 0..1: {off!r}")
            elif off < last:
                errors.append(f"{prefix}gradients.{name}[{i}]: offsets nicht aufsteigend")
            else:
                last = off
            if not isinstance(col, str) or not HEX.match(col):
                errors.append(f"{prefix}gradients.{name}[{i}]: kein Hexwert: {col!r}")

    for name, tok in data.get("metrics", {}).items():
        if name.startswith("_"):
            continue
        value = tok.get("value") if isinstance(tok, dict) else None
        if not isinstance(value, (int, float)) or value <= 0:
            errors.append(f"{prefix}metrics.{name}: muss eine positive Zahl sein: {value!r}")

    for name, tok in data.get("fonts", {}).items():
        if name.startswith("_"):
            continue
        chain = tok.get("family_chain") if isinstance(tok, dict) else None
        if not isinstance(chain, list) or not chain or chain[-1] not in ("sans-serif", "serif", "monospace"):
            errors.append(f"{prefix}fonts.{name}: family_chain muss mit einer generischen Familie enden")
    return errors


def check_variants(data):
    errors = []
    variants = data.get("variants")
    if variants is None:
        return errors
    if not isinstance(variants, dict):
        return ["variants muss ein Objekt sein"]
    if "blue" not in variants:
        errors.append("variants.blue fehlt (Basisvariante)")
    for vname, var in variants.items():
        if vname.startswith("_"):
            continue
        prefix = f"variants.{vname}."
        if not isinstance(var, dict):
            errors.append(f"variants.{vname}: muss ein Objekt sein")
            continue
        if not isinstance(var.get("label"), str) or not var["label"]:
            errors.append(f"{prefix}label fehlt")
        for key in var:
            if key not in VARIANT_SECTIONS and key != "label" and not key.startswith("_"):
                errors.append(f"{prefix}{key}: unbekannter Abschnitt")
        for section in VARIANT_SECTIONS:
            for name in var.get(section, {}):
                if not name.startswith("_") and name not in data.get(section, {}):
                    errors.append(f"{prefix}{section}.{name}: gibt es in der Basis nicht (Tippfehler?)")
        errors.extend(check_values(var, prefix))
    return errors


def check(data):
    errors = []

    for section, keys in REQUIRED.items():
        block = data.get(section)
        if not isinstance(block, dict):
            errors.append(f"Abschnitt fehlt: {section}")
            continue
        for key in keys:
            if key not in block:
                errors.append(f"Token fehlt: {section}.{key}")

    errors.extend(check_values(data))
    errors.extend(check_variants(data))
    return errors


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "tokens" / "luna.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FEHLER: {path} nicht lesbar: {exc}", file=sys.stderr)
        return 1

    errors = check(data)
    def unchecked_in(block, prefix=""):
        return [
            f"{prefix}{section}.{name}"
            for section in VARIANT_SECTIONS
            for name, tok in block.get(section, {}).items()
            if isinstance(tok, dict) and tok.get("status") == "ungeprueft"
        ]

    unchecked = unchecked_in(data)
    variant_unchecked = {
        vname: len(unchecked_in(var))
        for vname, var in data.get("variants", {}).items()
        if not vname.startswith("_") and isinstance(var, dict)
    }

    if errors:
        for e in errors:
            print(f"FEHLER: {e}", file=sys.stderr)
        return 1
    print(f"OK: {path.name} ist formal gültig.")
    if unchecked:
        print(f"Hinweis: {len(unchecked)} Basis-Token(s) als ungeprüft markiert: {', '.join(sorted(unchecked))}")
    for vname, count in variant_unchecked.items():
        label = data["variants"][vname].get("label", vname)
        print(f"Variante {vname} ({label}): {count} ungeprüfte Abweichung(en)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
