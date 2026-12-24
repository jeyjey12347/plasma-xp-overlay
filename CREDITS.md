# Fremdquellen und Lizenzen

Jede übernommene Datei oder jeder abgeleitete Code wird hier eingetragen, **bevor** er ins Repo kommt. Zugelassen sind GPL, LGPL, MIT, CC-BY, CC-BY-SA und vergleichbare freie Lizenzen.

| Was | Quelle | Lizenz | Wo im Repo | geprüft am |
|---|---|---|---|---|
| Farbwerte, Verlaufsstopps und Maße als Referenz (nur Zahlen, keine Dateien übernommen; die Knopfbilder `themes/XP/icon/*.svg` nur ausgemessen, nicht nachgezeichnet) | XP.css 0.2.6 von Adam Hammad und Jordan Scales (npm `xp.css`, github.com/botoxparty/XP.css), `themes/XP/` | MIT | `tokens/luna.json` (Status `abgeglichen`) | 2026-12-21, Knöpfe/Rahmen 2026-12-22, Bedienelemente 2026-12-24 |
| Farbwerte und Verlaufsstopps für Olivgrün und Silber (nur Zahlen, keine Dateien übernommen) | classic-stylesheets 2.1.3 von nielssp (npm `classic-stylesheets`, github.com/nielssp/classic-stylesheets), `themes/winxp/skins/` | MIT | `tokens/luna.json` (`variants`) | 2026-12-24 |
| Farbwerte für Fortschrittsbalken (Oliv, Silber) und Eingaberahmen (Silber), nur Zahlen | WPF von der .NET Foundation (github.com/dotnet/wpf), `PresentationFramework.Luna/Themes/` | MIT | `tokens/luna.json` (`variants`) | 2026-12-24 |
| Lizenztexte GPL-2.0-or-later, CC-BY-SA-4.0 | SPDX License List Data (github.com/spdx/license-list-data) | jeweilige Lizenztexte | `LICENSES/` | 2026-12-21 |
| Leiste `org.xpoverlay.panel` (Abzweig, Änderungen mit `XP-Overlay:` markiert) | plasma-desktop v6.8.4, `containments/panel/` – Marco Martin, Niccolò Venerandi, ivan tkachenko u. a. (KDE) | GPL-2.0-or-later; `LayoutManager.js` LGPL-2.0-or-later (laut Dateiköpfen) | `src/plasmoids/org.xpoverlay.panel/` | 2026-12-22 |
| Startmenü `org.xpoverlay.startmenu` (Abzweig von Kicker; eigener Start-Knopf in `CompactRepresentation.qml`, eigenes Menü in `Xp*.qml` und `KickerModel.qml`) | plasma-desktop v6.8.4, `applets/kicker/` – Eike Hein, Aurélien Gâteau, ivan tkachenko u. a. (KDE) | GPL-2.0-or-later (laut Dateiköpfen) | `src/plasmoids/org.xpoverlay.startmenu/` | 2026-12-22 |
| Umrisse des Schriftzugs „start“ (5 Buchstaben, geschert) | DejaVu Sans Bold (DejaVu-Projekt, auf Basis von Bitstream Vera) | Bitstream Vera (`LICENSES/Bitstream-Vera.txt`); keine Schriftdatei mitgeliefert | `src/glyphs/start.json`, `widgets/xp-startbutton.svg` | 2026-12-22 |
| Schrift „Tahoma“-Nachbau (`tahoma.ttf`, `tahomabd.ttf`) | Wine-Projekt (fonts/tahoma.sfd, tahomabd.sfd), gebaut im Debian/Ubuntu-Paket `fonts-wine` 9.0~repack-4build3 | LGPL-2.1-or-later (`LICENSES/LGPL-2.1-or-later.txt`); Quellen: Wine-Quelltext, Ordner `fonts/` | `src/fonts/wine-tahoma/` | 2026-12-22 |
| Lizenztext LGPL-2.1 | Debian `/usr/share/common-licenses/LGPL-2.1` (FSF) | Lizenztext | `LICENSES/LGPL-2.1-or-later.txt` | 2026-12-22 |
| Lizenztext LGPL-2.0 | Debian `/usr/share/common-licenses/LGPL-2` (FSF) | Lizenztext | `LICENSES/LGPL-2.0-or-later.txt` | 2026-12-22 |
| Lizenztext Bitstream Vera | Debian-Paket fonts-dejavu-core, `copyright` | Lizenztext | `LICENSES/Bitstream-Vera.txt` | 2026-12-22 |

