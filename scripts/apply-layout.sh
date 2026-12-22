#!/usr/bin/env bash
# apply-layout.sh – legt die XP-Taskleiste an (Plasma-Skript src/layout/xp-panel.js).
#
# Aufruf:
#   ./scripts/apply-layout.sh                     # Probelauf: zeigt nur, was passieren würde
#   ./scripts/apply-layout.sh --apply             # Leiste unten anlegen (nur wenn unten frei ist)
#   ./scripts/apply-layout.sh --apply --replace   # ALLE vorhandenen Leisten ersetzen
#
# Vorher wird immer automatisch gesichert (Label "vor-layout"). Zurück mit
#   ./scripts/restore-config.sh <sicherung>
# Empfohlen: zuerst im Testkonto xptest ausprobieren.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LAYOUT="$ROOT/src/layout/xp-panel.js"

apply=0
replace=0

usage() { sed -n '2,11p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }
die() { printf 'FEHLER: %s\n' "$*" >&2; exit 1; }

while [[ $# -gt 0 ]]; do
    case "$1" in
        --apply) apply=1; shift ;;
        --replace) replace=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) die "Unbekannte Option: $1 (siehe --help)" ;;
    esac
done

[[ "$(id -u)" -ne 0 ]] || die "Bitte nicht als root ausführen."
[[ -f "$LAYOUT" ]] || die "Layout-Skript fehlt: $LAYOUT"

script="var replacePanels = $([[ $replace -eq 1 ]] && echo true || echo false);
$(cat "$LAYOUT")"

if [[ $apply -eq 0 ]]; then
    echo "Probelauf – es wird nichts geändert."
    if [[ $replace -eq 1 ]]; then
        echo "Mit --apply würden ALLE vorhandenen Leisten entfernt und diese Leiste angelegt:"
    else
        echo "Mit --apply würde unten diese Leiste angelegt (nur wenn dort noch keine ist):"
    fi
    echo "  Startmenü (vorläufig Kickoff) → Schnellstart → Fensterliste → Systemabschnitt → Uhr"
    echo "  30 px hoch, deckend, nicht schwebend."
    echo "Vorher wird automatisch gesichert."
    exit 0
fi

qdbus=""
for c in qdbus6 qdbus-qt6 qdbus; do
    if command -v "$c" >/dev/null 2>&1; then qdbus="$c"; break; fi
done
[[ -n "$qdbus" ]] || die "qdbus6 nicht gefunden (Paket qt6-tools)."
"$qdbus" org.kde.plasmashell /PlasmaShell >/dev/null 2>&1 \
    || die "plasmashell läuft nicht – nur in einer laufenden Plasma-Sitzung möglich."

echo "Sichere die aktuelle Konfiguration …"
backup="$("$SCRIPT_DIR/backup-config.sh" --label vor-layout --quiet | tail -n1)"
[[ -f "$backup/MANIFEST.tsv" ]] || die "Sicherung fehlgeschlagen – nichts geändert."
echo "  Sicherung: $(basename "$backup")"

echo "Lege die Taskleiste an …"
output="$("$qdbus" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$script" 2>&1)" || true
printf '%s\n' "$output" | sed 's/^/  /'

if ! grep -q "OK: XP-Taskleiste angelegt" <<< "$output"; then
    echo
    echo "Die Leiste wurde nicht angelegt. Zurück zum vorherigen Zustand (falls nötig):"
    echo "  $SCRIPT_DIR/restore-config.sh $(basename "$backup")"
    exit 1
fi
echo
echo "Fertig. Zurück zum vorherigen Zustand:  $SCRIPT_DIR/restore-config.sh $(basename "$backup")"
