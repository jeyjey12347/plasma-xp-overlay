#!/usr/bin/env bash
# install.sh – installiert die Theme-Teile in den Benutzerordner (kein root).
#
# Aufruf:
#   ./scripts/install.sh                         # bauen und installieren, nichts aktivieren
#   ./scripts/install.sh --apply                 # zusätzlich aktivieren (vorher automatische Sicherung)
#   ./scripts/install.sh --apply --variant olive # Farbvariante: blue (Standard), olive, silver
#   ./scripts/install.sh --no-build              # vorhandenes build/ verwenden
#
# Installiert:
#   ~/.local/share/color-schemes/Luna{Blue,Olive,Silver}.colors
#   ~/.local/share/wallpapers/XP-Meadow/
#   ~/.icons/luna-cursors/
#   ~/.local/share/icons/luna-icons/   (Symbole; alles Fehlende kommt aus Breeze)
#   ~/.local/share/plasma/desktoptheme/luna-{blue,olive,silver}/   (Plasma-Style: Taskleiste, Popups)
#   ~/.local/share/plasma/plasmoids/org.xpoverlay.panel/      (XP-Taskleiste)
#   ~/.local/share/plasma/plasmoids/org.xpoverlay.startmenu/  (XP-Startmenü mit Start-Knopf)
#     – beide wirken erst, wenn scripts/apply-layout.sh die Taskleiste damit anlegt.
#   ~/.local/share/fonts/plasma-xp-overlay/   (Tahoma-Nachbau aus Wine; mit --apply wird
#     Tahoma 8 pt die Plasma-Schrift wie in XP)
#   ~/.local/share/aurorae/themes/Luna{Blue,Olive,Silver}/   (Fensterdekoration; mit --apply aktiv, Knöpfe
#     wie XP: links Programmsymbol, rechts Minimieren, Maximieren, Schließen)
#   ~/.config/Kvantum/Luna{,Olive,Silver}/   (Qt-Bedienelemente; mit --apply aktiv, wenn das Paket kvantum
#     installiert ist – sonst nur ein Hinweis, der Qt-Stil bleibt dann unverändert)
#   ~/.local/share/themes/Luna{,Olive,Silver}/   (GTK-3- und GTK-4-Programme; mit --apply aktiv, dazu feste
#     statt eingeblendeter Bildlaufleisten; libadwaita-Programme behalten ihr eigenes Aussehen)
#   ~/.local/share/kwin/tabbox/luna-switcher{,-olive,-silver}/   (Alt-Tab wie XP)
#   ~/.local/share/sounds/luna-sounds/   (eigene Klänge; mit --apply auch beim An- und Abmelden)
#   ~/.local/share/plasma/look-and-feel/org.xpoverlay.luna{,-olive,-silver}/   (globales Design mit
#     Willkommen-Bildschirm nach dem Anmelden)
#
# Die Mauszeiger liegen bewusst in ~/.icons und nicht in ~/.local/share/icons:
# plasma-apply-cursortheme und die Systemeinstellungen (Plasma 6.8.4) suchen ohne
# gesetztes XCURSOR_PATH nur in ~/.icons und /usr/share/icons (siehe docs/DECISIONS.md).
#
# Jede angelegte Datei steht danach in
#   ~/.local/share/plasma-xp-overlay/install-manifest.txt
# und nur diese Dateien entfernt scripts/uninstall.sh wieder.
# Dateien, die nicht von diesem Projekt stammen, werden nie überschrieben.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BUILD="$ROOT/build"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
STATE="$DATA/plasma-xp-overlay"
MANIFEST="$STATE/install-manifest.txt"
CURSOR_BASE="$HOME/.icons"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
# Kvantum liest Benutzer-Themes aus $XDG_CONFIG_HOME/Kvantum/<Name>/ (Kvantum 1.1.9, Kvantum.cpp)
KVANTUM_DIR="$CONFIG/Kvantum"
# Wo das Kvantum-Modul für Qt 6 liegen kann (Arch/CachyOS: /usr/lib/qt6/plugins/styles);
# XPO_QT_PLUGIN_DIRS ersetzt die Liste (für tests/test-install.sh)
qt_plugin_dirs() {
    if [[ -n "${XPO_QT_PLUGIN_DIRS:-}" ]]; then
        printf '%s' "$XPO_QT_PLUGIN_DIRS"
        return
    fi
    local q=""
    command -v qtpaths6 >/dev/null 2>&1 && q="$(qtpaths6 --query QT_INSTALL_PLUGINS 2>/dev/null || true)"
    printf '%s' "${q:+$q:}/usr/lib/qt6/plugins:/usr/lib64/qt6/plugins"
}
kvantum_present() {
    local dirs d
    IFS=: read -ra dirs <<< "$(qt_plugin_dirs)"
    for d in "${dirs[@]}"; do
        [[ -n "$d" && -e "$d/styles/libkvantum.so" ]] && return 0
    done
    return 1
}

