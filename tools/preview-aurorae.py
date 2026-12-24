#!/usr/bin/env python3
"""Vorschau der Fensterdekoration (alle Varianten) ohne KWin.

Baut die Anordnung von Aurorae v6.8.4 (v2/decoration.cpp) nach: Rahmen per KSvg-Neunteilung,
Knöpfe rechts (Minimieren, Maximieren, Schließen), links das Programmsymbol, dazwischen der
Titel in der Fenstertitel-Schrift. Maße kommen aus src/aurorae/Luna<Variante>/.

Aufruf (braucht PySide6):
  python3 tools/preview-aurorae.py [--out tests/screenshots/phase3] [--scale 1.2]

Grenzen: kein echter KWin. Schrift ist der mitgelieferte Tahoma-Nachbau, das Programmsymbol
ein Platzhalter, der Fensterinhalt nur angedeutet.
"""
import argparse
import configparser
import importlib.util
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter, QPixmap  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
THEME = ROOT / "src" / "aurorae" / "LunaBlue"
WINDOW = "#ECE9D8"
_spec = importlib.util.spec_from_file_location("pps", ROOT / "tools" / "preview-plasma-style.py")
pps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pps)
Frame = pps.Frame
sys.path.insert(0, str(ROOT / "tools"))
from luna_tokens import load_variant  # noqa: E402


def layout():
    cp = configparser.ConfigParser()
    cp.optionxform = str
    cp.read(THEME / f"{THEME.name}rc", encoding="utf-8")
    g, lay = cp["General"], {k: float(v) for k, v in cp["Layout"].items()}

    def col(v):
        return QColor(*(int(x) for x in v.split(",")))

    return lay, col(g["ActiveTextColor"]), col(g["InactiveTextColor"])


class Button:
    def __init__(self, name):
        self.r = QSvgRenderer(str(THEME / f"{name}.svg"))

    def paint(self, p, rect, state):
        self.r.render(p, f"{state}-center", rect)


