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

    for name, tok in data.get("colors", {}).items():
        if name.startswith("_"):
            continue
        value = tok.get("value") if isinstance(tok, dict) else None
        if not isinstance(value, str) or not HEX.match(value):
            errors.append(f"colors.{name}: kein Hexwert der Form #RRGGBB: {value!r}")

    for name, grad in data.get("gradients", {}).items():
        if name.startswith("_"):
            continue
        stops = grad.get("stops") if isinstance(grad, dict) else None
        if not isinstance(stops, list) or len(stops) < 2:
            errors.append(f"gradients.{name}: braucht mindestens 2 Stopps")
            continue
        if grad.get("direction") not in ("vertical", "horizontal"):
            errors.append(f"gradients.{name}: direction muss vertical oder horizontal sein")
        last = -1.0
        for i, stop in enumerate(stops):
            off, col = stop.get("offset"), stop.get("color")
            if not isinstance(off, (int, float)) or not 0.0 <= off <= 1.0:
                errors.append(f"gradients.{name}[{i}]: offset außerhalb 0..1: {off!r}")
            elif off < last:
                errors.append(f"gradients.{name}[{i}]: offsets nicht aufsteigend")
            else:
                last = off
            if not isinstance(col, str) or not HEX.match(col):
                errors.append(f"gradients.{name}[{i}]: kein Hexwert: {col!r}")

    for name, tok in data.get("metrics", {}).items():
        if name.startswith("_"):
            continue
        value = tok.get("value") if isinstance(tok, dict) else None
        if not isinstance(value, (int, float)) or value <= 0:
            errors.append(f"metrics.{name}: muss eine positive Zahl sein: {value!r}")

    for name, tok in data.get("fonts", {}).items():
        if name.startswith("_"):
            continue
        chain = tok.get("family_chain") if isinstance(tok, dict) else None
        if not isinstance(chain, list) or not chain or chain[-1] not in ("sans-serif", "serif", "monospace"):
            errors.append(f"fonts.{name}: family_chain muss mit einer generischen Familie enden")

    return errors


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "tokens" / "luna.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FEHLER: {path} nicht lesbar: {exc}", file=sys.stderr)
        return 1

    errors = check(data)
    unchecked = sorted(
        f"{section}.{name}"
        for section in ("colors", "fonts", "metrics")
        for name, tok in data.get(section, {}).items()
        if isinstance(tok, dict) and tok.get("status") == "ungeprueft"
    )

    if errors:
        for e in errors:
            print(f"FEHLER: {e}", file=sys.stderr)
        return 1
    print(f"OK: {path.name} ist formal gültig.")
    if unchecked:
        print(f"Hinweis: {len(unchecked)} Token(s) als ungeprüft markiert: {', '.join(unchecked)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
