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

need_build=0
for part in color-schemes wallpapers/XP-Meadow icons/luna-cursors icons/luna-icons plasma/desktoptheme/luna-{blue,olive,silver} \
            plasma/plasmoids/org.xpoverlay.panel plasma/plasmoids/org.xpoverlay.startmenu \
            fonts/plasma-xp-overlay aurorae/themes/Luna{Blue,Olive,Silver} {kvantum,themes}/Luna{,Olive,Silver} \
            kwin/tabbox/luna-switcher{,-olive,-silver} sounds/luna-sounds plasma/look-and-feel/org.xpoverlay.luna{,-olive,-silver}; do
    [[ -e "$ROOT/build/$part" ]] || need_build=1
done
if [[ $need_build -eq 1 ]]; then
    echo "build/ fehlt oder ist unvollständig – baue das Theme zuerst (dauert etwa eine Minute) …"
    "$ROOT/tools/build.sh"
    echo
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
export HOME="$TMP/home"
unset XDG_DATA_HOME
mkdir -p "$HOME/.config" "$TMP/bin"
DATA="$HOME/.local/share"
ICONS="$HOME/.icons"
LOG="$TMP/calls.log"

# Platzhalter für Plasma-Befehle
for cmd in plasma-apply-lookandfeel plasma-apply-colorscheme plasma-apply-wallpaperimage plasma-apply-desktoptheme kbuildsycoca6 kwriteconfig6 dbus-send; do
    printf '#!/bin/sh\necho "%s $*" >> "%s"\n' "$cmd" "$LOG" > "$TMP/bin/$cmd"
    chmod +x "$TMP/bin/$cmd"
done
# plasma-apply-cursortheme sucht wie das echte Programm in Plasma 6.8.4
# (kcms/cursortheme/xcursor/thememodel.cpp): XCURSOR_PATH, sonst
# ~/.icons:/usr/share/icons:/usr/share/pixmaps – also NICHT ~/.local/share/icons.
# Ein Design zählt nur mit index.theme und Unterordner cursors.
cat > "$TMP/bin/plasma-apply-cursortheme" <<EOS
#!/bin/bash
echo "plasma-apply-cursortheme \$*" >> "$LOG"
IFS=: read -ra dirs <<< "\${XCURSOR_PATH:-\$HOME/.icons:/usr/share/icons:/usr/share/pixmaps}"
for d in "\${dirs[@]}"; do
    d="\${d/#\~/\$HOME}"
    [[ -f "\$d/\$1/index.theme" && -d "\$d/\$1/cursors" ]] && exit 0
