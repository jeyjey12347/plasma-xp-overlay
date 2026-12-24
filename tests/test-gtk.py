#!/usr/bin/env python3
"""Prüft das GTK-Theme (src/gtk/Luna, LunaOlive, LunaSilver).

Aufruf:  python3 tests/test-gtk.py

Ohne weitere Pakete: Dateien aktuell, alle Bilder vorhanden und benutzt, jede Regel mit
Vorrang vor Adwaita, Farben aus den Tokens, Kontraste.
Zusätzlich, wenn PyGObject mit GTK 3 bzw. GTK 4 da ist: GTK liest die CSS-Datei ohne Warnung.
Zusätzlich, wenn auch Xvfb da ist (GTK 3): Knöpfe, Kästchen, Fortschritt und Markierung werden
unsichtbar gezeichnet und ihre Pixel geprüft. Die laufende Sitzung bleibt unberührt.
PyGObject liegt nicht im Standard-Python? Dann GI_PYTHON=/pfad/zu/python setzen.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from luna_tokens import load_variant  # noqa: E402

THEMES = {"blue": "Luna", "olive": "LunaOlive", "silver": "LunaSilver"}
THEME = ROOT / "src" / "gtk" / "Luna"
BASE = {3: "resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained.css",
        4: "resource:///org/gtk/libgtk/theme/Default/Default-light.css"}
passed = failed = 0


def check(ok, msg):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    if not ok:
        print(f"  FAIL  {msg}")


def luminance(c):
    v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrast(a, b):
    a, b = sorted((luminance(a), luminance(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def static(variant):
    t = load_variant(variant)
    index = (THEME / "index.theme").read_text(encoding="utf-8")
    check(f"\nName={THEME.name}\n" in index and f"\nGtkTheme={THEME.name}\n" in index, "index.theme nennt den Ordnernamen")
    used = set()
    for v in (3, 4):
        f = THEME / f"gtk-{v}.0" / "gtk.css"
        text = f.read_text(encoding="utf-8")
        check("CC-BY-SA-4.0" in text[:200], f"gtk{v}: Lizenzhinweis")
        body = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        check(re.findall(r'@import url\("([^"]+)"\)', body) == [BASE[v]], f"gtk{v}: genau ein @import, das eingebaute Theme")
        check(body.count("{") == body.count("}"), f"gtk{v}: Klammern ausgeglichen")
        rules = re.findall(r"([^{};]+)\{([^{}]*)\}", re.sub(r"@[^;{]*;", "", body))
        check(len(rules) > 100, f"gtk{v}: Regeln vorhanden")
        for sel, decl in rules:
            for s in sel.split(","):
                check(s.count(":not(#luna-xp)") == 1, f"gtk{v}: Vorrang fehlt bei „{s.strip()}“")
            check(all(":" in d for d in decl.split(";") if d.strip()), f"gtk{v}: Deklaration unvollständig in „{sel.strip()}“")
        for u in re.findall(r'url\("([^"]+)"\)', body):
            if u.startswith("resource:"):
                continue
            check(u.startswith("../assets/"), f"gtk{v}: nur eigene Bilder ({u})")
            check((f.parent / u).is_file(), f"gtk{v}: Bild fehlt: {u}")
            used.add(Path(u).name)
        for name in ("theme_bg_color", "theme_selected_bg_color"):
            check(f"@define-color {name} " in body, f"gtk{v}: Farbname {name}")
        check(t.color("button.border") in body and t.color("input.border") in body, f"gtk{v}: Farben aus den Tokens")
    files = {p.name for p in (THEME / "assets").iterdir()}
    check(files == used, f"alle Bilder benutzt (überzählig: {sorted(files - used)})")
    for p in sorted((THEME / "assets").iterdir()):
        root = ET.parse(p).getroot()
        check(not any(e.tag.split("}")[-1] in ("image", "text", "script", "foreignObject") for e in root.iter()), f"{p.name}: nur Formen")
        if not p.stem.endswith("@2"):
            big = ET.parse(p.with_name(p.stem + "@2.svg")).getroot()
            check(int(big.get("width")) == 2 * int(root.get("width")) and big.get("viewBox") == root.get("viewBox"),
                  f"{p.name}: @2-Fassung doppelt groß")
    extra = [p for p in THEME.rglob("*") if p.is_file() and p.parent.name not in ("assets", "gtk-3.0", "gtk-4.0") and p.name != "index.theme"]
    check(not extra, f"keine fremden Dateien ({extra})")
    for fg, bg, low in (("window.text", "window.background", 4.5), ("selection.text", "selection.background", 2.7 if variant == "olive" else 4.5),
                        ("tooltip.text", "tooltip.background", 4.5), ("groupbox.title", "window.background", 4.5)):
        c = contrast(t.color(fg), t.color(bg))
        check(c >= low, f"Kontrast {fg} auf {bg}: {c:.1f}")


PARSE = """
import sys, gi
v = sys.argv[1]
gi.require_version("Gtk", v + ".0")
from gi.repository import Gtk
errors = []
p = Gtk.CssProvider()
p.connect("parsing-error", lambda pr, sec, err: errors.append(sec.to_string() + " " + err.message if hasattr(sec, "to_string") else err.message))
try:
    p.load_from_path(sys.argv[2])
