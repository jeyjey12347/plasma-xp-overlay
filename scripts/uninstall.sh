#!/usr/bin/env bash
# uninstall.sh – entfernt genau die Dateien, die install.sh angelegt hat.
#
# Grundlage ist ~/.local/share/plasma-xp-overlay/install-manifest.txt. Was dort nicht
# steht, wird nicht angefasst. Sicherungen (backup-*) bleiben immer erhalten.
#
# Aufruf:
#   ./scripts/uninstall.sh              # mit Rückfrage
#   ./scripts/uninstall.sh --dry-run    # nur anzeigen
#   ./scripts/uninstall.sh --restore    # danach die Sicherung von vor der Aktivierung zurückspielen
#   ./scripts/uninstall.sh --yes        # ohne Rückfrage

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
KVANTUM_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/Kvantum"
STATE="$DATA/plasma-xp-overlay"
MANIFEST="$STATE/install-manifest.txt"

dry_run=0
assume_yes=0
restore=0
quiet=0
keep_active=0   # intern: install.sh ruft uns beim Upgrade auf

usage() { sed -n '2,12p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }
die() { printf 'FEHLER: %s\n' "$*" >&2; exit 1; }
say() { [[ $quiet -eq 1 ]] || printf '%s\n' "$*"; }

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dry-run) dry_run=1; shift ;;
        --yes|-y) assume_yes=1; shift ;;
        --restore) restore=1; shift ;;
        --quiet) quiet=1; shift ;;
        --keep-active) keep_active=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "Unbekannte Option: $1 (siehe --help)" ;;
    esac
done

[[ "$(id -u)" -ne 0 ]] || die "Bitte nicht als root ausführen."

if [[ ! -f "$MANIFEST" ]]; then
    say "Nichts installiert (keine Liste unter $MANIFEST)."
    exit 0
fi

