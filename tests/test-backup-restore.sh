#!/usr/bin/env bash
# test-backup-restore.sh – testet backup-config.sh und restore-config.sh in einem
# künstlichen Home-Verzeichnis. Fasst das echte Home nicht an.
#
# Aufruf: ./tests/test-backup-restore.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP="$ROOT/scripts/backup-config.sh"
RESTORE="$ROOT/scripts/restore-config.sh"

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home"
unset XDG_DATA_HOME
# plasmashell darf im Test nie angefasst werden
RESTORE_OPTS=(--yes --no-restart)

pass=0
fail=0
ok()   { echo "  ok    $*"; pass=$((pass + 1)); }
bad()  { echo "  FAIL  $*"; fail=$((fail + 1)); }
check() { local msg="$1"; shift; if "$@"; then ok "$msg"; else bad "$msg"; fi; }

mkdir -p "$HOME/.config/kdedefaults" "$HOME/.config/gtk-3.0" "$TMP/dotfiles"
echo "[General]
ColorScheme=BreezeLight" > "$HOME/.config/kdeglobals"
echo "[Plugins]" > "$HOME/.config/kwinrc"
echo "orig" > "$HOME/.config/kdedefaults/kdeglobals"
echo "theme=KvFlat" > "$TMP/dotfiles/plasmarc"
ln -s "$TMP/dotfiles/plasmarc" "$HOME/.config/plasmarc"      # Dotfile-Symlink

echo "1) Sicherung"
dir="$("$BACKUP" --quiet)"
check "Sicherungsordner angelegt" test -f "$dir/MANIFEST.tsv"
check "kdeglobals gesichert" cmp -s "$dir/files/.config/kdeglobals" "$HOME/.config/kdeglobals"
check "Ordner kdedefaults gesichert" test -f "$dir/files/.config/kdedefaults/kdeglobals"
check "Symlink als Inhalt gesichert" test ! -L "$dir/files/.config/plasmarc"
check "fehlende Datei als absent vermerkt" grep -q $'^absent\tfile\t.config/Kvantum/kvantum.kvconfig' "$dir/MANIFEST.tsv"
check "Label wird abgelehnt, wenn ungültig" bash -c "! '$BACKUP' --label 'a b' --quiet 2>/dev/null"

echo "2) Theme \"anwenden\" (simuliert)"
sleep 1   # eindeutiger Zeitstempel für die nächste Sicherung
echo "[General]
ColorScheme=LunaBlue" > "$HOME/.config/kdeglobals"
echo "changed" > "$HOME/.config/kdedefaults/kdeglobals"
echo "new" > "$HOME/.config/kdedefaults/neu"
echo "theme=KvFlat-geaendert" > "$HOME/.config/plasmarc"     # schreibt durch den Symlink
mkdir -p "$HOME/.config/Kvantum"
echo "theme=Luna" > "$HOME/.config/Kvantum/kvantum.kvconfig"
echo "* {}" > "$HOME/.config/gtk-3.0/gtk.css"

echo "3) Probelauf ändert nichts"
before="$(sha256sum "$HOME/.config/kdeglobals")"
"$RESTORE" --dry-run >/dev/null
check "dry-run lässt Dateien in Ruhe" test "$before" == "$(sha256sum "$HOME/.config/kdeglobals")"

echo "4) Zurückspielen"
"$RESTORE" "${RESTORE_OPTS[@]}" >/dev/null
check "kdeglobals wiederhergestellt" grep -q BreezeLight "$HOME/.config/kdeglobals"
check "Ordner kdedefaults wiederhergestellt" grep -q orig "$HOME/.config/kdedefaults/kdeglobals"
check "neue Datei im Ordner entfernt" test ! -e "$HOME/.config/kdedefaults/neu"
check "Symlink bleibt Symlink" test -L "$HOME/.config/plasmarc"
check "Symlink-Ziel wiederhergestellt" grep -qx "theme=KvFlat" "$TMP/dotfiles/plasmarc"
check "nachträglich angelegte Datei entfernt" test ! -e "$HOME/.config/Kvantum/kvantum.kvconfig"
check "gtk.css entfernt" test ! -e "$HOME/.config/gtk-3.0/gtk.css"
pre="$(find "$HOME/.local/share/plasma-xp-overlay" -maxdepth 1 -name '*-pre-restore*' | head -n1)"
check "pre-restore-Sicherung angelegt" test -n "$pre"
check "pre-restore enthält die entfernte Datei" grep -q Luna "$pre/files/.config/Kvantum/kvantum.kvconfig"

echo "5) Zweiter Lauf: nichts zu tun, wählt nicht die pre-restore-Sicherung"
out="$("$RESTORE" "${RESTORE_OPTS[@]}")"
check "meldet: nichts zu tun" grep -q "keine" <<<"$out"
check "nutzt die ursprüngliche Sicherung" grep -q "$(basename "$dir")" <<<"$out"

echo "6) Zurückspielen rückgängig machen (pre-restore explizit)"
"$RESTORE" "${RESTORE_OPTS[@]}" "$(basename "$pre")" >/dev/null
check "LunaBlue wieder aktiv" grep -q LunaBlue "$HOME/.config/kdeglobals"
check "Kvantum-Datei wieder da" grep -q Luna "$HOME/.config/Kvantum/kvantum.kvconfig"

echo "7) Fehlerfälle"
check "unbekannte Sicherung wird abgelehnt" bash -c "! '$RESTORE' --yes --no-restart gibtsnicht 2>/dev/null"
mkdir -p "$HOME/.local/share/plasma-xp-overlay/backup-evil"
printf 'present\tfile\t../../etc/passwd\tabc\n' > "$HOME/.local/share/plasma-xp-overlay/backup-evil/MANIFEST.tsv"
check "Pfad mit .. wird abgelehnt" bash -c "! '$RESTORE' --yes --no-restart backup-evil 2>/dev/null"
check "ohne Terminal und ohne --yes: Abbruch" bash -c "! '$RESTORE' --no-restart '$dir' </dev/null >/dev/null 2>&1"

echo
echo "Ergebnis: $pass bestanden, $fail fehlgeschlagen"
[[ $fail -eq 0 ]]