# plasma-changeicons ist das Hilfsprogramm der Systemeinstellungen (Paket plasma-workspace),
# bei Arch/CachyOS in /usr/lib; XPO_LIBEXEC_DIRS ersetzt die Liste (für tests/test-install.sh)
changeicons_path() {
    local dirs d
    IFS=: read -ra dirs <<< "${XPO_LIBEXEC_DIRS:-/usr/lib:/usr/libexec:/usr/lib64/libexec}"
    for d in "${dirs[@]}"; do
        [[ -n "$d" && -x "$d/plasma-changeicons" ]] && { printf '%s' "$d/plasma-changeicons"; return 0; }
    done
    return 1
}

apply=0
build=1
variant="blue"

usage() { sed -n '2,20p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }
die() { printf 'FEHLER: %s\n' "$*" >&2; exit 1; }

while [[ $# -gt 0 ]]; do
    case "$1" in
        --apply) apply=1; shift ;;
        --no-build) build=0; shift ;;
        --variant)
            [[ $# -ge 2 ]] || die "--variant braucht einen Wert (blue, olive, silver)"
            variant="$2"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) die "Unbekannte Option: $1 (siehe --help)" ;;
    esac
done

case "$variant" in
    # Farbschema/Fensterdekoration, Bedienelemente (Kvantum und GTK), Zusatz für Alt-Tab und globales Design
    blue)   scheme="LunaBlue";   widgets="Luna";       suffix="";        label="Blau" ;;
    olive)  scheme="LunaOlive";  widgets="LunaOlive";  suffix="-olive";  label="Olivgrün" ;;
    silver) scheme="LunaSilver"; widgets="LunaSilver"; suffix="-silver"; label="Silber" ;;
    *) die "Unbekannte Variante: $variant (erlaubt: blue, olive, silver)" ;;
esac

[[ "$(id -u)" -ne 0 ]] || die "Bitte nicht als root ausführen – installiert wird nur für den angemeldeten Benutzer."

# Pfad relativ zu $HOME, wie er im Manifest steht
rel() { printf '%s' "${1#"$HOME"/}"; }

# --- bauen ---------------------------------------------------------------------
# Im installierten Paket liegt das Theme fertig gebaut bei, ohne tools/
[[ -x "$ROOT/tools/build.sh" ]] || build=0
if [[ $build -eq 1 ]]; then
    "$ROOT/tools/build.sh"
fi
for part in color-schemes wallpapers/XP-Meadow icons/luna-cursors icons/luna-icons \
            plasma/plasmoids/org.xpoverlay.panel plasma/plasmoids/org.xpoverlay.startmenu fonts/plasma-xp-overlay sounds/luna-sounds \
            plasma/desktoptheme/luna-{blue,olive,silver} aurorae/themes/Luna{Blue,Olive,Silver} {kvantum,themes}/Luna{,Olive,Silver} \
            kwin/tabbox/luna-switcher{,-olive,-silver} plasma/look-and-feel/org.xpoverlay.luna{,-olive,-silver}; do
    [[ -e "$BUILD/$part" ]] || die "Build fehlt: build/$part – ohne --no-build aufrufen."
done

# --- frühere Installation dieses Projekts kennen -------------------------------
declare -A OWNED=()
if [[ -f "$MANIFEST" ]]; then
    while read -r kind path; do
        [[ "$kind" == f || "$kind" == d ]] && OWNED["$path"]=1
    done < "$MANIFEST"
