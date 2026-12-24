#!/usr/bin/env python3
"""Testet das erzeugte Kvantum-Theme src/kvantum/Luna, LunaOlive und LunaSilver.

Prüft: aktuell gegenüber tokens/luna.json; nur Sektionen und Schlüssel, die Kvantum 1.1.9
kennt (style/themeconfig/ThemeConfig.cpp); jede Sektion selbst festgelegt (sonst erbt sie
vom dunklen Standard-Theme); jedes Element, das Kvantum für die Sektionen anfragt, steht in
Luna.svg (Namen nach style/Kvantum.cpp, sonst nimmt Kvantum die Standardgrafik); Palette
gleich dem Farbschema LunaBlue; lesbarer Text; keine SVG-Funktionen, die Qt SVG nicht kann;
mit PySide6 außerdem Pixel der wichtigsten Elemente.

Aufruf: python3 tests/test-kvantum.py   (QT_PYTHON=… für die Qt-Prüfungen)
"""
import configparser
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES = {"blue": "Luna", "olive": "LunaOlive", "silver": "LunaSilver"}
VARIANT = os.environ.get("XP_VARIANT", "blue")      # nur für die Qt-Prüfung im Unterprozess
NAME = THEMES[VARIANT]
THEME = ROOT / "src" / "kvantum" / NAME
sys.path.insert(0, str(ROOT / "tools"))
from luna_tokens import VARIANTS, load_variant  # noqa: E402

NS = "{http://www.w3.org/2000/svg}"
FRAME_POS = ("top", "bottom", "left", "right", "topleft", "topright", "bottomleft", "bottomright")
FORBIDDEN = ("clipPath", "feComponentTransfer", "mask", "text", "image", "foreignObject", "filter", "use")

# Schlüssel, die Kvantum 1.1.9 liest (alle KSL("…")-Namen aus themeconfig/ThemeConfig.cpp)
KNOWN_KEYS = set("""
active_tab_overlap alt.base.color alt_mnemonic animate_states attach_active_tab author base.color
blur_only_active_window blur_translucent blurring bold_active_tab button.color button.text.color
button_contents_shift button_icon_size center_doc_tabs center_normal_tabs center_scrollbar_indicator
center_toolbar_handle centered_forms check_size click_behavior combo_as_lineedit combo_focus_rect
combo_menu comment composite contrast dark.color dialog_button_layout disabled.text.color
disabled_icon_opacity drag_from_buttons embedded_tabs fill_rubberband focusFrame focusRectElement
force_size_grip frame frame.bottom frame.element frame.expanded.bottom frame.expanded.left
frame.expanded.right frame.expanded.top frame.expandedElement frame.expansion frame.left
frame.patternsize frame.right frame.top group_toolbar_buttons groupbox_top_label hide_combo_checkboxes
highlight.color highlight.text.color iconless_menu iconless_pushbutton inactive.alt.base.color
inactive.base.color inactive.highlight.color inactive.highlight.text.color inactive.text.color
inactive.window.color inactive.window.text.color indicator.element indicator.size inherits
inline_spin_indicators inline_spin_separator intensity interior interior.element
interior.x.patternsize interior.y.patternsize joined_inactive_tabs kinetic_scrolling large_icon_size
layout_margin layout_spacing left_tabs light.color link.color link.visited.color lxqtmainmenu_iconsize
menu_blur_radius menu_separator_height menu_shadow_depth menubar_mouse_tracking
merge_menubar_with_toolbar mid.color mid.light.color middle_click_scroll min_height min_width
mirror_doc_tabs no_active_tab_separator no_inactive_tab_expansion no_inactiveness no_selection_tint
no_window_pattern noninteger_translucency normal_default_pushbutton opaque popup_blurring
progress.inactive.indicator.text.color progress.indicator.text.color progressbar_thickness
reduce_menu_opacity reduce_window_opacity remove_extra_frames respect_DE respect_darkness saturation
scroll_arrows scroll_min_extent scroll_width scrollable_menu scrollbar_in_view shadow.color
shadowless_popup single_top_toolbar slider_handle_length slider_handle_width slider_width
slim_toolbars small_icon_size spin_button_width splitter_width spread_header spread_menuitems
spread_progressbar square_combo_button style_vertical_toolbars submenu_delay submenu_overlap
tab_button_extra_margin text.bold text.boldness text.color text.focus.color text.focus.inactive.color
text.iconspacing text.inactive.shadow.color text.italic text.margin text.margin.bottom
text.margin.left text.margin.right text.margin.top text.normal.color text.normal.inactive.color
text.press.color text.press.inactive.color text.shadow text.shadow.alpha text.shadow.color
text.shadow.depth text.shadow.xshift text.shadow.yshift text.toggle.color text.toggle.inactive.color
tickless_slider_handle_size tint_on_mouseover toolbar_icon_size toolbar_interior_spacing
toolbar_item_spacing toolbar_separator_thickness toolbutton_style tooltip.base.color
tooltip.text.color tooltip_blur_radius tooltip_delay tooltip_shadow_depth transient_groove
transient_scrollbar translucent_windows transparent_arrow_button transparent_dolphin_view
transparent_ktitle_label transparent_menutitle transparent_pcmanfm_sidepane transparent_pcmanfm_view
tree_branch_line vertical_spin_indicators window.color window.text.color x11drag
""".split())