except Exception as e:
    errors.append(str(e))
print("\\n".join(errors))
sys.exit(1 if errors else 0)
"""

PIXELS = r"""
import sys, gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib
S = Gtk.StateFlags
def make(kind, flags=0, active=False):
    if kind == "check":
        w = Gtk.CheckButton(); w.set_active(active)
    elif kind == "progress":
        w = Gtk.ProgressBar(); w.set_fraction(1.0); w.set_size_request(80, -1)
    else:
        w = Gtk.Button(label=" "); w.set_size_request(75, 23)
    w.set_halign(Gtk.Align.START); w.set_valign(Gtk.Align.START)
    return w, flags
items = {"normal": make("button"), "hover": make("button", S.PRELIGHT), "aus": make("button", S.INSENSITIVE),
         "an": make("check", 0, True), "gedrueckt": make("check", S.ACTIVE), "balken": make("progress")}
win = Gtk.OffscreenWindow(); box = Gtk.Box(orientation=1, spacing=4); win.add(box)
for w, _ in items.values(): box.add(w)
win.show_all()
for w, f in items.values():
    if f: w.set_state_flags(f, False)
def shot():
    pb = win.get_pixbuf(); px, rs, nc = pb.get_pixels(), pb.get_rowstride(), pb.get_n_channels()
    for name, (w, _) in items.items():
        a = w.get_allocation()
        for y in range(a.height):
            row = [px[(a.y + y) * rs + (a.x + x) * nc:][:3].hex() for x in range(min(a.width, 80))]
            print(name, y, " ".join(row))
    Gtk.main_quit(); return False