fi

# Ziele, die installiert werden: Quelle -> Ziel
declare -a SOURCES=() TARGETS=()
for f in "$BUILD"/color-schemes/*.colors; do
    SOURCES+=("$f"); TARGETS+=("$DATA/color-schemes/$(basename "$f")")
done
SOURCES+=("$BUILD/wallpapers/XP-Meadow"); TARGETS+=("$DATA/wallpapers/XP-Meadow")
SOURCES+=("$BUILD/icons/luna-cursors");   TARGETS+=("$CURSOR_BASE/luna-cursors")
SOURCES+=("$BUILD/icons/luna-icons");     TARGETS+=("$DATA/icons/luna-icons")
for d in "$BUILD"/plasma/desktoptheme/*/; do
    d="${d%/}"
    SOURCES+=("$d"); TARGETS+=("$DATA/plasma/desktoptheme/$(basename "$d")")
done
for d in "$BUILD"/plasma/plasmoids/*/; do
    d="${d%/}"
    SOURCES+=("$d"); TARGETS+=("$DATA/plasma/plasmoids/$(basename "$d")")
done
SOURCES+=("$BUILD/fonts/plasma-xp-overlay"); TARGETS+=("$DATA/fonts/plasma-xp-overlay")
for name in LunaBlue LunaOlive LunaSilver; do
    SOURCES+=("$BUILD/aurorae/themes/$name"); TARGETS+=("$DATA/aurorae/themes/$name")
done
for name in Luna LunaOlive LunaSilver; do
    SOURCES+=("$BUILD/kvantum/$name"); TARGETS+=("$KVANTUM_DIR/$name")
    SOURCES+=("$BUILD/themes/$name");  TARGETS+=("$DATA/themes/$name")
done
for name in "" -olive -silver; do
    SOURCES+=("$BUILD/kwin/tabbox/luna-switcher$name"); TARGETS+=("$DATA/kwin/tabbox/luna-switcher$name")
    SOURCES+=("$BUILD/plasma/look-and-feel/org.xpoverlay.luna$name"); TARGETS+=("$DATA/plasma/look-and-feel/org.xpoverlay.luna$name")
done
SOURCES+=("$BUILD/sounds/luna-sounds");       TARGETS+=("$DATA/sounds/luna-sounds")

# Konflikte: Ziel existiert, gehört aber nicht uns
for target in "${TARGETS[@]}"; do
    if [[ -e "$target" || -L "$target" ]] && [[ -z "${OWNED[$(rel "$target")]:-}" ]]; then
        die "$target existiert bereits und stammt nicht von diesem Projekt – nichts geändert. Bitte umbenennen oder entfernen."
    fi
done

# --- alte Installation entfernen (Upgrade), dann neu kopieren --------------------
if [[ -f "$MANIFEST" ]]; then
    "$SCRIPT_DIR/uninstall.sh" --yes --quiet --keep-active
fi

mkdir -p "$STATE"
# Standardordner, nie im Manifest: uninstall.sh löscht nur in $DATA, ~/.icons und Kvantum/Luna*
mkdir -p "$CONFIG"
tmp_manifest="$(mktemp "$STATE/install-manifest.XXXXXX")"
trap 'rm -f "$tmp_manifest"' EXIT
{
    echo "# plasma-xp-overlay – installierte Dateien (f) und angelegte Ordner (d), relativ zu \$HOME"
    echo "# installiert: $(date -Iseconds), Commit: $(cat "$ROOT/VERSION" 2>/dev/null || git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo unbekannt)"
} > "$tmp_manifest"

# legt fehlende Elternordner an und vermerkt sie
make_parents() {
    local dir="$1" missing=()
    while [[ ! -d "$dir" ]]; do
        missing+=("$dir")
        dir="$(dirname "$dir")"
    done
    local i
    for (( i=${#missing[@]}-1; i>=0; i-- )); do
        mkdir "${missing[$i]}"
        echo "d $(rel "${missing[$i]}")" >> "$tmp_manifest"
    done
}

for i in "${!SOURCES[@]}"; do
    src="${SOURCES[$i]}"; target="${TARGETS[$i]}"
    make_parents "$(dirname "$target")"
    cp -a "$src" "$target"
    if [[ -d "$target" ]]; then
        while IFS= read -r -d '' d; do echo "d $(rel "$d")" >> "$tmp_manifest"; done \
            < <(find "$target" -type d -print0 | sort -z)
        while IFS= read -r -d '' f; do echo "f $(rel "$f")" >> "$tmp_manifest"; done \
            < <(find "$target" \( -type f -o -type l \) -print0 | sort -z)
    else
        echo "f $(rel "$target")" >> "$tmp_manifest"
    fi
    echo "  installiert  $(rel "$target")"
done
mv "$tmp_manifest" "$MANIFEST"
trap - EXIT

# Plasma soll neue Dateien sofort finden
command -v kbuildsycoca6 >/dev/null 2>&1 && kbuildsycoca6 >/dev/null 2>&1 || true
command -v fc-cache >/dev/null 2>&1 && fc-cache "$DATA/fonts" >/dev/null 2>&1 || true

echo "Installation fertig ($(grep -c '^f ' "$MANIFEST") Dateien). Liste: $MANIFEST"

# --- aktivieren ------------------------------------------------------------------
if [[ $apply -eq 0 ]]; then
    echo
    echo "Noch nichts aktiviert. Aktivieren mit:  $0 --apply --no-build [--variant blue|olive|silver]"
    echo "oder einzeln in den Systemeinstellungen (Farben, Zeiger, Hintergrundbild, Plasma-Stil)."
    echo "Die Taskleisten-Anordnung ändert nur:  $SCRIPT_DIR/apply-layout.sh"
    exit 0
fi

for cmd in plasma-apply-colorscheme plasma-apply-cursortheme plasma-apply-wallpaperimage plasma-apply-desktoptheme kwriteconfig6; do
    command -v "$cmd" >/dev/null 2>&1 || die "$cmd fehlt – Aktivieren nur in einer Plasma-Sitzung möglich."
done

echo
echo "Sichere die aktuelle Konfiguration vor dem Aktivieren …"
backup="$("$SCRIPT_DIR/backup-config.sh" --label vor-install --quiet | tail -n1)"
[[ -f "$backup/MANIFEST.tsv" ]] || die "Sicherung fehlgeschlagen – nichts aktiviert."
echo "  Sicherung: $(basename "$backup")"

failed=0
# Globales Design zuerst: Plasma merkt sich „Luna (XP)“ als Grundlage und legt dessen Werte in
# ~/.config/kdedefaults ab. Ohne --resetLayout bleibt die Taskleiste unberührt. Die Schritte
# danach setzen jeden Teil einzeln (GTK und Hintergrundbild kennt das globale Design nicht).
if command -v plasma-apply-lookandfeel >/dev/null 2>&1; then
    echo "Aktiviere globales Design org.xpoverlay.luna$suffix …"
    plasma-apply-lookandfeel --apply "org.xpoverlay.luna$suffix" || failed=1
else
    echo "Hinweis: plasma-apply-lookandfeel fehlt – die Teile werden nur einzeln aktiviert."
fi
echo "Aktiviere Farbschema $scheme …"
plasma-apply-colorscheme "$scheme" || failed=1
echo "Aktiviere Mauszeiger luna-cursors …"
if [[ -n "${XCURSOR_PATH:-}" && ":$XCURSOR_PATH:" != *":$CURSOR_BASE:"* && ":$XCURSOR_PATH:" != *":~/.icons:"* ]]; then
    echo "  Hinweis: XCURSOR_PATH ist gesetzt und enthält $CURSOR_BASE nicht – der Zeiger wird dann evtl. nicht gefunden."
fi
plasma-apply-cursortheme luna-cursors || failed=1
echo "Aktiviere Plasma-Style luna-$variant …"
plasma-apply-desktoptheme "luna-$variant" || failed=1
echo "Aktiviere Symbole luna-icons …"
icons_set=0
if changeicons="$(changeicons_path)" && "$changeicons" luna-icons >/dev/null 2>&1 \
   && [[ "$(kreadconfig6 --file kdeglobals --group Icons --key Theme 2>/dev/null)" == luna-icons ]]; then
    icons_set=1
fi
if [[ $icons_set -eq 0 ]]; then
    # --notify: Plasma und kde-gtk-config (GTK-Programme) übernehmen den Wert sofort
    kwriteconfig6 --notify --file kdeglobals --group Icons --key Theme "luna-icons" || failed=1
fi
if command -v dbus-send >/dev/null 2>&1; then
    # laufende Programme laden ihre Symbole neu (Gruppen 0–5 wie KIconLoader::emitChange)
    for group in 0 1 2 3 4 5; do
        dbus-send --session --type=signal /KIconLoader org.kde.KIconLoader.iconChanged "int32:$group" >/dev/null 2>&1 || true
    done
fi
echo "Setze Schrift Tahoma 8 pt (wie XP; Festbreitenschrift bleibt) …"
# Qt-6-Schriftbeschreibung wie die Systemeinstellungen sie schreiben (Familie, Punktgröße, …)
for key in font menuFont toolBarFont; do
    kwriteconfig6 --file kdeglobals --group General --key "$key" "Tahoma,8,-1,5,400,0,0,0,0,0,0,0,0,0,0,1" || failed=1
done
kwriteconfig6 --file kdeglobals --group General --key smallestReadableFont "Tahoma,7,-1,5,400,0,0,0,0,0,0,0,0,0,0,1" || failed=1
echo "Aktiviere Fensterdekoration Luna $label …"
# Schlüssel wie die Systemeinstellungen (kcm_kwindecoration) sie schreiben; KWin 6.8.4 nimmt
# SVG-Aurorae-Themes über die Bibliothek org.kde.kwin.aurorae.v2.
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "org.kde.kwin.aurorae.v2" || failed=1
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "__aurorae__svg__$scheme" || failed=1
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft "M" || failed=1
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight "IAX" || failed=1
# Rahmengröße „Klein“: erlaubt 1–4 px, sonst hebt KWin die 3-px-Ränder auf 4 px an
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize "Tiny" || failed=1
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSizeAuto "false" || failed=1
# Titelschrift: XP nimmt Trebuchet MS Fett (nicht frei). Am nächsten kommt Fira Sans Fett 10 pt
# (OFL, bei CachyOS vorinstalliert). Der Wine-Tahoma-Nachbau ist als Fettschrift zu dünn.
title_family="Fira Sans"
if command -v fc-list >/dev/null 2>&1 && [[ -z "$(fc-list "Fira Sans:style=Bold" family 2>/dev/null)" ]]; then
    echo "  Hinweis: Fira Sans Fett ist nicht installiert (Paket ttf-fira-sans) – Titel in Tahoma Fett."
    title_family="Tahoma"
fi
kwriteconfig6 --file kdeglobals --group WM --key activeFont "$title_family,10,-1,5,700,0,0,0,0,0,0,0,0,0,0,1" || failed=1
echo "Aktiviere Fensterwechsler (Alt-Tab) luna-switcher$suffix …"
kwriteconfig6 --file kwinrc --group TabBox --key LayoutName "luna-switcher$suffix" || failed=1
# XP blendet die übrigen Fenster beim Umschalten nicht aus
kwriteconfig6 --file kwinrc --group TabBox --key HighlightWindows "false" || failed=1
if command -v dbus-send >/dev/null 2>&1; then
    dbus-send --session --type=signal /KWin org.kde.KWin.reloadConfig >/dev/null 2>&1 || true
fi
echo "Aktiviere Willkommen-Bildschirm …"
kwriteconfig6 --file ksplashrc --group KSplash --key Theme "org.xpoverlay.luna$suffix" || failed=1
kwriteconfig6 --file ksplashrc --group KSplash --key Engine "KSplashQML" || failed=1
echo "Aktiviere Klänge luna-sounds …"
# „Systemklänge an/aus“ (Sounds/Enable) bleibt, wie es ist
kwriteconfig6 --notify --file kdeglobals --group Sounds --key Theme "luna-sounds" || failed=1
# Plasma spielt beim An- und Abmelden von sich aus nichts ab; XP schon
for event in startkde exitkde; do
    kwriteconfig6 --file plasma_workspace.notifyrc --group "Event/$event" --key Action "Sound" || failed=1
done
echo "Aktiviere Qt-Stil Kvantum mit Theme $widgets …"
if kvantum_present; then
    # Nur der Schlüssel theme wird gesetzt; andere Einträge in kvantum.kvconfig bleiben.
    # Die Datei ist in scripts/backup-files.txt und wurde eben gesichert.
    kwriteconfig6 --file "$KVANTUM_DIR/kvantum.kvconfig" --group General --key theme "$widgets" || failed=1
    kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle "kvantum" || failed=1
    echo "  Laufende Programme zeigen den neuen Stil erst nach ihrem Neustart."
else
    echo "  Hinweis: Kvantum ist nicht installiert – Qt-Stil bleibt unverändert."
    echo "  Installieren (root, bitte selbst ausführen):  sudo pacman -S kvantum"
    echo "  danach erneut:  $0 --apply --no-build --variant $variant"
fi
echo "Aktiviere GTK-Theme $widgets …"
# Wie die Systemeinstellungen: Plasmas Dienst kde-gtk-config schreibt gsettings, xsettings,
# settings.ini (GTK 3/4) und ~/.gtkrc-2.0. ~/.config/gtk-*/gtk.css und colors.css gehören
# Plasma und bleiben unberührt.
have_gsettings=0
# nur wenn das Schema da ist (Paket gsettings-desktop-schemas, kommt mit GTK)
gsettings get org.gnome.desktop.interface overlay-scrolling >/dev/null 2>&1 && have_gsettings=1
if ! { command -v dbus-send >/dev/null 2>&1 && dbus-send --session --print-reply --dest=org.kde.GtkConfig \
        /GtkConfig org.kde.GtkConfig.setGtkTheme "string:$widgets" >/dev/null 2>&1; }; then
    echo "  Hinweis: Dienst kde-gtk-config nicht erreichbar – schreibe die Einstellungen direkt."
    for v in 3.0 4.0; do
        kwriteconfig6 --file "$CONFIG/gtk-$v/settings.ini" --group Settings --key gtk-theme-name "$widgets" || failed=1
        kwriteconfig6 --file "$CONFIG/gtk-$v/settings.ini" --group Settings --key gtk-icon-theme-name "luna-icons" || failed=1
    done
    [[ $have_gsettings -eq 0 ]] || gsettings set org.gnome.desktop.interface gtk-theme "$widgets" || failed=1
    [[ $have_gsettings -eq 0 ]] || gsettings set org.gnome.desktop.interface icon-theme "luna-icons" || failed=1
