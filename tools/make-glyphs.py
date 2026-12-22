#!/usr/bin/env python3
"""Wandelt kurze Schriftzüge (z. B. „start“) in SVG-Pfade um: src/glyphs/<name>.json.

So hängt der Start-Knopf nicht von installierten Schriften ab, und es wird keine
Schriftdatei mitgeliefert. Quelle ist DejaVu Sans Bold (Bitstream-Vera-Lizenz, siehe
CREDITS.md); die Schrägstellung (XP-Schriftzug ist kursiv) entsteht hier per Scherung.

Braucht PySide6 und DejaVu Sans Bold. Nur zum Neu-Erzeugen nötig; das Ergebnis liegt im Git.

Aufruf:
  python3 tools/make-glyphs.py [--font /pfad/DejaVuSans-Bold.ttf]
"""
import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "glyphs"

# name: (Text, Pixelgröße, Scherung) – Größen in den Einheiten der Grafik, die sie benutzt
TEXTS = {
    "start": ("start", 16, -0.21),   # -0.21 ≈ 12° Neigung
}
FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",            # Arch/CachyOS
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
)


def fmt(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font")
    args = ap.parse_args()
    try:
        from PySide6.QtGui import QFont, QFontDatabase, QGuiApplication, QPainterPath, QTransform
    except ImportError:
        print("PySide6 fehlt – Schriftzüge können nicht neu erzeugt werden.", file=sys.stderr)
        return 2
    font_file = args.font or next((f for f in FONT_CANDIDATES if Path(f).exists()), None)
    if not font_file:
        print("DejaVu Sans Bold nicht gefunden (--font angeben).", file=sys.stderr)
        return 1
    QGuiApplication(sys.argv[:1])
    fid = QFontDatabase.addApplicationFont(font_file)
    family = QFontDatabase.applicationFontFamilies(fid)[0]
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (text, size, shear) in TEXTS.items():
        font = QFont(family)
        font.setPixelSize(size)
        font.setBold(True)
        font.setKerning(True)
        path = QPainterPath()
        path.addText(0, 0, font, text)          # Grundlinie bei y = 0
        path = QTransform(1, 0, shear, 1, 0, 0).map(path)
        d = []
        i = 0
        n = path.elementCount()
        while i < n:
            e = path.elementAt(i)
            if e.type == QPainterPath.ElementType.MoveToElement:
                d.append(f"M{fmt(e.x)},{fmt(e.y)}")
                i += 1
            elif e.type == QPainterPath.ElementType.LineToElement:
                d.append(f"L{fmt(e.x)},{fmt(e.y)}")
                i += 1
            else:   # CurveTo + zwei CurveToData
                c1, c2 = path.elementAt(i + 1), path.elementAt(i + 2)
                d.append(f"C{fmt(e.x)},{fmt(e.y)} {fmt(c1.x)},{fmt(c1.y)} {fmt(c2.x)},{fmt(c2.y)}")
                i += 3
        b = path.boundingRect()
        data = {
            "_hinweis": f"erzeugt von tools/make-glyphs.py aus {Path(font_file).name} ({family}), geschert {shear}",
            "text": text, "size": size,
            "bbox": [round(b.x(), 2), round(b.y(), 2), round(b.width(), 2), round(b.height(), 2)],
            "d": " ".join(d) + " Z",
        }
        (OUT / f"{name}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{name}: {len(d)} Pfadbefehle, Größe {b.width():.1f}×{b.height():.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
