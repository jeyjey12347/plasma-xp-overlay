#!/usr/bin/env python3
"""Zeichnet die Luna-Mauszeiger (eigene Entwürfe im XP-Stil) und baut daraus ein Xcursor-Theme.

Aufruf:
  python3 tools/make-cursors.py --out build/icons/luna-cursors     # komplettes Theme bauen
  python3 tools/make-cursors.py --svg-only DIR                     # nur die SVGs schreiben (Vorschau)
  python3 tools/make-cursors.py --list                             # Zeiger und Aliase anzeigen

Braucht: rsvg-convert (librsvg), xcursorgen (xorg-xcursorgen).

Alle Formen sind auf einer 24×24-Fläche gezeichnet (= Nenngröße 24) und werden für
jede Größe in SIZES neu gerastert. Fehlende Zeiger erbt das Theme von breeze_cursors.
Lizenz der Grafiken: CC-BY-SA-4.0.
"""
import argparse
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_SRC = ROOT / "src" / "cursors" / "luna-cursors"

# 24 = Standard; 29/58 ≈ 24/48 bei 120 %; 30/36 = 125 %/150 %
SIZES = (24, 29, 30, 32, 36, 48, 58, 64, 72, 96)
CANVAS = 24

WHITE = "#FFFFFF"
BLACK = "#000000"
SAND = "#E9B53B"
GLASS = "#E8F1FF"

SHADOW_FILTER = (
    '<filter id="shadow" x="-20%" y="-20%" width="150%" height="150%">'
    '<feGaussianBlur in="SourceAlpha" stdDeviation="0.7"/>'
    '<feOffset dx="1.1" dy="1.1" result="b"/>'
    '<feComponentTransfer><feFuncA type="linear" slope="0.38"/></feComponentTransfer>'
    '<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>'
    '</filter>'
)


def svg(body, extra_defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS}" height="{CANVAS}" '
            f'viewBox="0 0 {CANVAS} {CANVAS}"><defs>{SHADOW_FILTER}{extra_defs}</defs>'
            f'<g filter="url(#shadow)">{body}</g></svg>')


# --- Formen -------------------------------------------------------------------

ARROW = "M1.5,1.5 L1.5,18.3 L5.4,14.6 L8.1,20.6 L10.6,19.5 L8,13.6 L13.2,13.6 Z"


def arrow():
    return f'<path d="{ARROW}" fill="{WHITE}" stroke="{BLACK}" stroke-width="1" stroke-linejoin="round"/>'


def ibeam():
    d = ("M8.8,3.5 Q12,3.5 12,5.6 Q12,3.5 15.2,3.5 M12,5.6 L12,18.4 "
         "M8.8,20.5 Q12,20.5 12,18.4 Q12,20.5 15.2,20.5 M10.2,12 L13.8,12")
    return (f'<path d="{d}" fill="none" stroke="{WHITE}" stroke-width="3" stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="{BLACK}" stroke-width="1.2" stroke-linecap="round"/>')


def hand():
    d = ("M7.5,3.2 C7.5,1.3 10.5,1.3 10.5,3.2 L10.5,9.6 C10.5,8.1 13,8.1 13,9.6 L13,10.3 "
         "C13,9 15.5,9 15.5,10.5 L15.5,11.1 C15.5,10 17.6,10 17.6,11.4 L17.6,16 "
         "C17.6,18.4 16.6,19.4 15.6,20 L15.6,22.5 L7.1,22.5 L7.1,20.3 "
         "C5.6,19 4.5,17 3.2,14.6 C2.4,13 3.9,11.6 5.2,12.8 L7.5,14.6 Z")
    details = "M10.5,9.6 L10.5,12.6 M13,10.3 L13,12.9 M15.5,11.1 L15.5,13.1 M7.1,20.3 L15.6,20.3"
    return (f'<path d="{d}" fill="{WHITE}" stroke="{BLACK}" stroke-width="1" stroke-linejoin="round"/>'
            f'<path d="{details}" fill="none" stroke="{BLACK}" stroke-width="0.7" stroke-linecap="round"/>')


GLASS_PATH = ("M7.6,4.6 C7.6,9 11,10.4 11,12 C11,13.6 7.6,15 7.6,19.4 L16.4,19.4 "
              "C16.4,15 13,13.6 13,12 C13,10.4 16.4,9 16.4,4.6 Z")