fi
# XP hat feste Bildlaufleisten; GTK blendet sie sonst nur beim Darüberfahren ein
for v in 3.0 4.0; do
    kwriteconfig6 --file "$CONFIG/gtk-$v/settings.ini" --group Settings --key gtk-overlay-scrolling "false" || failed=1
done
[[ $have_gsettings -eq 0 ]] || gsettings set org.gnome.desktop.interface overlay-scrolling false || failed=1
echo "Setze Hintergrundbild …"
plasma-apply-wallpaperimage "$DATA/wallpapers/XP-Meadow" || failed=1

echo
if [[ $failed -ne 0 ]]; then
    echo "Mindestens ein Schritt ist fehlgeschlagen. Zurück zum vorherigen Zustand:"
    echo "  $SCRIPT_DIR/restore-config.sh $(basename "$backup")"
    exit 1
fi
echo "Aktiviert. Der Mauszeiger wechselt in manchen Programmen erst nach dem Neustart des Programms bzw. nach Neuanmeldung."
echo "Zurück zum vorherigen Zustand:  $SCRIPT_DIR/restore-config.sh $(basename "$backup")"
echo "Die Taskleisten-Anordnung (Reihenfolge, Höhe) ändert separat:  $SCRIPT_DIR/apply-layout.sh"
[[ ! -f "$STATE/firefox-manifest.json" ]] || echo "Firefox passend einfärben (Firefox vorher schließen):  $SCRIPT_DIR/firefox-theme.py --apply --variant $variant"
