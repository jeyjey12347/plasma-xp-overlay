#!/usr/bin/env python3
"""Zeichnet eine Übersicht des Icon-Themes (gezeichnete Vorschau mit Qt SVG, kein Plasma-Screenshot).

Aufruf:  python3 tools/preview-icons.py [--out tests/screenshots/phase6/symbole.png] [--scale 2]
Braucht PySide6. Jedes Symbol erscheint in 48 px und daneben in 16 px, der Infobereich auf der
Farbe der Taskleiste in 24 px.
"""
import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from luna_tokens import ROOT, load_variant  # noqa: E402

try:
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QLinearGradient, QPainter
    from PySide6.QtSvg import QSvgRenderer
except ImportError:
    sys.exit("PySide6 fehlt (z. B. python -m venv .venv && .venv/bin/pip install PySide6-Essentials)")

THEME = ROOT / "src/icons/luna-icons"
WIDTH, CELL, ROW, HEAD = 1100, 100, 82, 30
GROUPS = [
    ("Orte und Ordner", "places", None), ("Geräte", "devices", None), ("Programme", "apps", None),
    ("Aktionen", "actions", None), ("Dateitypen", "mimetypes", None), ("Meldungen", "status", "dialog-"),
]
TRAY = ("network-wired-activated network-wired-activated-limited network-unavailable network-wireless-100 network-wireless-60 "
        "network-wireless-60-locked network-wireless-disconnected audio-volume-high audio-volume-medium audio-volume-low "
        "audio-volume-muted battery-100 battery-060 battery-020 battery-010 battery-050-charging").split()


def find(name, px):
    groups = ("16", "scalable") if px <= 22 else ("48", "scalable")
    return next(p for g in groups for p in THEME.glob(f"{g}/*/{name}.svg"))


def draw(painter, name, x, y, px):
    QSvgRenderer(str(find(name, px))).render(painter, QRectF(x, y, px, px))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "tests/screenshots/phase6/symbole.png"))
    ap.add_argument("--scale", type=float, default=2)
    args = ap.parse_args()
    app = QGuiApplication([])  # noqa: F841
    for f in (ROOT / "src/fonts/wine-tahoma").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))
    t = load_variant("blue")
    columns = (WIDTH - 20) // CELL
    sections = [(title, sorted({p.stem for p in THEME.glob(f"*/{context}/*.svg")
                                if not p.is_symlink() and (prefix is None or p.stem.startswith(prefix))}))
                for title, context, prefix in GROUPS]
    height = 10 + sum(HEAD + -(-len(names) // columns) * ROW for _, names in sections) + HEAD + 50
    img = QImage(round(WIDTH * args.scale), round(height * args.scale), QImage.Format.Format_ARGB32)
    img.setDevicePixelRatio(args.scale)
    img.fill(QColor("#FFFFFF"))
    p = QPainter(img)
    title_font, small = QFont("Tahoma"), QFont("Tahoma")
    title_font.setPixelSize(14)
    title_font.setBold(True)
    small.setPixelSize(10)

    def heading(text, y):
        p.setFont(title_font)
        p.setPen(QColor("#0A246A"))
        p.drawText(QRectF(12, y, WIDTH - 24, HEAD - 6), Qt.AlignmentFlag.AlignVCenter, text)

    y = 8
    for title, names in sections:
        heading(title, y)
        y += HEAD
        p.setFont(small)
        for i, name in enumerate(names):
            x, top = 10 + i % columns * CELL, y + i // columns * ROW
            draw(p, name, x + 14, top, 48)
            draw(p, name, x + 68, top + 28, 16)
            p.setPen(QColor("#404040"))
            p.drawText(QRectF(x, top + 50, CELL, 26), Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap, name)
        y += -(-len(names) // columns) * ROW
    heading("Infobereich", y)
    y += HEAD
    grad = QLinearGradient(0, y, 0, y + 30)
    for offset, color in t.gradient("tray.background"):
        grad.setColorAt(float(offset), QColor(color))
    p.fillRect(QRectF(12, y, len(TRAY) * 40 + 12, 30), grad)
    for i, name in enumerate(TRAY):
        draw(p, name, 24 + i * 40, y + 3, 24)
    p.end()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out))
    print(f"{out}: {img.width()}×{img.height()}")


if __name__ == "__main__":
    main()
