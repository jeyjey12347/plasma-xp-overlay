# plasma-xp-overlay

Ein rein benutzerseitiges Theme-Paket, das KDE Plasma 6 (CachyOS) wie Windows XP „Luna“ aussehen lässt – in den drei Varianten Blau, Olivgrün und Silber: Taskleiste unten, grüner Start-Button, zweispaltiges Startmenü, Fensterleisten in der Variantenfarbe, beige bzw. silbergraue Fensterflächen.

„Overlay“ heißt: Nichts am System wird überschrieben. Alles liegt unter `~/.local/share` bzw. `~/.config` und lässt sich zurücknehmen.

> **Stand: Phase 8** – Farbschemata (Blau, Olivgrün, Silber), Hintergrundbild „Luna-Wiese“, Mauszeiger, Plasma-Stil „Luna Blau“ (Taskleiste, Task-Knöpfe, Popups, Tooltips), grüner Start-Knopf, heller Systemabschnitt, Schrift Tahoma (freier Nachbau aus Wine), Taskleisten-Layout, Fensterrahmen „Luna Blau“ (blaue Titelleiste mit runden Ecken, XP-Knöpfe, Titel in Fira Sans Fett) und **Qt-Bedienelemente im XP-Stil** (Kvantum-Theme „Luna“: Schaltflächen, Kontrollkästchen, Felder, Reiter, Bildlaufleisten, Menüs) sowie das passende **GTK-Theme** für GTK-3- und GTK-4-Programme (ohne libadwaita). Farben und Maße von Leiste, Start-Knopf und Systemabschnitt sind an Bildschirmfotos eines echten XP gemessen (`docs/DECISIONS.md`). Dazu das **zweispaltige Startmenü** wie in XP und neu ein eigenes **Icon-Theme** im XP-Stil (Ordner, Laufwerke, Papierkorb, Werkzeugleiste, Dateitypen, Infobereich; der Rest kommt aus Breeze). Für **Firefox** gibt es einen eigenen, freiwilligen Schritt (siehe Installation). Neu: **Alt-Tab** wie in XP, eigene **Klänge** (auch beim An- und Abmelden), ein **Willkommen-Bildschirm** und das globale Design „Luna (XP)“, das alles bündelt.

![Anmeldebildschirm (echtes QML mit nachgebildeten SDDM-Daten gezeichnet; freiwillig, braucht root)](tests/screenshots/phase8/anmeldung.png)

![Fensterwechsler (Alt-Tab; echtes QML mit nachgebildeten KWin-Modulen gezeichnet, kein Plasma-Screenshot)](tests/screenshots/phase7/fensterwechsler.png)

![Willkommen-Bildschirm nach dem Anmelden (echtes QML, kein Plasma-Screenshot)](tests/screenshots/phase7/willkommen.png)

![Startmenü mit den eigenen Symbolen (echtes QML, mit nachgebildeten Plasma-Modulen gezeichnet, kein Plasma-Screenshot; Kate, Discover, Gwenview, Okular: Breeze)](tests/screenshots/phase6/startmenue-blue.png)

![Übersicht der eigenen Symbole (gezeichnete Vorschau)](tests/screenshots/phase6/symbole.png)

![Zweispaltiges Startmenü mit „Alle Programme“ (echtes QML, mit nachgebildeten Plasma-Modulen gezeichnet, kein Plasma-Screenshot; Symbole: Breeze)](tests/screenshots/phase5/alle-programme-blue.png)

![Firefox-Stil (nachgebautes Fenster in Chromium mit der echten CSS-Datei, kein Firefox-Screenshot)](tests/screenshots/phase4b/firefox-blue.png)

![Qt-Bedienelemente mit dem Kvantum-Theme Luna (mit echtem Kvantum gezeichnet, kein Plasma-Screenshot)](tests/screenshots/phase4/qt-fenster-blue.png)

![GTK-Programme mit dem Theme Luna (mit echtem GTK 3 gezeichnet, kein Plasma-Screenshot)](tests/screenshots/phase4/gtk3-zustaende-blue.png)

![Taskleiste mit Start-Knopf, Systemabschnitt und Kalender-Popup (gezeichnete Vorschau, kein Plasma-Screenshot)](tests/screenshots/phase2b/taskleiste-blue.png)

![Farbvorschau der drei Varianten](tests/screenshots/phase1/farbvorschau-varianten.png)

## Installation

Benötigt: `python`, `librsvg`, `xorg-xcursorgen` (alle in den CachyOS-Paketquellen). Für die XP-Bedienelemente in Qt-Programmen zusätzlich `kvantum` – ohne bleibt der Qt-Stil unverändert.

```bash
./scripts/install.sh --apply                    # bauen, installieren, aktivieren (Blau)
./scripts/install.sh --apply --variant olive    # oder: silver
./scripts/apply-layout.sh --apply --replace     # Taskleiste im XP-Aufbau (ersetzt vorhandene Leisten)
./scripts/uninstall.sh --restore                # alles entfernen, vorherigen Zustand zurück
```

Firefox (freiwillig, eigenes Skript; Firefox vorher schließen):

```bash
./scripts/firefox-theme.py             # zeigt nur, was passieren würde
./scripts/firefox-theme.py --apply     # einrichten (sichert vorher)
./scripts/firefox-theme.py --remove    # zurücknehmen
```