done
echo "Das Design \"\$1\" wurde nicht gefunden." >&2
exit 1
EOS
chmod +x "$TMP/bin/plasma-apply-cursortheme"
unset XCURSOR_PATH
# fc-list: Fira Sans Fett nur vorhanden, wenn FAKE_FIRA=1
# shellcheck disable=SC2016  # $FAKE_FIRA soll erst im Platzhalter-Skript ausgewertet werden
printf '#!/bin/sh\n[ "$FAKE_FIRA" = 1 ] && echo "Fira Sans"\nexit 0\n' > "$TMP/bin/fc-list"; chmod +x "$TMP/bin/fc-list"
export FAKE_FIRA=1
# plasma-changeicons wie in Plasma 6.8.4: schreibt kdeglobals [Icons] Theme, Rückgabewert immer 0.
# kreadconfig6 liest hier nur diesen einen Wert, sonst meldet es „nichts aktiv“.
export XPO_LIBEXEC_DIRS="$TMP/libexec" ICONTHEME="$TMP/icontheme"
mkdir -p "$TMP/libexec"
printf '#!/bin/sh\necho "plasma-changeicons $*" >> "%s"\necho "$1" > "%s"\n' "$LOG" "$ICONTHEME" > "$TMP/libexec/plasma-changeicons"
chmod +x "$TMP/libexec/plasma-changeicons"
cat > "$TMP/bin/kreadconfig6" <<'EOS'
#!/bin/sh
[ "$*" = "--file kdeglobals --group Icons --key Theme" ] && cat "$ICONTHEME" 2>/dev/null
exit 0
EOS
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
chmod +x "$TMP/bin/kreadconfig6"
echo "'Breeze'" > "$GSET/gtk-theme"; echo "'breeze-dark'" > "$GSET/icon-theme"; echo true > "$GSET/overlay-scrolling"
export PATH="$TMP/bin:$PATH"
# Kvantum-Modul für Qt 6: nur vorhanden, wenn styles/libkvantum.so in diesem Ordner liegt
export XPO_QT_PLUGIN_DIRS="$TMP/qtplugins"
mkdir -p "$XPO_QT_PLUGIN_DIRS/styles"
: > "$XPO_QT_PLUGIN_DIRS/styles/libkvantum.so"
KV="$HOME/.config/Kvantum"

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
check "Zeiger installiert" test -f "$ICONS/luna-cursors/cursors/default"
check "Zeiger-Alias als Symlink" test -L "$ICONS/luna-cursors/cursors/left_ptr"
check "SVG-Zeiger für Plasma 6 installiert" test -f "$ICONS/luna-cursors/cursors_scalable/default/metadata.json"
check "keine Zeiger unter ~/.local/share/icons" test ! -e "$DATA/icons/luna-cursors"
check "Symbole installiert" test -f "$DATA/icons/luna-icons/index.theme" -a -f "$DATA/icons/luna-icons/48/places/folder.svg"
check "  … Alias als Symlink, zeigt auf eine Datei" test -L "$DATA/icons/luna-icons/48/places/inode-directory.svg" -a -f "$DATA/icons/luna-icons/48/places/inode-directory.svg"
check "  … und im Manifest" grep -qx "f .local/share/icons/luna-icons/48/places/inode-directory.svg" "$M"
check "Plasma-Style installiert" test -f "$DATA/plasma/desktoptheme/luna-blue/widgets/tasks.svg"
check "Plasma-Style: solid-Varianten installiert" test -f "$DATA/plasma/desktoptheme/luna-blue/solid/widgets/panel-background.svg"
check "XP-Taskleiste installiert" test -f "$DATA/plasma/plasmoids/org.xpoverlay.panel/contents/ui/main.qml"
check "XP-Startmenü installiert (mit qmldir für das Singleton)" test -f "$DATA/plasma/plasmoids/org.xpoverlay.startmenu/contents/ui/qmldir"
check "  … und im Manifest" grep -qx "f .local/share/plasma/plasmoids/org.xpoverlay.startmenu/metadata.json" "$M"
check "Tahoma-Nachbau installiert" test -f "$DATA/fonts/plasma-xp-overlay/tahoma.ttf" -a -f "$DATA/fonts/plasma-xp-overlay/tahomabd.ttf"
check "Fensterdekoration installiert" test -f "$DATA/aurorae/themes/LunaBlue/decoration.svg" -a -f "$DATA/aurorae/themes/LunaBlue/LunaBluerc"
check "  … mit metadata.desktop (ohne lässt Aurorae das Theme aus)" test -f "$DATA/aurorae/themes/LunaBlue/metadata.desktop"
check "  … alle vier Knöpfe" bash -c "for b in minimize maximize restore close; do test -f '$DATA/aurorae/themes/LunaBlue/'\$b.svg || exit 1; done"
check "Kvantum-Theme installiert" test -f "$KV/Luna/Luna.kvconfig" -a -f "$KV/Luna/Luna.svg"
check "  … und im Manifest" grep -qx "f .config/Kvantum/Luna/Luna.svg" "$M"
check "  … Ordner Kvantum als angelegt vermerkt" grep -qx "d .config/Kvantum" "$M"
check "GTK-Theme installiert (GTK 3, GTK 4, Bilder)" test -f "$DATA/themes/Luna/gtk-3.0/gtk.css" -a -f "$DATA/themes/Luna/gtk-4.0/gtk.css" -a -f "$DATA/themes/Luna/assets/check-checked-normal.svg"
check "  … und im Manifest" grep -qx "f .local/share/themes/Luna/index.theme" "$M"
check "  … GTK-Einstellung unverändert" grep -qx "'Breeze'" "$GSET/gtk-theme"
check "alle Teile auch in Oliv und Silber" bash -c "cd '$DATA' && for v in Olive Silver; do l=\${v,,}; test -f aurorae/themes/Luna\$v/Luna\${v}rc -a -f '$KV'/Luna\$v/Luna\$v.kvconfig -a -f themes/Luna\$v/index.theme -a -f plasma/desktoptheme/luna-\$l/colors -a -f kwin/tabbox/luna-switcher-\$l/metadata.json -a -f plasma/look-and-feel/org.xpoverlay.luna-\$l/contents/defaults || exit 1; done"
check "Fensterwechsler installiert" test -f "$DATA/kwin/tabbox/luna-switcher/contents/ui/main.qml" -a -f "$DATA/kwin/tabbox/luna-switcher/metadata.json"
check "Klänge installiert (auch Zweitnamen)" test -f "$DATA/sounds/luna-sounds/index.theme" -a -f "$DATA/sounds/luna-sounds/stereo/desktop-login.wav" -a -f "$DATA/sounds/luna-sounds/stereo/dialog-error-serious.wav"
LNF="$DATA/plasma/look-and-feel/org.xpoverlay.luna"
check "globales Design installiert" test -f "$LNF/metadata.json" -a -f "$LNF/contents/defaults" -a -f "$LNF/contents/splash/Splash.qml"
check "  … mit Vorschaubildern und Leisten-Skript" test -s "$LNF/contents/previews/preview.png" -a -s "$LNF/contents/previews/splash.png" -a -f "$LNF/contents/layouts/org.kde.plasma.desktop-layout.js"
check "kein Plasma-Befehl aufgerufen" bash -c "! grep -q plasma-apply '$LOG' 2>/dev/null"
check "fremde Datei steht nicht im Manifest" bash -c "! grep -q Fremd.colors '$M'"
check "vorhandener Ordner color-schemes nicht als 'angelegt' vermerkt" bash -c "! grep -qx 'd .local/share/color-schemes' '$M'"
check "Zeiger findet auch plasma-apply-cursortheme" plasma-apply-cursortheme luna-cursors 2>/dev/null
: > "$LOG"
n_files="$(grep -c '^f ' "$M")"