# Sektionen, die Kvantum 1.1.9 abfragt (doc/Theme-Config, style/Kvantum.cpp)
REQUIRED_SECTIONS = """
%General GeneralColors Hacks PanelButtonCommand PanelButtonTool ToolbarButton Dock DockTitle
IndicatorSpinBox RadioButton CheckBox Focus GenericFrame LineEdit DropDownButton IndicatorArrow
ToolboxTab Tab TabFrame TabBarFrame TreeExpander HeaderSection SizeGrip Toolbar Slider SliderCursor
Progressbar ProgressbarContents ItemView Splitter Scrollbar ScrollbarGroove ScrollbarSlider MenuItem
MenuBar MenuBarItem TitleBar ComboBox Menu GroupBox ToolTip Window Dialog
""".split()

# Zeichen-Elemente je Sektion: (Endungen nach dem Elementnamen)
ARROW_DIRS = ("up", "down", "left", "right")
STATES = ("normal", "focused", "pressed", "disabled")

passed = failed = 0


def ok(cond, msg):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print("  FAIL  " + msg)


def luminance(rgb):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(hex_rgb(a)), luminance(hex_rgb(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def kvconfig():
    cp = configparser.ConfigParser(interpolation=None, strict=True)
    cp.optionxform = str
    cp.read(THEME / f"{NAME}.kvconfig", encoding="utf-8")
    return cp


def resolved(cp, section, key):
    """Wert mit Vererbung (inherits=…) wie ThemeConfig::getValue."""
    seen = set()
    while section and section not in seen:
        seen.add(section)
        if cp.has_option(section, key):
            return cp.get(section, key)
        section = cp.get(section, "inherits", fallback=None)
    return None


def expected_elements(cp):
    """Elemente, die Kvantum für diese Konfiguration zeichnen will (Zustand „normal“ und die,
    für die es kein Ausweichen auf „normal“ gibt)."""
    need = {}

    def add(name, why):
        need.setdefault(name, why)

    for sec in cp.sections():
        if sec in ("%General", "GeneralColors", "Hacks"):
            continue
        frame = resolved(cp, sec, "frame") == "true"
        interior = resolved(cp, sec, "interior") == "true"
        fel = resolved(cp, sec, "frame.element")
        iel = resolved(cp, sec, "interior.element")
        if frame and fel and sec != "Focus":
            # Rahmenteile der Breite 0 fragt Kvantum nicht an
            size = {s: int(resolved(cp, sec, f"frame.{s}") or 0) for s in ("top", "bottom", "left", "right")}
            for pos in FRAME_POS:
                if all(size[s] for s in ("top", "bottom", "left", "right") if s in pos):
                    add(f"{fel}-normal-{pos}", f"[{sec}] Rahmen")
        if interior and iel and sec not in ("CheckBox", "RadioButton"):
            add(f"{iel}-normal", f"[{sec}] Fläche")
        if resolved(cp, sec, "focusFrame") == "true" and fel:
            for pos in FRAME_POS:
                add(f"{fel}-focus-{pos}", f"[{sec}] Fokusrahmen")
    fel = cp.get("Focus", "frame.element")
    for pos in FRAME_POS:
        add(f"{fel}-{pos}", "[Focus] gepunktete Fokuslinie")

    def ind(sec):
        return resolved(cp, sec, "indicator.element")

    for sec in ("PanelButtonCommand", "IndicatorArrow", "DropDownButton", "ToolbarButton", "HeaderSection"):
        for d in ARROW_DIRS if sec != "HeaderSection" else ("up", "down"):
            for st in ("normal", "disabled"):
                add(f"{ind(sec)}-{d}-{st}", f"[{sec}] Pfeil")
    for d in ("up", "down", "plus", "minus"):
        for st in ("normal", "disabled"):
            add(f"{ind('IndicatorSpinBox')}-{d}-{st}", "[IndicatorSpinBox] Zeichen")
    for d in ("up", "down", "left", "right"):
        for st in STATES:
            add(f"{ind('Scrollbar')}-{d}-{st}", "[Scrollbar] Pfeilknopf")
    for st in STATES:
        add(f"{ind('ComboBox')}-{st}", "[ComboBox] Pfeilknopf")
    add(f"{ind('ScrollbarSlider')}-normal", "[ScrollbarSlider] Griff")
    for sign in ("plus", "minus"):
        add(f"{ind('TreeExpander')}-{sign}-normal", "[TreeExpander]")
    add(f"{ind('Toolbar')}-handle", "[Toolbar] Griff")
    add(f"{ind('Toolbar')}-separator", "[Toolbar] Trenner")
    add(f"{ind('Tab')}-close-normal", "[Tab] Schließen")
    add(f"{ind('SizeGrip')}-normal", "[SizeGrip]")
    add(f"{ind('Splitter')}-normal", "[Splitter]")
    for d in ("left", "right"):
        add(f"{ind('MenuItem')}-{d}-normal", "[MenuItem] Untermenü")
    add(f"{ind('MenuItem')}-separator", "[MenuItem] Trenner")
    for name in ("close", "maximize", "restore", "minimize"):
        add(f"{ind('TitleBar')}-{name}-normal", "[TitleBar]")
    add(f"{cp.get('Slider', 'interior.element')}-tick-normal", "[Slider] Teilstrich")
    for chk in ("checkbox", "radio"):
        sec = "CheckBox" if chk == "checkbox" else "RadioButton"
        el = cp.get(sec, "interior.element")
        for c in ("", "-checked") + (("-tristate",) if chk == "checkbox" else ()):
            for st in ("normal", "focused"):
                add(f"{el}{c}-{st}", f"[{sec}]")
                add(f"menu-{el}{c}-{st}", f"[{sec}] im Menü")
    for name in ("button-default-indicator", "header-separator"):
        add(name, "fester Name in Kvantum.cpp")
    bel = cp.get("PanelButtonCommand", "frame.element")
    for pos in FRAME_POS:
        add(f"{bel}-default-{pos}", "Standard-Schaltfläche")
    return need


def main():
    global VARIANT, NAME, THEME
    r = subprocess.run([sys.executable, str(ROOT / "tools/make-kvantum.py"), "--check"],
                       capture_output=True, text=True)
    ok(r.returncode == 0, "Kvantum-Themes aktuell (tools/make-kvantum.py --check)\n" + r.stdout)
    same = sorted(p.name for p in (ROOT / "src/kvantum").iterdir() if p.is_dir())
    ok(same == sorted(THEMES.values()), f"genau ein Theme je Variante: {same}")
    for VARIANT, NAME in THEMES.items():
        THEME = ROOT / "src" / "kvantum" / NAME
        before = failed
        check_theme()
        if failed > before:
            print(f"  ^ in {NAME}")
    print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
    return 1 if failed else 0


def check_theme():
    files = sorted(p.name for p in THEME.iterdir())
    ok(files == [f"{NAME}.kvconfig", f"{NAME}.svg"], f"genau {NAME}.kvconfig und {NAME}.svg: {files}")

    # --- Konfiguration ---------------------------------------------------------------
    try:
        cp = kvconfig()
        ok(True, "Luna.kvconfig lesbar")
    except configparser.Error as e:
        ok(False, f"Luna.kvconfig lesbar: {e}")
        return
    for sec in REQUIRED_SECTIONS:
        ok(cp.has_section(sec), f"Sektion [{sec}] vorhanden")
    for sec in cp.sections():
        ok(sec in REQUIRED_SECTIONS or sec in ("ToolbarComboBox", "ToolbarLineEdit"), f"Sektion [{sec}] bekannt")
        for key in cp.options(sec):
            ok(key in KNOWN_KEYS, f"[{sec}] {key}: Schlüssel bekannt")
        parent = cp.get(sec, "inherits", fallback=None)
        if parent:
            ok(cp.has_section(parent), f"[{sec}] erbt von vorhandener Sektion {parent}")
    # Sektionen außer den reinen Einstellungen legen frame/interior selbst fest oder erben sie
    for sec in REQUIRED_SECTIONS[3:]:
        for key in ("frame", "interior"):
            if sec in ("ToolbarButton",):
                continue
            ok(resolved(cp, sec, key) in ("true", "false"), f"[{sec}] {key} festgelegt")
    g = cp["%General"]
    for key, want in (("composite", "false"), ("translucent_windows", "false"), ("animate_states", "false"),
                      ("scroll_width", "17"), ("check_size", "13"), ("dialog_button_layout", "4"),
                      ("menu_shadow_depth", "0"), ("tooltip_shadow_depth", "0"), ("transient_scrollbar", "false"),
                      ("scroll_arrows", "true"), ("no_inactiveness", "true")):
        ok(g.get(key) == want, f"[%General] {key}={want} (ist {g.get(key)})")

    # --- Palette = Farbschema --------------------------------------------------------
    t = load_variant(VARIANT)
    gc = cp["GeneralColors"]
    for key, token in (("window.color", "window.background"), ("base.color", "view.background"),
                       ("alt.base.color", "view.background.alternate"), ("highlight.color", "selection.background"),
                       ("highlight.text.color", "selection.text"), ("text.color", "window.text"),
                       ("window.text.color", "window.text"), ("button.text.color", "window.text"),
                       ("disabled.text.color", "disabled.text"), ("tooltip.base.color", "tooltip.background"),
                       ("tooltip.text.color", "tooltip.text"), ("link.color", "link.text"),
                       ("link.visited.color", "link.visited")):
        ok(gc.get(key, "").upper() == t.color(token).upper(), f"[GeneralColors] {key} = Token {token}")
    colors = configparser.ConfigParser(interpolation=None)
    colors.optionxform = str
    colors.read(ROOT / f"src/colors/Luna{VARIANTS[VARIANT]}.colors", encoding="utf-8")

    def scheme(group, key):
        return "#%02X%02X%02X" % tuple(int(v) for v in colors.get(group, key).split(",")[:3])
    for key, (group, skey) in (("window.color", ("Colors:Window", "BackgroundNormal")),
                               ("base.color", ("Colors:View", "BackgroundNormal")),
                               ("highlight.color", ("Colors:Selection", "BackgroundNormal")),
                               ("text.color", ("Colors:View", "ForegroundNormal"))):
        ok(gc.get(key).upper() == scheme(group, skey), f"[GeneralColors] {key} gleich Farbschema {group}")

    # --- lesbarer Text ---------------------------------------------------------------------
    # Oliv: weiß auf #93A070 ist das XP-Original (2,8), siehe DECISIONS
    marked = 2.7 if VARIANT == "olive" else 4.5
    for fg, bg, minimum, what in (
            (cp.get("PanelButtonCommand", "text.normal.color"), "#ECEBE5", 4.5, "Knopftext auf Knopf"),
            (gc["highlight.text.color"], gc["highlight.color"], marked, "markierter Text"),
            (cp.get("GroupBox", "text.normal.color"), gc["window.color"], 4.5, "Gruppentitel"),
            (cp.get("MenuItem", "text.focus.color"), gc["highlight.color"], marked, "Menüeintrag unter der Maus"),
            (gc["tooltip.text.color"], gc["tooltip.base.color"], 7, "Tooltip"),
            (gc["link.color"], gc["base.color"], 4.5, "Link"),
            (gc["disabled.text.color"], gc["window.color"], 1.7, "deaktivierter Text noch erkennbar")):
        c = contrast(fg, bg)
        ok(c >= minimum, f"Kontrast {what}: {c:.1f} ≥ {minimum}")

    # --- SVG -----------------------------------------------------------------------------
    root = ET.parse(THEME / f"{NAME}.svg").getroot()
    ids = {}
    for el in root.iter():
        tag = el.tag.replace(NS, "")
        ok(tag not in FORBIDDEN, f"kein <{tag}> im SVG") if tag in FORBIDDEN else None
        if el.get("id"):
            ok(el.get("id") not in ids, f"id {el.get('id')} eindeutig")
            ids[el.get("id")] = el
    need = expected_elements(cp)
    for name, why in sorted(need.items()):
        ok(name in ids, f"Element {name} vorhanden ({why})")
    # gezeichnete Elemente nicht leer (außer den absichtlich leeren)
    empty_ok = {"button-default-indicator", "sgroove-normal-topglow", "sgroove-normal-bottomglow",
                "mdi-menu-normal", "dial-notches", "tbtn-normal",
                # ohne Markierung/Haken zeichnen XP-Menüs und -Listen nichts
                "mitem-normal", "mbitem-normal", "iview-normal", "iview-focused",
                "menu-checkbox-normal", "menu-checkbox-focused", "menu-radio-normal", "menu-radio-focused"}
    for name, el in ids.items():
        if name.startswith(("g", "hint")) and re.fullmatch(r"g\d+", name):
            continue
        if el.tag != NS + "g":
            continue
        visible = [c for c in el if c.get("fill-opacity") != "0"]
        if name in empty_ok or any(name.startswith(e + "-") for e in empty_ok if e.startswith(("tbtn", "sgroove"))):
            continue
        if name.endswith(("-center",)):
            continue
        ok(visible, f"Element {name} zeichnet etwas")
    text = (THEME / f"{NAME}.svg").read_text(encoding="utf-8") + (THEME / f"{NAME}.kvconfig").read_text(encoding="utf-8")
    ok(not re.search(r"Microsoft|Windows|Tahoma|Trebuchet|Bliss", text), "keine fremden Namen")
    ok("CC-BY-SA-4.0" in text, "Lizenzhinweis in den Dateien")

    # --- Qt ----------------------------------------------------------------------------------
    python = os.environ.get("QT_PYTHON", sys.executable)
    r = subprocess.run([python, str(ROOT / "tools/qt-svg-check.py"), str(THEME / f"{NAME}.svg")],
                       capture_output=True, text=True)
    if r.returncode == 2:
        print("  (übersprungen: Qt-Prüfungen – PySide6 fehlt; QT_PYTHON=… setzen)")
    else:
        ok(r.returncode == 0, "Qt SVG zeichnet Luna.svg ohne Warnung\n" + r.stdout + r.stderr)
        r = subprocess.run([python, str(Path(__file__).resolve()), "--qt-pixels", *sorted(need)],
                           capture_output=True, text=True, env={**os.environ, "XP_VARIANT": VARIANT})
        for line in r.stdout.splitlines():
            if line.startswith("FAIL "):
                ok(False, line[5:])
            elif line.startswith("OK "):
                ok(True, line[3:])
        ok(r.returncode == 0, "Qt-Pixelprüfung lief durch\n" + r.stderr[-2000:])


def qt_pixels(names):
    """Prüft mit Qt SVG, dass jedes Element gefunden wird und die wichtigsten richtig aussehen."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    QGuiApplication(sys.argv[:1])
    r = QSvgRenderer(str(THEME / f"{NAME}.svg"))

    def report(cond, msg):
        print(("OK " if cond else "FAIL ") + msg)

    for n in names:
        report(r.elementExists(n), f"Qt findet Element {n}")

    def render(el, w=None, h=None):
        b = r.boundsOnElement(el)
        w, h = w or round(b.width()), h or round(b.height())
        img = QImage(w, h, QImage.Format_ARGB32)
        img.fill(QColor(0, 0, 0, 0))
        p = QPainter(img)
        r.render(p, el, QRectF(0, 0, w, h))
        p.end()
        return img

    def px(img, x, y):
        c = img.pixelColor(x, y)
        return c.red(), c.green(), c.blue(), c.alpha()

    def near(a, hexcol, tol=24):
        b = hex_rgb(hexcol)
        return a[3] > 200 and all(abs(a[i] - b[i]) <= tol for i in range(3))

    t = load_variant(VARIANT)
    top = render("button-normal-top")
    report(near(px(top, 2, 0), t.color("button.border"), 8), "Knopf: dunkle Kontur oben")
    report(min(px(top, 2, 2)[:3]) > 240, "Knopf: oben fast weiß")
    hov = render("button-focused-bottom")
    report(px(hov, 2, 1)[0] > 200 and px(hov, 2, 1)[2] < 120, "Knopf unter der Maus: oranger Rand unten")
    foc = render("button-focus-bottom")
    report(near(px(foc, 2, 1), t.color("button.focus.4"), 40), "Fokus: farbiger Rand unten")
    mid_n, mid_p = render("button-normal", 20, 20), render("button-pressed", 20, 20)
    report(sum(px(mid_p, 10, 2)[:3]) < sum(px(mid_n, 10, 2)[:3]), "Knopf gedrückt oben dunkler als normal")
    chk = render("checkbox-checked-normal")
    g = px(chk, 5, 7)
    report(g[1] > g[0] + 60 and g[1] > g[2] + 60, "Kontrollkästchen: grünes Häkchen")
    report(near(px(chk, 0, 6), t.color("check.border"), 10), "Kontrollkästchen: blauer Rand")
    hv = render("checkbox-focused")
    report(px(hv, 11, 11)[0] > 200 and px(hv, 11, 11)[2] < 140, "Kontrollkästchen unter der Maus: orange")
    rad = render("radio-checked-normal")
    d = px(rad, 6, 6)
    report(d[1] > d[0] + 50, "Optionsfeld: grüner Punkt")
    report(px(rad, 0, 0)[3] < 60, "Optionsfeld: rund (Ecke frei)")
    chunk = render("pchunk-normal")
    report(px(chunk, 0, 5)[3] == 0 and near(px(chunk, 5, 5), t.gradient_at("progressbar.chunk", 0.4), 40), "Fortschritt: farbiger Block mit Lücke")
    sa = render("sarrow-up-normal")
    c = px(sa, 3, 12)
    report(near(c, t.color("scrollbutton.normal.mid"), 32), "Bildlaufpfeil: Knopf in der Variantenfarbe")
    report(near(px(sa, 8, 7), t.color("dropdown.chevron"), 50), "Bildlaufpfeil: Winkel")
    tab = render("tab-toggled-top")
    report(px(tab, 10, 0)[0] > 200 and px(tab, 10, 0)[2] < 100, "gewählter Reiter: orange Oberkante")
    report(near(px(render("menu-normal", 20, 20), 10, 10), "#FFFFFF", 2), "Menü weiß")
    report(near(px(render("tip-normal", 20, 20), 10, 10), t.color("tooltip.background"), 2), "Tooltip hellgelb")
    report(near(px(render("mitem-focused", 20, 20), 10, 10), t.color("selection.background"), 2),
           "Menüeintrag unter der Maus in Markierungsfarbe")
    return 0


if __name__ == "__main__":
    if "--qt-pixels" in sys.argv:
        sys.exit(qt_pixels(sys.argv[2:]))
    sys.exit(main())
