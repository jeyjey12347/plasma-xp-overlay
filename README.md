# plasma-xp-overlay

KDE Plasma 6 (CachyOS, Arch) im Stil von Windows XP „Luna“: Taskleiste mit grünem Start-Knopf, zweispaltiges Startmenü, blaue Titelleisten, beige Fenster, eigene Symbole, Klänge und Mauszeiger.

„Overlay“ heißt: Nichts am System wird überschrieben. Alles liegt in deinem Benutzerordner und lässt sich zurücknehmen. Ausnahme ist nur der freiwillige Anmeldebildschirm.

![Startmenü mit den eigenen Symbolen (Kate, Discover, Gwenview, Okular: Breeze)](tests/screenshots/phase6/startmenue-blue.png)

| Alt-Tab | Anmeldebildschirm |
|---|---|
| ![Fensterwechsler](tests/screenshots/phase7/fensterwechsler.png) | ![Anmeldebildschirm](tests/screenshots/phase8/anmeldung.png) |

| Qt-Programme | GTK-Programme |
|---|---|
| ![Qt-Bedienelemente](tests/screenshots/phase4/qt-fenster-blue.png) | ![GTK-Bedienelemente](tests/screenshots/phase4/gtk3-zustaende-blue.png) |

| Taskleiste und Kalender | Symbole |
|---|---|
| ![Taskleiste](tests/screenshots/phase2b/taskleiste-blue.png) | ![Eigene Symbole](tests/screenshots/phase6/symbole.png) |

| Olivgrün | Silber |
|---|---|
| ![Olivgrün](tests/screenshots/varianten/desktop-olive.png) | ![Silber](tests/screenshots/varianten/desktop-silver.png) |

Alle Bilder sind gezeichnete Vorschauen aus den echten Theme-Dateien, keine Bildschirmfotos einer Plasma-Sitzung.

## Was dabei ist

| Teil | Blau, Olivgrün, Silber |
|---|---|
| Farbschema, Taskleiste, Popups, Startmenü | je Farbe eigen |
| Fensterrahmen, Qt- und GTK-Bedienelemente, Alt-Tab, Firefox | je Farbe eigen |
| Symbole, Mauszeiger, Klänge, Hintergrundbild, grüner Start-Knopf, Willkommen- und Anmeldebildschirm | in allen Farben gleich |

In Olivgrün und Silber sind Startmenü, Popups, Fensterknöpfe in der Leiste und der Bereich um die Uhr geschätzt, dafür gab es keine frei lizenzierte Vorlage.

**Grenzen:** Programme mit libadwaita (neuere GNOME-Programme) behalten ihr eigenes Aussehen. Schrift, Symbole und Klänge sind freie Nachbauten oder Eigenes und gleichen dem Original nur. Geprüft mit Plasma 6.8.4; ein Plasma-Update kann einzelne Teile verändern.

## Installation

**Zuerst in einem Testkonto ausprobieren.** Es gibt zwei gleichwertige Wege.

### Als Paket

```bash
git clone https://github.com/jeyjey12347/plasma-xp-overlay.git
cd plasma-xp-overlay/packaging
makepkg -si
git restore PKGBUILD        # makepkg trägt dort die Version ein; das würde das nächste „git pull“ stören
```

Das Paket legt das Theme nur bereit. Aktivieren, als normaler Benutzer:

```bash
plasma-xp-overlay install --apply
plasma-xp-overlay layout --apply --replace      # Taskleiste im XP-Aufbau; ersetzt vorhandene Leisten
```

`plasma-xp-overlay --help` zeigt alle Befehle.

### Aus dem Ordner

Benötigt `python`, `librsvg` und `xorg-xcursorgen`; für die Bedienelemente in Qt-Programmen zusätzlich `kvantum`.

```bash
./scripts/install.sh --apply                    # bauen, installieren, aktivieren
./scripts/apply-layout.sh --apply --replace     # Taskleiste im XP-Aufbau; ersetzt vorhandene Leisten
```

Danach einmal ab- und wieder anmelden. Vor jedem Aktivieren wird die aktuelle Konfiguration gesichert. Ohne `--apply` wird nur installiert bzw. nur gezeigt, was passieren würde.

### Farbe wechseln

```bash
./scripts/install.sh --apply --variant olive     # Olivgrün
./scripts/install.sh --apply --variant silver    # Silber
./scripts/install.sh --apply --variant blue      # zurück zu Blau
```

Danach ab- und wieder anmelden. Firefox wird getrennt umgestellt: `./scripts/firefox-theme.py --apply --variant olive`. Im Paket heißen die Befehle `plasma-xp-overlay install` und `plasma-xp-overlay firefox` mit denselben Optionen.

