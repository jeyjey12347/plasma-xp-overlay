#!/usr/bin/env python3
"""Testet tools/check-tokens.py: die echte luna.json muss bestehen,
absichtlich kaputte Kopien müssen abgelehnt werden.

Aufruf: python3 tests/test-check-tokens.py
"""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKER = ROOT / "tools" / "check-tokens.py"
TOKENS = json.loads((ROOT / "tokens" / "luna.json").read_text(encoding="utf-8"))


def run(data):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
        json.dump(data, fh)
        path = fh.name
    try:
        return subprocess.run([sys.executable, str(CHECKER), path], capture_output=True, text=True)
    finally:
        Path(path).unlink()


BROKEN = {
    "Basisfarbe ohne #": lambda d: d["colors"]["window.background"].__setitem__("value", "ECE9D8"),
    "Pflicht-Token fehlt": lambda d: d["colors"].pop("selection.background"),
    "Maß nicht positiv": lambda d: d["metrics"]["taskbar.height"].__setitem__("value", 0),
    "Schriftkette ohne generische Familie": lambda d: d["fonts"]["font.ui"]["family_chain"].pop(),
    "Variante: Token gibt es in der Basis nicht": lambda d: d["variants"]["olive"]["colors"].__setitem__("selection.backgrund", {"value": "#000000"}),
    "Variante: kein Hexwert": lambda d: d["variants"]["silver"]["colors"]["window.background"].__setitem__("value", "E0DFE3"),
    "Variante: Stopps absteigend": lambda d: d["variants"]["olive"]["gradients"]["titlebar.active"]["stops"].reverse(),
    "Variante: label fehlt": lambda d: d["variants"]["silver"].pop("label"),
    "Variante: unbekannter Abschnitt": lambda d: d["variants"]["silver"].__setitem__("farben", {}),
    "Basisvariante blue fehlt": lambda d: d["variants"].pop("blue"),
}

failed = 0
result = run(TOKENS)
if result.returncode == 0:
    print("  ok    echte luna.json besteht")
else:
    print("  FAIL  echte luna.json besteht nicht:\n" + result.stderr)
    failed += 1

for name, breaker in BROKEN.items():
    data = copy.deepcopy(TOKENS)
    breaker(data)
    result = run(data)
    if result.returncode == 1 and "FEHLER" in result.stderr:
        print(f"  ok    abgelehnt: {name}")
    else:
        print(f"  FAIL  nicht abgelehnt: {name}")
        failed += 1

print(f"\nErgebnis: {len(BROKEN) + 1 - failed} bestanden, {failed} fehlgeschlagen")
sys.exit(1 if failed else 0)
