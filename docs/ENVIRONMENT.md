# Umgebung

Erzeugt von `scripts/check-env.sh` am 2026-12-21T12:48:29+01:00.
Nicht von Hand bearbeiten – Skript erneut ausführen (z. B. nach jedem Plasma-Update).

## Annahmen aus dem Strukturplan (Abschnitt 2)

| Annahme | Gefunden |
|---|---|
| CachyOS, Arch-Basis, pacman | CachyOS (ID=cachyos, ID_LIKE=arch); pacman: ja |
| Plasma 6.x | plasmashell 6.8.4 |
| Qt 6 | qt6-base: 6.12.1-2.1; qtpaths6 --qt-version: – |
| KDE Frameworks 6 | kconfig: 6.33.0-1.1; libplasma: 6.8.4-1.1 |
| Sitzung | XDG_SESSION_TYPE=wayland, XDG_CURRENT_DESKTOP=KDE, KDE_SESSION_VERSION=6 |
| Login-Manager | sddm |

## Pakete (pacman -Q)

| Paket | Version |
|---|---|
| plasma-desktop | 6.8.4-1.1 |
| plasma-workspace | 6.8.4-1.1 |
| kwin | 6.8.4-1.1 |
| kdecoration | 6.8.4-1.1 |
| aurorae | 6.8.4-1.1 |
| breeze | 6.8.4-1.1 |
| plasma-login-manager | nicht installiert |
| sddm | 0.21.0-8 |
| kvantum | nicht installiert |
| kvantum-qt5 | nicht installiert |
| qt5-base | 5.15.19+kde+r97-1.1 |
| xorg-xcursorgen | nicht installiert |
| librsvg | 2:2.63.4-1.1 |
| inkscape | nicht installiert |
| ffmpeg | 2:9.1-2.1 |
| vorbis-tools | nicht installiert |
| kde-gtk-config | 6.8.4-1.1 |
| xsettingsd | 1.0.4-2.1 |
| flatpak | nicht installiert |
| spectacle | 1:6.8.4-1.1 |

## Grafik (wichtig für Blur/Transparenz)

```
00:02.0 VGA compatible controller: Intel Corporation WhiskeyLake-U GT2 [UHD Graphics 620] (rev 02)
	Subsystem: Lenovo Device 2286
	Kernel driver in use: i915
	Kernel modules: i915
```

## Bildschirme und Skalierung

```
Output: 1 eDP-1 726eb469-3f53-4bdf-9d53-ac0bd409e43f
	enabled
	connected
	priority 1
	Panel
	replication source:0
	Modes:  1:1920x1080@60.00*!  2:1920x1080@48.00  3:1280x1024@59.90  4:1024x768@59.92  5:1280x800@59.81  6:1600x900@59.95  7:1368x768@59.88  8:1280x720@59.85 
	Custom modes: None
	Geometry: 0,0 1600x900
	Scale: 1.2
	Rotation: 1
	Overscan: 0
	Vrr: incapable
	RgbRange: Full
	HDR: incapable
	Wide Color Gamut: incapable
	ICC profile: none
	Color profile source: EDID
	Color power preference: prefer accuracy
	Brightness control: supported, set to 25% and dimming to 100%
	Color resolution: automatic (16), range: [6; 12] bits per color
	Allow EDR: always
	Sharpness control: unsupported
	Automatic brightness: unsupported
	Auto Rotate Policy: incapable
	Adaptive backlight modulation: unsupported
```

## Aktuelle Theme-Einstellungen (Ausgangszustand)

| Einstellung | Wert |
|---|---|
| Globales Design (kdeglobals KDE/LookAndFeelPackage) | org.kde.breezedark.desktop |
| Farbschema (kdeglobals General/ColorScheme) | BreezeDark |
| Anwendungsstil (kdeglobals KDE/widgetStyle) | Breeze |
| Symbole (kdeglobals Icons/Theme) | breeze-dark |
| Schrift (kdeglobals General/font) | – |
| Plasma-Stil (plasmarc Theme/name) | default |
| Zeiger (kcminputrc Mouse/cursorTheme) | breeze_cursors |
| Fensterdeko-Bibliothek (kwinrc org.kde.kdecoration2/library) | org.kde.breeze |
| Fensterdeko-Theme (kwinrc org.kde.kdecoration2/theme) | Breeze |
| Sound-Theme (kdeglobals Sounds/Theme) | – |
| Kvantum-Theme (~/.config/Kvantum/kvantum.kvconfig) | – |
| ~/.face vorhanden | nein |

