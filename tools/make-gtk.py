#!/usr/bin/env python3
"""Erzeugt das GTK-Theme „Luna“ (GTK 3 und GTK 4) aus tokens/luna.json.

Aufruf:
  python3 tools/make-gtk.py           # schreibt src/gtk/Luna/
  python3 tools/make-gtk.py --check   # prüft nur, ob die Dateien aktuell sind

Aufbau von src/gtk/Luna/:
  index.theme            Name und Beschreibung (Systemeinstellungen, GNOME-Werkzeuge)
  gtk-3.0/gtk.css        GTK 3 (Firefox, Thunderbird, GIMP 2, …)
  gtk-4.0/gtk.css        GTK 4 ohne libadwaita
  assets/*.svg           eigene Zeichnungen (Kästchen, Optionsfelder, Pfeilknöpfe, Regler, Baum),
                         dieselben Zeichenfunktionen wie das Kvantum-Theme (tools/make-kvantum.py)

Grundlage ist das in GTK eingebaute Adwaita bzw. „Default“: es wird zur Laufzeit aus der
GTK-Bibliothek geladen (resource:///org/gtk/libgtk/theme/…), nicht kopiert. Darüber legt diese
Datei die XP-Formen und -Farben. Was hier nicht festgelegt ist, sieht aus wie Adwaita in
unseren Farben (Plasma schreibt zusätzlich ~/.config/gtk-*/colors.css aus dem Farbschema).

Ergebnis liegt im Git (Text). Nicht von Hand bearbeiten.
"""
import importlib.util
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from luna_tokens import ROOT, load_variant, mix  # noqa: E402
from svgframe import _fmt  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


KV = _load("make_kvantum", "make-kvantum.py")
AUR = _load("make_aurorae", "make-aurorae.py")

THEME = "Luna"
OUT = ROOT / "src" / "gtk" / THEME
SPDX = "SPDX-License-Identifier: CC-BY-SA-4.0"
NOTE = "erzeugt von tools/make-gtk.py, nicht von Hand bearbeiten"
WHITE, BLACK = "#FFFFFF", "#000000"
STATES = ("normal", "hover", "active", "disabled")
# GTK-Zustand → Zustand der Zeichenfunktionen (Kvantum-Namen)
KV_STATE = {"normal": "normal", "hover": "focused", "active": "pressed", "disabled": "disabled"}


# --- Bilder -------------------------------------------------------------------------
def asset(t, w, h, fn, transpose=False):
    """Eine eigenständige SVG-Datei aus einer Zeichenfunktion fn(p, x, y)."""
    p = KV.Painter(t)
    inner = fn(p, 0, 0)
    if transpose:   # an der Diagonale spiegeln: senkrechte Zeichnung → waagerecht
        inner = f'<g transform="matrix(0 1 1 0 0 0)">{inner}</g>'
        w, h = h, w
    defs = "<defs>" + "".join(p.doc.defs) + "</defs>" if p.doc.defs else ""
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<!-- {SPDX} – {NOTE} -->\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{_fmt(w)}" height="{_fmt(h)}" '
            f'viewBox="0 0 {_fmt(w)} {_fmt(h)}">{defs}{inner}</svg>\n')


def assets(t):
    out = {}
    for st in STATES:
        k = KV_STATE[st]
        for name, checked in (("unchecked", ""), ("checked", "checked"), ("mixed", "tristate")):
            out[f"check-{name}-{st}.svg"] = asset(t, 13, 13, lambda p, x, y, k=k, c=checked: KV.checkbox(p, x, y, k, c))
        for name, checked in (("unchecked", False), ("checked", True)):
            out[f"radio-{name}-{st}.svg"] = asset(t, 13, 13, lambda p, x, y, k=k, c=checked: KV.radio(p, x, y, k, c))
        # Bildlaufknöpfe: senkrecht gezeichnet; waagerecht = gespiegelt (Rinnenverlauf passt dann)
        for d in ("up", "down"):
            out[f"scroll-{d}-{st}.svg"] = asset(t, 17, 17, lambda p, x, y, k=k, d=d: KV.arrow_button(p, x, y, k, d, track=True))
        for d, src in (("left", "up"), ("right", "down")):
            out[f"scroll-{d}-{st}.svg"] = asset(t, 17, 17, lambda p, x, y, k=k, s=src: KV.arrow_button(p, x, y, k, s, track=True),
                                                transpose=True)
        # Regler-Griff: Spitze rechts (senkrechter Regler) bzw. unten (waagerecht)
        out[f"slider-v-{st}.svg"] = asset(t, 21, 11, lambda p, x, y, k=k: KV.slider_handle(p, x, y, k))
        out[f"slider-h-{st}.svg"] = asset(t, 21, 11, lambda p, x, y, k=k: KV.slider_handle(p, x, y, k), transpose=True)
    for st in ("normal", "hover"):
        k = KV_STATE[st]
        out[f"menu-check-checked-{st}.svg"] = asset(t, 13, 13, lambda p, x, y, k=k: KV.checkbox(p, x, y, k, "checked", True))
        out[f"menu-check-mixed-{st}.svg"] = asset(t, 13, 13, lambda p, x, y, k=k: KV.checkbox(p, x, y, k, "tristate", True))
        out[f"menu-radio-checked-{st}.svg"] = asset(t, 13, 13, lambda p, x, y, k=k: KV.radio(p, x, y, k, True, True))
    out["tree-plus.svg"] = asset(t, 9, 9, lambda p, x, y: KV.tree_box(p, x, y, "plus"))
    out["tree-minus.svg"] = asset(t, 9, 9, lambda p, x, y: KV.tree_box(p, x, y, "minus"))
    # GTK 3 zieht das Bild auf die Zeilenhöhe (13–14 px bei 8 pt): Kästchen mittig in 9 × 13
    for sign in ("plus", "minus"):
        out[f"tree-row-{sign}.svg"] = asset(t, 9, 13, lambda p, x, y, s=sign: KV.tree_box(p, x, y + 2, s))
    # Winkel 9 × 9 für Auswahlliste und Drehfeld (die Knopffläche zeichnet blue_css)
    chev = t.color("dropdown.chevron")
    for st, colr in (("normal", chev), ("disabled", mix(chev, "#F4F3EE", 0.6))):
        for d in ("up", "down"):
            out[f"chevron-{d}-{st}.svg"] = asset(t, 9, 9, lambda p, x, y, d=d, colr=colr: KV.path(
                KV._shift(KV.ARROWS[d], x, y), stroke=colr, width=1.6, extra=' stroke-linecap="square"'))
    return out