GLib.timeout_add(500, shot); Gtk.main()
"""


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def near(h, token, tol=10):
    return all(abs(a - b) <= tol for a, b in zip(rgb(h), rgb(token.lstrip("#").lower())))


def gi_python(v):
    for py in filter(None, (os.environ.get("GI_PYTHON"), sys.executable, "/usr/bin/python3")):
        r = subprocess.run([py, "-c", f"import gi; gi.require_version('Gtk', '{v}.0'); from gi.repository import Gtk"],
                           capture_output=True)
        if r.returncode == 0:
            return py
    return None


def with_gtk(variant):
    t = load_variant(variant)
    for v in (3, 4):
        py = gi_python(v)
        if not py:
            print(f"  –     GTK {v}: PyGObject fehlt, CSS-Prüfung mit GTK übersprungen")
            continue
        r = subprocess.run([py, "-c", PARSE, str(v), str(THEME / f"gtk-{v}.0/gtk.css")], capture_output=True, text=True)
        check(r.returncode == 0, f"GTK {v} liest gtk.css ohne Fehler: {r.stdout.strip()[:400]} {r.stderr.strip()[-200:]}")
    py = gi_python(3)
    if not py or not shutil.which("xvfb-run"):
        print("  –     Pixelprüfung übersprungen (braucht PyGObject mit GTK 3 und xvfb-run)")
        return
    with tempfile.TemporaryDirectory() as home:
        themes = Path(home) / ".local/share/themes"
        themes.mkdir(parents=True)
        (themes / THEME.name).symlink_to(THEME)
        env = {k: v for k, v in os.environ.items() if k not in ("WAYLAND_DISPLAY", "DISPLAY", "DBUS_SESSION_BUS_ADDRESS")}
        env |= {"HOME": home, "XDG_DATA_HOME": f"{home}/.local/share", "XDG_CONFIG_HOME": f"{home}/.config",
                "GTK_THEME": THEME.name, "GDK_BACKEND": "x11", "GDK_SCALE": "1", "NO_AT_BRIDGE": "1", "GSETTINGS_BACKEND": "memory"}
        r = subprocess.run(["xvfb-run", "-a", py, "-c", PIXELS], env=env, capture_output=True, text=True, timeout=60)
    img = {}
    for line in r.stdout.splitlines():
        name, y, *row = line.split()
        img.setdefault(name, []).append(row)
    if not check_images(img, r):
        return
    b, h, d = img["normal"], img["hover"], img["aus"]
    check(len(b) == 23, f"Schaltfläche 23 px hoch wie in XP (ist {len(b)})")
    check(near(b[11][0], t.color("button.border")), f"Schaltfläche: Rand {b[11][0]}")
    check(near(b[2][30], "#FFFFFF", 12), f"Schaltfläche: oben fast weiß {b[2][30]}")
    # Reihenfolge der Schatten: außen unten button.hover.4, darüber die helleren Lagen
    check(near(h[21][37], t.color("button.hover.4")), f"Hover unten {h[21][37]}")
    check(near(h[1][37], t.color("button.hover.1")), f"Hover oben {h[1][37]} (Schattenreihenfolge)")
    check(near(d[11][0], t.color("button.disabled.border")), f"deaktiviert: Rand {d[11][0]}")
    flat = [rgb(p) for row in img["an"] for p in row]
    check(any(g > r + 60 and g > bl + 60 for r, g, bl in flat), "Kästchen: grünes Häkchen")
    pressed = [p for row in img["gedrueckt"] for p in row]
    check(any(near(p, t.color("check.border")) for p in pressed), "gedrücktes Kästchen ist sichtbar (Adwaita blendet es aus)")
    mid = [rgb(p) for p in img["balken"][len(img["balken"]) // 2]]
    # g = Block (kräftige Farbe: Grün, in Oliv Orange), w = weiße Lücke
    blocks = "".join("w" if min(c) > 235 else "g" if max(c) - min(c) > 40 else "." for c in mid)
    check("gggggggg" in blocks and re.search(r"gwwg", blocks), f"Fortschritt: Blöcke 8 px mit 2 px Lücke ({blocks})")


def check_images(img, r):
    ok = {"normal", "hover", "aus", "an", "gedrueckt", "balken"} <= set(img)
    check(ok, f"GTK 3 zeichnet das Testfenster: {r.stderr.strip()[-400:]}")
    return ok


r = subprocess.run([sys.executable, ROOT / "tools/make-gtk.py", "--check"], capture_output=True, text=True)
check(r.returncode == 0, f"make-gtk.py --check: {r.stdout.strip()}")
for name_, folder in THEMES.items():
    THEME = ROOT / "src" / "gtk" / folder
    before = failed
    static(name_)
    with_gtk(name_)
    if failed > before:
        print(f"  ^ in {folder}")
print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
sys.exit(1 if failed else 0)
