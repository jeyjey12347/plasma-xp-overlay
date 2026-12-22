#!/usr/bin/env python3
"""Gezeichnete Vorschau des Plasma-Styles – KEIN Plasma-Screenshot.

Die Rahmen werden wie in KSvg 6 (framesvg.cpp) zusammengesetzt: Ecken in fester Größe,
Ränder und Mitte gestreckt, abgeschaltete Ränder (am Bildschirmrand) entfallen samt
ihren Ecken. Gerendert wird mit Qt SVG (PySide6), also mit derselben SVG-Bibliothek
wie Plasma. Symbole sind schlichte Platzhalter, die Schrift ist DejaVu Sans.

Aufruf (PySide6 nötig, siehe docs/TESTING.md):
  python3 tools/preview-plasma-style.py [--variant blue] [--out tests/screenshots/phase2]
"""
import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QLinearGradient, QPainter, QPen
    from PySide6.QtSvg import QSvgRenderer
except ImportError:
    print("PySide6 fehlt – Vorschau nicht möglich.", file=sys.stderr)
    sys.exit(2)

ROOT = Path(__file__).resolve().parent.parent
T, R, B, L = "t", "r", "b", "l"


class Frame:
    """Ein KSvg-Rahmen aus einer Plasma-Style-SVG."""

    def __init__(self, path, prefix="", require_center=True):
        self.r = QSvgRenderer(str(path))
        if not self.r.isValid():
            raise SystemExit(f"SVG ungültig: {path}")
        self.pre = f"{prefix}-" if prefix else ""
        if require_center and not self.r.elementExists(self.pre + "center"):
            raise SystemExit(f"{path}: Element {self.pre}center fehlt")

    def size(self, name):
        if not self.r.elementExists(self.pre + name):
            return 0.0, 0.0
        b = self.r.boundsOnElement(self.pre + name)
        return b.width(), b.height()

    def borders(self):
        return {T: self.size("top")[1], B: self.size("bottom")[1],
                L: self.size("left")[0], R: self.size("right")[0]}

    def margins(self, enabled="trbl"):
        out = {}
        for key, side in ((T, "top"), (R, "right"), (B, "bottom"), (L, "left")):
            if key not in enabled:
                out[key] = 0.0
                continue
            hint = f"{self.pre}hint-{side}-margin"
            if self.r.elementExists(hint):
                b = self.r.boundsOnElement(hint)
                out[key] = b.height() if key in (T, B) else b.width()
            else:
                out[key] = self.borders()[key]
        return out

    def paint(self, p, rect, enabled="trbl"):
        # Wie KSvg in Gerätepixeln rechnen und Teilkanten auf ganze Pixel legen,
        # damit sich die Teile ohne Naht berühren.
        sc = p.worldTransform().m11()
        bd = {k: (v if k in enabled else 0.0) * sc for k, v in self.borders().items()}
        x0, y0, w, h = rect.x() * sc, rect.y() * sc, rect.width() * sc, rect.height() * sc
        xs = [round(v) for v in (x0, x0 + bd[L], x0 + w - bd[R], x0 + w)]
        ys = [round(v) for v in (y0, y0 + bd[T], y0 + h - bd[B], y0 + h)]
        p.save()
        p.resetTransform()
        names = (("topleft", "top", "topright"), ("left", "center", "right"),
                 ("bottomleft", "bottom", "bottomright"))
        need = ((T + L, T, T + R), (L, "", R), (B + L, B, B + R))
        for ri in range(3):
            for ci in range(3):
                req = need[ri][ci]
                if any(c not in enabled for c in req):
                    continue
                pr = QRectF(QPointF(xs[ci], ys[ri]), QPointF(xs[ci + 1], ys[ri + 1]))
                el = self.pre + names[ri][ci]
                if pr.width() > 0 and pr.height() > 0 and self.r.elementExists(el):
                    self.r.render(p, el, pr)
        p.restore()


def placeholder_icon(p, rect, color, shape="square"):
    p.save()
    g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    c = QColor(color)
    g.setColorAt(0, c.lighter(150))
    g.setColorAt(1, c)
    p.setBrush(g)
    p.setPen(QPen(c.darker(160), 1))
    if shape == "circle":
        p.drawEllipse(rect.adjusted(1, 1, -1, -1))
    else:
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 3, 3)
    p.restore()


def text(p, rect, s, color, size=9, bold=False, align=Qt.AlignVCenter | Qt.AlignLeft, elide=False):
    f = QFont("DejaVu Sans")
    f.setPixelSize(round(size * 96 / 72 * 0.92))
    f.setBold(bold)
    p.setFont(f)
    p.setPen(QColor(color))
    if elide:
        s = p.fontMetrics().elidedText(s, Qt.ElideRight, int(rect.width()))
    p.drawText(rect, int(align), s)


def read_colors(path):
    groups, cur = {}, None
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            cur = groups.setdefault(line[1:-1], {})
        elif "=" in line and cur is not None and not line.startswith("#"):
            k, v = line.split("=", 1)
            cur[k] = v
    return groups