## Eigene Werke dieses Projekts

| Was | Wo | Lizenz |
|---|---|---|
| Hintergrundbild „Luna-Wiese“ (prozedural, eigene Komposition) | `tools/make-wallpaper.py`, `src/wallpaper/XP-Meadow/` | CC-BY-SA-4.0 |
| Mauszeiger „Luna-Zeiger“ (eigene Zeichnungen) | `tools/make-cursors.py` | CC-BY-SA-4.0 |
| Farbschemata | `tools/gen-colors.py`, `src/colors/` | GPL-2.0-or-later |
| Plasma-Stil „Luna“ in Blau, Oliv, Silber (eigene Zeichnungen, inkl. Start-Knopf mit eigenem Zeichen und Systemabschnitt) | `tools/make-plasma-style.py`, `src/plasma-style/` | CC-BY-SA-4.0 (Grafik), Generator GPL-2.0-or-later |
| Taskleisten-Layout | `src/layout/xp-panel.js`, `scripts/apply-layout.sh` | GPL-2.0-or-later |
| Fensterdekoration „Luna“ in Blau, Oliv, Silber (eigene Zeichnungen: Rahmen, Titelleiste, vier Knöpfe) | `tools/make-aurorae.py`, `src/aurorae/` | CC-BY-SA-4.0 (Grafik), Generator GPL-2.0-or-later |
| Kvantum-Theme „Luna“ (eigene Zeichnungen aller Qt-Bedienelemente) | `tools/make-kvantum.py`, `src/kvantum/` | CC-BY-SA-4.0 (Grafik und Konfiguration), Generator GPL-2.0-or-later |
| GTK-Theme „Luna“ (eigene Zeichnungen, eigenes CSS) | `tools/make-gtk.py`, `src/gtk/` | CC-BY-SA-4.0 (Grafik und CSS), Generator GPL-2.0-or-later |
| Startmenü-Symbole und Farben (eigene Zeichnungen: Schlüssel, Ein/Aus-Zeichen, Pfeile, Margerite als Benutzerbild) | `tools/make-startmenu.py`, `src/plasmoids/org.xpoverlay.startmenu/contents/images/` | CC-BY-SA-4.0 (Grafik), Generator GPL-2.0-or-later |
| Icon-Theme „Luna“ (eigene Zeichnungen: Ordner, Geräte, Programme, Aktionen, Dateitypen, Meldungen, Infobereich) | `tools/make-icons.py`, `src/icons/luna-icons/` | CC-BY-SA-4.0 (Grafik), Generator GPL-2.0-or-later |
| Firefox-Stil „Luna“ (eigenes CSS, eigene Symbole) | `tools/make-firefox.py`, `src/firefox/`, `scripts/firefox-theme.py` | CC-BY-SA-4.0 (CSS und Grafik), Skripte GPL-2.0-or-later |
| Fensterwechsler, Willkommen-Bildschirm und globales Design (eigenes QML, eigene Vorschaubilder) | `tools/make-lookandfeel.py`, `src/kwin/tabbox/`, `src/look-and-feel/` | GPL-2.0-or-later, Vorschaubilder CC-BY-SA-4.0 |
| Anmelde-Theme „Luna (XP)“ für SDDM (eigenes QML, eigene Zeichnungen und Texte; enthält den Tahoma-Nachbau aus Wine, LGPL-2.1-or-later) | `tools/make-sddm.py`, `src/sddm/luna-sddm/` | GPL-2.0-or-later, Grafik CC-BY-SA-4.0 |
| Klang-Theme „Luna“ (synthetisiert, eigene Tonfolgen, keine Microsoft-Klänge) | `tools/make-sounds.py` | Klänge CC-BY-SA-4.0, Generator GPL-2.0-or-later |
| Paket und Startbefehl | `packaging/` | GPL-2.0-or-later |
| Nachbildungen der Plasma-Module für Tests | `tests/plasma_mocks.py`, `tests/mocks/` | GPL-2.0-or-later |

