#!/usr/bin/env python3
"""Erzeugt den Firefox-Stil „Luna“ aus tokens/luna.json und den eigenen Symbolen.

Aufruf:
  python3 tools/make-firefox.py           # schreibt src/firefox/
  python3 tools/make-firefox.py --check   # prüft nur, ob die Dateien aktuell sind

  src/firefox/luna.css      Tab-Leiste, Symbolleiste, Adressleiste, Menüs
  src/firefox/*.svg         Zurück, Vorwärts, Neu laden, Stopp, Startseite (aus tools/make-icons.py)

scripts/firefox-theme.py legt sie in ein Firefox-Profil. Die Regeln gelten nur im normalen
Browserfenster (#main-window). Private Fenster bleiben unverändert, damit sie erkennbar sind.
Alle Regeln tragen !important: Firefox lädt userChrome.css als Benutzer-Stylesheet, das sonst
gegen die eigenen Regeln von Firefox verliert.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from luna_tokens import ROOT, VARIANTS, load_variant, mix  # noqa: E402

OUT = ROOT / "src" / "firefox"
NOTE = "erzeugt von tools/make-firefox.py, nicht von Hand bearbeiten"
WINDOW = "#main-window:not([privatebrowsingmode])"
ICONS = {"back": "go-previous", "forward": "go-next", "reload": "view-refresh", "stop": "process-stop", "home": "go-home"}


def vertical(stops):
    return "linear-gradient(to bottom, " + ", ".join(f"{c} {round(o * 100, 1):g}%" for o, c in stops) + ")"


def css(t):
    c = t.color
    face, light, shade = c("window.background"), mix(c("window.background"), "#FFFFFF", 0.55), c("menu.border")
    out = [f"/* SPDX-License-Identifier: CC-BY-SA-4.0 – {NOTE} */", ""]

    def rule(selectors, comment="", **props):
        if comment:
            out.append(f"/* {comment} */")
        out.append(",\n".join(f"{WINDOW}{'' if s == ':self' else ' ' + s}" for s in selectors.split("|")) + " {")
        out.extend(f"  {('--' + k[2:] if k.startswith('__') else k).replace('_', '-')}: {v} !important;" for k, v in props.items())
        out.append("}\n")

    rule(":self", "Farben, die Firefox selbst weiterreicht", color_scheme="light",
         __toolbar_bgcolor=face, __toolbar_color=c("window.text"),
         __toolbar_field_background_color=c("view.background"), __toolbar_field_color=c("window.text"),
         __toolbar_field_focus_background_color=c("view.background"), __toolbar_field_focus_color=c("window.text"),
         __toolbarbutton_icon_fill=c("window.text"), __toolbarbutton_border_radius="3px",
         __arrowpanel_background=c("menu.background"), __arrowpanel_color=c("window.text"),
         __arrowpanel_border_color=c("menu.border"), __arrowpanel_border_radius="0px",
         __tab_border_radius="3px", __focus_outline_color=c("selection.background"))
    rule("#navigator-toolbox", "Beige Leisten wie im XP-Explorer", background=face, color=c("window.text"),
         border_bottom=f"1px solid {shade}")
    rule("#toolbar-menubar|#TabsToolbar", background=face, color=c("window.text"))
    rule("#nav-bar|#PersonalToolbar", background=vertical([(0, light), (1, face)]), color=c("window.text"),
         border_top="1px solid #FFFFFF", box_shadow="none")

    tabs = "#tabbrowser-tabs:not([orient=\"vertical\"])"
    back = f"{tabs} .tabbrowser-tab"
    rule(f"{back} .tab-background", "Registerkarten wie im XP-Dialog (senkrechte Tabs bleiben unverändert)",
         background=vertical(t.gradient("tab.background")), border=f"1px solid {c('tab.border.inactive')}", border_bottom="none",
         border_radius="3px 3px 0 0", outline="none", box_shadow="none", margin_block="4px 0")
    rule(f"{back}:hover .tab-background", box_shadow=f"inset 0 2px 0 {c('tab.hot.glow')}", border_top_color=c("tab.hot.edge"))
    sel = "|".join(f"{back}{state} .tab-background" for state in ("[selected]", "[visuallyselected]"))
    rule(sel, background=light, border_color=c("tab.border.inactive"), border_top_color=c("tab.hot.edge"),
         box_shadow=f"inset 0 2px 0 {c('tab.hot.glow')}", margin_block="2px 0")
    rule(f"{back}[multiselected]:not([selected]) .tab-background", "Mehrere markierte Registerkarten bleiben erkennbar",
         background=mix("#FFFFFF", c("selection.background"), 0.3), border_color=c("selection.background"))
    rule(f"{back} .tab-label|{back} .tab-close-button", color=c("window.text"), text_shadow="none")

    buttons = "|".join(f"#nav-bar toolbarbutton:not(.bookmark-item):not([disabled]){{}} > .toolbarbutton-{part}"
                       for part in ("icon", "badge-stack"))
    rule("#nav-bar toolbarbutton > .toolbarbutton-icon|#nav-bar toolbarbutton > .toolbarbutton-badge-stack",
         "Schaltflächen: erst unter der Maus ein Rahmen", border="1px solid transparent", border_radius="3px")
    rule(buttons.replace("{}", ":hover") + "|#PersonalToolbar .bookmark-item:not([disabled]):hover",
         background=vertical([(0, "#FFFFFF"), (1, light)]), border_color=c("toolbutton.hover.border"), border_radius="3px")
    pressed = buttons.replace("{}", ":hover:active") + "|" + buttons.replace("{}", "[open]")
    rule(pressed + "|#PersonalToolbar .bookmark-item[open]", background=mix(face, c("menu.border"), 0.25),
         border_color=c("toolbutton.pressed.border"))
    for name, ident in (("back", "back-button"), ("forward", "forward-button"), ("reload", "reload-button"),
                        ("stop", "stop-button"), ("home", "home-button")):
        rule(f"#{ident}", "Eigene farbige Symbole" if name == "back" else "", list_style_image=f'url("{name}.svg")')
    ids = [f"#{i}" for i in ("back-button", "forward-button", "reload-button", "stop-button", "home-button")]
    rule("|".join(f"{i} > .toolbarbutton-icon" for i in ids), width="28px", height="28px", padding="2px", fill="none")
    rule("|".join(f"{i}[disabled] > .toolbarbutton-icon" for i in ids), filter="grayscale(1)", opacity="0.45")

    field = "#urlbar-background|#urlbar .urlbar-background|#searchbar"
    rule(field, "Adressleiste wie ein XP-Eingabefeld (beide Schreibweisen: Firefox hat den Namen geändert)",
         background=c("view.background"), color=c("window.text"), border=f"1px solid {c('input.border')}", border_radius="0",
         box_shadow="none", outline="none")
    rule("#urlbar[focused] .urlbar-background|#urlbar[focused] #urlbar-background", border_color=c("selection.background"))
    rule(".urlbarView-row[selected] > .urlbarView-row-inner|.urlbarView-row[selected] .urlbarView-title|"
         ".urlbarView-row[selected] .urlbarView-secondary|.urlbarView-row[selected] .urlbarView-url",
         "Vorschlagsliste", background_color=c("selection.background"), color=c("selection.text"), border_radius="0")

    rule("menupopup", "Menüs: weiß, eckig, blaue Markierung", appearance="none", color=c("window.text"),
         __panel_background=c("menu.background"), __panel_color=c("window.text"), __panel_border_color=c("menu.border"),
         __panel_border_radius="0px", __panel_padding="2px")
    rule("menupopup > menuitem:not([type])|menupopup > menu", "Einträge mit [type] haben Häkchen: deren Zeichnung nicht anfassen",
         appearance="none", border_radius="0", margin="0", padding_block="3px")
    active = "[_moz-menuactive]:not([disabled])"
    rule(f"menupopup > menuitem{active}|menupopup > menu{active}|#toolbar-menubar menubar > menu{active}",
         background_color=c("selection.background"), color=c("selection.text"))
    rule("menupopup > menuitem[disabled]|menupopup > menu[disabled]", color=c("disabled.text"))
    rule("menupopup > menuseparator", appearance="none", border="none", border_top=f"1px solid {c('menu.border')}",
         margin="3px 1px", padding="0", height="0", min_height="0")
    rule("#statuspanel-label", "Statusanzeige beim Überfahren von Links", background=face, color=c("window.text"),
         border=f"1px solid {shade}", border_radius="0")
    return "\n".join(out)


def build():
    spec = importlib.util.spec_from_file_location("make_icons", ROOT / "tools/make-icons.py")
    icons = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(icons)
    catalog = icons.catalog()
    files = {f"luna{'' if v == 'blue' else '-' + v}.css": css(load_variant(v)) for v in VARIANTS}
    for name, source in ICONS.items():
        c = icons.Icon(48)
        catalog[source]["48"](c)
        files[f"{name}.svg"] = c.svg()
    return files


def main(argv):
    files = build()
    stale = [f for f, text in files.items() if not (OUT / f).is_file() or (OUT / f).read_text(encoding="utf-8") != text]
    extra = [p.name for p in OUT.glob("*") if p.name not in files] if OUT.is_dir() else []
    if "--check" in argv:
        if stale or extra:
            print("veraltet:", ", ".join(stale + extra), "– bitte ausführen: python3 tools/make-firefox.py")
            return 1
        print("OK: Firefox-Stil ist aktuell.")
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    for f in stale:
        (OUT / f).write_text(files[f], encoding="utf-8")
    print(f"{len(files)} Dateien ({len(stale)} neu) nach {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