def rgb(groups, group, key):
    r, g, b = (int(x) for x in groups[f"Colors:{group}"][key].split(","))
    return QColor(r, g, b)


class Style:
    def __init__(self, base):
        self.base = base
        self.panel = Frame(base / "solid/widgets/panel-background.svg")
        self.tasks = {s: Frame(base / "widgets/tasks.svg", s)
                      for s in ("normal", "hover", "focus", "attention", "minimized", "progress")}
        self.dialog = Frame(base / "solid/dialogs/background.svg")
        self.shadow = Frame(base / "solid/dialogs/background.svg", "shadow", require_center=False) \
            if QSvgRenderer(str(base / "solid/dialogs/background.svg")).elementExists("shadow-top") else None
        self.tip_panel = Frame(base / "widgets/tooltip.svg")
        self.tip_popup = Frame(base / "solid/widgets/tooltip.svg")
        self.view = {s: Frame(base / "widgets/viewitem.svg", s) for s in ("hover", "selected")}
        self.colors = read_colors(base / "colors")
        self.fg = rgb(self.colors, "Window", "ForegroundNormal")
        self.tip_fg = rgb(self.colors, "Tooltip", "ForegroundNormal")

    def popup(self, p, rect, frame=None):
        frame = frame or self.dialog
        if self.shadow:
            s = self.shadow.borders()
            self.shadow.paint(p, rect.adjusted(-s[L], -s[T], s[R], s[B]))
        frame.paint(p, rect)
        m = frame.margins()
        return rect.adjusted(m[L], m[T], -m[R], -m[B])


TASKS = [("focus", "Dolphin – Persönlicher Ordner", "#E8B64C"),
         ("normal", "Kate – notizen.txt", "#4C9BE8"),
         ("hover", "Firefox – Startseite", "#E8724C"),
         ("attention", "Konsole", "#3A3A3A"),
         ("minimized", "Systemeinstellungen", "#7A8FA6")]


def draw_horizontal_panel(st, p, rect, edge, task_width=160):
    """Taskleiste an oberem oder unterem Rand; Inhalt wie im geplanten Layout."""
    enabled = T if edge == "bottom" else B
    st.panel.paint(p, rect, enabled)
    m = st.panel.margins(enabled)
    inner = rect.adjusted(m[L], m[T], -m[R], -m[B])
    h = inner.height()
    x = inner.x() + 4
    # Kickoff (vorläufig, Phase 5 bringt den Start-Knopf) und Schnellstart
    placeholder_icon(p, QRectF(x, inner.y() + (h - 24) / 2, 24, 24), "#3C9A3C", "circle")
    x += 32
    for c in ("#E8724C", "#E8B64C", "#3A3A3A"):
        placeholder_icon(p, QRectF(x, inner.y() + (h - 16) / 2, 16, 16), c)
        x += 22
    x += 8
    task_h = h - 2
    for state, label, color in TASKS:
        r = QRectF(x, inner.y() + 1, task_width, task_h)
        st.tasks[state].paint(p, r)
        tm = st.tasks[state].margins()
        icon = QRectF(r.x() + tm[L], r.y() + (task_h - 16) / 2, 16, 16)
        placeholder_icon(p, icon, color)
        text(p, QRectF(icon.right() + 4, r.y(), r.right() - icon.right() - 4 - tm[R], task_h),
             label, st.fg, 8, elide=True)
        x += task_width + 3
    # Systemabschnitt + Uhr
    clock = QRectF(inner.right() - 52, inner.y(), 48, h)
    text(p, clock, "14:35", st.fg, 8, align=Qt.AlignCenter)
    tx = clock.x() - 8
    for c in ("#9FD06A", "#F0F0F0", "#6AB0F0"):
        tx -= 22
        placeholder_icon(p, QRectF(tx, inner.y() + (h - 16) / 2, 16, 16), c)
    return {"clock": clock, "task0": QRectF(inner.x() + 92, inner.y(), task_width, h)}


def draw_vertical_panel(st, p, rect, edge):
    enabled = R if edge == "left" else L
    st.panel.paint(p, rect, enabled)
    m = st.panel.margins(enabled)
    inner = rect.adjusted(m[L], m[T], -m[R], -m[B])
    w = inner.width()
    y = inner.y() + 4
    placeholder_icon(p, QRectF(inner.x() + (w - 24) / 2, y, 24, 24), "#3C9A3C", "circle")
    y += 34
    for state, _label, color in TASKS:
        r = QRectF(inner.x() + 1, y, w - 2, w - 2)
        st.tasks[state].paint(p, r)
        placeholder_icon(p, QRectF(r.center().x() - 8, r.center().y() - 8, 16, 16), color)
        y += w + 1
    text(p, QRectF(inner.x(), inner.bottom() - 40, w, 36), "14:\n35", st.fg, 8, align=Qt.AlignCenter)