echo "2) Erneut installieren (Upgrade)"
"$INSTALL" --no-build >/dev/null
check "gleich viele Dateien im Manifest" test "$(grep -c '^f ' "$M")" -eq "$n_files"
check "keine doppelten Einträge" test -z "$(grep -v '^#' "$M" | sort | uniq -d)"

echo "3) Aktivieren mit Variante olive"
check "Aktivieren meldet Erfolg" bash -c "'$INSTALL' --no-build --apply --variant olive >/dev/null 2>&1"
check "Sicherung vor dem Aktivieren angelegt" bash -c "ls -d '$DATA'/plasma-xp-overlay/backup-*-vor-install >/dev/null 2>&1"
check "Zeiger aktiviert" grep -qx "plasma-apply-cursortheme luna-cursors" "$LOG"
check "Wallpaper gesetzt" grep -qx "plasma-apply-wallpaperimage $DATA/wallpapers/XP-Meadow" "$LOG"
# jeder Teil in der gewählten Farbe, keiner in Blau
variant_applied() {   # variant_applied olive Olive
    local v="$1" n="Luna$2" line
    for line in "plasma-apply-colorscheme $n" "plasma-apply-desktoptheme luna-$v" "plasma-apply-lookandfeel --apply org.xpoverlay.luna-$v" \
        "kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__$n" \
        "kwriteconfig6 --file $KV/kvantum.kvconfig --group General --key theme $n" \
        "kwriteconfig6 --file kwinrc --group TabBox --key LayoutName luna-switcher-$v" \
        "kwriteconfig6 --file ksplashrc --group KSplash --key Theme org.xpoverlay.luna-$v" \
        "dbus-send --session --print-reply --dest=org.kde.GtkConfig /GtkConfig org.kde.GtkConfig.setGtkTheme string:$n"; do
        check "$v: ${line%% *} … ${line##* }" grep -qxF "$line" "$LOG"
    done
    check "$v: nichts in Blau" bash -c "! grep -qE 'LunaBlue|luna-blue|org\.xpoverlay\.luna\$|luna-switcher\$|theme Luna\$|string:Luna\$' '$LOG'"
}
variant_applied olive Olive
: > "$LOG"
"$INSTALL" --no-build --apply --variant silver >/dev/null
variant_applied silver Silver
: > "$LOG"
"$INSTALL" --no-build --apply >/dev/null
check "Plasma-Style luna-blue aktiviert" grep -qx "plasma-apply-desktoptheme luna-blue" "$LOG"
check "Symbole über plasma-changeicons aktiviert" bash -c "grep -qx 'plasma-changeicons luna-icons' '$LOG' && ! grep -q 'group Icons' '$LOG'"
check "  … laufende Programme laden neu" test "$(grep -c 'org.kde.KIconLoader.iconChanged int32:' "$LOG")" -eq 6
check "Schrift Tahoma 8 pt gesetzt" grep -qx "kwriteconfig6 --file kdeglobals --group General --key font Tahoma,8,-1,5,400,0,0,0,0,0,0,0,0,0,0,1" "$LOG"
check "  … Festbreitenschrift unverändert" bash -c "! grep -q 'key fixed' '$LOG'"
check "Fensterdekoration: Bibliothek Aurorae v2" grep -qx "kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.kwin.aurorae.v2" "$LOG"
check "  … Theme LunaBlue" grep -qx "kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__LunaBlue" "$LOG"
check "  … Knöpfe wie XP (links Menü, rechts I A X)" bash -c "grep -qx 'kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft M' '$LOG' && grep -qx 'kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight IAX' '$LOG'"
check "  … Rahmengröße Klein (3 px wie XP)" bash -c "grep -qx 'kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize Tiny' '$LOG' && grep -qx 'kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSizeAuto false' '$LOG'"
check "  … Titelschrift Fira Sans Fett 10 pt" grep -qx "kwriteconfig6 --file kdeglobals --group WM --key activeFont Fira Sans,10,-1,5,700,0,0,0,0,0,0,0,0,0,0,1" "$LOG"
check "  … KWin lädt neu" grep -q "dbus-send --session --type=signal /KWin org.kde.KWin.reloadConfig" "$LOG"
check "Qt-Stil: Kvantum-Theme Luna gewählt" grep -qx "kwriteconfig6 --file $KV/kvantum.kvconfig --group General --key theme Luna" "$LOG"
check "  … Qt-Stil kvantum gesetzt" grep -qx "kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle kvantum" "$LOG"
check "globales Design angewendet, ohne die Taskleiste zurückzusetzen" bash -c "grep -qx 'plasma-apply-lookandfeel --apply org.xpoverlay.luna' '$LOG' && ! grep -q resetLayout '$LOG'"
check "  … vor den Einzelschritten" bash -c "[[ \$(grep -n 'plasma-apply-lookandfeel' '$LOG' | tail -n1 | cut -d: -f1) -lt \$(grep -n 'plasma-apply-colorscheme LunaBlue' '$LOG' | tail -n1 | cut -d: -f1) ]]"
check "Fensterwechsler gesetzt" bash -c "grep -qx 'kwriteconfig6 --file kwinrc --group TabBox --key LayoutName luna-switcher' '$LOG' && grep -qx 'kwriteconfig6 --file kwinrc --group TabBox --key HighlightWindows false' '$LOG'"
check "Willkommen-Bildschirm gesetzt" grep -qx "kwriteconfig6 --file ksplashrc --group KSplash --key Theme org.xpoverlay.luna" "$LOG"
check "Klänge gesetzt, Systemklänge an/aus unverändert" bash -c "grep -qx 'kwriteconfig6 --notify --file kdeglobals --group Sounds --key Theme luna-sounds' '$LOG' && ! grep -q 'key Enable' '$LOG'"
check "  … An- und Abmeldeklang an" test "$(grep -c '^kwriteconfig6 --file plasma_workspace.notifyrc --group Event/\(startkde\|exitkde\) --key Action Sound$' "$LOG")" -ge 2
check "GTK-Theme über Plasmas Dienst gesetzt" grep -qx "dbus-send --session --print-reply --dest=org.kde.GtkConfig /GtkConfig org.kde.GtkConfig.setGtkTheme string:Luna" "$LOG"
check "  … Dateien von Plasma (gtk.css, colors.css) nicht angefasst" bash -c "! grep -q 'gtk.css\|colors.css' '$LOG'"
check "  … feste Bildlaufleisten" bash -c "grep -qx false '$GSET/overlay-scrolling' && grep -qx 'kwriteconfig6 --file $HOME/.config/gtk-3.0/settings.ini --group Settings --key gtk-overlay-scrolling false' '$LOG'"
: > "$LOG"
mv "$TMP/bin/dbus-send" "$TMP/dbus-send.bak"
printf '#!/bin/sh\nexit 1\n' > "$TMP/bin/dbus-send"; chmod +x "$TMP/bin/dbus-send"
mv "$TMP/libexec/plasma-changeicons" "$TMP/changeicons.bak"; rm -f "$ICONTHEME"
check "ohne den Dienst: Aktivieren trotzdem erfolgreich" bash -c "'$INSTALL' --no-build --apply >/dev/null 2>&1"
check "  … Theme direkt gesetzt" bash -c "grep -qx \"'Luna'\" '$GSET/gtk-theme' && grep -qx 'kwriteconfig6 --file $HOME/.config/gtk-4.0/settings.ini --group Settings --key gtk-theme-name Luna' '$LOG'"
check "  … Symbole für GTK direkt gesetzt" bash -c "grep -qx \"'luna-icons'\" '$GSET/icon-theme' && grep -qx 'kwriteconfig6 --file $HOME/.config/gtk-3.0/settings.ini --group Settings --key gtk-icon-theme-name luna-icons' '$LOG'"
check "ohne plasma-changeicons: Symbole direkt in kdeglobals" grep -qx "kwriteconfig6 --notify --file kdeglobals --group Icons --key Theme luna-icons" "$LOG"
mv "$TMP/changeicons.bak" "$TMP/libexec/plasma-changeicons"
mv "$TMP/dbus-send.bak" "$TMP/bin/dbus-send"
: > "$LOG"
mv "$XPO_QT_PLUGIN_DIRS/styles/libkvantum.so" "$TMP/libkvantum.so"
check "ohne Kvantum: Aktivieren trotzdem erfolgreich" bash -c "'$INSTALL' --no-build --apply > '$TMP/out.txt' 2>&1"
check "  … mit Hinweis auf das Paket" grep -q "sudo pacman -S kvantum" "$TMP/out.txt"
check "  … Qt-Stil unverändert" bash -c "! grep -q 'widgetStyle\|kvantum.kvconfig' '$LOG'"
mv "$TMP/libkvantum.so" "$XPO_QT_PLUGIN_DIRS/styles/libkvantum.so"
: > "$LOG"
check "ohne Fira Sans: Hinweis und Tahoma Fett" bash -c "FAKE_FIRA=0 '$INSTALL' --no-build --apply 2>&1 | grep -q 'Fira Sans Fett ist nicht installiert'"
check "  … Titelschrift Tahoma Fett" grep -qx "kwriteconfig6 --file kdeglobals --group WM --key activeFont Tahoma,10,-1,5,700,0,0,0,0,0,0,0,0,0,0,1" "$LOG"