# --- CSS-Bausteine ------------------------------------------------------------------
def grad(stops, direction="to bottom"):
    parts = ", ".join(f"{c} {_fmt(o * 100)}%" for o, c in stops)
    return f"linear-gradient({direction}, {parts})"


def grip(t, direction):
    """Vier Rillenpaare (hell/dunkel, je 1 px) mittig auf dem Schieber.

    Als Verlauf mit harten Kanten statt als Bild: ein zentriertes Bild landet bei ungerader
    Schieberlänge auf halben Pixeln und verwischt. Der Versatz um ¼ px hält die Farbgrenzen
    von den Pixelmitten fern (geprüft mit GTK 3.24 und 4.14, gerade und ungerade Längen)."""
    light, dark = t.color("scrollbar.grip.light"), t.color("scrollbar.grip.dark")

    def at(px):
        off = px - 4.25
        return f"calc(50% {'-' if off < 0 else '+'} {_fmt(abs(off))}px)"
    stops = [f"transparent {at(0)}"]
    for i in range(8):
        colr = light if i % 2 == 0 else dark
        stops += [f"{colr} {at(i)}", f"{colr} {at(i + 1)}"]
    stops.append(f"transparent {at(8)}")
    return f"linear-gradient({direction}, {', '.join(stops)})"


def url(name):
    """Bild samt doppelt großer Fassung, damit es bei Skalierung (HiDPI) scharf bleibt."""
    return f'-gtk-scaled(url("../assets/{name}"), url("../assets/{name[:-4]}@2.svg"))'


def blue_css(t, state, direction):
    """Hellblauer Knopf (Auswahlliste, Drehfeld) als Verlauf mit Rand: passt sich jeder Höhe an."""
    tl, mid, br, top, left, bottom, right = KV.blue_states(t)[KV_STATE[state]]
    mark = "disabled" if state == "disabled" else "normal"
    face = grad([(0, tl), (0.5, mid), (1, br)], "135deg")
    return (f"background-image: {url(f'chevron-{direction}-{mark}.svg')}, {face}; "
            f"border-color: {top} {right} {bottom} {left};")


BLUE_BASE = ("border: 1px solid; border-radius: 2px; box-shadow: none; background-color: transparent; "
             "background-repeat: no-repeat, no-repeat; background-position: center, 0 0; background-size: 9px 9px, auto;")


def image_states(selector, prefix, states=STATES, extra=""):
    """-gtk-icon-source je Zustand; extra: zusätzlicher Pseudo-Zustand (z. B. :checked)."""
    pseudo = {"normal": "", "hover": ":hover", "active": ":active", "disabled": ":disabled"}
    sel = selector.split(",")
    lines = []
    for st in states:
        s = ", ".join(f"{x.strip()}{extra}{pseudo[st]}" for x in sel)
        lines.append(f"{s} {{ -gtk-icon-source: {url(f'{prefix}-{st}.svg')}; }}")
    return "\n".join(lines)


def tab_sides(t):
    """Reiter je Seite: runde Ecken und orange Kante liegen außen, zum Blatt hin offen."""
    c = t.color
    out = []
    for side, opposite, radius, (dx, dy) in (
            ("top", "bottom", "3px 3px 0 0", (0, 1)), ("bottom", "top", "0 0 3px 3px", (0, -1)),
            ("left", "right", "3px 0 0 3px", (1, 0)), ("right", "left", "0 3px 3px 0", (-1, 0))):
        def shift(n, dx=dx, dy=dy):
            return " ".join(f"{v * n}px" if v else "0" for v in (dx, dy))
        hot = f"inset {shift(1)} {c('tab.hot.edge')}, inset {shift(3)} {c('tab.hot.glow')}"
        base = f"notebook > header.{side}"
        outer = 4 if side in ("top", "bottom") else 10   # der gewählte Reiter füllt die 2 px aus
        out += [
            f"{base} {{ box-shadow: inset {shift(-1)} {c('tab.border')}; }}",
            # nicht gewählte Reiter sind außen 2 px kürzer
            f"{base} tab {{ margin: 0; margin-{side}: 2px; padding: 2px 8px; border-radius: {radius}; "
            f"border-{opposite}-color: {c('tab.border')}; }}",
            f"{base} tab:hover {{ box-shadow: {hot}; }}",
            f"{base} tab:checked {{ margin-{side}: 0; padding-{side}: {outer}px; "
            f"border-{opposite}-color: {c('tab.selected')}; box-shadow: {hot}; }}",
        ]
    return "\n".join(out)


