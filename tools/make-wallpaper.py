#!/usr/bin/env python3
"""Erzeugt das Hintergrundbild „Luna-Wiese“ als SVG (src/wallpaper/XP-Meadow/meadow.svg).

Eigene Komposition im Stil eines Frühlingstags: gestaffelte Hügelketten mit
Luftperspektive, Blumenwiese im Vordergrund, Schleierwolken. Ausdrücklich kein
Nachbau eines bekannten Fotos. Alles ist deterministisch (fester Zufallswert),
damit jeder Lauf dasselbe Bild liefert.

Aufruf:
  python3 tools/make-wallpaper.py            # schreibt das SVG
  python3 tools/make-wallpaper.py --check    # prüft, ob das SVG aktuell ist

Die PNGs in den einzelnen Auflösungen baut tools/build.sh mit rsvg-convert.
Lizenz des Bildes: CC-BY-SA-4.0.
"""
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "wallpaper" / "XP-Meadow" / "meadow.svg"
W, H = 1920, 1080
SEED = 2001


def ridge(rng, base_y, amplitude, waves, phase_shift):
    """Höhenlinie als Liste (x, y): Summe weicher Sinuswellen."""
    params = [(rng.uniform(0.6, 1.0) * amplitude / (i + 1),
               rng.uniform(0.7, 1.3) * (i + 1) * math.pi / W * waves,
               rng.uniform(0, 2 * math.pi) + phase_shift) for i in range(3)]
    points = []
    for step in range(0, 41):
        x = -40 + step * (W + 80) / 40
        y = base_y + sum(a * math.sin(f * x + p) for a, f, p in params)
        points.append((x, y))
    return points