Erst im Testkonto ausprobieren. `apply-layout.sh` ohne `--apply` ist ein Probelauf; ohne `--replace` legt es die Leiste nur an, wenn unten noch keine ist.

Ohne `--apply` wird nur installiert; aktivieren lässt sich dann auch in den Systemeinstellungen. Vor dem Aktivieren wird die aktuelle Konfiguration automatisch gesichert.

## Rechtliches in Kürze

Dieses Projekt enthält **keine** Dateien von Microsoft: keine Icons, Cursor, Sounds, Schriften, kein Bliss-Hintergrund, kein Windows-Logo. Alles wird im XP-Stil neu gezeichnet bzw. synthetisiert; die Schrift „Tahoma“ ist der freie Nachbau des Wine-Projekts (LGPL). Siehe `CREDITS.md`.

- Code: GPL-2.0-or-later (`LICENSES/GPL-2.0-or-later.txt`)
- Schrift-Nachbau Tahoma (Wine): LGPL-2.1-or-later (`LICENSES/LGPL-2.1-or-later.txt`); abgezweigter KDE-Code: GPL-2.0-or-later bzw. LGPL-2.0-or-later
- Eigene Grafiken: CC-BY-SA-4.0 (`LICENSES/CC-BY-SA-4.0.txt`)

## Prüfen und Testen

```bash
./scripts/check-env.sh                # prüft Versionen, schreibt docs/ENVIRONMENT.md (ändert nichts)
./scripts/backup-config.sh            # sichert deine aktuelle Plasma-Konfiguration
./scripts/restore-config.sh --list    # zeigt vorhandene Sicherungen
./tests/test-backup-restore.sh        # testet Sicherung/Wiederherstellung in einem Test-Home
./tests/test-install.sh               # testet Installation/Deinstallation in einem Test-Home
python3 tests/test-gen-colors.py      # prüft Farbschemata inkl. Kontrasten
python3 tools/check-tokens.py         # prüft tokens/luna.json
python3 tests/test-check-tokens.py    # testet den Token-Prüfer
python3 tests/test-plasma-style.py    # prüft den Plasma-Stil (Elemente, Kontraste, mit PySide6 auch Qt)
python3 tests/test-kvantum.py         # prüft das Kvantum-Theme (Qt)
python3 tests/test-gtk.py             # prüft das GTK-Theme (mit PyGObject/Xvfb auch echte Pixel)
./tests/test-layout.sh                # testet Taskleisten-Layout und apply-layout.sh
python3 tests/test-plasmoids.py       # prüft XP-Taskleiste und XP-Startmenü (mit qmllint auch QML-Syntax)
python3 tests/test-firefox.py         # prüft Firefox-Stil und -Skript in künstlichen Profilen
python3 tests/test-icons.py           # prüft das Icon-Theme (mit PySide6/PyGObject auch mit Qt und GTK)
python3 tests/test-lookandfeel.py     # prüft Alt-Tab, Willkommen-Bildschirm, Klänge und globales Design
python3 tests/test-sddm.py            # prüft Anmeldebildschirm und sddm-theme.sh (vorher ./tools/build.sh)
python3 tests/test-startmenu.py       # bedient das Startmenü mit nachgebildeten Plasma-Modulen (braucht PySide6)
```

Sicherungen liegen in `~/.local/share/plasma-xp-overlay/backup-<datum>/`.

## Anmeldebildschirm (freiwillig, braucht root)

Als einziger Teil liegt er außerhalb deines Benutzerordners, deshalb macht `install.sh` ihn nicht mit. Voraussetzung ist SDDM.

```bash
./tools/build.sh
./scripts/sddm-theme.sh                 # Probelauf: zeigt genau, was angelegt würde
./scripts/sddm-theme.sh --preview       # ansehen, ohne etwas zu ändern
sudo ./scripts/sddm-theme.sh --apply    # einrichten
sudo ./scripts/sddm-theme.sh --remove   # wieder entfernen
```

Angelegt werden nur `/usr/share/sddm/themes/luna-sddm/` und `/etc/sddm.conf.d/zz-plasma-xp-overlay.conf`; vorhandene Dateien bleiben, wie sie sind.
Klappt die Anmeldung nicht: `Strg+Alt+F3`, anmelden, `sudo rm /etc/sddm.conf.d/zz-plasma-xp-overlay.conf`, neu starten.

## Not-Aus

Wenn die Oberfläche kaputt aussieht:

1. `Strg+Alt+F3`, anmelden
2. `cd <projektordner> && ./scripts/restore-config.sh`
3. `Strg+Alt+F1` (bzw. `F2`) zurück, im Zweifel neu anmelden

`restore-config.sh` sichert vorher den aktuellen Zustand, das Zurückspielen ist also selbst wieder umkehrbar.

## Aufbau

| Ordner | Inhalt |
|---|---|
| `tokens/luna.json` | Farben, Maße, Schriften – die Quelle der Wahrheit |
| `tools/` | Generatoren und Prüfskripte |
| `src/` | die einzelnen Theme-Pakete (ab Phase 1) |
| `scripts/` | Prüfen, Sichern, Wiederherstellen, später Installieren |
| `docs/` | Umgebung, Entscheidungen, Tests |
| `tests/` | Testskripte und Screenshots je Phase |
| `packaging/` | PKGBUILD (Phase 9) |

Der vollständige Plan steht in `docs/STRUKTURPLAN.md`.
