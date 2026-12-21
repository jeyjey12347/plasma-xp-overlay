#!/usr/bin/env bash
# check-env.sh – prüft die Annahmen aus Abschnitt 2 des Strukturplans und schreibt
# das Ergebnis nach docs/ENVIRONMENT.md.
#
# Das Skript ändert nichts am System: es liest nur Versionen, Pfade und
# Einstellungen aus. Kein sudo nötig. Benutzername und Rechnername werden
# nicht in die Datei geschrieben.
#
# Aufruf (in der grafischen Plasma-Sitzung, z. B. in Konsole):
#   ./scripts/check-env.sh            # schreibt docs/ENVIRONMENT.md
#   ./scripts/check-env.sh --stdout   # nur anzeigen

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$SCRIPT_DIR/../docs/ENVIRONMENT.md"
to_stdout=0
[[ "${1:-}" == "--stdout" ]] && to_stdout=1
[[ "${1:-}" == "-h" || "${1:-}" == "--help" ]] && { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0; }

have() { command -v "$1" >/dev/null 2>&1; }
# Ausgabe eines Befehls, oder "–" wenn er fehlt/fehlschlägt; Benutzer-/Rechnername maskiert
run() {
    local out
    out="$("$@" 2>/dev/null)" || true
    [[ -n "$out" ]] || { echo "–"; return; }
    printf '%s\n' "$out" | sed -e "s#$HOME#~#g" -e "s#\b$(id -un)\b#<benutzer>#g" -e "s#\b$(uname -n)\b#<rechner>#g"
}
first() { run "$@" | head -n1; }
pkg() {
    have pacman || { echo "–"; return; }
    local v; v="$(pacman -Q "$1" 2>/dev/null | awk '{print $2}')"
    echo "${v:-nicht installiert}"
}
readcfg() { have kreadconfig6 && kreadconfig6 --file "$1" --group "$2" --key "$3" 2>/dev/null; }
cell() { local v="${1:-}"; [[ -n "$v" ]] || v="–"; printf '%s' "$v" | tr '\n' ' ' | sed 's/|/\\|/g; s/ *$//'; }

