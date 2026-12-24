#!/usr/bin/env bash
# restore-config.sh – spielt eine mit backup-config.sh erstellte Sicherung zurück.
#
# Not-Aus, falls die Oberfläche kaputt aussieht:
#   1. Strg+Alt+F3 drücken, anmelden
#   2. cd <projektordner> && ./scripts/restore-config.sh
#   3. Strg+Alt+F1 (oder F2) zurück zur grafischen Sitzung; im Zweifel neu anmelden
#
# Ablauf:
#   - wählt die neueste Sicherung, die nicht selbst eine "pre-restore"-Sicherung ist
#     (oder die angegebene)
#   - sichert zuerst den aktuellen Zustand (Label "pre-restore"), damit auch das
#     Zurückspielen rückgängig gemacht werden kann
#   - hält plasmashell an, damit es die Dateien nicht mit seinem Speicherstand
#     überschreibt, spielt die Dateien zurück und startet plasmashell wieder
#   - Dateien, die es zum Zeitpunkt der Sicherung nicht gab, werden entfernt –
#     aber erst, nachdem sie in der pre-restore-Sicherung liegen
#
# Aufruf:
#   ./scripts/restore-config.sh                  # neueste Sicherung, mit Rückfrage
#   ./scripts/restore-config.sh --list           # Sicherungen anzeigen
#   ./scripts/restore-config.sh backup-2026...   # bestimmte Sicherung (Name oder Pfad)
#   ./scripts/restore-config.sh --dry-run        # nur anzeigen, nichts ändern
#   ./scripts/restore-config.sh --yes            # ohne Rückfrage
#   ./scripts/restore-config.sh --no-restart     # plasmashell nicht anhalten/neu starten

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKUP_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/plasma-xp-overlay"

dry_run=0
assume_yes=0
restart=1
target=""

usage() {
    sed -n '2,26p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}
die() { printf 'FEHLER: %s\n' "$*" >&2; exit 1; }

list_backups() {
    # neueste zuerst
    find "$BACKUP_ROOT" -mindepth 1 -maxdepth 1 -type d -name 'backup-*' 2>/dev/null \
        | sort -r
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --list)
            found=0
            while IFS= read -r d; do
                found=1
                printf '%s\t%s\n' "$(basename "$d")" "$(grep -m1 '^vorhanden:' "$d/INFO.txt" 2>/dev/null || echo '?')"
            done < <(list_backups)
            [[ $found -eq 1 ]] || echo "Keine Sicherungen in $BACKUP_ROOT"
            exit 0 ;;
        --dry-run) dry_run=1; shift ;;
        --yes|-y) assume_yes=1; shift ;;
        --no-restart) restart=0; shift ;;
        -h|--help) usage; exit 0 ;;
        -*) die "Unbekannte Option: $1 (siehe --help)" ;;
        *)
            [[ -z "$target" ]] || die "Bitte nur eine Sicherung angeben"
            target="$1"; shift ;;
    esac
done

[[ "$(id -u)" -ne 0 ]] || die "Bitte nicht als root ausführen."

# --- Sicherung auswählen -----------------------------------------------------
if [[ -z "$target" ]]; then
    while IFS= read -r d; do
        case "$(basename "$d")" in
            *-pre-restore|*-pre-restore-[0-9]*) continue ;;
        esac
        target="$d"; break
    done < <(list_backups)
    [[ -n "$target" ]] || die "Keine Sicherung gefunden in $BACKUP_ROOT"