def draw_window(p, rect, title, active, lay, colors, font, maximized=False, hover=None, title_font="Fira Sans"):
    """rect = ganzes Fenster samt Dekoration (logische Pixel)."""
    deco = QSvgRenderer(str(THEME / "decoration.svg"))
    if maximized:
        top = lay["TitleHeight"] + lay["TitleEdgeTopMaximized"] + lay["TitleEdgeBottomMaximized"]
        edges = (lay["TitleEdgeLeftMaximized"], lay["TitleEdgeTopMaximized"], lay["TitleEdgeRightMaximized"])
        borders = (0, top, 0, 0)
        prefix = "decoration-maximized" + ("" if active else "-inactive")
        # Kachel in Gerätepixeln wie KSvg (tileCenter): Elementgröße ohne Skalierung
        sc = p.worldTransform().m11()
        b = deco.boundsOnElement(prefix + "-center")
        tile = QImage(int(b.width()), int(b.height()), QImage.Format_ARGB32_Premultiplied)
        tile.fill(0)
        tp = QPainter(tile)
        deco.render(tp, prefix + "-center", QRectF(0, 0, b.width(), b.height()))
        tp.end()
        p.save()
        dev = p.worldTransform()
        p.resetTransform()
        p.drawTiledPixmap(dev.mapRect(QRectF(rect.x(), rect.y(), rect.width(), top)),
                          QPixmap.fromImage(tile))
        p.restore()
    else:
        top = lay["TitleHeight"] + lay["TitleEdgeTop"] + lay["TitleEdgeBottom"]
        edges = (lay["TitleEdgeLeft"], lay["TitleEdgeTop"], lay["TitleEdgeRight"])
        borders = (lay["BorderLeft"], top, lay["BorderRight"], lay["BorderBottom"])
        Frame(THEME / "decoration.svg", "decoration" + ("" if active else "-inactive")).paint(p, rect)
    # Fensterinhalt (beige wie XP-Fenster) über der Dekoration
    client = QRectF(rect.x() + borders[0], rect.y() + borders[1],
                    rect.width() - borders[0] - borders[2], rect.height() - borders[1] - borders[3])
    p.fillRect(client, QColor(WINDOW))
    p.setPen(QColor("#000000"))
    f = QFont(font)
    f.setPixelSize(11)
    f.setBold(False)
    p.setFont(f)
    p.drawText(client.adjusted(10, 10, -10, -10), int(Qt.AlignLeft | Qt.AlignTop), "Fensterinhalt")
    # Knöpfe rechts: I A X
    bw, bh, sp = lay["ButtonWidth"], lay["ButtonHeight"], lay["ButtonSpacing"]
    y = rect.y() + edges[1] + (lay["ButtonMarginTopMaximized"] if maximized else lay["ButtonMarginTop"])
    names = ["minimize", "restore" if maximized else "maximize", "close"]
    group_w = len(names) * bw + (len(names) - 1) * sp
    x = rect.right() - edges[2] - group_w
    for n in names:
        if active:
            state = "hover" if hover == n else "active"
        else:
            state = "hover-inactive" if hover == n else "inactive"
        Button(n).paint(p, QRectF(x, y, bw, bh), state)
        x += bw + sp
    right_group_left = rect.right() - edges[2] - group_w
    # Programmsymbol links (Platzhalter, 16 × 16 mittig in 16 × 21)
    mw = lay["ButtonWidthMenu"]
    ix, iy = rect.x() + edges[0], y + (bh - 16) / 2
    p.fillRect(QRectF(ix + 1, iy + 1, 14, 14), QColor("#F5F5F5"))
    p.fillRect(QRectF(ix + 1, iy + 1, 14, 4), QColor("#3A6FD8"))
    p.setPen(QColor("#5A5A5A"))
    p.drawRect(QRectF(ix + 1, iy + 1, 13, 13))
    # Titel
    left = rect.x() + edges[0] + mw + lay["TitleBorderLeft"]
    right = right_group_left - lay["TitleBorderRight"]
    cap = QRectF(left, y, right - left, max(lay["TitleHeight"], bh))
    tf = QFont(title_font)
    tf.setPixelSize(13)   # 10 pt bei 96 dpi
    tf.setBold(True)
    p.setFont(tf)
    p.setPen(colors[0] if active else colors[1])
    text = p.fontMetrics().elidedText(title, Qt.ElideMiddle, int(cap.width()))
    p.drawText(cap, int(Qt.AlignLeft | Qt.AlignVCenter | Qt.TextSingleLine), text)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "tests" / "screenshots" / "phase3"))
    ap.add_argument("--scale", type=float, default=1.2)
    ap.add_argument("--title-font-file", help="Schriftdatei für die Titel (Standard: installierte „Fira Sans“ Fett)")
    ap.add_argument("--variant", choices=("blue", "olive", "silver"), default="blue")
    args = ap.parse_args(argv)
    global THEME, WINDOW
    THEME = ROOT / "src" / "aurorae" / f"Luna{args.variant.capitalize()}"
    colors = load_variant(args.variant)
    WINDOW = colors.color("window.background")
    QGuiApplication(sys.argv[:1])
    fid = QFontDatabase.addApplicationFont(str(ROOT / "src/fonts/wine-tahoma/tahoma.ttf"))
    QFontDatabase.addApplicationFont(str(ROOT / "src/fonts/wine-tahoma/tahomabd.ttf"))
    family = QFontDatabase.applicationFontFamilies(fid)[0]
    title_family = "Fira Sans"
    if args.title_font_file:
        title_family = QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(args.title_font_file))[0]
    elif "Fira Sans" not in QFontDatabase.families():
        print("Hinweis: Fira Sans nicht installiert – Titel in Ersatzschrift", file=sys.stderr)
    lay, act, inact = layout()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    wall = ROOT / "build" / "wallpapers" / "XP-Meadow" / "contents" / "images" / "1920x1080.png"
    s = args.scale

    # 1) Zwei Fenster auf der Wiese: aktiv und inaktiv
    lw, lh = 760, 400
    img = QImage(round(lw * s), round(lh * s), QImage.Format_ARGB32_Premultiplied)
    img.fill(QColor("#3A6EA5"))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    if wall.exists():
        p.drawImage(QRectF(0, 0, img.width(), img.height()), QImage(str(wall)))
    p.scale(s, s)
    draw_window(p, QRectF(30, 30, 380, 220), "Eigene Dateien", False, lay, (act, inact), family, title_font=title_family)
    draw_window(p, QRectF(300, 130, 420, 240), "Unbenannt – Editor", True, lay, (act, inact), family,
                hover="close", title_font=title_family)
    p.end()
    img.save(str(out / f"fenster-{args.variant}.png"))

    # 2) Knopf-Zustände groß
    states = ["active", "hover", "pressed", "inactive", "hover-inactive", "pressed-inactive", "deactivated"]
    names = ["minimize", "maximize", "restore", "close"]
    z = 4
    img = QImage((len(states) * 26 + 10) * z, (len(names) * 26 + 10) * z, QImage.Format_ARGB32_Premultiplied)
    img.fill(QColor(colors.gradient_at("titlebar.active", 0.5)))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(z, z)
    for r, n in enumerate(names):
        for c, st in enumerate(states):
            Button(n).paint(p, QRectF(8 + c * 26, 8 + r * 26, 21, 21), st)
    p.end()
    img.save(str(out / f"knoepfe-{args.variant}.png"))

    # 3) Maximiert, oben am Bildschirm
    img = QImage(round(lw * s), round(80 * s), QImage.Format_ARGB32_Premultiplied)
    img.fill(QColor(WINDOW))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    p.scale(s, s)
    draw_window(p, QRectF(0, 0, lw, 80), "Maximiertes Fenster – Firefox", True, lay, (act, inact), family,
                maximized=True, title_font=title_family)
    p.end()
    img.save(str(out / f"maximiert-{args.variant}.png"))
    print(f"Vorschau geschrieben nach {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