check "Hinweis bei XCURSOR_PATH ohne ~/.icons" bash -c "XCURSOR_PATH=/usr/share/icons '$INSTALL' --no-build --apply 2>&1 | grep -q 'XCURSOR_PATH ist gesetzt'"

echo "4) Fehlerfälle"
check "unbekannte Variante abgelehnt" bash -c "! '$INSTALL' --no-build --variant pink >/dev/null 2>&1"
mv "$M" "$TMP/manifest.bak"
check "fremder Ordner gleichen Namens wird nicht überschrieben" bash -c "! '$INSTALL' --no-build >/dev/null 2>&1"
check "  … und bleibt unverändert" test -f "$ICONS/luna-cursors/cursors/default"
mv "$TMP/manifest.bak" "$M"
printf 'f ../../etc/passwd\n' >> "$M"
check "Manifest mit .. wird abgelehnt" bash -c "! '$UNINSTALL' --yes >/dev/null 2>&1"
sed -i '$d' "$M"

echo "5) Deinstallieren"
APPLETSRC="$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc"
mkdir -p "$HOME/.config"
[[ -e "$APPLETSRC" ]] && cp "$APPLETSRC" "$TMP/appletsrc.bak"
printf '[Containments][2]\nplugin=org.xpoverlay.panel\n' > "$APPLETSRC"
check "Hinweis, wenn die Taskleiste noch eigene Widgets nutzt" \
    bash -c "'$UNINSTALL' --dry-run 2>&1 | grep -q 'XP-Taskleiste/XP-Startmenü'"