def smooth_path(points, bottom=H + 20):
    """Catmull-Rom durch die Punkte -> kubische Bézier-Kurven, unten geschlossen."""
    d = [f"M {points[0][0]:.1f},{bottom} L {points[0][0]:.1f},{points[0][1]:.1f}"]
    for i in range(len(points) - 1):
        p0 = points[i - 1] if i > 0 else points[i]
        p1, p2 = points[i], points[i + 1]
        p3 = points[i + 2] if i + 2 < len(points) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append(f"C {c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    d.append(f"L {points[-1][0]:.1f},{bottom} Z")
    return " ".join(d)


def height_at(points, x):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if x1 <= x <= x2:
            return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    return points[-1][1]


def build():
    rng = random.Random(SEED)
    # (Grundhöhe, Amplitude, Wellen, Farbverlauf oben/unten, Weichzeichnung)
    layers = [
        (590, 26, 2.4, ("#9DC0AE", "#8DB29A"), 1.6),   # ferne Hügel, bläulich
        (655, 44, 1.8, ("#7DB86C", "#5E9E4C"), 0.9),
        (745, 62, 1.2, ("#5DB040", "#3F8E2A"), 0.4),
        (870, 70, 0.8, ("#4AA52C", "#2A7417"), 0.0),   # Vordergrund-Wiese
    ]
    ridges = []
    parts = []
    for index, (base, amp, waves, (top, bottom), blur) in enumerate(layers):
        pts = ridge(rng, base, amp, waves, index * 1.3)
        ridges.append(pts)
        min_y = min(p[1] for p in pts)
        filt = f' filter="url(#blur{index})"' if blur else ""
        parts.append(
            f'<linearGradient id="hill{index}" x1="0" y1="{min_y:.0f}" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>')
        if blur:
            parts.append(f'<filter id="blur{index}" x="-5%" y="-5%" width="110%" height="110%">'
                         f'<feGaussianBlur stdDeviation="{blur}"/></filter>')
        parts.append(f'<path d="{smooth_path(pts)}" fill="url(#hill{index})"{filt}/>')
        # Sonnenlicht von links oben: heller Schimmer auf jedem Hügel
        parts.append(
            f'<radialGradient id="sun{index}" cx="{W * 0.28:.0f}" cy="{min_y:.0f}" r="{W * 0.55:.0f}" '
            f'gradientTransform="matrix(1 0 0 0.35 0 {min_y * 0.65:.0f})" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="#F4FFB0" stop-opacity="{0.30 - 0.04 * index:.2f}"/>'
            f'<stop offset="1" stop-color="#F4FFB0" stop-opacity="0"/></radialGradient>')
        parts.append(f'<path d="{smooth_path(pts)}" fill="url(#sun{index})"{filt}/>')
        # zarter Lichtsaum auf dem Hügelkamm
        parts.append(f'<path d="{smooth_path([(x, y + 3) for x, y in pts])}" fill="none" '
                     f'stroke="#FFFFFF" stroke-opacity="{0.10 + 0.04 * index:.2f}" stroke-width="2"/>')

    # Blumen auf der vordersten Wiese
    front = ridges[-1]
    flowers = []
    colors = ["#FFFFFF", "#FFF4A8", "#FFE15A", "#F7F2FF"]
    for _ in range(420):
        x = rng.uniform(0, W)
        top_y = height_at(front, x) + 18
        depth = rng.random() ** 1.7          # mehr Blumen weiter hinten, größer vorne
        y = top_y + depth * (H - top_y)
        r = 1.2 + depth * 3.2
        flowers.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{rng.choice(colors)}" '
                       f'fill-opacity="{0.55 + depth * 0.4:.2f}"/>')

    # Haufenwolken aus weichgezeichneten Ellipsen
    shadows, bodies, cores = [], [], []
    for cx, cy, scale in [(330, 190, 1.0), (980, 120, 0.7), (1530, 250, 1.15), (1250, 390, 0.55), (600, 430, 0.5)]:
        # flache, bläuliche Unterseite
        shadows.append(f'<ellipse cx="{cx:.1f}" cy="{cy + 34 * scale:.1f}" rx="{190 * scale:.1f}" ry="{28 * scale:.1f}"/>')
        for _ in range(10):
            rx = rng.uniform(55, 120) * scale
            ry = rx * rng.uniform(0.45, 0.7)
            ex = cx + rng.uniform(-160, 160) * scale
            ey = cy + rng.uniform(-35, 15) * scale - (1 - abs(ex - cx) / (170 * scale)) * 25 * scale
            bodies.append(f'<ellipse cx="{ex:.1f}" cy="{ey:.1f}" rx="{rx:.1f}" ry="{ry:.1f}"/>')
            if rng.random() < 0.6:
                cores.append(f'<ellipse cx="{ex - 8 * scale:.1f}" cy="{ey - 10 * scale:.1f}" '
                             f'rx="{rx * 0.55:.1f}" ry="{ry * 0.5:.1f}"/>')

    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- Luna-Wiese – erzeugt von tools/make-wallpaper.py, nicht von Hand bearbeiten.
     SPDX-License-Identifier: CC-BY-SA-4.0 -->
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="{H * 0.62:.0f}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#1F5FD0"/><stop offset="0.55" stop-color="#4F95EC"/><stop offset="1" stop-color="#BFDDF7"/>
</linearGradient>
<filter id="cloudblur" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="14"/></filter>
<filter id="cloudsoft" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="22"/></filter>
<filter id="cloudcore" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="7"/></filter>
<radialGradient id="sunglow" cx="260" cy="-40" r="700" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#FFFFFF" stop-opacity="0.35"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
</radialGradient>
<filter id="haze" x="0" y="0" width="100%" height="100%">
<feTurbulence type="fractalNoise" baseFrequency="0.0018 0.009" numOctaves="4" seed="7"/>
<feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1.6 -0.75"/>
</filter>
<linearGradient id="hazefade" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset="0.25" stop-color="#FFFFFF" stop-opacity="1"/>
<stop offset="0.8" stop-color="#FFFFFF" stop-opacity="1"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
</linearGradient>
<mask id="hazemask"><rect x="0" y="40" width="{W}" height="520" fill="url(#hazefade)"/></mask>
<filter id="grass" x="0" y="0" width="100%" height="100%">
<feTurbulence type="fractalNoise" baseFrequency="0.7 0.05" numOctaves="3" seed="3"/>
<feColorMatrix type="matrix" values="0 0 0 0 0.04  0 0 0 0 0.22  0 0 0 0 0.02  0 0 0 1.4 -0.35"/>
<feComposite in2="SourceGraphic" operator="in"/>
</filter>
{"".join(p for p in parts if p.startswith(("<linearGradient", "<radialGradient", "<filter")))}
</defs>
<rect width="{W}" height="{H}" fill="url(#sky)"/>
<rect width="{W}" height="{H}" filter="url(#haze)" opacity="0.45" mask="url(#hazemask)"/>
<rect width="{W}" height="{H}" fill="url(#sunglow)"/>
<g fill="#9DB6DA" fill-opacity="0.55" filter="url(#cloudsoft)">
{chr(10).join(shadows)}
</g>
<g fill="#F4F8FF" fill-opacity="0.92" filter="url(#cloudblur)">
{chr(10).join(bodies)}
</g>
<g fill="#FFFFFF" fill-opacity="0.95" filter="url(#cloudcore)">
{chr(10).join(cores)}
</g>
{chr(10).join(p for p in parts if p.startswith("<path"))}
<path d="{smooth_path(front)}" fill="#000000" filter="url(#grass)" opacity="0.6"/>
<g>
{chr(10).join(flowers)}
</g>
</svg>
'''
    return svg


def main(argv):
    svg = build()
    if argv[:1] == ["--check"]:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != svg:
            print("VERALTET: bitte python3 tools/make-wallpaper.py ausführen", file=sys.stderr)
            return 1
        print("OK: meadow.svg ist aktuell.")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(svg, encoding="utf-8")
    print(f"geschrieben: {OUT.relative_to(ROOT)} ({len(svg) // 1024} KiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