elif [[ "$target" != */* ]]; then
    target="$BACKUP_ROOT/$target"
fi
target="${target%/}"
manifest="$target/MANIFEST.tsv"
[[ -f "$manifest" ]] || die "Keine gültige Sicherung (MANIFEST.tsv fehlt): $target"

# Manifest einlesen und Pfade prüfen (keine absoluten Pfade, kein "..")
declare -a M_STATUS=() M_TYPE=() M_PATH=() M_SUM=()
while IFS=$'\t' read -r status type rel sum; do
    [[ "$status" == \#* || -z "$status" ]] && continue
    [[ "$status" == present || "$status" == absent ]] || die "Manifest beschädigt: Status '$status'"
    [[ "$type" == file || "$type" == dir ]] || die "Manifest beschädigt: Typ '$type'"
    [[ "$rel" != /* && "/$rel/" != */../* && -n "$rel" ]] || die "Manifest enthält unzulässigen Pfad: $rel"
    if [[ "$status" == present && ! -e "$target/files/$rel" ]]; then
        die "Sicherung unvollständig, Datei fehlt: $rel"
    fi
    M_STATUS+=("$status"); M_TYPE+=("$type"); M_PATH+=("$rel"); M_SUM+=("$sum")
done < "$manifest"

# Sicherungen von vor Phase 7 kennen plasma_workspace.notifyrc (An- und Abmeldeklang) nicht.
# Gab es die Datei laut der ältesten Sicherung, die sie kennt, noch nicht, stammt sie von
# install.sh und verschwindet wieder; andernfalls bleibt sie, mit einem Hinweis.
late_file=".config/plasma_workspace.notifyrc"
if [[ -f "$HOME/$late_file" ]] && ! grep -q $'\t'"$late_file"$'\t' "$manifest"; then
    first="$(list_backups | sort | while IFS= read -r d; do
        s="$(awk -F'\t' -v f="$late_file" '$3==f {print $1}' "$d/MANIFEST.tsv" 2>/dev/null)"
        [[ -z "$s" ]] || { printf '%s' "$s"; break; }
    done || true)"
    if [[ "$first" == absent ]]; then
        M_STATUS+=(absent); M_TYPE+=(file); M_PATH+=("$late_file"); M_SUM+=(-)
    else
        echo "Hinweis: $late_file (An- und Abmeldeklang) kennt diese Sicherung nicht; die Datei bleibt, wie sie ist."
    fi
fi

# gsettings-Werte (GTK). Sicherungen von vor Phase 4a (GTK) haben die Liste nicht: ist dann
# gerade unser Theme aktiv, gilt der Name aus der gesicherten settings.ini, sonst Breeze.
G_SCHEMA="org.gnome.desktop.interface"
declare -a G_KEY=() G_VALUE=()
add_gsetting() {
    local cur
    cur="$(gsettings get "$G_SCHEMA" "$1" 2>/dev/null)" || return 0
    [[ "$cur" == "$2" ]] || { G_KEY+=("$1"); G_VALUE+=("$2"); }
}
if command -v gsettings >/dev/null 2>&1; then
    if [[ -f "$target/GSETTINGS.tsv" ]]; then
        while IFS=$'\t' read -r key value; do
            [[ "$key" == gtk-theme || "$key" == icon-theme || "$key" == overlay-scrolling ]] || die "Unzulässiger gsettings-Schlüssel in der Sicherung: $key"
            add_gsetting "$key" "$value"
        done < "$target/GSETTINGS.tsv"
    elif [[ "$(gsettings get "$G_SCHEMA" gtk-theme 2>/dev/null)" =~ ^\'Luna(Olive|Silver)?\'$ ]]; then
        old_theme="$(sed -n 's/^gtk-theme-name=//p' "$target/files/.config/gtk-3.0/settings.ini" 2>/dev/null | head -n1 | tr -cd 'A-Za-z0-9 ._-')" || true
        add_gsetting gtk-theme "'${old_theme:-Breeze}'"
        add_gsetting overlay-scrolling true
    fi
    # Sicherungen von vor Phase 6 kennen das GTK-Symbolthema nicht: dann gilt das von Plasma
    if ! grep -qs $'^icon-theme\t' "$target/GSETTINGS.tsv" \
       && [[ "$(gsettings get "$G_SCHEMA" icon-theme 2>/dev/null)" == "'luna-icons'" ]]; then
        old_icons="$(sed -n '/^\[Icons\]/,/^\[/s/^Theme=//p' "$target/files/.config/kdeglobals" 2>/dev/null | head -n1 | tr -cd 'A-Za-z0-9 ._-')" || true
        add_gsetting icon-theme "'${old_icons:-breeze}'"
    fi
fi

# --- Plan anzeigen -----------------------------------------------------------
echo "Sicherung: $(basename "$target")"
[[ -f "$target/INFO.txt" ]] && sed 's/^/  /' "$target/INFO.txt"
echo
echo "Geplante Änderungen in $HOME:"
changes=0
for i in "${!M_PATH[@]}"; do
    rel="${M_PATH[$i]}"; cur="$HOME/$rel"
    if [[ "${M_STATUS[$i]}" == present ]]; then
        if [[ "${M_TYPE[$i]}" == file && -f "$cur" ]] \
           && [[ "$(sha256sum "$cur" | cut -d' ' -f1)" == "${M_SUM[$i]}" ]]; then
            continue
        fi
        if [[ "${M_TYPE[$i]}" == dir && -d "$cur" ]] && diff -rq "$target/files/$rel" "$cur" >/dev/null 2>&1; then
            continue
        fi
        echo "  zurückspielen  $rel"; changes=$((changes + 1))
    elif [[ -e "$cur" || -L "$cur" ]]; then
        echo "  entfernen      $rel   (gab es bei der Sicherung noch nicht)"; changes=$((changes + 1))
    fi
done
for i in "${!G_KEY[@]}"; do
    echo "  zurücksetzen   gsettings ${G_KEY[$i]} = ${G_VALUE[$i]}"; changes=$((changes + 1))
done
if [[ $changes -eq 0 ]]; then
    echo "  keine – der aktuelle Stand entspricht bereits der Sicherung."
    exit 0
fi
echo

if [[ $dry_run -eq 1 ]]; then
    echo "Probelauf (--dry-run): nichts geändert."
    exit 0
fi

if [[ $assume_yes -ne 1 ]]; then
    [[ -t 0 ]] || die "Keine Rückfrage möglich (kein Terminal). Mit --yes bestätigen."
    read -r -p "Fortfahren? [j/N] " answer
    [[ "$answer" =~ ^[jJyY]$ ]] || { echo "Abgebrochen."; exit 1; }
fi

# --- plasmashell anhalten ----------------------------------------------------
stopped_plasma=0
if [[ $restart -eq 1 ]] && command -v systemctl >/dev/null 2>&1 \
   && systemctl --user is-active --quiet plasma-plasmashell.service 2>/dev/null; then
    echo "Halte plasmashell an …"
    systemctl --user stop plasma-plasmashell.service
    stopped_plasma=1
fi
restart_plasma() {
    if [[ $stopped_plasma -eq 1 ]]; then
        echo "Starte plasmashell …"
        systemctl --user start plasma-plasmashell.service || \
            echo "WARNUNG: plasmashell ließ sich nicht starten – bitte neu anmelden." >&2
        stopped_plasma=0
    fi
}
trap restart_plasma EXIT

# --- aktuellen Zustand sichern -----------------------------------------------
pre="$("$SCRIPT_DIR/backup-config.sh" --label pre-restore --quiet | tail -n1)"
[[ -f "$pre/MANIFEST.tsv" ]] || die "Sicherung des aktuellen Zustands fehlgeschlagen – nichts geändert."
echo "Aktueller Zustand gesichert: $(basename "$pre")"

# --- zurückspielen -----------------------------------------------------------
errors=0
for i in "${!M_PATH[@]}"; do
    rel="${M_PATH[$i]}"; cur="$HOME/$rel"; src="$target/files/$rel"
    if [[ "${M_STATUS[$i]}" == present ]]; then
        mkdir -p "$(dirname "$cur")"
        if [[ "${M_TYPE[$i]}" == file ]]; then
            # cp folgt einem Symlink am Ziel und schreibt in dessen Zieldatei –
            # so bleiben Dotfile-Symlinks erhalten
            cp --preserve=mode,timestamps "$src" "$cur"
            if [[ "$(sha256sum "$cur" | cut -d' ' -f1)" != "${M_SUM[$i]}" ]]; then
                echo "FEHLER: Prüfsumme stimmt nach dem Zurückspielen nicht: $rel" >&2
                errors=$((errors + 1))
            fi
        else
            if [[ -e "$cur" || -L "$cur" ]]; then
                [[ -e "$pre/files/$rel" ]] || { echo "FEHLER: $rel nicht in pre-restore gesichert, übersprungen" >&2; errors=$((errors + 1)); continue; }
                rm -rf -- "$cur"
            fi
            cp -R --preserve=mode,timestamps "$src" "$cur"
        fi
    elif [[ -e "$cur" || -L "$cur" ]]; then
        if [[ -e "$pre/files/$rel" ]]; then
            rm -rf -- "$cur"
        else
            echo "FEHLER: $rel nicht in pre-restore gesichert, wird nicht entfernt" >&2
            errors=$((errors + 1))
        fi
    fi
done

for i in "${!G_KEY[@]}"; do
    gsettings set "$G_SCHEMA" "${G_KEY[$i]}" "${G_VALUE[$i]}" || {
        echo "FEHLER: gsettings ${G_KEY[$i]} ließ sich nicht zurücksetzen" >&2; errors=$((errors + 1)); }
done

restart_plasma
trap - EXIT

if command -v dbus-send >/dev/null 2>&1; then
    # laufende Programme laden ihre Symbole neu (Gruppen 0–5 wie KIconLoader::emitChange)
    for group in 0 1 2 3 4 5; do
        dbus-send --session --type=signal /KIconLoader org.kde.KIconLoader.iconChanged "int32:$group" >/dev/null 2>&1 || true
    done
fi

if command -v qdbus6 >/dev/null 2>&1 && [[ $restart -eq 1 ]]; then
    qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
fi

echo
if [[ $errors -gt 0 ]]; then
    echo "Fertig mit $errors Fehler(n). Der Zustand vor dem Zurückspielen liegt in:"
    echo "  $pre"
    exit 1
fi
echo "Fertig. Damit alle Einstellungen sicher greifen: einmal ab- und wieder anmelden."
echo "Rückgängig machen:  $0 $(basename "$pre")"