if [[ -e "$TMP/appletsrc.bak" ]]; then mv "$TMP/appletsrc.bak" "$APPLETSRC"; else rm -f "$APPLETSRC"; fi
check "dry-run läuft auch bei vielen Dateien durch" bash -c "'$UNINSTALL' --dry-run | grep -c . >/dev/null && test \${PIPESTATUS[0]} -eq 0"
check "dry-run lässt Dateien stehen" test -f "$ICONS/luna-cursors/cursors/default"
check "ohne Terminal und ohne --yes: Abbruch" bash -c "! '$UNINSTALL' </dev/null >/dev/null 2>&1"
"$UNINSTALL" --yes >/dev/null
check "Zeiger entfernt" test ! -e "$ICONS/luna-cursors"
check "Symbole entfernt, leerer Ordner icons weg" test ! -e "$DATA/icons"
check "Wallpaper entfernt" test ! -e "$DATA/wallpapers/XP-Meadow"
check "Plasma-Style entfernt, leerer Ordner plasma weg" test ! -e "$DATA/plasma"
check "Schriften entfernt" test ! -e "$DATA/fonts/plasma-xp-overlay"
check "Fensterdekoration entfernt, leerer Ordner aurorae weg" test ! -e "$DATA/aurorae"
check "Kvantum-Theme entfernt, leerer Ordner Kvantum weg" test ! -e "$KV"
check "GTK-Theme entfernt, leerer Ordner themes weg" test ! -e "$DATA/themes"
check "eigene Farbschemata entfernt" test -z "$(find "$DATA/color-schemes" -name "Luna*")"
check "fremdes Farbschema bleibt" test -f "$DATA/color-schemes/Fremd.colors"
check "von uns angelegter leerer Ordner ~/.icons entfernt" test ! -e "$ICONS"
check "Manifest entfernt" test ! -e "$M"
check "Sicherungen bleiben" bash -c "ls -d '$DATA'/plasma-xp-overlay/backup-* >/dev/null 2>&1"
check "zweites Deinstallieren: nichts zu tun" bash -c "'$UNINSTALL' --yes | grep -q 'Nichts installiert'"

