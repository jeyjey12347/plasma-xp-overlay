#!/usr/bin/env bash
# plasma-xp-overlay – Startbefehl des Pakets. Ruft die Skripte in ../share/plasma-xp-overlay/scripts auf.
set -euo pipefail

SHARE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../share/plasma-xp-overlay" && pwd)"

usage() {
    cat <<'EOT'
plasma-xp-overlay – KDE Plasma 6 im Stil von Windows XP „Luna“

Nur für den angemeldeten Benutzer (ohne sudo):
  plasma-xp-overlay install --apply [--variant blue|olive|silver]   Theme einrichten und aktivieren
  plasma-xp-overlay layout  --apply --replace                       Taskleiste im XP-Aufbau (ersetzt vorhandene Leisten)
  plasma-xp-overlay firefox [--apply|--remove]                      Firefox-Stil (freiwillig)
  plasma-xp-overlay uninstall --restore                             alles entfernen, vorherigen Zustand zurück
  plasma-xp-overlay backup                                          Konfiguration sichern
  plasma-xp-overlay restore [--list|SICHERUNG]                      Sicherung zurückspielen

Für den ganzen Rechner:
  plasma-xp-overlay login [--preview]                               Anmeldebildschirm: Probelauf, Vorschau
  sudo plasma-xp-overlay login --apply|--remove                     einrichten, entfernen

Hilfe zu einem Teil: plasma-xp-overlay install --help
Das Paket zu entfernen (pacman -R) nimmt nichts zurück, was ein Benutzer aktiviert hat: vorher „uninstall --restore“.
EOT
}

[[ $# -gt 0 ]] || { usage; exit 0; }
command="$1"; shift
case "$command" in
    install) exec "$SHARE/scripts/install.sh" "$@" ;;
    uninstall) exec "$SHARE/scripts/uninstall.sh" "$@" ;;
    layout) exec "$SHARE/scripts/apply-layout.sh" "$@" ;;
    firefox) exec "$SHARE/scripts/firefox-theme.py" "$@" ;;
    login) exec "$SHARE/scripts/sddm-theme.sh" "$@" ;;
    backup) exec "$SHARE/scripts/backup-config.sh" "$@" ;;
    restore) exec "$SHARE/scripts/restore-config.sh" "$@" ;;
    -h|--help|help) usage ;;
    *) usage >&2; echo "FEHLER: Unbekannter Befehl: $command" >&2; exit 1 ;;
esac
