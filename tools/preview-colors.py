#!/usr/bin/env python3
"""Zeichnet eine Farbvorschau aller Varianten (kein Plasma-Screenshot!).

Je Variante ein nachgezeichnetes Fenster aus den Tokens: Titelleiste, Liste mit
Markierung, Schaltfläche, Tooltip – vor dem Hintergrundbild. Dient dazu, die
Farben zu beurteilen, bevor die echte Fensterdekoration (Phase 3) existiert.

Aufruf: python3 tools/preview-colors.py AUSGABE.png
Braucht: rsvg-convert
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from luna_tokens import ROOT, VARIANTS, load_variant

WALLPAPER = ROOT / "src" / "wallpaper" / "XP-Meadow" / "meadow.svg"
LABELS = {"blue": "Blau", "olive": "Olivgrün", "silver": "Silber"}
W, H = 1440, 520
FONT = "font-family=\"Noto Sans, DejaVu Sans, sans-serif\""


def stops(t, name):
    return "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in t.gradient(name))


def window(t, x, y, idx):
    w, h, th = 420, 300, t.metric("titlebar.height")
    r = t.metric("window.radius.top")
    bw = t.metric("window.border.width")
    border = t.color("window.border")
    title_fg = t.color("titlebar.text")
    shadow = t.color("titlebar.text.shadow") if variant_has_light_title(t) else "none"
    sel_bg, sel_fg = t.color("selection.background"), t.color("selection.text")
    g = f"v{idx}"
    defs = (f'<linearGradient id="tb{g}" x1="0" y1="0" x2="0" y2="1">{stops(t, "titlebar.active")}</linearGradient>'
            f'<linearGradient id="bt{g}" x1="0" y1="0" x2="0" y2="1">{stops(t, "button.background")}</linearGradient>')
    path = (f"M{x},{y + h} L{x},{y + r} Q{x},{y} {x + r},{y} L{x + w - r},{y} "
            f"Q{x + w},{y} {x + w},{y + r} L{x + w},{y + h} Z")
    rows = ["Dokumente", "Bilder", "Musik", "Arbeitsplatz", "Netzwerk"]
    items = []
    for i, label in enumerate(rows):
        ry = y + th + 46 + i * 24
        if i == 1:
            items.append(f'<rect x="{x + bw + 12}" y="{ry - 16}" width="{w - 2 * bw - 24}" height="22" fill="{sel_bg}"/>')
            color = sel_fg
        else:
            color = t.color("window.text")
        items.append(f'<text x="{x + bw + 20}" y="{ry}" font-size="14" fill="{color}" {FONT}>{label}</text>')
    shadow_text = (f'<text x="{x + 13}" y="{y + 21}" font-size="15" font-weight="bold" fill="{shadow}" {FONT}>'
                   f'Luna {LABELS[t.variant]}</text>') if shadow != "none" else ""
    body = f'''
<path d="{path}" fill="{border}" stroke="{t.color('window.border.dark')}" stroke-width="1"/>
<path d="M{x + 1},{y + th} L{x + 1},{y + r} Q{x + 1},{y + 1} {x + r},{y + 1} L{x + w - r},{y + 1} Q{x + w - 1},{y + 1} {x + w - 1},{y + r} L{x + w - 1},{y + th} Z" fill="url(#tb{g})"/>
{shadow_text}
<text x="{x + 12}" y="{y + 20}" font-size="15" font-weight="bold" fill="{title_fg}" {FONT}>Luna {LABELS[t.variant]}</text>
<rect x="{x + w - 32}" y="{y + 5}" width="21" height="21" rx="3" fill="#E0442B" stroke="#FFFFFF" stroke-width="1"/>
<path d="M{x + w - 26},{y + 10} l9,11 m0,-11 l-9,11" stroke="#FFFFFF" stroke-width="2"/>
<rect x="{x + bw}" y="{y + th}" width="{w - 2 * bw}" height="{h - th - bw}" fill="{t.color('window.background')}"/>
<rect x="{x + bw + 10}" y="{y + th + 20}" width="{w - 2 * bw - 20}" height="134" fill="{t.color('view.background')}" stroke="{t.color('input.border')}"/>
{"".join(items)}
<rect x="{x + w - 120}" y="{y + h - 52}" width="96" height="26" rx="3" fill="url(#bt{g})" stroke="{t.color('button.border')}"/>
<rect x="{x + w - 118}" y="{y + h - 50}" width="92" height="22" rx="2" fill="none" stroke="{t.color('button.focus.glow')}" stroke-width="1.5"/>
<text x="{x + w - 72}" y="{y + h - 34}" font-size="13" text-anchor="middle" fill="{t.color('window.text')}" {FONT}>OK</text>
<text x="{x + bw + 12}" y="{y + h - 34}" font-size="12" fill="{t.color('secondary.text')}" {FONT}>5 Objekte</text>
<rect x="{x + 150}" y="{y + th + 120}" width="150" height="24" fill="{t.color('tooltip.background')}" stroke="{t.color('tooltip.border')}"/>
<text x="{x + 158}" y="{y + th + 137}" font-size="12" fill="{t.color('tooltip.text')}" {FONT}>Tooltip-Beispiel</text>
'''
    return defs, body


def variant_has_light_title(t):
    return sum(t.rgb("titlebar.text")) > 380


def main(argv):
    if len(argv) != 1:
        sys.exit(__doc__)
    out = Path(argv[0])
    defs, bodies = [], []
    for i, variant in enumerate(VARIANTS):
        d, b = window(load_variant(variant), 40 + i * 470, 110, i)
        defs.append(d)
        bodies.append(b)
    with tempfile.TemporaryDirectory() as tmp:
        bg = Path(tmp) / "bg.png"
        subprocess.run(["rsvg-convert", "-w", str(W), "-h", str(round(W * 1080 / 1920)),
                        str(WALLPAPER), "-o", str(bg)], check=True)
        doc = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}">
<defs>{"".join(defs)}</defs>
<image href="{bg}" xlink:href="{bg}" x="0" y="{H - round(W * 1080 / 1920)}" width="{W}" height="{round(W * 1080 / 1920)}"/>
<rect width="{W}" height="56" fill="#000000" fill-opacity="0.45"/>
<text x="20" y="36" font-size="22" fill="#FFFFFF" {FONT}>Farbvorschau aus tokens/luna.json – gezeichnet, kein Plasma-Screenshot</text>
{"".join(bodies)}
</svg>'''
        src = Path(tmp) / "preview.svg"
        src.write_text(doc, encoding="utf-8")
        subprocess.run(["rsvg-convert", str(src), "-o", str(out)], check=True)
    print(f"geschrieben: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