declare -a FILES=() DIRS=()
while read -r kind path; do
    [[ "$kind" == \#* || -z "$kind" ]] && continue
    [[ -n "$path" && "$path" != /* && "/$path/" != */../* ]] || die "Ungültiger Eintrag im Manifest: $kind $path"
    # nur innerhalb des Datenordners, des eigenen Zeiger-Ordners und des eigenen Kvantum-Themes löschen
    case "$HOME/$path" in
        "$DATA"/*|"$HOME/.icons/luna-cursors"|"$HOME/.icons/luna-cursors"/*) ;;
        "$KVANTUM_DIR/Luna"|"$KVANTUM_DIR/Luna"/*) ;;
        "$KVANTUM_DIR/LunaOlive"|"$KVANTUM_DIR/LunaOlive"/*|"$KVANTUM_DIR/LunaSilver"|"$KVANTUM_DIR/LunaSilver"/*) ;;
        "$HOME/.icons"|"$KVANTUM_DIR") [[ "$kind" == d ]] || die "Ungültiger Eintrag im Manifest: $kind $path" ;;
        *) die "Eintrag liegt außerhalb der erlaubten Ordner: $path" ;;
    esac
    case "$kind" in
        f) FILES+=("$path") ;;
        d) DIRS+=("$path") ;;
        *) die "Ungültiger Eintrag im Manifest: $kind $path" ;;
    esac
done < "$MANIFEST"

# Warnen, wenn Teile gerade aktiv sind
if [[ $keep_active -eq 0 && $quiet -eq 0 ]] && command -v kreadconfig6 >/dev/null 2>&1; then
    active=()
    [[ "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme 2>/dev/null)" == Luna* ]] && active+=("Farbschema")
    [[ "$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme 2>/dev/null)" == luna-cursors ]] && active+=("Mauszeiger")
    [[ "$(kreadconfig6 --file kdeglobals --group Icons --key Theme 2>/dev/null)" == luna-icons ]] && active+=("Symbole")
    [[ "$(kreadconfig6 --file plasmarc --group Theme --key name 2>/dev/null)" == luna-* ]] && active+=("Plasma-Stil")
    [[ "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme 2>/dev/null)" == __aurorae__svg__Luna* ]] && active+=("Fensterdekoration")
    [[ "$(kreadconfig6 --file kwinrc --group TabBox --key LayoutName 2>/dev/null)" =~ ^luna-switcher(-olive|-silver)?$ ]] && active+=("Fensterwechsler")
    [[ "$(kreadconfig6 --file ksplashrc --group KSplash --key Theme 2>/dev/null)" =~ ^org\.xpoverlay\.luna(-olive|-silver)?$ ]] && active+=("Willkommen-Bildschirm")
    [[ "$(kreadconfig6 --file kdeglobals --group Sounds --key Theme 2>/dev/null)" == luna-sounds ]] && active+=("Klänge")
    if [[ "$(kreadconfig6 --file kdeglobals --group KDE --key widgetStyle 2>/dev/null)" == kvantum* ]] \
       && [[ "$(kreadconfig6 --file "${XDG_CONFIG_HOME:-$HOME/.config}/Kvantum/kvantum.kvconfig" --group General --key theme 2>/dev/null)" =~ ^Luna(Olive|Silver)?$ ]]; then
        active+=("Qt-Stil")
    fi
    if command -v gsettings >/dev/null 2>&1 \
       && [[ "$(gsettings get org.gnome.desktop.interface gtk-theme 2>/dev/null)" =~ ^\'Luna(Olive|Silver)?\'$ ]]; then
        active+=("GTK-Theme")
    fi
    if [[ ${#active[@]} -gt 0 && $restore -eq 0 ]]; then
        echo "Hinweis: Aktiv sind noch: ${active[*]}. Ohne --restore bleibt die Einstellung stehen,"
        echo "Plasma fällt dann auf Standardwerte zurück. Empfohlen: $0 --restore"
        echo
    fi
fi
# Taskleiste mit eigenen Widgets: ohne sie zeigt Plasma dort nur Fehlermeldungen
if [[ $quiet -eq 0 ]] && grep -qs '^plugin=org\.xpoverlay\.' "$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc"; then
    echo "Hinweis: Die Taskleiste benutzt noch XP-Taskleiste/XP-Startmenü. Nach dem Entfernen zeigt"
    echo "Plasma dort Fehlermeldungen. Vorher zurücksetzen, z. B. mit der Sicherung vor-layout:"
    echo "  $SCRIPT_DIR/restore-config.sh --list"
    echo
fi

if [[ $quiet -eq 0 && -f /usr/share/sddm/themes/luna-sddm/.plasma-xp-overlay ]]; then
    echo "Hinweis: Der Anmeldebildschirm bleibt eingerichtet. Entfernen:  sudo $SCRIPT_DIR/sddm-theme.sh --remove"
    echo
fi
if [[ $quiet -eq 0 && -f "$STATE/firefox-manifest.json" ]]; then
    echo "Hinweis: Der Firefox-Stil bleibt eingerichtet. Zurücknehmen:  $SCRIPT_DIR/firefox-theme.py --remove"
    echo
fi

say "Zu entfernen: ${#FILES[@]} Dateien, ${#DIRS[@]} Ordner (nur wenn leer)."
if [[ $dry_run -eq 1 ]]; then
    # kein „| head“: bricht head bei vielen Dateien früh ab, beendet pipefail das ganze Skript
    printf '  %s\n' "${FILES[@]:0:20}"
    [[ ${#FILES[@]} -le 20 ]] || echo "  … und $(( ${#FILES[@]} - 20 )) weitere"
    echo "Probelauf (--dry-run): nichts geändert."
    exit 0
fi

if [[ $assume_yes -ne 1 ]]; then
    [[ -t 0 ]] || die "Keine Rückfrage möglich (kein Terminal). Mit --yes bestätigen."
    read -r -p "Entfernen? [j/N] " answer
    [[ "$answer" =~ ^[jJyY]$ ]] || { echo "Abgebrochen."; exit 1; }
fi

for path in "${FILES[@]}"; do
    target="$HOME/$path"
    if [[ -L "$target" || -f "$target" ]]; then
        rm -f -- "$target"
    fi
done
# tiefste Ordner zuerst; nur leere Ordner entfernen
while IFS= read -r path; do
    [[ -d "$HOME/$path" ]] && rmdir --ignore-fail-on-non-empty -- "$HOME/$path"
done < <(printf '%s\n' "${DIRS[@]}" | awk '{ print gsub("/", "/") "\t" $0 }' | sort -rn | cut -f2-)
rm -f -- "$MANIFEST"
say "Entfernt. Sicherungen in $STATE bleiben erhalten."

if [[ $restore -eq 1 ]]; then
    # neueste Sicherung, in der noch kein Luna-Farbschema aktiv war: nach mehrmaligem
    # „install.sh --apply“ enthalten die jüngeren Sicherungen schon unser eigenes Theme
    latest=""
    while IFS= read -r d; do
        if ! grep -qs '^ColorScheme=Luna' "$d/files/.config/kdeglobals"; then latest="$d"; break; fi
    done < <(find "$STATE" -mindepth 1 -maxdepth 1 -type d -name 'backup-*-vor-install*' 2>/dev/null | sort -r)
    if [[ -z "$latest" ]]; then
        echo "Keine Sicherung von vor der Aktivierung gefunden – nichts zurückgespielt."
        exit 0
    fi
    restore_args=()
    [[ $assume_yes -eq 1 ]] && restore_args+=(--yes)
    "$SCRIPT_DIR/restore-config.sh" "${restore_args[@]}" "$(basename "$latest")"
fi