def css(t, gtk):
    """gtk = 3 oder 4."""
    c = t.color
    win, view, text = c("window.background"), c("view.background"), c("window.text")
    sel, sel_fg = c("selection.background"), c("selection.text")
    disabled = c("disabled.text")
    button_bg, button_pressed = grad(t.gradient("button.background")), grad(t.gradient("button.pressed"))
    hover = (f"inset -1px 1px {c('button.hover.1')}, inset 1px 2px {c('button.hover.2')}, "
             f"inset -2px 2px {c('button.hover.3')}, inset 2px -2px {c('button.hover.4')}")
    focus = (f"inset -1px 1px {c('button.focus.1')}, inset 1px 2px {c('button.focus.2')}, "
             f"inset -2px 2px {c('button.focus.3')}, inset 1px -1px {c('button.focus.4')}, "
             f"inset 2px -2px {c('button.focus.4')}")
    header_shade = (f"inset 0 -1px {c('header.shade.3')}, inset 0 -2px {c('header.shade.2')}, "
                    f"inset 0 -3px {c('header.shade.1')}")
    header_hot = (f"inset 0 -1px {c('button.hover.4')}, inset 0 -2px {c('button.hover.3')}, "
                  f"inset 0 -3px {c('button.hover.2')}")
    chunk = grad(t.gradient("progressbar.chunk"))
    chunk_v = grad(t.gradient("progressbar.chunk"), "to right")
    track = t.gradient("scrollbar.track")
    title_active = [(o, col) for o, col in t.gradient("titlebar.active")]
    base = c("window.inactive.base")
    title_inactive = [(o, mix(col, base, AUR.INACTIVE_AMOUNT)) for o, col in title_active]

    def tb(kind, st, inactive=False):
        """Verlauf eines Titelleistenknopfs aus den Tokens der Fensterdekoration."""
        def k(name):
            v = c(f"{kind}.{st}.{name}")
            return mix(v, base, AUR.INACTIVE_BUTTON_AMOUNT) if inactive else v
        return grad([(0, mix(k("tl"), WHITE, 0.15)), (0.18, k("tl")), (0.5, k("mid")), (1, k("br"))], "135deg")

    def frame(inactive):
        pal = AUR.palette(t, inactive)
        layers = [f"-1px 0 {pal['l3']}", f"1px 0 {pal['d3']}", f"0 1px {pal['d3']}",
                  f"-2px 0 {pal['l3']}", f"2px 0 {pal['d3']}", f"0 2px {pal['d3']}",
                  f"-3px 0 {pal['l2']}", f"3px 0 {pal['d2']}", f"0 3px {pal['d2']}",
                  f"-4px 0 {pal['l1']}", f"4px 0 {pal['d1']}", f"0 4px {pal['d1']}",
                  f"-4px 4px {pal['d1']}", f"4px 4px {pal['d1']}"]
        return ", ".join(layers)

    def inset_frame(inactive):
        """Ohne Compositor (X11, „solid-csd“): Rahmen nach innen wie XP.css (window)."""
        pal = AUR.palette(t, inactive)
        layers = [f"inset -1px -1px {pal['d1']}", f"inset 1px 1px {pal['l1']}", f"inset -2px -2px {pal['d2']}",
                  f"inset 2px 2px {pal['l2']}", f"inset -3px -3px {pal['d3']}", f"inset 3px 3px {pal['l3']}",
                  f"inset -4px -4px {pal['d3']}", f"inset 4px 4px {pal['l3']}"]
        return ", ".join(layers)

    if gtk == 3:   # GTK 3 zeichnet die Fokuslinie nur, wenn sie sichtbar sein soll (Tastatur)
        focus_button = "button:focus"
        focus_check = "checkbutton:focus, radiobutton:focus"
        focus_none = "entry:focus, spinbutton:focus, combobox button.combo:focus, scale:focus, notebook:focus"
    else:
        focus_button = "button:focus-visible"
        focus_check = "checkbutton:focus-visible"
        focus_none = ("entry:focus-within, spinbutton:focus-within, entry > text:focus-visible, "
                      "dropdown > button:focus-visible, scale:focus-visible, notebook:focus-visible, "
                      "notebook > header > tabs:focus-visible, check:focus-visible, radio:focus-visible")

    solid = "window.solid-csd > decoration" if gtk == 3 else "window.solid-csd"
    solid_backdrop = solid + ":backdrop"

    if gtk == 3:
        csd_window = "window.csd:not(.popup) > decoration"
        csd_window_backdrop = "window.csd:not(.popup) > decoration:backdrop"
        csd_flat = ("window.maximized > decoration, window.fullscreen > decoration, window.tiled > decoration, "
                    "window.tiled-top > decoration, window.tiled-bottom > decoration, window.tiled-left > decoration, "
                    "window.tiled-right > decoration")
    else:
        csd_window = "window.csd:not(.popup)"
        csd_window_backdrop = "window.csd:not(.popup):backdrop"
        csd_flat = ("window.csd.maximized, window.csd.fullscreen, window.csd.tiled, window.csd.tiled-top, "
                    "window.csd.tiled-bottom, window.csd.tiled-left, window.csd.tiled-right")

    import_line = ('@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained.css");' if gtk == 3 else
                   '@import url("resource:///org/gtk/libgtk/theme/Default/Default-light.css");')
    # Knoten, die sich zwischen GTK 3 und 4 unterscheiden
    menu_item = "menu menuitem" if gtk == 3 else "popover.menu modelbutton"
    menubar_item = "menubar > menuitem" if gtk == 3 else "menubar > item"
    menu_box = "menu, .menu, .context-menu" if gtk == 3 else "popover.menu > contents"
    titlebuttons = "headerbar button.titlebutton" if gtk == 3 else "windowcontrols > button"
    combo_button = "combobox button.combo" if gtk == 3 else "combobox button.combo, dropdown > button"
    combo_arrow = "combobox arrow" if gtk == 3 else "combobox arrow, dropdown arrow"
    spin = "spinbutton:not(.vertical)" if gtk == 3 else "spinbutton:not(.vertical)"
    spin_entry = f"{spin} entry" if gtk == 3 else f"{spin} > text"

    out = [f"/* {SPDX}\n * GTK-{gtk}-Theme „Luna“ (plasma-xp-overlay), {NOTE}.\n"
           f" * Grundlage: eingebautes GTK-Theme, zur Laufzeit geladen. */",
           import_line, "",
           "/* Farben für Programme, die die üblichen Namen abfragen */"]
    for name, v in (("theme_bg_color", win), ("theme_fg_color", text), ("theme_base_color", view),
                    ("theme_text_color", text), ("theme_selected_bg_color", sel),
                    ("theme_selected_fg_color", sel_fg), ("insensitive_fg_color", disabled),
                    ("insensitive_bg_color", win), ("theme_unfocused_bg_color", win),
                    ("theme_unfocused_fg_color", text), ("theme_unfocused_selected_bg_color", sel),
                    ("theme_unfocused_selected_fg_color", sel_fg), ("borders", c("menu.border")),
                    ("unfocused_borders", c("menu.border")), ("theme_tooltip_bg_color", c("tooltip.background")),
                    ("theme_tooltip_fg_color", c("tooltip.text")), ("link_color", c("link.text")),
                    ("accent_bg_color", sel), ("accent_fg_color", sel_fg), ("accent_color", sel),
                    ("window_bg_color", win), ("window_fg_color", text), ("view_bg_color", view),
                    ("view_fg_color", text), ("headerbar_bg_color", "#0050EE"), ("headerbar_fg_color", WHITE),
                    ("popover_bg_color", view), ("popover_fg_color", text), ("card_bg_color", view)):
        out.append(f"@define-color {name} {v};")
    out.append(f"""
/* ---- keine Überblendungen (XP schaltet Zustände sofort um) ---- */
* {{ transition: none; }}

/* ---- Grundfläche, Markierung, Links ---- */
.background, window.background {{ background-color: {win}; color: {text}; }}
*:disabled, label:disabled {{ color: {disabled}; }}
.view:selected, iconview:selected, row:selected, flowboxchild:selected, selection {{ background-color: {sel}; color: {sel_fg}; }}
row:selected label, .view:selected label {{ color: {sel_fg}; }}
*:link, button:link, button:visited {{ color: {c('link.text')}; }}
*:visited {{ color: {c('link.visited')}; }}
.view, iconview, textview text, textview > text {{ background-color: {view}; color: {text}; }}

/* ---- Schaltflächen (XP.css: Rand #003C74, Verlauf, oranger Hover, blauer Fokus) ---- */
button {{
  min-height: 17px; padding: 2px 8px; color: {text};
  border: 1px solid {c('button.border')}; border-radius: 3px;
  background-color: {c('button.border')}; background-image: {button_bg};
  box-shadow: none; text-shadow: none; -gtk-icon-shadow: none; outline-color: rgba(0, 0, 0, 0.6);
}}
button:hover {{ background-image: {button_bg}; box-shadow: {hover}; }}
button:focus, button.default, button.suggested-action {{ box-shadow: {focus}; }}
button:active, button:checked, button:hover:active, button:checked:hover {{ background-image: {button_pressed}; box-shadow: none; }}
button:disabled, button:disabled:checked {{
  border-color: {c('button.disabled.border')}; background-image: none;
  background-color: {c('button.disabled.background')}; box-shadow: none; color: {disabled};
}}
button.destructive-action {{ color: {c('status.negative')}; }}
button label, button:hover label, button:active label {{ color: inherit; }}

toolbar, .toolbar {{ background-color: {win}; background-image: none; border: none; box-shadow: none; }}
/* flache Knöpfe (Werkzeugleisten): erst unter der Maus ein Knopf */
button.flat, toolbar button, .toolbar button {{ border-color: transparent; background-image: none; background-color: transparent; box-shadow: none; }}
button.flat:hover, toolbar button:hover, .toolbar button:hover {{
  border-color: {c('toolbutton.hover.border')}; background-image: {button_bg}; box-shadow: none; }}
button.flat:active, button.flat:checked, toolbar button:active, toolbar button:checked,
.toolbar button:active, .toolbar button:checked {{
  border-color: {c('toolbutton.pressed.border')}; background-image: {button_pressed}; box-shadow: none; }}
button.flat:disabled, toolbar button:disabled {{ border-color: transparent; background-color: transparent; }}

/* ---- Kontrollkästchen und Optionsfelder (eigene Bilder, 13 px) ---- */
check, radio {{
  min-width: 13px; min-height: 13px; margin: 0 4px 0 0; padding: 0;
  border: none; border-radius: 0; background-color: transparent; background-image: none;
  box-shadow: none; -gtk-icon-shadow: none; outline: none;
  -gtk-icon-transform: none;  /* Adwaita blendet gedrückte Kästchen mit scale(0) aus */
}}
{image_states("check", "check-unchecked")}
{image_states("check", "check-checked", extra=":checked")}
{image_states("check", "check-mixed", extra=":indeterminate")}
{image_states("radio", "radio-unchecked")}
{image_states("radio", "radio-checked", extra=":checked")}
{image_states("radio", "radio-checked", extra=":indeterminate")}

/* ---- Eingabefelder (1 px #7F9DB9, eckig) ---- */
entry {{
  min-height: 19px; padding: 0 3px; color: {text}; caret-color: {text};
  border: 1px solid {c('input.border')}; border-radius: 0;
  background-color: {view}; background-image: none; box-shadow: none; outline: none;
}}
entry:focus, entry:focus-within {{ border-color: {c('input.border')}; box-shadow: none; outline: none; }}
entry:disabled {{ background-color: {win}; color: {disabled}; }}
entry selection, entry > text > selection {{ background-color: {sel}; color: {sel_fg}; }}

/* ---- Auswahllisten: weißes Feld, hellblauer Pfeilknopf ---- */
{combo_button} {{
  min-height: 19px; padding: 0 1px 0 3px; color: {text};
  border: 1px solid {c('input.border')}; border-radius: 0;
  background-color: {view}; background-image: none; box-shadow: none;
}}
{", ".join(f"{s.strip()}:hover, {s.strip()}:active, {s.strip()}:checked" for s in combo_button.split(","))} {{
  background-color: {view}; background-image: none; box-shadow: none; }}
{combo_arrow} {{ min-width: 14px; min-height: 15px; padding: 0; margin: 1px 0; -gtk-icon-source: none; {BLUE_BASE} {blue_css(t, "normal", "down")} }}
""")
    if gtk == 3:
        out.append(f"""combobox entry.combo {{ border-right: none; }}
combobox entry.combo + button.combo {{ border-left: none; background-color: {view}; padding: 0 1px; }}
""")
    else:
        # GTK 4 zeichnet Symbole in -gtk-icon-size (sonst 16 px): unsere Bilder 1:1
        out.append("""check, radio { -gtk-icon-size: 13px; }
combobox arrow, dropdown arrow { -gtk-icon-size: 9px; }
treeexpander > expander, expander-widget > box > title > expander { -gtk-icon-size: 9px; margin-right: 4px; }
checkbutton { padding: 2px 0; border-spacing: 0; }
spinbutton > button > image { opacity: 0; }
listview > row, columnview > listview > row { min-height: 0; padding: 1px 2px; }
columnview > listview > row > cell { padding: 0 4px; }
""")
    combo_parents = ["combobox button.combo"] + (["dropdown > button"] if gtk == 4 else [])
    for st, pseudos in (("hover", (":hover",)), ("active", (":active", ":checked")), ("disabled", (":disabled",))):
        sel_list = ", ".join(f"{b}{ps} arrow" for b in combo_parents for ps in pseudos)
        out.append(f"{sel_list} {{ {blue_css(t, st, 'down')} }}")
    spin_states = "\n".join(
        f"{spin} button.{d}{ps} {{ {blue_css(t, st, d)} box-shadow: none; }}"
        for st, ps in (("normal", ""), ("hover", ":hover"), ("active", ":active"), ("disabled", ":disabled"))
        for d in ("up", "down"))
    out.append(f"""/* ---- Drehfelder: Feld wie Eingabe, Knöpfe hellblau ---- */
{spin} {{ min-height: 0; border: 1px solid {c('input.border')}; border-radius: 0; background-color: {view}; box-shadow: none; padding: 0; }}
{spin_entry} {{ border: none; box-shadow: none; min-height: 19px; padding: 0 3px; }}
/* Knöpfe nebeneinander (GTK ordnet sie so an), Winkel ab/auf wie im Kvantum-Theme;
   das Plus/Minus-Symbol von GTK wird auf 0 verkleinert und durch eigene Winkel ersetzt */
{spin} button {{
  min-width: 15px; min-height: 0; padding: 0; margin: 0; color: {c('dropdown.chevron')};
  -gtk-icon-transform: scale(0); {BLUE_BASE}
}}
{spin_states}

/* ---- Bildlaufleisten: 17 px, hellblau ---- */
scrollbar {{ background-color: {win}; border: none; box-shadow: none; }}
scrollbar.vertical {{ background-image: {grad(track, "to right")}; }}
scrollbar.horizontal {{ background-image: {grad(track, "to bottom")}; }}
scrollbar trough {{ background: none; border: none; min-width: 17px; min-height: 17px; }}
scrollbar slider {{
  min-width: 15px; min-height: 15px; margin: 0; border: 1px solid {WHITE}; border-radius: 2px;
  background-color: {c('scrollbar.thumb')}; background-repeat: no-repeat;
  background-image: {grip(t, "to bottom")}; background-size: 6px 100%; background-position: 4px 0;
  box-shadow: inset -3px 0 {c('scrollbar.thumb.shade')}, inset 1px 1px {c('scrollbar.thumb.edge')};
}}
scrollbar.horizontal slider {{
  background-image: {grip(t, "to right")}; background-size: 100% 6px; background-position: 0 4px;
  box-shadow: inset 0 -3px {c('scrollbar.thumb.shade')}, inset 1px 1px {c('scrollbar.thumb.edge')}; }}
scrollbar slider:hover {{ background-color: {mix(c('scrollbar.thumb'), WHITE, 0.3)}; }}
scrollbar slider:active {{ background-color: {mix(c('scrollbar.thumb'), c('scrollbar.grip.dark'), 0.35)}; }}
scrollbar slider:disabled {{ background-color: {win}; background-image: none; box-shadow: none; }}
""")
    if gtk == 3:
        out.append("scrollbar { -GtkScrollbar-has-backward-stepper: true; -GtkScrollbar-has-forward-stepper: true; }\n"
                   "scrollbar button { min-width: 17px; min-height: 17px; padding: 0; margin: 0; border: none; "
                   "border-radius: 0; background-color: transparent; box-shadow: none; -gtk-icon-source: none; }")
        for orient, pairs in (("vertical", (("up", "up"), ("down", "down"))),
                              ("horizontal", (("up", "left"), ("down", "right")))):
            for cls, img in pairs:
                for st, pseudo in (("normal", ""), ("hover", ":hover"), ("active", ":active"), ("disabled", ":disabled")):
                    out.append(f"scrollbar.{orient} button.{cls}{pseudo} {{ background-image: {url(f'scroll-{img}-{st}.svg')}; }}")
        out.append("")
    out.append(f"""/* ---- Reiter ---- */
notebook > header {{ background: none; border: none; box-shadow: none; padding: 0; }}
notebook > header tab {{
  min-height: 16px; min-width: 0; color: {text}; outline: none; background-color: {win};
  background-image: {grad(t.gradient('tab.background'))}; border: 1px solid {c('tab.border.inactive')}; box-shadow: none; }}
notebook > header tab:checked {{ background-image: none; background-color: {c('tab.selected')}; border-color: {c('tab.border')}; }}
{tab_sides(t)}
notebook > header tab label {{ color: {text}; }}
notebook > stack:not(:only-child) {{ background-color: {c('tab.selected')}; background-image: {grad(t.gradient('tab.panel'))}; border: none; }}
/* Rand ums ganze Blatt; die Kante zu den Reitern zeichnet die Reiterleiste */
notebook.frame {{ border: 1px solid {c('tab.border')}; }}

/* ---- Menüs: weiß, grauer Rand, blaue Markierung ---- */
menubar {{ background-color: {win}; background-image: none; box-shadow: none; padding: 0; }}
{menubar_item} {{ padding: 2px 6px; min-height: 16px; color: {text}; box-shadow: none; }}
{menubar_item}:hover, {menubar_item}:selected {{ background-color: {sel}; color: {sel_fg}; box-shadow: none; }}
{menu_box} {{ background-color: {c('menu.background')}; border: 1px solid {c('menu.border')}; border-radius: 0; padding: 2px; margin: 0; box-shadow: none; }}
{menu_item} {{ min-height: 17px; padding: 2px 6px; color: {text}; border-radius: 0; text-shadow: none; }}
{menu_item}:hover, {menu_item}:selected {{ background-color: {sel}; color: {sel_fg}; }}
{menu_item}:hover label, {menu_item}:hover accelerator {{ color: {sel_fg}; }}
{menu_item}:disabled, {menu_item}:disabled label {{ color: {disabled}; }}
{menu_item} accelerator {{ color: inherit; }}
""")
    if gtk == 3:
        out.append(f"""menu separator {{ background-color: {c('menu.border')}; min-height: 1px; margin: 3px 1px; }}
.csd.popup decoration {{ border-radius: 0; box-shadow: none; border: none; }}
menu menuitem check, menu menuitem radio {{ -gtk-icon-source: none; margin: 0 4px 0 0; }}
menu menuitem check:checked {{ -gtk-icon-source: {url('menu-check-checked-normal.svg')}; }}
menu menuitem check:indeterminate {{ -gtk-icon-source: {url('menu-check-mixed-normal.svg')}; }}
menu menuitem radio:checked {{ -gtk-icon-source: {url('menu-radio-checked-normal.svg')}; }}
menu menuitem:hover check:checked {{ -gtk-icon-source: {url('menu-check-checked-hover.svg')}; }}
menu menuitem:hover check:indeterminate {{ -gtk-icon-source: {url('menu-check-mixed-hover.svg')}; }}
menu menuitem:hover radio:checked {{ -gtk-icon-source: {url('menu-radio-checked-hover.svg')}; }}
""")
    else:
        out.append(f"""popover.menu separator {{ background-color: {c('menu.border')}; min-height: 1px; margin: 3px 1px; }}
popover {{ box-shadow: none; }}
popover.menu > arrow {{ background: none; border: none; min-height: 0; min-width: 0; }}
popover > contents, popover > arrow {{ background-color: {view}; border: 1px solid {c('menu.border')}; border-radius: 0; box-shadow: none; }}
popover.menu modelbutton check, popover.menu modelbutton radio {{ -gtk-icon-source: none; }}
popover.menu modelbutton check:checked {{ -gtk-icon-source: {url('menu-check-checked-normal.svg')}; }}
popover.menu modelbutton radio:checked {{ -gtk-icon-source: {url('menu-radio-checked-normal.svg')}; }}
popover.menu modelbutton:hover check:checked {{ -gtk-icon-source: {url('menu-check-checked-hover.svg')}; }}
popover.menu modelbutton:hover radio:checked {{ -gtk-icon-source: {url('menu-radio-checked-hover.svg')}; }}
""")
    out.append(f"""/* ---- Tooltips: hellgelb, schwarzer Rand ---- */
tooltip, tooltip.background {{
  background-color: {c('tooltip.background')}; background-image: none; color: {c('tooltip.text')};
  border: 1px solid {c('tooltip.border')}; border-radius: 0; box-shadow: none; padding: 1px 2px; text-shadow: none;
}}
tooltip decoration {{ background-color: transparent; box-shadow: none; }}
tooltip *, tooltip label {{ color: {c('tooltip.text')}; padding: 0; background-color: transparent; }}

/* ---- Listen, Bäume, Spaltenköpfe ---- */
treeview.view {{ background-color: {view}; color: {text}; }}
treeview.view:selected, treeview.view:selected:focus, list row:selected, listview > row:selected,
columnview > listview > row:selected {{ background-color: {sel}; color: {sel_fg}; }}
treeview.view header button, columnview > header > button, header button {{
  padding: 2px 6px; min-height: 0; color: {text}; border: none; border-right: 1px solid {c('header.separator')};
  border-radius: 0; background-color: {view}; background-image: {grad([(0, WHITE), (1, c('header.background.bottom'))])};
  box-shadow: {header_shade};
}}
treeview.view header button:hover, columnview > header > button:hover, header button:hover {{ box-shadow: {header_hot}; }}
treeview.view header button:active, columnview > header > button:active {{ background-image: none; background-color: {c('header.background.bottom')}; }}
""")
    if gtk == 3:
        out.append(f"""treeview, treeview.view {{ -GtkTreeView-expander-size: 9; }}
treeview.expander {{ min-width: 9px; min-height: 13px; -gtk-icon-source: {url('tree-row-plus.svg')}; color: {text}; }}
treeview.expander:checked {{ -gtk-icon-source: {url('tree-row-minus.svg')}; }}
treeview.view check, treeview.view radio {{ margin: 0; }}
""")
    else:
        out.append(f"""expander-widget > box > title > expander, treeexpander > expander {{ min-width: 9px; min-height: 9px; -gtk-icon-source: {url('tree-plus.svg')}; }}
treeexpander > expander:checked {{ -gtk-icon-source: {url('tree-minus.svg')}; }}
""")
    out.append(f"""/* ---- Fortschritt: grüne Blöcke ---- */
progressbar trough {{
  min-height: 12px; min-width: 12px; padding: 1px 2px 1px 1px; border: 1px solid {c('progress.border')};
  border-radius: 4px; background-color: {WHITE}; background-image: none; box-shadow: none; }}
progressbar progress {{
  min-height: 12px; min-width: 12px; border: none; border-radius: 0; box-shadow: none; background-color: transparent;
  background-image: repeating-linear-gradient(to right, transparent 0px, transparent 8px, {WHITE} 8px, {WHITE} 10px), {chunk};
}}
progressbar.vertical progress {{
  background-image: repeating-linear-gradient(to bottom, transparent 0px, transparent 8px, {WHITE} 8px, {WHITE} 10px), {chunk_v}; }}
progressbar text {{ color: {text}; }}

/* ---- Schieberegler ---- */
scale trough {{
  min-height: 2px; min-width: 2px; border: 1px solid; border-color: {c('slider.groove.dark')} {WHITE} {WHITE} {c('slider.groove.dark')};
  border-radius: 0; background-color: {c('slider.groove')}; background-image: none; box-shadow: none; outline: none; }}
scale highlight, scale fill {{ background: none; border: none; box-shadow: none; margin: 0; }}
scale slider {{ border: none; border-radius: 0; background-color: transparent; box-shadow: none; outline: none; background-repeat: no-repeat; background-position: center; }}
scale.horizontal slider {{ min-width: 11px; min-height: 21px; margin: -10px 0; background-image: {url('slider-h-normal.svg')}; }}
scale.vertical slider {{ min-width: 21px; min-height: 11px; margin: 0 -10px; background-image: {url('slider-v-normal.svg')}; }}
""")
    for orient in ("h", "v"):
        name = "horizontal" if orient == "h" else "vertical"
        for st, pseudo in (("hover", ":hover"), ("active", ":active"), ("disabled", ":disabled")):
            out.append(f"scale.{name} slider{pseudo} {{ background-image: {url(f'slider-{orient}-{st}.svg')}; }}")
    out.append(f"""scale marks indicator {{ background-color: {c('secondary.text')}; min-height: 4px; min-width: 1px; }}

/* ---- Rahmen: Gruppenfeld rund und hellgrau, Listenrahmen blaugrau ---- */
frame > border, frame.frame > border {{ border: 1px solid {c('groupbox.border')}; border-radius: 4px; box-shadow: none; }}
frame > label {{ color: {c('groupbox.title')}; }}
scrolledwindow.frame, .frame:not(frame) {{ border: 1px solid {c('input.border')}; border-radius: 0; }}

/* ---- Fokus: gepunktete Linie wie XP.css (button:focus → outline 1px dotted, -4px) ---- */
{focus_button} {{ outline: 1px dotted {text}; outline-offset: -4px; }}
{focus_check} {{ outline: 1px dotted {text}; outline-offset: 0; border-radius: 0; -gtk-outline-radius: 0; }}
{focus_none} {{ outline: none; }}

/* ---- keine Über-/Unterlauf-Schatten an Listenrändern (gab es in XP nicht) ---- */
scrolledwindow overshoot.top, scrolledwindow overshoot.bottom, scrolledwindow overshoot.left, scrolledwindow overshoot.right,
scrolledwindow undershoot.top, scrolledwindow undershoot.bottom, scrolledwindow undershoot.left, scrolledwindow undershoot.right {{
  background: none; box-shadow: none; }}

/* ---- Hinweisleiste hellgelb, Dialogknöpfe mit Abstand ---- */
infobar, infobar > revealer > box {{ background-color: {c('tooltip.background')}; background-image: none; color: {text};
  border: none; box-shadow: none; }}
infobar label {{ color: {text}; }}
.dialog-action-area > button {{ margin: 0 4px 8px 4px; }}

/* ---- Schalter, Pegel (kein XP-Vorbild: in XP-Farben) ---- */
switch {{ border: 1px solid {c('button.border')}; border-radius: 3px; background-color: {win}; background-image: none; box-shadow: none; }}
switch:checked {{ background-color: {sel}; }}
switch slider {{ border: 1px solid {c('button.border')}; border-radius: 3px; background-image: {button_bg}; box-shadow: none; }}
levelbar block.filled {{ background-color: {sel}; border-color: {c('button.border')}; }}

/* ---- eigene Titelleisten (CSD): Luna-Blau wie die Fensterdekoration ---- */
headerbar, .titlebar:not(headerbar) {{
  min-height: 24px; padding: 2px 4px; color: {WHITE}; border: none; border-radius: 8px 7px 0 0;
  background-color: #0050EE; background-image: {grad(title_active)}; box-shadow: none;
}}
headerbar:backdrop, .titlebar:not(headerbar):backdrop {{ background-image: {grad(title_inactive)}; }}
headerbar .title, headerbar label.title {{ color: {WHITE}; font-weight: bold; text-shadow: 1px 1px {c('titlebar.text.shadow')}; }}
headerbar .subtitle {{ color: {c('titlebar.text.inactive')}; }}
headerbar:backdrop .title {{ color: {c('titlebar.text.inactive')}; text-shadow: none; }}
{titlebuttons} {{
  min-width: 19px; min-height: 19px; padding: 0; margin: 0 1px; color: {WHITE};
  border: 1px solid {WHITE}; border-radius: 3px; background-image: {tb('titlebutton', 'normal')}; box-shadow: none;
  -gtk-icon-shadow: none;
}}
{titlebuttons}:hover {{ background-image: {tb('titlebutton', 'hover')}; box-shadow: none; }}
{titlebuttons}:active {{ background-image: {tb('titlebutton', 'pressed')}; }}
{titlebuttons}.close {{ background-image: {tb('closebutton', 'normal')}; }}
{titlebuttons}.close:hover {{ background-image: {tb('closebutton', 'hover')}; }}
{titlebuttons}.close:active {{ background-image: {tb('closebutton', 'pressed')}; }}
{titlebuttons}:backdrop {{ background-image: {tb('titlebutton', 'normal', True)}; }}
{titlebuttons}.close:backdrop {{ background-image: {tb('closebutton', 'normal', True)}; }}
/* Fensterrahmen 4 px wie die Fensterdekoration (aurorae): links/unten/rechts als versetzte
   Schatten ohne Unschärfe, oben schließt die Titelleiste ab. XP hatte keine weichen Schatten. */
{csd_window} {{ border-radius: 8px 7px 0 0; box-shadow: {frame(False)}; }}
{csd_window_backdrop} {{ box-shadow: {frame(True)}; }}
{csd_flat} {{ border-radius: 0; box-shadow: none; }}
{solid} {{ border-radius: 0; margin: 0; padding: 4px 4px 4px 4px; box-shadow: {inset_frame(False)}; }}
{solid_backdrop} {{ box-shadow: {inset_frame(True)}; }}
.maximized headerbar, .tiled headerbar, .tiled-top headerbar, .maximized .titlebar, .tiled .titlebar,
.solid-csd headerbar, .solid-csd .titlebar {{ border-radius: 0; }}
""")
    if gtk == 4:
        out = [x.replace(" -gtk-outline-radius: 0;", "") for x in out]
    return gtk_shadow_order(boost("\n".join(out).rstrip() + "\n"))