echo "5b) Upgrade von einer Installation mit Zeigern unter ~/.local/share/icons (Stand 9d68455)"
mkdir -p "$DATA/icons" "$DATA/plasma-xp-overlay"
cp -a "$ROOT/build/icons/luna-cursors" "$DATA/icons/luna-cursors"
{
    echo "# alte Installation"
    echo "d .local/share/icons"
    (cd "$HOME" && find .local/share/icons/luna-cursors -type d | sort | sed 's/^/d /')
    (cd "$HOME" && find .local/share/icons/luna-cursors \( -type f -o -type l \) | sort | sed 's/^/f /')
} > "$M"
"$INSTALL" --no-build >/dev/null
check "alte Zeiger unter ~/.local/share/icons entfernt" test ! -e "$DATA/icons/luna-cursors"
check "neue Zeiger unter ~/.icons" test -f "$ICONS/luna-cursors/index.theme"
check "Manifest nennt Zeiger nur noch unter ~/.icons" bash -c "! grep -q 'local/share/icons/luna-cursors' '$M'"
printf 'f .bashrc\n' >> "$M"
check "Manifest-Eintrag außerhalb erlaubter Ordner abgelehnt" bash -c "! '$UNINSTALL' --yes >/dev/null 2>&1"
printf 'f .icons/fremd/index.theme\n' > "$TMP/x"; sed -i '$d' "$M"; cat "$TMP/x" >> "$M"
check "fremdes Zeigerdesign in ~/.icons abgelehnt" bash -c "! '$UNINSTALL' --yes >/dev/null 2>&1"
sed -i '$d' "$M"
"$UNINSTALL" --yes >/dev/null