def hourglass(fill_level, angle=0.0, frame_id="0"):
    """fill_level 0 = aller Sand oben, 1 = aller Sand unten."""
    top_level = 4.8 + fill_level * 7.0          # Oberkante des oberen Sands sinkt
    bottom_level = 19.4 - fill_level * 5.6      # Oberkante des unteren Sands steigt
    clip = f"glass{frame_id}"
    stream = ""
    if 0.0 < fill_level < 1.0:
        stream = f'<path d="M12,11.6 L12,{bottom_level:.2f}" stroke="{SAND}" stroke-width="0.8"/>'
    body = (
        f'<path d="{GLASS_PATH}" fill="{GLASS}" stroke="{BLACK}" stroke-width="0.9"/>'
        f'<g clip-path="url(#{clip})">'
        f'<rect x="6" y="{top_level:.2f}" width="12" height="{12 - top_level:.2f}" fill="{SAND}"/>'
        f'<path d="M6,19.6 L6,{bottom_level + 1.4:.2f} Q12,{bottom_level - 1.2:.2f} 18,{bottom_level + 1.4:.2f} L18,19.6 Z" fill="{SAND}"/>'
        f'</g>{stream}'
        f'<rect x="5.8" y="2.4" width="12.4" height="2.3" rx="0.6" fill="#3A4E8C" stroke="{BLACK}" stroke-width="0.9"/>'
        f'<rect x="5.8" y="19.3" width="12.4" height="2.3" rx="0.6" fill="#3A4E8C" stroke="{BLACK}" stroke-width="0.9"/>'
    )
    if angle:
        body = f'<g transform="rotate({angle} 12 12)">{body}</g>'
    defs = f'<clipPath id="{clip}"><path d="{GLASS_PATH}"/></clipPath>'
    return body, defs


def help_cursor():
    q = "M14.2,6.6 C14.2,3.9 19.6,3.9 19.6,6.8 C19.6,9 16.9,8.9 16.9,11.2"
    return (arrow()
            + f'<path d="{q}" fill="none" stroke="{WHITE}" stroke-width="3.2" stroke-linecap="round"/>'
            + f'<path d="{q}" fill="none" stroke="{BLACK}" stroke-width="1.5" stroke-linecap="round"/>'
            + f'<circle cx="16.9" cy="13.9" r="1.4" fill="{WHITE}"/>'
            + f'<circle cx="16.9" cy="13.9" r="0.95" fill="{BLACK}"/>')


def crosshair():
    d = "M12,2.5 L12,10 M12,14 L12,21.5 M2.5,12 L10,12 M14,12 L21.5,12"
    return (f'<path d="{d}" stroke="{WHITE}" stroke-width="2.8" stroke-linecap="square"/>'
            f'<path d="{d}" stroke="{BLACK}" stroke-width="1"/>')


def not_allowed():
    return (f'<circle cx="12" cy="12" r="7.6" fill="none" stroke="{WHITE}" stroke-width="4.2"/>'
            f'<path d="M6.9,17.1 L17.1,6.9" stroke="{WHITE}" stroke-width="4.2"/>'
            f'<circle cx="12" cy="12" r="7.6" fill="none" stroke="#D11A1A" stroke-width="2.3"/>'
            f'<path d="M6.9,17.1 L17.1,6.9" stroke="#D11A1A" stroke-width="2.3"/>')


DOUBLE_ARROW = "M2.6,12 L6.6,8.2 L6.6,11.1 L17.4,11.1 L17.4,8.2 L21.4,12 L17.4,15.8 L17.4,12.9 L6.6,12.9 L6.6,15.8 Z"
MOVE_ARROWS = ("M12,2.5 L15.2,5.9 L12.9,5.9 L12.9,11.1 L18.1,11.1 L18.1,8.8 L21.5,12 L18.1,15.2 L18.1,12.9 "
               "L12.9,12.9 L12.9,18.1 L15.2,18.1 L12,21.5 L8.8,18.1 L11.1,18.1 L11.1,12.9 L5.9,12.9 L5.9,15.2 "
               "L2.5,12 L5.9,8.8 L5.9,11.1 L11.1,11.1 L11.1,5.9 L8.8,5.9 Z")


def move_arrows():
    return (f'<path d="{MOVE_ARROWS}" fill="{WHITE}" stroke="{WHITE}" stroke-width="2" stroke-linejoin="round"/>'
            f'<path d="{MOVE_ARROWS}" fill="{BLACK}"/>')


def double_arrows(*angles, scale=1.0):
    """Schwarze Doppelpfeile mit weißem Rand; mehrere Winkel ergeben z. B. das Verschieben-Kreuz."""
    def shape(angle, **attrs):
        a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in attrs.items())
        t = f"rotate({angle} 12 12) translate(12 12) scale({scale}) translate(-12 -12)"
        return f'<path d="{DOUBLE_ARROW}" transform="{t}" {a}/>'
    outline = "".join(shape(a, fill=WHITE, stroke=WHITE, stroke_width=2, stroke_linejoin="round") for a in angles)
    fill = "".join(shape(a, fill=BLACK) for a in angles)
    return outline + fill


# --- Zeiger-Tabelle -----------------------------------------------------------
# name: (Hotspot x, y auf 24er-Fläche), Frames [(svg, Verzögerung ms)], Aliase

def static(body, defs=""):
    return [(svg(body, defs), 0)]


def busy_frames(with_arrow):
    frames = []
    steps = [0.0, 0.17, 0.33, 0.5, 0.67, 0.83, 1.0]
    for i, level in enumerate(steps):
        body, defs = hourglass(level, frame_id=f"s{i}")
        frames.append((body, defs, 110))
    for i, angle in enumerate((45, 90, 135)):
        body, defs = hourglass(1.0, angle=angle, frame_id=f"r{i}")
        frames.append((body, defs, 60))
    result = []
    for body, defs, delay in frames:
        if with_arrow:
            body = arrow() + f'<g transform="translate(11.2 9.8) scale(0.52)">{body}</g>'
        result.append((svg(body, defs), delay))
    return result


