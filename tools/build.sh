#!/usr/bin/env bash
# build.sh – baut alle Theme-Teile nach build/ (wird von scripts/install.sh benutzt).
#
# Braucht: python3, rsvg-convert (librsvg), xcursorgen (xorg-xcursorgen)
#
# Aufruf:  ./tools/build.sh
# Ergebnis:
#   build/color-schemes/Luna{Blue,Olive,Silver}.colors
#   build/wallpapers/XP-Meadow/            (Plasma-Wallpaper-Paket)
#   build/icons/luna-cursors/              (Xcursor- und SVG-Zeiger)
#   build/icons/luna-icons/                (Symbole)
#   build/plasma/desktoptheme/luna-blue/   (Plasma-Style)
#   build/plasma/plasmoids/org.xpoverlay.*/ (XP-Taskleiste und XP-Startmenü)
#   build/fonts/plasma-xp-overlay/          (Tahoma-Nachbau aus Wine, LGPL-2.1-or-later)
#   build/aurorae/themes/LunaBlue/          (Fensterdekoration für KWin/Aurorae)
#   build/kvantum/Luna/                     (Qt-Bedienelemente für Kvantum)
#   build/themes/Luna/                      (GTK 3 und GTK 4)
#   build/kwin/tabbox/luna-switcher/        (Alt-Tab)
#   build/sounds/luna-sounds/               (eigene Klänge)
#   build/plasma/look-and-feel/org.xpoverlay.luna/  (globales Design mit Willkommen-Bildschirm)
#   build/sddm/luna-sddm/                   (Anmeldebildschirm; nur scripts/sddm-theme.sh installiert ihn)

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="$ROOT/build"

die() { printf 'FEHLER: %s\n' "$*" >&2; exit 1; }
for tool in python3 rsvg-convert xcursorgen; do
    command -v "$tool" >/dev/null 2>&1 || die "$tool fehlt. Pakete: python, librsvg, xorg-xcursorgen"
done

echo "Prüfe Tokens und erzeugte Quellen …"
python3 "$ROOT/tools/check-tokens.py" >/dev/null
python3 "$ROOT/tools/gen-colors.py" --check >/dev/null || die "Farbschemata veraltet: python3 tools/gen-colors.py"
python3 "$ROOT/tools/make-wallpaper.py" --check >/dev/null || die "Wallpaper-SVG veraltet: python3 tools/make-wallpaper.py"
python3 "$ROOT/tools/make-plasma-style.py" --check >/dev/null || die "Plasma-Style veraltet: python3 tools/make-plasma-style.py"
python3 "$ROOT/tools/make-aurorae.py" --check >/dev/null || die "Fensterdekoration veraltet: python3 tools/make-aurorae.py"
python3 "$ROOT/tools/make-kvantum.py" --check >/dev/null || die "Kvantum-Theme veraltet: python3 tools/make-kvantum.py"
python3 "$ROOT/tools/make-startmenu.py" --check >/dev/null || die "Startmenü-Farben veraltet: python3 tools/make-startmenu.py"
python3 "$ROOT/tools/make-icons.py" --check >/dev/null || die "Symbole veraltet: python3 tools/make-icons.py"
python3 "$ROOT/tools/make-firefox.py" --check >/dev/null || die "Firefox-Stil veraltet: python3 tools/make-firefox.py"
python3 "$ROOT/tools/make-lookandfeel.py" --check >/dev/null || die "Fensterwechsler/globales Design veraltet: python3 tools/make-lookandfeel.py"
python3 "$ROOT/tools/make-sddm.py" --check >/dev/null || die "Anmelde-Theme veraltet: python3 tools/make-sddm.py"
python3 "$ROOT/tools/make-gtk.py" --check >/dev/null || die "GTK-Theme veraltet: python3 tools/make-gtk.py"

rm -rf "$BUILD"
mkdir -p "$BUILD"