echo "6) Deinstallieren mit --restore spielt den Zustand vor der Aktivierung zurück"
printf '[General]\nColorScheme=BreezeDark\n\n[Icons]\nTheme=breeze-dark\n' > "$HOME/.config/kdeglobals"
echo "'Breeze'" > "$GSET/gtk-theme"; echo "'breeze-dark'" > "$GSET/icon-theme"; echo true > "$GSET/overlay-scrolling"
sleep 1   # eindeutiger Zeitstempel für die Sicherung
"$INSTALL" --no-build --apply >/dev/null
printf '[General]\nColorScheme=LunaBlue\n' > "$HOME/.config/kdeglobals"   # was Plasma beim Aktivieren schreiben würde
echo "'Luna'" > "$GSET/gtk-theme"; echo "'luna-icons'" > "$GSET/icon-theme"
sleep 1
"$INSTALL" --no-build --apply >/dev/null   # zweites --apply: diese Sicherung enthält schon Luna
"$UNINSTALL" --yes --restore >/dev/null
check "GTK-Einstellungen zurück auf Breeze" bash -c "grep -qx \"'Breeze'\" '$GSET/gtk-theme' && grep -qx true '$GSET/overlay-scrolling'"
check "Symbole zurück auf breeze-dark (Plasma und GTK)" bash -c "grep -qx 'Theme=breeze-dark' '$HOME/.config/kdeglobals' && grep -qx \"'breeze-dark'\" '$GSET/icon-theme'"
check "Farbschema-Einstellung zurück auf BreezeDark (auch nach zweimal --apply)" grep -q "ColorScheme=BreezeDark" "$HOME/.config/kdeglobals"
check "Theme-Dateien entfernt" test ! -e "$ICONS/luna-cursors"

echo
echo "Ergebnis: $pass bestanden, $fail fehlgeschlagen"
[[ $fail -eq 0 ]]