CURSORS = {
    "default": ((1.5, 1.5), static(arrow()), ["left_ptr", "arrow", "top_left_arrow", "left_arrow"]),
    "text": ((12, 12), static(ibeam()), ["xterm", "ibeam"]),
    "pointer": ((9, 1.8), static(hand()), ["hand2", "hand1", "hand", "pointing_hand"]),
    "wait": ((12, 12), busy_frames(False), ["watch"]),
    "progress": ((1.5, 1.5), busy_frames(True), ["left_ptr_watch", "half-busy"]),
    "help": ((1.5, 1.5), static(help_cursor()), ["question_arrow", "whats_this", "left_ptr_help"]),
    "crosshair": ((12, 12), static(crosshair()), ["cross", "tcross", "cross_reverse", "diamond_cross"]),
    "not-allowed": ((12, 12), static(not_allowed()),
                    ["forbidden", "no-drop", "dnd-no-drop", "crossed_circle", "circle"]),
    "move": ((12, 12), static(move_arrows()), ["fleur", "all-scroll", "size_all"]),
    "ew-resize": ((12, 12), static(double_arrows(0)),
                  ["size_hor", "sb_h_double_arrow", "h_double_arrow", "e-resize", "w-resize",
                   "col-resize", "split_h", "left_side", "right_side"]),
    "ns-resize": ((12, 12), static(double_arrows(90)),
                  ["size_ver", "sb_v_double_arrow", "v_double_arrow", "n-resize", "s-resize",
                   "row-resize", "split_v", "top_side", "bottom_side"]),
    "nwse-resize": ((12, 12), static(double_arrows(45, scale=0.86)),
                    ["size_fdiag", "bd_double_arrow", "nw-resize", "se-resize",
                     "top_left_corner", "bottom_right_corner"]),
    "nesw-resize": ((12, 12), static(double_arrows(-45, scale=0.86)),
                    ["size_bdiag", "fd_double_arrow", "ne-resize", "sw-resize",
                     "top_right_corner", "bottom_left_corner"]),
}


# --- Bauen --------------------------------------------------------------------

def need(tool):
    if shutil.which(tool) is None:
        sys.exit(f"FEHLER: {tool} fehlt (Paket: {'librsvg' if tool == 'rsvg-convert' else 'xorg-xcursorgen'})")


def write_svgs(out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, (_, frames, _) in CURSORS.items():
        for i, (data, _) in enumerate(frames):
            suffix = f"-{i:02d}" if len(frames) > 1 else ""
            (out_dir / f"{name}{suffix}.svg").write_text(data, encoding="utf-8")


def build_theme(out):
    need("rsvg-convert")
    need("xcursorgen")
    out = Path(out)
    cursors_dir = out / "cursors"
    if cursors_dir.exists():
        shutil.rmtree(cursors_dir)
    cursors_dir.mkdir(parents=True)
    shutil.copy2(THEME_SRC / "index.theme", out / "index.theme")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name, ((hx, hy), frames, aliases) in CURSORS.items():
            config_lines = []
            for i, (data, delay) in enumerate(frames):
                svg_path = tmp / f"{name}-{i}.svg"
                svg_path.write_text(data, encoding="utf-8")
                for size in SIZES:
                    png = tmp / f"{name}-{i}-{size}.png"
                    subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size),
                                    str(svg_path), "-o", str(png)], check=True)
                    scale = size / CANVAS
                    # floor: der Pixel, in dem der Punkt liegt (Pfeilspitze 1.5 -> Pixel 1)
                    x = min(size - 1, max(0, math.floor(hx * scale)))
                    y = min(size - 1, max(0, math.floor(hy * scale)))
                    line = f"{size} {x} {y} {png.name}"
                    if delay:
                        line += f" {delay}"
                    config_lines.append(line)
            config = tmp / f"{name}.cfg"
            config.write_text("\n".join(config_lines) + "\n", encoding="utf-8")
            subprocess.run(["xcursorgen", "-p", str(tmp), str(config), str(cursors_dir / name)], check=True)
            for alias in aliases:
                link = cursors_dir / alias
                if link.exists() or link.is_symlink():
                    link.unlink()
                link.symlink_to(name)
    print(f"gebaut: {out} ({len(CURSORS)} Zeiger, {sum(len(c[2]) for c in CURSORS.values())} Aliase, "
          f"Größen {', '.join(map(str, SIZES))})")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", help="Zielordner des Themes")
    group.add_argument("--svg-only", help="nur SVGs in diesen Ordner schreiben")
    group.add_argument("--list", action="store_true")
    args = parser.parse_args()
    if args.list:
        for name, ((hx, hy), frames, aliases) in CURSORS.items():
            print(f"{name:12} Hotspot {hx:>4},{hy:<4} Frames {len(frames):2}  Aliase: {', '.join(aliases)}")
    elif args.svg_only:
        write_svgs(Path(args.svg_only))
    else:
        build_theme(args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