echo "Farbschemata …"
mkdir -p "$BUILD/color-schemes"
cp "$ROOT"/src/colors/*.colors "$BUILD/color-schemes/"

echo "Hintergrundbild …"
wp_src="$ROOT/src/wallpaper/XP-Meadow"
wp_out="$BUILD/wallpapers/XP-Meadow"
mkdir -p "$wp_out/contents/images"
cp "$wp_src/metadata.json" "$wp_out/"
for size in 1920x1080 2560x1440 3840x2160; do
    rsvg-convert -w "${size%x*}" -h "${size#*x}" "$wp_src/meadow.svg" -o "$wp_out/contents/images/$size.png"
done
rsvg-convert -w 400 -h 225 "$wp_src/meadow.svg" -o "$wp_out/contents/screenshot.png"

echo "Mauszeiger …"
python3 "$ROOT/tools/make-cursors.py" --out "$BUILD/icons/luna-cursors"

echo "Symbole …"
cp -a "$ROOT"/src/icons/luna-icons "$BUILD/icons/"

echo "Plasma-Style …"
mkdir -p "$BUILD/plasma/desktoptheme"
cp -a "$ROOT"/src/plasma-style/* "$BUILD/plasma/desktoptheme/"

echo "Widgets …"
mkdir -p "$BUILD/plasma/plasmoids"
cp -a "$ROOT"/src/plasmoids/* "$BUILD/plasma/plasmoids/"

echo "Schriften …"
mkdir -p "$BUILD/fonts/plasma-xp-overlay"
cp "$ROOT"/src/fonts/wine-tahoma/*.ttf "$BUILD/fonts/plasma-xp-overlay/"

echo "Fensterdekoration …"
mkdir -p "$BUILD/aurorae/themes"
cp -a "$ROOT"/src/aurorae/Luna* "$BUILD/aurorae/themes/"

echo "Kvantum-Theme …"
mkdir -p "$BUILD/kvantum"
cp -a "$ROOT"/src/kvantum/Luna* "$BUILD/kvantum/"

echo "GTK-Theme …"
mkdir -p "$BUILD/themes"
cp -a "$ROOT"/src/gtk/Luna* "$BUILD/themes/"

echo "Fensterwechsler …"
mkdir -p "$BUILD/kwin/tabbox"
cp -a "$ROOT"/src/kwin/tabbox/luna-switcher* "$BUILD/kwin/tabbox/"

echo "Klänge …"
python3 "$ROOT/tools/make-sounds.py" --out "$BUILD/sounds/luna-sounds"

echo "Globales Design …"
for lnf_src in "$ROOT"/src/look-and-feel/org.xpoverlay.luna*; do
    lnf_out="$BUILD/plasma/look-and-feel/$(basename "$lnf_src")"
    mkdir -p "$lnf_out/contents/previews"
    cp "$lnf_src/metadata.json" "$lnf_out/"
    cp -a "$lnf_src"/contents/. "$lnf_out/contents/"
    # läuft nur, wenn jemand beim Anwenden ausdrücklich „Arbeitsflächen-Layout“ wählt bzw. --resetLayout angibt
    cp "$ROOT/src/layout/xp-panel.js" "$lnf_out/contents/layouts/org.kde.plasma.desktop-layout.js"
    for name in preview splash; do
        rsvg-convert -w 600 -h 337 "$lnf_src/previews-src/$name.svg" -o "$lnf_out/contents/previews/$name.png"
    done
done

echo "Anmelde-Theme …"
sddm_src="$ROOT/src/sddm/luna-sddm"
sddm_out="$BUILD/sddm/luna-sddm"
mkdir -p "$sddm_out/images" "$sddm_out/fonts" "$sddm_out/faces"
cp "$sddm_src"/{Main.qml,metadata.desktop,theme.conf} "$sddm_out/"
cp "$ROOT"/src/fonts/wine-tahoma/*.ttf "$sddm_out/fonts/"
# PNG statt SVG: Der Anmeldebildschirm soll nicht vom SVG-Modul von Qt abhängen
for name in go shutdown restart standby user; do
    rsvg-convert -w 256 -h 256 "$sddm_src/images-src/$name.svg" -o "$sddm_out/images/$name.png"
done
cp "$sddm_out/images/user.png" "$sddm_out/faces/.face.icon"      # Standardbild, das SDDM selbst sucht
rsvg-convert -w 600 -h 337 "$ROOT/src/look-and-feel/org.xpoverlay.luna/previews-src/splash.svg" -o "$sddm_out/preview.png"

echo "Fertig: $BUILD"
