#!/usr/bin/env python3
"""Baut das Zeiger-Theme in einen temporären Ordner und prüft es.

Prüft: jede Xcursor-Datei ist gültig und enthält alle Größen; Hotspots liegen im Bild;
cursors_scalable hat je Zeiger eine gültige metadata.json mit vorhandenen SVGs;
alle Aliase (Xcursor und SVG) zeigen auf vorhandene Zeiger.

Aufruf: python3 tests/test-cursors.py   (braucht rsvg-convert und xcursorgen)
"""
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("make_cursors", ROOT / "tools" / "make-cursors.py")
mc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mc)

passed = failed = 0


def ok(cond, msg):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print(f"  FAIL  {msg}")


def read_xcursor(path):
    data = path.read_bytes()
    magic, _, _, ntoc = struct.unpack("<4sIII", data[:16])
    assert magic == b"Xcur", "kein Xcursor"
    images = []
    for i in range(ntoc):
        typ, _, pos = struct.unpack("<III", data[16 + 12 * i:28 + 12 * i])
        if typ == 0xFFFD0002:
            _, _, size, _, w, h, xh, yh, delay = struct.unpack("<IIIIIIIII", data[pos:pos + 36])
            images.append((size, w, h, xh, yh, delay))
    return images


with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "luna-cursors"
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "make-cursors.py"), "--out", str(out)],
                       capture_output=True, text=True)
    ok(r.returncode == 0, "Bauen fehlgeschlagen: " + r.stderr)
    ok((out / "index.theme").is_file(), "index.theme fehlt")

    for name, (_, frames, aliases) in mc.CURSORS.items():
        xc = out / "cursors" / name
        ok(xc.is_file() and not xc.is_symlink(), f"{name}: Xcursor-Datei fehlt")
        if xc.is_file():
            images = read_xcursor(xc)
            sizes = sorted({img[0] for img in images})
            ok(sizes == sorted(mc.SIZES), f"{name}: Größen {sizes}")
            ok(len(images) == len(mc.SIZES) * len(frames), f"{name}: {len(images)} Bilder statt {len(mc.SIZES) * len(frames)}")
            ok(all(0 <= xh < w and 0 <= yh < h for _, w, h, xh, yh, _ in images), f"{name}: Hotspot außerhalb des Bildes")

        sdir = out / "cursors_scalable" / name
        meta = sdir / "metadata.json"
        ok(meta.is_file(), f"{name}: cursors_scalable/metadata.json fehlt")
        if meta.is_file():
            entries = json.loads(meta.read_text())
            ok(isinstance(entries, list) and len(entries) == len(frames), f"{name}: metadata.json hat falsche Anzahl Einträge")
            for e in entries:
                ok(set(e) >= {"filename", "hotspot_x", "hotspot_y", "nominal_size"}, f"{name}: Schlüssel fehlen in {e}")
                ok((sdir / e["filename"]).is_file(), f"{name}: {e['filename']} fehlt")
                ok(0 <= e["hotspot_x"] < e["nominal_size"] and 0 <= e["hotspot_y"] < e["nominal_size"],
                   f"{name}: SVG-Hotspot außerhalb")
                if len(frames) > 1:
                    ok(isinstance(e.get("delay"), int) and e["delay"] > 0, f"{name}: Animation ohne delay")

        for alias in aliases:
            for base in ("cursors", "cursors_scalable"):
                link = out / base / alias
                ok(link.is_symlink() and link.resolve().exists(), f"{base}/{alias}: Alias kaputt")

    # Mit dem Qt-Renderer prüfen (so zeichnet KWin SVG-Zeiger); übersprungen ohne PySide6
    qt = subprocess.run([sys.executable, str(ROOT / "tools" / "qt-svg-check.py"), str(out / "cursors_scalable")],
                        capture_output=True, text=True)
    if qt.returncode == 2:
        print("  info  Qt-SVG-Prüfung übersprungen (PySide6 nicht installiert)")
    else:
        ok(qt.returncode == 0, "Qt SVG meldet Warnungen:\n" + qt.stdout)

print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
sys.exit(1 if failed else 0)
