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

mkdir -p "$TMP/bin"
# gsettings mit eigenem Speicher, damit der Test nie die echten GTK-Einstellungen ändert
export GSET="$TMP/gsettings"; mkdir -p "$GSET"
cat > "$TMP/bin/gsettings" <<'EOS'
#!/bin/sh
# get|set SCHEMA KEY [WERT]; Texte ohne Anführungszeichen speichert gsettings mit
case "$1" in
    get) cat "$GSET/$3" 2>/dev/null || { echo "kein Schlüssel" >&2; exit 1; } ;;
    set) case "$4" in true|false|\'*) echo "$4" ;; *) echo "'$4'" ;; esac > "$GSET/$3" ;;
esac
EOS
chmod +x "$TMP/bin/gsettings"
echo "'Breeze'" > "$GSET/gtk-theme"; echo "'breeze-dark'" > "$GSET/icon-theme"; echo true > "$GSET/overlay-scrolling"
export PATH="$TMP/bin:$PATH"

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
check "GTK-Werte aus gsettings gesichert" grep -qx $'gtk-theme\t\'Breeze\'' "$dir/GSETTINGS.tsv"
check "  … auch das Symbolthema" grep -qx $'icon-theme\t\'breeze-dark\'' "$dir/GSETTINGS.tsv"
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

echo "'Luna'" > "$GSET/gtk-theme"; echo "'luna-icons'" > "$GSET/icon-theme"; echo false > "$GSET/overlay-scrolling"

echo "3) Probelauf ändert nichts"
before="$(sha256sum "$HOME/.config/kdeglobals")"
"$RESTORE" --dry-run >/dev/null
check "dry-run lässt Dateien in Ruhe" test "$before" == "$(sha256sum "$HOME/.config/kdeglobals")"

check "  … auch gsettings" grep -q Luna "$GSET/gtk-theme"

echo "4) Zurückspielen"
"$RESTORE" "${RESTORE_OPTS[@]}" >/dev/null
check "kdeglobals wiederhergestellt" grep -q BreezeLight "$HOME/.config/kdeglobals"
check "Ordner kdedefaults wiederhergestellt" grep -q orig "$HOME/.config/kdedefaults/kdeglobals"
check "neue Datei im Ordner entfernt" test ! -e "$HOME/.config/kdedefaults/neu"
check "Symlink bleibt Symlink" test -L "$HOME/.config/plasmarc"
check "Symlink-Ziel wiederhergestellt" grep -qx "theme=KvFlat" "$TMP/dotfiles/plasmarc"
check "nachträglich angelegte Datei entfernt" test ! -e "$HOME/.config/Kvantum/kvantum.kvconfig"
check "gtk.css entfernt" test ! -e "$HOME/.config/gtk-3.0/gtk.css"
check "GTK-Werte zurückgesetzt" bash -c "grep -q Breeze '$GSET/gtk-theme' && grep -q breeze-dark '$GSET/icon-theme' && grep -qx true '$GSET/overlay-scrolling'"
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

check "GTK-Theme Luna wieder gesetzt" grep -q Luna "$GSET/gtk-theme"

echo "6b) Ältere Sicherung ohne GTK-Werte"
rm "$dir/GSETTINGS.tsv"
mkdir -p "$dir/files/.config/gtk-3.0"; printf '[Settings]\ngtk-theme-name=Adwaita\n' > "$dir/files/.config/gtk-3.0/settings.ini"
"$RESTORE" "${RESTORE_OPTS[@]}" "$(basename "$dir")" >/dev/null
check "Theme-Name aus der gesicherten settings.ini" grep -qx "'Adwaita'" "$GSET/gtk-theme"

echo "'luna-icons'" > "$GSET/icon-theme"
printf "gtk-theme\t'Breeze'\n" > "$dir/GSETTINGS.tsv"
printf '[Icons]\nTheme=breeze-dark\n' > "$dir/files/.config/kdeglobals"
"$RESTORE" "${RESTORE_OPTS[@]}" "$(basename "$dir")" >/dev/null 2>&1 || true     # Prüfsumme passt absichtlich nicht
check "Sicherung ohne Symbolthema: Name aus der gesicherten kdeglobals" grep -qx "'breeze-dark'" "$GSET/icon-theme"

echo "6c) Sicherungen von vor Phase 7 kennen den An- und Abmeldeklang nicht"
STORE="$HOME/.local/share/plasma-xp-overlay"
NRC=".config/plasma_workspace.notifyrc"
sed -i "\\#$NRC#d" "$dir/MANIFEST.tsv"
for d in "$STORE"/backup-*; do [[ "$d" == "$dir" ]] || rm -r "$d"; done        # künstliches Home
new="$("$BACKUP" --label vor-install --quiet | tail -n1)"
check "neue Sicherung vermerkt: Datei fehlte" grep -q "^absent.*$NRC" "$new/MANIFEST.tsv"
printf '[Event/startkde]\nAction=Sound\n' > "$HOME/$NRC"
"$RESTORE" "${RESTORE_OPTS[@]}" "$(basename "$dir")" >/dev/null 2>&1 || true
check "von install.sh angelegte Datei verschwindet" test ! -e "$HOME/$NRC"
echo "# eigene" > "$HOME/$NRC"
sed -i "s#^absent\(.*$NRC\)#present\1#" "$new/MANIFEST.tsv"
out="$("$RESTORE" "${RESTORE_OPTS[@]}" "$(basename "$dir")" 2>&1 || true)"
check "Datei des Nutzers bleibt, mit Hinweis" bash -c "grep -q eigene '$HOME/$NRC' && grep -q 'An- und Abmeldeklang' <<<'$out'"

echo "7) Fehlerfälle"
check "unbekannte Sicherung wird abgelehnt" bash -c "! '$RESTORE' --yes --no-restart gibtsnicht 2>/dev/null"
mkdir -p "$HOME/.local/share/plasma-xp-overlay/backup-evil"
printf 'present\tfile\t../../etc/passwd\tabc\n' > "$HOME/.local/share/plasma-xp-overlay/backup-evil/MANIFEST.tsv"
check "Pfad mit .. wird abgelehnt" bash -c "! '$RESTORE' --yes --no-restart backup-evil 2>/dev/null"
echo "geaendert" >> "$HOME/.config/kdeglobals"   # sonst gäbe es nichts zurückzuspielen
check "ohne Terminal und ohne --yes: Abbruch" bash -c "! '$RESTORE' --no-restart '$dir' </dev/null >/dev/null 2>&1"

echo
echo "Ergebnis: $pass bestanden, $fail fehlgeschlagen"
[[ $fail -eq 0 ]]