BOOST = ":not(#luna-xp)"


def boost(text):
    """Hängt an den ersten Teil jedes Selektors :not(#luna-xp) an.

    Das zählt wie ein ID-Selektor und hat damit Vorrang vor jeder Adwaita-Regel (die nur
    Klassen und Zustände benutzen, höchstens acht davon). Ohne das gewinnen speziellere
    Adwaita-Regeln wie „scale.horizontal.marks-after:not(.marks-before) slider“. Programme
    mit eigenem CSS (höhere Priorität) behalten trotzdem ihr Aussehen."""
    out, pos = [], 0
    # Kommentare und @-Zeilen bleiben, wie sie sind; ein Selektor beginnt nicht mit Leerraum
    for m in re.finditer(r"/\*.*?\*/|@[^;{]*;|([^{}\s;/][^{};]*)\{", text, flags=re.S):
        out.append(text[pos:m.start()])
        pos = m.end()
        if m.group(1) is None:
            out.append(m.group(0))
            continue
        sels = []
        for sel in m.group(1).split(","):
            sel = sel.strip()
            first = re.match(r"[^\s>+~]+", sel)
            sels.append(sel[:first.end()] + BOOST + sel[first.end():])
        out.append(", ".join(sels) + " {")
    out.append(text[pos:])
    return "".join(out)


