# Fremdquellen und Lizenzen

Jede übernommene Datei oder jeder abgeleitete Code wird hier eingetragen, **bevor** er ins Repo kommt. Zugelassen sind GPL, LGPL, MIT, CC-BY, CC-BY-SA und vergleichbare freie Lizenzen.

| Was | Quelle | Lizenz | Wo im Repo | geprüft am |
|---|---|---|---|---|
| Farbwerte und Verlaufsstopps als Referenz (nur Zahlen, keine Dateien übernommen) | XP.css 0.2.6 von Adam Hammad und Jordan Scales (npm `xp.css`, github.com/botoxparty/XP.css), `themes/XP/` | MIT | `tokens/luna.json` (Status `abgeglichen`) | 2026-12-21 |
| Lizenztexte GPL-2.0-or-later, CC-BY-SA-4.0 | SPDX License List Data (github.com/spdx/license-list-data) | jeweilige Lizenztexte | `LICENSES/` | 2026-12-21 |

## Eigene Werke dieses Projekts

| Was | Wo | Lizenz |
|---|---|---|
| Hintergrundbild „Luna-Wiese“ (prozedural, eigene Komposition) | `tools/make-wallpaper.py`, `src/wallpaper/XP-Meadow/` | CC-BY-SA-4.0 |
| Mauszeiger „Luna-Zeiger“ (eigene Zeichnungen) | `tools/make-cursors.py` | CC-BY-SA-4.0 |
| Farbschemata | `tools/gen-colors.py`, `src/colors/` | GPL-2.0-or-later |
| Plasma-Stil „Luna Blau“ (eigene Zeichnungen) | `tools/make-plasma-style.py`, `src/plasma-style/` | CC-BY-SA-4.0 (Grafik), Generator GPL-2.0-or-later |
| Taskleisten-Layout | `src/layout/xp-panel.js`, `scripts/apply-layout.sh` | GPL-2.0-or-later |

Element-Namen und Verhalten des Plasma-Stils und der Skript-API wurden im Quelltext von KDE Plasma 6.8.4 nachgelesen (libplasma, ksvg, plasma-desktop, plasma-workspace, kdeplasma-addons; GPL/LGPL). Übernommen wurden nur Namen und Regeln, kein Code und keine Grafik.

Nicht mitgeliefert, nur zur Laufzeit geerbt: Plasma-Stil-Teile, die wir nicht zeichnen (Knöpfe, Eingabefelder, Schieberegler …), nimmt Plasma aus dem installierten Breeze und färbt sie mit unseren Farben ein.

Nicht mitgeliefert, nur zur Laufzeit geerbt: fehlende Mauszeiger kommen aus dem auf dem System installierten Breeze-Theme (`Inherits=breeze_cursors`).

## Geplant, noch nicht übernommen

| Was | Quelle | Lizenz (zu prüfen) | Phase |
|---|---|---|---|
| Startmenü-Grundgerüst (Fork von `org.kde.plasma.kicker`) | plasma-desktop (KDE) | GPL-2.0-or-later (laut Plan; in Phase 5 an den Dateiköpfen prüfen) | 5 |
| Tahoma-Ersatz | z. B. Wine-Schriften, Noto Sans, DejaVu Sans | zu prüfen | 4–7 |

## Bewusst ausgeschlossen

Alle Dateien aus Windows XP oder einer anderen Windows-Installation sowie Kopien davon aus dem Internet (Icons, Cursor, Sounds, Schriften, Bliss-Hintergrund, Start-Button-Grafik).
