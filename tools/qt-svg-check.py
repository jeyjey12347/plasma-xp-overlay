#!/usr/bin/env python3
"""Prüft SVGs mit dem Qt-SVG-Renderer – dem, den Plasma und KWin wirklich benutzen.

librsvg (rsvg-convert) kann mehr als Qt SVG. Ein SVG kann deshalb in der Vorschau
richtig aussehen und in Plasma trotzdem kaputt sein (z. B. fehlende Filter, ignorierte
clipPaths). Dieses Skript rendert jede Datei mit QSvgRenderer und meldet jede
Warnung von Qt.

Aufruf:
  python3 tools/qt-svg-check.py DATEI_ODER_ORDNER … [--png AUSGABEORDNER]
Exit 0 = keine Warnungen, 1 = Warnungen, 2 = PySide6 fehlt.

Braucht PySide6 (z. B. python -m venv .venv && .venv/bin/pip install PySide6-Essentials),
am besten in der Qt-Version des Zielsystems (docs/ENVIRONMENT.md).
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtCore import QRectF, qInstallMessageHandler, qVersion
    from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
except ImportError:
    print("PySide6 fehlt – Prüfung übersprungen.", file=sys.stderr)
    sys.exit(2)


def main(argv):
    png_dir = None
    if "--png" in argv:
        i = argv.index("--png")
        png_dir = Path(argv[i + 1])
        png_dir.mkdir(parents=True, exist_ok=True)
        argv = argv[:i] + argv[i + 2:]
    files = []
    for arg in argv:
        p = Path(arg)
        files.extend(sorted(p.rglob("*.svg")) if p.is_dir() else [p])
    if not files:
        sys.exit(__doc__)

    messages = []
    qInstallMessageHandler(lambda mode, ctx, msg: messages.append(msg))
    app = QGuiApplication([sys.argv[0]])  # noqa: F841 – muss existieren
    problems = 0
    seen = set()
    for f in files:
        real = f.resolve()
        if real in seen:          # Aliase (Symlinks) nur einmal prüfen
            continue
        seen.add(real)
        messages.clear()
        renderer = QSvgRenderer(str(f))
        if not renderer.isValid():
            messages.append("ungültiges SVG")
        img = QImage(96, 96, QImage.Format_ARGB32)
        img.fill(QColor("#ECE9D8"))
        painter = QPainter(img)
        renderer.render(painter, QRectF(0, 0, 96, 96))
        painter.end()
        if png_dir:
            img.save(str(png_dir / f"{f.parent.name}-{f.stem}.png"))
        if messages:
            problems += 1
            print(f"WARNUNG {f}: {'; '.join(sorted(set(messages)))}")
    print(f"Qt {qVersion()}: {len(seen)} SVG(s) geprüft, {problems} mit Warnungen.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