report() {
    local os_name os_id os_like
    os_name="$(. /etc/os-release 2>/dev/null; echo "${PRETTY_NAME:-}")"
    os_id="$(. /etc/os-release 2>/dev/null; echo "${ID:-}")"
    os_like="$(. /etc/os-release 2>/dev/null; echo "${ID_LIKE:-}")"

    local dm_unit dm_name
    if [[ -L /etc/systemd/system/display-manager.service ]]; then
        dm_unit="$(readlink -f /etc/systemd/system/display-manager.service)"
        dm_name="$(basename "$dm_unit" .service)"
    else
        dm_name=""
    fi

    echo "# Umgebung"
    echo
    echo "Erzeugt von \`scripts/check-env.sh\` am $(date -Iseconds)."
    echo "Nicht von Hand bearbeiten – Skript erneut ausführen (z. B. nach jedem Plasma-Update)."
    echo
    echo "## Annahmen aus dem Strukturplan (Abschnitt 2)"
    echo
    echo "| Annahme | Gefunden |"
    echo "|---|---|"
    echo "| CachyOS, Arch-Basis, pacman | $(cell "$os_name (ID=$os_id, ID_LIKE=$os_like); pacman: $(have pacman && echo ja || echo nein)") |"
    echo "| Plasma 6.x | $(cell "$(first plasmashell --version)") |"
    echo "| Qt 6 | $(cell "qt6-base: $(pkg qt6-base)") |"
    echo "| KDE Frameworks 6 | $(cell "kconfig: $(pkg kconfig); libplasma: $(pkg libplasma)") |"
    echo "| Sitzung | $(cell "XDG_SESSION_TYPE=${XDG_SESSION_TYPE:-?}, XDG_CURRENT_DESKTOP=${XDG_CURRENT_DESKTOP:-?}, KDE_SESSION_VERSION=${KDE_SESSION_VERSION:-?}") |"
    echo "| Login-Manager | $(cell "${dm_name:-nicht ermittelbar}") |"
    echo
    echo "## Pakete (pacman -Q)"
    echo
    echo "| Paket | Version |"
    echo "|---|---|"
    local p
    for p in plasma-desktop plasma-workspace kwin kdecoration aurorae breeze \
             plasma-login-manager sddm kvantum kvantum-qt5 qt5-base \
             xorg-xcursorgen librsvg inkscape ffmpeg vorbis-tools \
             kde-gtk-config xsettingsd flatpak spectacle \
             firefox firefox-esr cachy-browser librewolf; do
        echo "| $p | $(cell "$(pkg "$p")") |"
    done
    echo
    echo "## Grafik (wichtig für Blur/Transparenz)"
    echo
    echo '```'
    if have lspci; then
        lspci -k 2>/dev/null | grep -A3 -E 'VGA|3D|Display' || echo "keine Grafikkarte gefunden"
    else
        echo "lspci nicht vorhanden (Paket pciutils)"
    fi
    echo '```'
    echo
    echo "## Bildschirme und Skalierung"
    echo
    echo '```'
    if have kscreen-doctor; then
        kscreen-doctor -o 2>/dev/null | sed 's/\x1b\[[0-9;]*m//g' || echo "kscreen-doctor ohne Ausgabe"
    else
        echo "kscreen-doctor nicht vorhanden"
    fi
    echo '```'
    echo
    echo "## Aktuelle Theme-Einstellungen (Ausgangszustand)"
    echo
    echo "| Einstellung | Wert |"
    echo "|---|---|"
    echo "| Globales Design (kdeglobals KDE/LookAndFeelPackage) | $(cell "$(readcfg kdeglobals KDE LookAndFeelPackage)") |"
    echo "| Farbschema (kdeglobals General/ColorScheme) | $(cell "$(readcfg kdeglobals General ColorScheme)") |"
    echo "| Anwendungsstil (kdeglobals KDE/widgetStyle) | $(cell "$(readcfg kdeglobals KDE widgetStyle)") |"
    echo "| Symbole (kdeglobals Icons/Theme) | $(cell "$(readcfg kdeglobals Icons Theme)") |"
    echo "| Schrift (kdeglobals General/font) | $(cell "$(readcfg kdeglobals General font)") |"
    echo "| Plasma-Stil (plasmarc Theme/name) | $(cell "$(readcfg plasmarc Theme name)") |"
    echo "| Zeiger (kcminputrc Mouse/cursorTheme) | $(cell "$(readcfg kcminputrc Mouse cursorTheme)") |"
    echo "| Fensterdeko-Bibliothek (kwinrc org.kde.kdecoration2/library) | $(cell "$(readcfg kwinrc org.kde.kdecoration2 library)") |"
    echo "| Fensterdeko-Theme (kwinrc org.kde.kdecoration2/theme) | $(cell "$(readcfg kwinrc org.kde.kdecoration2 theme)") |"
    echo "| Sound-Theme (kdeglobals Sounds/Theme) | $(cell "$(readcfg kdeglobals Sounds Theme)") |"
    echo "| Kvantum-Theme (~/.config/Kvantum/kvantum.kvconfig) | $(cell "$(grep -m1 '^theme=' "$HOME/.config/Kvantum/kvantum.kvconfig" 2>/dev/null)") |"
    echo "| ~/.face vorhanden | $([[ -e "$HOME/.face" || -e "$HOME/.face.icon" ]] && echo ja || echo nein) |"
    echo
    echo "## Werkzeuge"
    echo
    echo "| Befehl | vorhanden |"
    echo "|---|---|"
    local t
    for t in kpackagetool6 plasmoidviewer plasmawindowed kcmshell6 kbuildsycoca6 \
             kreadconfig6 kwriteconfig6 qdbus6 \
             plasma-apply-colorscheme plasma-apply-desktoptheme plasma-apply-cursortheme \
             plasma-apply-lookandfeel plasma-apply-wallpaperimage \
             kvantummanager xcursorgen rsvg-convert inkscape ffmpeg oggenc \
             gtk-update-icon-cache spectacle python3 git makepkg fc-list; do
        echo "| $t | $(have "$t" && echo ja || echo "**fehlt**") |"
    done
    echo
    echo "## Pfade, die spätere Phasen brauchen"
    echo
    echo "| Was | Ergebnis |"
    echo "|---|---|"
    local kicker_pkg kicker_qml deco_plugins aurorae_dir
    # Plasma 6 liefert viele Plasmoids als kompiliertes Plugin (QML eingebettet) statt als Ordner
    kicker_pkg="$(ls -d /usr/share/plasma/plasmoids/org.kde.plasma.kicker \
                       /usr/lib/qt6/plugins/plasma/applets/org.kde.plasma.kicker.so 2>/dev/null | tr '\n' ' ')"
    kicker_qml="$(ls -d /usr/lib/qt6/qml/org/kde/plasma/private/kicker 2>/dev/null)"
    deco_plugins="$(ls /usr/lib/qt6/plugins/org.kde.kdecoration3/ 2>/dev/null | tr '\n' ' ')"
    if [[ -z "$deco_plugins" ]]; then
        deco_plugins="$(ls /usr/lib/qt6/plugins/org.kde.kdecoration2/ 2>/dev/null | tr '\n' ' ')"
        [[ -n "$deco_plugins" ]] && deco_plugins="$deco_plugins (Ordner org.kde.kdecoration2)" || deco_plugins="nicht gefunden"
    fi
    aurorae_dir="$(ls -d /usr/share/aurorae/themes 2>/dev/null)"
    echo "| Kicker-Plasmoid (Basis fürs Startmenü) | $(cell "${kicker_pkg:-nicht gefunden}") |"
    echo "| Kicker-QML-Modell org.kde.plasma.private.kicker | $(cell "${kicker_qml:-nicht gefunden}") |"
    echo "| Fensterdeko-Plugins | $(cell "$deco_plugins") |"
    echo "| Aurorae-Systemthemes | $(cell "${aurorae_dir:-nicht gefunden}") |"
    if have kpackagetool6; then
        # --global: systemweite Pakete; ohne die Option nur ~/.local/share
        echo "| Fensterwechsler (KWin/WindowSwitcher, global) | $(cell "$(kpackagetool6 --global --list --type KWin/WindowSwitcher 2>/dev/null | tail -n +2)") |"
        echo "| Globale Designs (Plasma/LookAndFeel, global) | $(cell "$(kpackagetool6 --global --list --type Plasma/LookAndFeel 2>/dev/null | tail -n +2)") |"
    fi
    local tabbox_dirs
    tabbox_dirs="$(ls -d /usr/share/kwin/tabbox /usr/share/kwin-wayland/tabbox 2>/dev/null | tr '\n' ' ')"
    echo "| Fensterwechsler-Ordner | $(cell "${tabbox_dirs:-nicht gefunden}") |"
    if have ffmpeg; then
        echo "| ffmpeg-Encoder für .oga (Sounds) | $(cell "$(ffmpeg -hide_banner -encoders 2>/dev/null | awk '/libvorbis|libopus/ {print $2}')") |"
    fi
    echo
    echo "## Firefox-Profile (für userChrome.css in Phase 4)"
    echo
    echo "| Ordner | Profile | Standardprofil (profiles.ini) |"
    echo "|---|---|---|"
    local ff_dir ini count def
    for ff_dir in "$HOME/.mozilla/firefox" "$HOME/.config/mozilla/firefox" "$HOME/.cachy" "$HOME/.librewolf"; do
        ini="$ff_dir/profiles.ini"
        [[ -f "$ini" ]] || continue
        count="$(grep -c '^\[Profile' "$ini")"
        def="$(awk -F= '/^\[Install/{i=1} i&&/^Default=/{print $2; exit}' "$ini")"
        [[ -n "$def" ]] || def="$(awk -F= '/^Path=/{p=$2} /^Default=1/{print p; exit}' "$ini")"
        echo "| ${ff_dir/#$HOME/\~} | $count | $(cell "$def") |"
    done
    echo
    echo "## Schriften (Kandidaten für Tahoma-/Trebuchet-Ersatz)"
    echo
    echo '```'
    if have fc-list; then
        fc-list : family 2>/dev/null | cut -d, -f1 | sort -u \
            | grep -iE '^(tahoma|trebuchet.*|noto sans|dejavu sans( condensed)?|liberation sans( narrow)?|.*wine.*|fira sans( condensed)?|open sans|ubuntu|verdana)$' \
            || echo "keine Treffer"
    else
        echo "fc-list nicht vorhanden"
    fi
    echo '```'
}

if [[ $to_stdout -eq 1 ]]; then
    report
else
    report > "$OUT"
    echo "Geschrieben: $(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")"
    echo "Bitte kurz durchsehen, ob nichts Persönliches darin steht, bevor du es committest."
fi