## Werkzeuge

| Befehl | vorhanden |
|---|---|
| kpackagetool6 | ja |
| plasmoidviewer | **fehlt** |
| plasmawindowed | ja |
| kcmshell6 | ja |
| kbuildsycoca6 | ja |
| kreadconfig6 | ja |
| kwriteconfig6 | ja |
| qdbus6 | ja |
| plasma-apply-colorscheme | ja |
| plasma-apply-desktoptheme | ja |
| plasma-apply-cursortheme | ja |
| plasma-apply-lookandfeel | ja |
| plasma-apply-wallpaperimage | ja |
| kvantummanager | **fehlt** |
| xcursorgen | **fehlt** |
| rsvg-convert | ja |
| inkscape | **fehlt** |
| ffmpeg | ja |
| oggenc | **fehlt** |
| gtk-update-icon-cache | ja |
| spectacle | ja |
| python3 | ja |
| git | ja |
| makepkg | ja |
| fc-list | ja |

## Pfade, die spätere Phasen brauchen

| Was | Ergebnis |
|---|---|
| Kicker-Plasmoid (Basis fürs Startmenü) | nicht gefunden |
| Kicker-QML-Modell org.kde.plasma.private.kicker | /usr/lib/qt6/qml/org/kde/plasma/private/kicker |
| Fensterdeko-Plugins | org.kde.breeze.so org.kde.kwin.aurorae.so org.kde.kwin.aurorae.v2.so |
| Aurorae-Systemthemes | nicht gefunden |
| Fensterwechsler (KWin/WindowSwitcher) | – |
| Globale Designs (Plasma/LookAndFeel) | – |

## Schriften (Kandidaten für Tahoma-/Trebuchet-Ersatz)

```
DejaVu Sans
Fira Sans
Fira Sans Compressed
Fira Sans Compressed,Fira Sans Compressed Book
Fira Sans Compressed,Fira Sans Compressed Eight
Fira Sans Compressed,Fira Sans Compressed ExtraBold
Fira Sans Compressed,Fira Sans Compressed ExtraLight
Fira Sans Compressed,Fira Sans Compressed Four
Fira Sans Compressed,Fira Sans Compressed Hair
Fira Sans Compressed,Fira Sans Compressed Heavy
Fira Sans Compressed,Fira Sans Compressed Light
Fira Sans Compressed,Fira Sans Compressed Medium
Fira Sans Compressed,Fira Sans Compressed SemiBold
Fira Sans Compressed,Fira Sans Compressed Thin
Fira Sans Compressed,Fira Sans Compressed Two
Fira Sans Compressed,Fira Sans Compressed UltraLight
Fira Sans Condensed
Fira Sans Condensed,Fira Sans Condensed Book
Fira Sans Condensed,Fira Sans Condensed Eight
Fira Sans Condensed,Fira Sans Condensed ExtraBold
Fira Sans Condensed,Fira Sans Condensed ExtraLight
Fira Sans Condensed,Fira Sans Condensed Four
Fira Sans Condensed,Fira Sans Condensed Hair
Fira Sans Condensed,Fira Sans Condensed Heavy
Fira Sans Condensed,Fira Sans Condensed Light
Fira Sans Condensed,Fira Sans Condensed Medium
Fira Sans Condensed,Fira Sans Condensed SemiBold
Fira Sans Condensed,Fira Sans Condensed Thin
Fira Sans Condensed,Fira Sans Condensed Two
Fira Sans Condensed,Fira Sans Condensed UltraLight
Fira Sans,Fira Sans Book
Fira Sans,Fira Sans Eight
Fira Sans,Fira Sans ExtraBold
Fira Sans,Fira Sans ExtraLight
Fira Sans,Fira Sans Four
Fira Sans,Fira Sans Hair
Fira Sans,Fira Sans Heavy
Fira Sans,Fira Sans Light
Fira Sans,Fira Sans Medium
Fira Sans,Fira Sans SemiBold
Fira Sans,Fira Sans Thin
Fira Sans,Fira Sans Two
Fira Sans,Fira Sans Ultra
Fira Sans,Fira Sans UltraLight
Liberation Sans
Noto Sans
Open Sans
Open Sans,Open Sans Condensed
Open Sans,Open Sans Condensed ExtraBold
Open Sans,Open Sans Condensed Light
Open Sans,Open Sans Condensed SemiBold
Open Sans,Open Sans ExtraBold
Open Sans,Open Sans Light
Open Sans,Open Sans SemiBold
```
