#!/usr/bin/env bash
# test-install.sh – testet install.sh und uninstall.sh in einem künstlichen Home.
# Plasma-Befehle werden durch Platzhalter ersetzt, die ihre Aufrufe protokollieren.
# Das echte Home und die echte Plasma-Sitzung bleiben unberührt.
#
# Aufruf: ./tests/test-install.sh   (baut build/ einmal, falls es fehlt)

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INSTALL="$ROOT/scripts/install.sh"
UNINSTALL="$ROOT/scripts/uninstall.sh"

if [[ ! -d "$ROOT/build/icons/luna-cursors" ]]; then
    echo "build/ fehlt – baue das Theme zuerst (dauert etwa eine Minute) …"
    "$ROOT/tools/build.sh"
    echo
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home"
unset XDG_DATA_HOME
mkdir -p "$HOME/.config" "$TMP/bin"
DATA="$HOME/.local/share"
LOG="$TMP/calls.log"

# Platzhalter für Plasma-Befehle
for cmd in plasma-apply-colorscheme plasma-apply-cursortheme plasma-apply-wallpaperimage kbuildsycoca6; do
    printf '#!/bin/sh\necho "%s $*" >> "%s"\n' "$cmd" "$LOG" > "$TMP/bin/$cmd"
    chmod +x "$TMP/bin/$cmd"
done
# kreadconfig6 meldet "nichts aktiv"
printf '#!/bin/sh\nexit 0\n' > "$TMP/bin/kreadconfig6"; chmod +x "$TMP/bin/kreadconfig6"
export PATH="$TMP/bin:$PATH"

pass=0; fail=0
ok()  { echo "  ok    $*"; pass=$((pass + 1)); }
bad() { echo "  FAIL  $*"; fail=$((fail + 1)); }
check() { local msg="$1"; shift; if "$@"; then ok "$msg"; else bad "$msg"; fi; }

# fremde Datei in einem Ordner, den wir mitbenutzen
mkdir -p "$DATA/color-schemes"
echo "[General]" > "$DATA/color-schemes/Fremd.colors"

echo "1) Installieren ohne Aktivieren"
"$INSTALL" --no-build >/dev/null
M="$DATA/plasma-xp-overlay/install-manifest.txt"
check "Manifest angelegt" test -f "$M"
check "Farbschema installiert" test -f "$DATA/color-schemes/LunaBlue.colors"
check "alle drei Varianten" test -f "$DATA/color-schemes/LunaSilver.colors"
check "Wallpaper-Paket installiert" test -f "$DATA/wallpapers/XP-Meadow/contents/images/1920x1080.png"
check "Zeiger installiert" test -f "$DATA/icons/luna-cursors/cursors/default"
check "Zeiger-Alias als Symlink" test -L "$DATA/icons/luna-cursors/cursors/left_ptr"
check "kein Plasma-Befehl aufgerufen" bash -c "! grep -q plasma-apply '$LOG' 2>/dev/null"
check "fremde Datei steht nicht im Manifest" bash -c "! grep -q Fremd.colors '$M'"
check "vorhandener Ordner color-schemes nicht als 'angelegt' vermerkt" bash -c "! grep -qx 'd .local/share/color-schemes' '$M'"
n_files="$(grep -c '^f ' "$M")"

echo "2) Erneut installieren (Upgrade)"
"$INSTALL" --no-build >/dev/null
check "gleich viele Dateien im Manifest" test "$(grep -c '^f ' "$M")" -eq "$n_files"
check "keine doppelten Einträge" test -z "$(grep -v '^#' "$M" | sort | uniq -d)"

echo "3) Aktivieren mit Variante olive"
"$INSTALL" --no-build --apply --variant olive >/dev/null
check "Sicherung vor dem Aktivieren angelegt" bash -c "ls -d '$DATA'/plasma-xp-overlay/backup-*-vor-install >/dev/null 2>&1"
check "Farbschema LunaOlive aktiviert" grep -qx "plasma-apply-colorscheme LunaOlive" "$LOG"
check "Zeiger aktiviert" grep -qx "plasma-apply-cursortheme luna-cursors" "$LOG"
check "Wallpaper gesetzt" grep -qx "plasma-apply-wallpaperimage $DATA/wallpapers/XP-Meadow" "$LOG"

echo "4) Fehlerfälle"
check "unbekannte Variante abgelehnt" bash -c "! '$INSTALL' --no-build --variant pink >/dev/null 2>&1"
mv "$M" "$TMP/manifest.bak"
check "fremder Ordner gleichen Namens wird nicht überschrieben" bash -c "! '$INSTALL' --no-build >/dev/null 2>&1"
check "  … und bleibt unverändert" test -f "$DATA/icons/luna-cursors/cursors/default"
mv "$TMP/manifest.bak" "$M"
printf 'f ../../etc/passwd\n' >> "$M"
check "Manifest mit .. wird abgelehnt" bash -c "! '$UNINSTALL' --yes >/dev/null 2>&1"
sed -i '$d' "$M"

echo "5) Deinstallieren"
"$UNINSTALL" --dry-run >/dev/null
check "dry-run lässt Dateien stehen" test -f "$DATA/icons/luna-cursors/cursors/default"
check "ohne Terminal und ohne --yes: Abbruch" bash -c "! '$UNINSTALL' </dev/null >/dev/null 2>&1"
"$UNINSTALL" --yes >/dev/null
check "Zeiger entfernt" test ! -e "$DATA/icons/luna-cursors"
check "Wallpaper entfernt" test ! -e "$DATA/wallpapers/XP-Meadow"
check "eigene Farbschemata entfernt" test ! -e "$DATA/color-schemes/LunaBlue.colors"
check "fremdes Farbschema bleibt" test -f "$DATA/color-schemes/Fremd.colors"
check "von uns angelegter leerer Ordner icons entfernt" test ! -e "$DATA/icons"
check "Manifest entfernt" test ! -e "$M"
check "Sicherungen bleiben" bash -c "ls -d '$DATA'/plasma-xp-overlay/backup-* >/dev/null 2>&1"
check "zweites Deinstallieren: nichts zu tun" bash -c "'$UNINSTALL' --yes | grep -q 'Nichts installiert'"

echo "6) Deinstallieren mit --restore spielt den Zustand vor der Aktivierung zurück"
printf '[General]\nColorScheme=BreezeDark\n' > "$HOME/.config/kdeglobals"
sleep 1   # eindeutiger Zeitstempel für die Sicherung
"$INSTALL" --no-build --apply >/dev/null
printf '[General]\nColorScheme=LunaBlue\n' > "$HOME/.config/kdeglobals"   # was Plasma beim Aktivieren schreiben würde
"$UNINSTALL" --yes --restore >/dev/null
check "Farbschema-Einstellung zurück auf BreezeDark" grep -q "ColorScheme=BreezeDark" "$HOME/.config/kdeglobals"
check "Theme-Dateien entfernt" test ! -e "$DATA/icons/luna-cursors"

echo
echo "Ergebnis: $pass bestanden, $fail fehlgeschlagen"
[[ $fail -eq 0 ]]