Die Vorschaubilder `tests/screenshots/phase5/*.png` und `tests/screenshots/phase6/startmenue-blue.png` zeigen Programmsymbole aus KDEs breeze-icons (LGPL-3.0-or-later); die Dateien selbst sind nicht im Repo.

Symbolnamen und Suchregeln des Icon-Themes wurden in kiconthemes 6.33, breeze-icons, plasma-workspace, plasma-nm, plasma-pa, powerdevil (6.8.4), kio und Dolphin nachgelesen; übernommen wurden nur Namen und Regeln. Nicht mitgeliefert, nur zur Laufzeit geerbt: alle übrigen Symbole aus dem installierten Breeze.

Element-Namen und Verhalten des Plasma-Stils und der Skript-API wurden im Quelltext von KDE Plasma 6.8.4 nachgelesen (libplasma, ksvg, plasma-desktop, plasma-workspace, kdeplasma-addons; GPL/LGPL). Außer den beiden oben genannten Abzweigen wurden daraus nur Namen und Regeln übernommen, kein Code und keine Grafik.

Nicht mitgeliefert, nur zur Laufzeit geerbt: Plasma-Stil-Teile, die wir nicht zeichnen (Knöpfe, Eingabefelder, Schieberegler …), nimmt Plasma aus dem installierten Breeze und färbt sie mit unseren Farben ein.

Nicht mitgeliefert, nur zur Laufzeit geladen: das GTK-Theme baut auf dem in GTK eingebauten Adwaita/Default auf (LGPL-2.1-or-later). Selektoren und Verhalten wurden dort und in kde-gtk-config v6.8.4 nachgelesen; übernommen wurden nur Namen und Regeln. Die Vorschaubilder `tests/screenshots/phase4/gtk*-widget-factory-blue.png` zeigen GTKs Vorführprogramm (LGPL) mit Symbolen aus adwaita-icon-theme (LGPL-3.0/CC-BY-SA-3.0).

Nicht mitgeliefert, nur benutzt: Titelschrift **Fira Sans** Fett (Carrois/Mozilla, OFL-1.1), bei CachyOS vorinstalliert; `install.sh --apply` trägt sie nur in `kdeglobals` ein. Für die gezeichnete Vorschau wurde sie aus dem npm-Paket `@fontsource/fira-sans` (OFL-1.1) geladen, aber nicht ins Repo übernommen.

Element-Namen, rc-Schlüssel und Verhalten der Fensterdekoration wurden im Quelltext von aurorae, kwin und plasma-integration v6.8.4 nachgelesen (GPL); daraus wurden nur Namen und Regeln übernommen.

Nicht mitgeliefert, nur zur Laufzeit geerbt: fehlende Mauszeiger kommen aus dem auf dem System installierten Breeze-Theme (`Inherits=breeze_cursors`).

## Geplant, noch nicht übernommen

| Was | Quelle | Lizenz (zu prüfen) | Phase |
|---|---|---|---|

## Bewusst ausgeschlossen

Alle Dateien aus Windows XP oder einer anderen Windows-Installation sowie Kopien davon aus dem Internet (Icons, Cursor, Sounds, Schriften, Bliss-Hintergrund, Start-Button-Grafik).

Sektionen, Schlüssel und Element-Namen des Kvantum-Themes wurden in Dokumentation und Quelltext von Kvantum 1.1.9 (Pedram Pourang, GPL-3.0-or-later, github.com/tsujan/Kvantum) nachgelesen; übernommen wurden nur Namen und Regeln, kein Code und keine Grafik. Kvantum selbst wird nicht mitgeliefert (Paket `kvantum`).