def gtk_shadow_order(text):
    """Dreht mehrlagige box-shadow-Listen um.

    Im Generator stehen sie wie im CSS-Standard (erste Lage oben, Werte wie XP.css). GTK malt
    aber der Reihe nach, die letzte Lage liegt also oben (gtkcssshadowvalue.c, 3.24 bis 4.22)."""
    def turn(m):
        value = m.group(1)
        if "(" in value and "," in re.sub(r"\([^)]*\)", "", value):
            raise ValueError(f"box-shadow mit Funktionswerten kann nicht umgedreht werden: {value}")
        return "box-shadow: " + ", ".join(reversed([v.strip() for v in value.split(",")])) + ";"
    return re.sub(r"box-shadow: ([^;}]+);", turn, text)


def index_theme():
    return f"""# {SPDX} – {NOTE}
[Desktop Entry]
Type=X-GNOME-Metatheme
Name=Luna
Comment=Bedienelemente im Stil von Luna (Blau), eigene Zeichnungen (plasma-xp-overlay)
Encoding=UTF-8

[X-GNOME-Metatheme]
GtkTheme=Luna
"""


def build():
    t = load_variant("blue")
    files = {"index.theme": index_theme(), "gtk-3.0/gtk.css": css(t, 3), "gtk-4.0/gtk.css": css(t, 4)}
    for name, content in assets(t).items():
        files[f"assets/{name}"] = content
        # doppelt große Fassung: gleiche Zeichnung (viewBox bleibt), nur width/height verdoppelt
        big = re.sub(r'<svg ([^>]*)width="(\d+)" height="(\d+)"',
                     lambda m: f'<svg {m[1]}width="{2 * int(m[2])}" height="{2 * int(m[3])}"', content, count=1)
        files[f"assets/{name[:-4]}@2.svg"] = big
    return files


def main(argv):
    check = "--check" in argv
    files = build()
    stale = []
    expected = {OUT / rel for rel in files}
    if OUT.exists():
        for f in sorted(OUT.rglob("*")):
            if f.is_file() and f not in expected:
                stale.append(str(f.relative_to(ROOT)) + " (überzählig)")
                if not check:
                    f.unlink()
    for rel, content in files.items():
        f = OUT / rel
        if f.exists() and f.read_text(encoding="utf-8") == content:
            continue
        stale.append(str(f.relative_to(ROOT)))
        if not check:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(content, encoding="utf-8")
    if check:
        if stale:
            print("Veraltet – bitte tools/make-gtk.py ausführen:")
            for s in stale:
                print("  " + s)
            return 1
        print("OK: GTK-Theme ist aktuell.")
        return 0
    print(f"Geschrieben: {len(stale)} Datei(en).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
