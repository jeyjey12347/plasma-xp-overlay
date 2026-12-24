"""Gemeinsamer Zugriff auf tokens/luna.json für alle Generatoren.

    from luna_tokens import load_variant, VARIANTS
    t = load_variant("olive")
    t.color("selection.background")     -> "#93A070"
    t.rgb("selection.background")       -> (147, 160, 112)
    t.gradient("titlebar.active")       -> [(0.0, "#8CA165"), ...]
    t.gradient_at("titlebar.active", 0.5)  -> "#..."  (interpoliert)
"""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKENS_FILE = ROOT / "tokens" / "luna.json"
SECTIONS = ("colors", "gradients", "metrics", "fonts")

# Reihenfolge = Reihenfolge der Ausgabe; Name für Dateien/Pakete
VARIANTS = {
    "blue": "Blue",
    "olive": "Olive",
    "silver": "Silver",
}


def hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def mix(a, b, amount):
    """Mischt Farbe a mit b; amount=0 -> a, amount=1 -> b."""
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    return rgb_to_hex(tuple(x + (y - x) * amount for x, y in zip(ra, rb)))


class Tokens:
    def __init__(self, data, variant, label):
        self.data = data
        self.variant = variant
        self.label = label

    def color(self, name):
        return self.data["colors"][name]["value"].upper()

    def rgb(self, name):
        return hex_to_rgb(self.color(name))

    def gradient(self, name):
        return [(s["offset"], s["color"].upper()) for s in self.data["gradients"][name]["stops"]]

    def gradient_at(self, name, pos):
        stops = self.gradient(name)
        if pos <= stops[0][0]:
            return stops[0][1]
        for (o1, c1), (o2, c2) in zip(stops, stops[1:]):
            if o1 <= pos <= o2:
                return c1 if o2 == o1 else mix(c1, c2, (pos - o1) / (o2 - o1))
        return stops[-1][1]

    def metric(self, name):
        return self.data["metrics"][name]["value"]

    def font(self, name):
        return self.data["fonts"][name]


def sync(folders, check, tool, what):
    """Schreibt {Ordner: {Datei: Inhalt}} oder prüft (check), ob alles aktuell ist. Liefert den Exit-Code."""
    stale = []
    for out, files in folders.items():
        for p in sorted(out.rglob("*")) if out.exists() else ():
            if p.is_file() and p not in {out / rel for rel in files}:
                stale.append(f"{p.relative_to(ROOT)} (überzählig)")
                if not check:
                    p.unlink()
        for rel, content in files.items():
            p = out / rel
            if p.exists() and p.read_text(encoding="utf-8") == content:
                continue
            stale.append(str(p.relative_to(ROOT)))
            if not check:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
    if not check:
        print(f"Geschrieben: {len(stale)} Datei(en).")
        return 0
    if stale:
        print(f"Veraltet – bitte tools/{tool} ausführen:")
        print("\n".join(f"  {s}" for s in stale))
        return 1
    print(f"OK: {what} aktuell.")
    return 0


def load_raw(path=TOKENS_FILE):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_variant(variant, path=TOKENS_FILE):
    raw = load_raw(path)
    variants = raw.get("variants", {})
    if variant not in variants:
        raise KeyError(f"Unbekannte Variante: {variant}")
    merged = {s: copy.deepcopy(raw.get(s, {})) for s in SECTIONS}
    for section in SECTIONS:
        for name, value in variants[variant].get(section, {}).items():
            if name.startswith("_"):
                continue
            if name not in merged[section]:
                raise KeyError(f"variants.{variant}.{section}.{name} gibt es in der Basis nicht")
            merged[section][name] = copy.deepcopy(value)
    return Tokens(merged, variant, variants[variant].get("label", variant))