def wallpaper(p, rect):
    img = ROOT / "build/wallpapers/XP-Meadow/contents/images/1920x1080.png"
    if img.exists():
        p.drawImage(rect, QImage(str(img)))
    else:
        g = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        g.setColorAt(0, QColor("#4A86D8"))
        g.setColorAt(0.65, QColor("#A9CCF0"))
        g.setColorAt(0.66, QColor("#5C9E3A"))
        g.setColorAt(1, QColor("#3F7A26"))
        p.fillRect(rect, g)


def render_desktop(st, out, scale):
    lw, lh = 1366, 768
    img = QImage(round(lw * scale), round(lh * scale), QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.scale(scale, scale)
    wallpaper(p, QRectF(0, 0, lw, lh))
    panel = QRectF(0, lh - 30, lw, 30)
    spots = draw_horizontal_panel(st, p, panel, "bottom")

    # Kalender-Popup über der Uhr
    pop = QRectF(lw - 268, lh - 30 - 252, 260, 244)
    c = st.popup(p, pop)
    text(p, QRectF(c.x() + 4, c.y(), c.width(), 26), "Dezember 2026", st.fg, 11, bold=True)
    days = "Mo Di Mi Do Fr Sa So".split()
    cw = (c.width() - 8) / 7
    for i, d in enumerate(days):
        text(p, QRectF(c.x() + 4 + i * cw, c.y() + 30, cw, 18), d, st.fg, 8, bold=True, align=Qt.AlignCenter)
    day = 1
    for row in range(5):
        for col in range(7):
            if row == 0 and col < 1:
                continue
            if day > 31:
                break
            r = QRectF(c.x() + 4 + col * cw, c.y() + 52 + row * 26, cw, 24)
            if day == 22:
                st.view["selected"].paint(p, r.adjusted(2, 1, -2, -1))
            elif day == 17:
                st.view["hover"].paint(p, r.adjusted(2, 1, -2, -1))
            text(p, r, str(day), st.fg, 9, align=Qt.AlignCenter)
            day += 1
    # Tooltip in einem Popup (Plasma-Komponenten) – XP-gelb
    tip = QRectF(c.x() + 70, c.bottom() - 40, 150, 26)
    st.popup(p, tip, st.tip_popup)
    text(p, tip, "Heute: Dienstag", st.tip_fg, 8, align=Qt.AlignCenter)

    # Tooltip über dem aktiven Task (Taskleiste) – Window-Farben
    t0 = spots["task0"]
    tip2 = QRectF(t0.x(), panel.y() - 40, 230, 32)
    inner = st.popup(p, tip2, st.tip_panel)
    text(p, inner, "Dolphin – Persönlicher Ordner", st.fg, 8, bold=True)
    p.end()
    img.save(str(out))


def render_edges(st, out, scale):
    lw, lh = 900, 520
    img = QImage(round(lw * scale), round(lh * scale), QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(scale, scale)
    wallpaper(p, QRectF(0, 0, lw, lh))
    draw_horizontal_panel(st, p, QRectF(30, 0, lw - 60, 30), "top", task_width=110)
    draw_horizontal_panel(st, p, QRectF(30, lh - 30, lw - 60, 30), "bottom", task_width=110)
    draw_vertical_panel(st, p, QRectF(0, 0, 30, lh), "left")
    draw_vertical_panel(st, p, QRectF(lw - 30, 0, 30, lh), "right")
    p.end()
    img.save(str(out))


def render_states(st, out, scale):
    lw, lh = 760, 96
    img = QImage(round(lw * scale), round(lh * scale), QImage.Format_ARGB32_Premultiplied)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(scale, scale)
    st.panel.paint(p, QRectF(0, 0, lw, lh), T)
    labels = {"normal": "normal", "hover": "Maus darüber", "focus": "aktiv",
              "attention": "Aufmerksamkeit", "minimized": "minimiert"}
    x = 10
    for state, label in labels.items():
        r = QRectF(x, 30, 140, 28)
        st.tasks[state].paint(p, r)
        text(p, r.adjusted(8, 0, 0, 0), "Fenster", st.fg, 8)
        text(p, QRectF(x, 62, 140, 20), label, st.fg, 8, align=Qt.AlignCenter)
        x += 150
    p.end()
    img.save(str(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--variant", default="blue")
    ap.add_argument("--out", default=str(ROOT / "tests/screenshots/phase2"))
    ap.add_argument("--scale", type=float, default=1.2, help="Skalierung wie beim Nutzer (Standard 1.2)")
    args = ap.parse_args()
    QGuiApplication(sys.argv[:1])
    base = ROOT / "src/plasma-style" / f"luna-{args.variant}"
    st = Style(base)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    render_desktop(st, out / f"taskleiste-{args.variant}.png", args.scale)
    render_edges(st, out / f"taskleiste-raender-{args.variant}.png", 1.0)
    render_states(st, out / f"task-zustaende-{args.variant}.png", 2.0)
    print(f"Vorschau geschrieben nach {out}")


if __name__ == "__main__":
    main()
