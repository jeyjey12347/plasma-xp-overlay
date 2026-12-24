#!/usr/bin/env bash
# backup-config.sh – sichert die Plasma-/Theme-Konfiguration des aktuellen Benutzers.
#
# Ziel:  ${XDG_DATA_HOME:-~/.local/share}/plasma-xp-overlay/backup-<datum>[-<label>]/
# Liste: scripts/backup-files.txt
#
# Das Skript liest nur und schreibt ausschließlich in den Sicherungsordner.
# Es braucht kein root.
#
# Aufruf:
#   ./scripts/backup-config.sh                 # normale Sicherung
#   ./scripts/backup-config.sh --label vor-phase1
#
# Ausgabe: Meldungen auf stderr, der Pfad des neuen Sicherungsordners als
# letzte Zeile auf stdout (damit andere Skripte ihn übernehmen können).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIST_FILE="$SCRIPT_DIR/backup-files.txt"
BACKUP_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/plasma-xp-overlay"

label=""
quiet=0

usage() {
    sed -n '2,17p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

log() { [[ $quiet -eq 1 ]] || printf '%s\n' "$*" >&2; }
die() { printf 'FEHLER: %s\n' "$*" >&2; exit 1; }

while [[ $# -gt 0 ]]; do
    case "$1" in
        --label)
            [[ $# -ge 2 ]] || die "--label braucht einen Wert"
            label="$2"; shift 2 ;;
        --quiet) quiet=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "Unbekannte Option: $1 (siehe --help)" ;;
    esac
done

if [[ -n "$label" && ! "$label" =~ ^[A-Za-z0-9._-]+$ ]]; then
    die "Label darf nur Buchstaben, Ziffern, Punkt, Unterstrich und Bindestrich enthalten"
fi
[[ -r "$LIST_FILE" ]] || die "Dateiliste nicht gefunden: $LIST_FILE"
[[ "$(id -u)" -ne 0 ]] || die "Bitte nicht als root ausführen – gesichert wird die Konfiguration des angemeldeten Benutzers."

stamp="$(date +%Y%m%d-%H%M%S)"
name="backup-$stamp${label:+-$label}"
dest="$BACKUP_ROOT/$name"
n=2
while [[ -e "$dest" ]]; do
    dest="$BACKUP_ROOT/$name-$n"; n=$((n + 1))
done

mkdir -p "$dest/files"
manifest="$dest/MANIFEST.tsv"
printf '# status\ttyp\tpfad\tsha256\n' > "$manifest"

present=0
absent=0
while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%%#*}"
    line="$(printf '%s' "$line" | sed 's/[[:space:]]*$//')"
    [[ -z "$line" ]] && continue

    if [[ "$line" == */ ]]; then
        rel="${line%/}"
        src="$HOME/$rel"
        if [[ -d "$src" ]]; then
            mkdir -p "$dest/files/$(dirname "$rel")"
            # -L: Symlinks (z. B. aus Dotfile-Verwaltung) werden als Inhalt gesichert
            cp -RL --preserve=mode,timestamps "$src" "$dest/files/$rel"
            printf 'present\tdir\t%s\t-\n' "$rel" >> "$manifest"
            present=$((present + 1))
            log "  gesichert  $rel/"
        else
            printf 'absent\tdir\t%s\t-\n' "$rel" >> "$manifest"
            absent=$((absent + 1))
        fi
    else
        rel="$line"
        src="$HOME/$rel"
        if [[ -f "$src" ]]; then
            mkdir -p "$dest/files/$(dirname "$rel")"
            cp -L --preserve=mode,timestamps "$src" "$dest/files/$rel"
            sum="$(sha256sum "$dest/files/$rel" | cut -d' ' -f1)"
            printf 'present\tfile\t%s\t%s\n' "$rel" "$sum" >> "$manifest"
            present=$((present + 1))
            log "  gesichert  $rel"
        else
            printf 'absent\tfile\t%s\t-\n' "$rel" >> "$manifest"
            absent=$((absent + 1))
        fi
    fi
done < "$LIST_FILE"

# GTK liest unter Wayland gsettings (dconf), nicht nur settings.ini. install.sh ändert dort
# genau diese Schlüssel – hier als eigene Liste, weil dconf keine kopierbare Datei hat.
if command -v gsettings >/dev/null 2>&1; then
    for key in gtk-theme icon-theme overlay-scrolling; do
        if value="$(gsettings get org.gnome.desktop.interface "$key" 2>/dev/null)" && [[ -n "$value" ]]; then
            printf '%s\t%s\n' "$key" "$value" >> "$dest/GSETTINGS.tsv"
            log "  gesichert  gsettings $key = $value"
        fi
    done
fi

{
    echo "erstellt: $(date -Iseconds)"
    echo "label: ${label:--}"
    if command -v plasmashell >/dev/null 2>&1; then
        echo "plasmashell: $(plasmashell --version 2>/dev/null || echo unbekannt)"
    fi
    echo "vorhanden: $present"
    echo "nicht vorhanden (zum Zeitpunkt der Sicherung): $absent"
} > "$dest/INFO.txt"

log "Sicherung fertig: $present Einträge gesichert, $absent nicht vorhanden."
log "Ordner: $dest"
printf '%s\n' "$dest"
