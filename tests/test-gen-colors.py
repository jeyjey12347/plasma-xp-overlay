#!/usr/bin/env python3
"""Testet die erzeugten KDE-Farbschemata in src/colors/.

Prüft: aktuell gegenüber tokens/luna.json, vollständige Abschnitte und Schlüssel,
Zahlenformat, eindeutige Namen und lesbare Kontraste (WCAG).

Aufruf: python3 tests/test-gen-colors.py
"""
import configparser
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLORS = ROOT / "src" / "colors"
SETS = ("Button", "Complementary", "Header", "Selection", "Tooltip", "View", "Window")
SET_KEYS = {
    "BackgroundAlternate", "BackgroundNormal", "DecorationFocus", "DecorationHover",
    "ForegroundActive", "ForegroundInactive", "ForegroundLink", "ForegroundNegative",
    "ForegroundNeutral", "ForegroundNormal", "ForegroundPositive", "ForegroundVisited",
}
WM_KEYS = {"activeBackground", "activeBlend", "activeForeground",
           "inactiveBackground", "inactiveBlend", "inactiveForeground"}

failed = 0
passed = 0


def ok(cond, msg):
    global failed, passed
    if cond:
        passed += 1
    else:
        failed += 1
        print(f"  FAIL  {msg}")


def rgb(value):
    parts = [int(p) for p in value.split(",")]
    assert len(parts) == 3 and all(0 <= p <= 255 for p in parts)
    return parts


def luminance(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


r = subprocess.run([sys.executable, str(ROOT / "tools" / "gen-colors.py"), "--check"],
                   capture_output=True, text=True)
ok(r.returncode == 0, "Farbschemata sind nicht aktuell: " + r.stderr.strip())

files = sorted(COLORS.glob("*.colors"))
ok(len(files) == 3, f"erwartet 3 Farbschemata, gefunden {len(files)}")
names = set()
for path in files:
    cfg = configparser.ConfigParser(interpolation=None, strict=True)
    cfg.optionxform = str
    cfg.read(path, encoding="utf-8")
    label = path.name

    ok(cfg.get("General", "ColorScheme", fallback="") == path.stem, f"{label}: ColorScheme passt nicht zum Dateinamen")
    name = cfg.get("General", "Name", fallback="")
    ok(name and name not in names, f"{label}: Name fehlt oder doppelt")
    names.add(name)

    for s in SETS:
        sec = f"Colors:{s}"
        ok(cfg.has_section(sec), f"{label}: Abschnitt [{sec}] fehlt")
        if not cfg.has_section(sec):
            continue
        ok(set(cfg[sec]) == SET_KEYS, f"{label}: [{sec}] Schlüssel unvollständig/überzählig")
        try:
            values = {k: rgb(v) for k, v in cfg[sec].items()}
        except (ValueError, AssertionError):
            ok(False, f"{label}: [{sec}] ungültiger Farbwert")
            continue
        c = contrast(values["ForegroundNormal"], values["BackgroundNormal"])
        # Oliv: weiße Schrift auf #93A070 ist das XP-Original (2,8), siehe DECISIONS
        low = 2.7 if "Olive" in label and sec == "Colors:Selection" else 4.5
        ok(c >= low, f"{label}: [{sec}] Text/Hintergrund-Kontrast {c:.2f} < {low}")
        c = contrast(values["ForegroundLink"], values["BackgroundNormal"])
        ok(c >= 3.0, f"{label}: [{sec}] Link-Kontrast {c:.2f} < 3.0")

    ok(cfg.has_section("WM") and set(cfg["WM"]) == WM_KEYS, f"{label}: [WM] unvollständig")
    if cfg.has_section("WM"):
        c = contrast(rgb(cfg["WM"]["activeForeground"]), rgb(cfg["WM"]["activeBackground"]))
        ok(c >= 3.0, f"{label}: Titelleiste aktiv, Kontrast {c:.2f} < 3.0")
    for sec in ("ColorEffects:Disabled", "ColorEffects:Inactive", "KDE"):
        ok(cfg.has_section(sec), f"{label}: Abschnitt [{sec}] fehlt")

print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
sys.exit(1 if failed else 0)