### Firefox (freiwillig, Firefox vorher schließen)

```bash
./scripts/firefox-theme.py             # zeigt nur, was passieren würde
./scripts/firefox-theme.py --apply     # einrichten (sichert vorher)
./scripts/firefox-theme.py --remove    # zurücknehmen
```

Im Paket: `plasma-xp-overlay firefox`.

### Anmeldebildschirm (freiwillig, braucht root)

Als einziger Teil liegt er außerhalb deines Benutzerordners, deshalb macht `install.sh` ihn nicht mit. Voraussetzung ist SDDM.

```bash
./tools/build.sh
./scripts/sddm-theme.sh                 # Probelauf: zeigt genau, was angelegt würde
./scripts/sddm-theme.sh --preview       # ansehen, ohne etwas zu ändern
sudo ./scripts/sddm-theme.sh --apply    # einrichten
sudo ./scripts/sddm-theme.sh --remove   # wieder entfernen
```

Angelegt werden nur `/usr/share/sddm/themes/luna-sddm/` und `/etc/sddm.conf.d/zz-plasma-xp-overlay.conf`; vorhandene Dateien bleiben, wie sie sind.
Im Paket: `plasma-xp-overlay login`. Klappt die Anmeldung nicht: `Strg+Alt+F3`, anmelden, `sudo rm /etc/sddm.conf.d/zz-plasma-xp-overlay.conf`, neu starten.

## Entfernen

```bash
sudo ./scripts/sddm-theme.sh --remove   # nur falls eingerichtet
./scripts/firefox-theme.py --remove     # nur falls eingerichtet
./scripts/uninstall.sh --restore        # alles Übrige entfernen, vorherigen Zustand zurück
```

Beim Paket heißen die Befehle `plasma-xp-overlay login`, `firefox` und `uninstall` mit denselben Optionen. **Erst danach** das Paket entfernen (`sudo pacman -R plasma-xp-overlay-git`): pacman nimmt nichts zurück, was ein Benutzer aktiviert hat.

Die Sicherungen in `~/.local/share/plasma-xp-overlay/` bleiben liegen; du kannst sie von Hand löschen.

## Not-Aus

Wenn die Oberfläche kaputt aussieht:

1. `Strg+Alt+F3`, anmelden
2. `cd <projektordner> && ./scripts/restore-config.sh` (mit Paket: `plasma-xp-overlay restore`)
3. `Strg+Alt+F1` (bzw. `F2`) zurück, im Zweifel neu anmelden

`restore-config.sh` sichert vorher den aktuellen Zustand, das Zurückspielen ist also selbst wieder umkehrbar.

## Aufbau

| Ordner | Inhalt |
|---|---|
| `tokens/luna.json` | Farben, Maße, Schriften – die Quelle der Wahrheit |
| `tools/` | Generatoren und Prüfskripte |
| `src/` | die einzelnen Theme-Pakete |
| `scripts/` | Installieren, Entfernen, Sichern, Wiederherstellen |
| `docs/` | Umgebung, Entscheidungen, Tests |
| `tests/` | Testskripte und Screenshots je Phase |
| `packaging/` | PKGBUILD, Startbefehl |

Der vollständige Plan steht in `docs/STRUKTURPLAN.md`.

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
python3 tests/test-package.py         # frische Installation und Deinstallation des Pakets (vorher ./tools/build.sh)
python3 tests/test-startmenu.py       # bedient das Startmenü mit nachgebildeten Plasma-Modulen (braucht PySide6)
```

Sicherungen liegen in `~/.local/share/plasma-xp-overlay/backup-<datum>/`.

## Rechtliches in Kürze

Dieses Projekt enthält **keine** Dateien von Microsoft: keine Icons, Cursor, Sounds, Schriften, kein Bliss-Hintergrund, kein Windows-Logo. Alles wird im XP-Stil neu gezeichnet bzw. synthetisiert; die Schrift „Tahoma“ ist der freie Nachbau des Wine-Projekts (LGPL). Siehe `CREDITS.md`.

- Code: GPL-2.0-or-later (`LICENSES/GPL-2.0-or-later.txt`)
- Schrift-Nachbau Tahoma (Wine): LGPL-2.1-or-later (`LICENSES/LGPL-2.1-or-later.txt`); abgezweigter KDE-Code: GPL-2.0-or-later bzw. LGPL-2.0-or-later
- Eigene Grafiken: CC-BY-SA-4.0 (`LICENSES/CC-BY-SA-4.0.txt`)
