# Tests

## Grundregel

Nie zuerst im echten Profil. Erst im zweiten Benutzerkonto oder in einer VM, dann im eigenen Profil. Vor jeder Änderung an der echten Konfiguration: `./scripts/backup-config.sh`.

## Automatische Tests

| Test | Befehl | prüft |
|---|---|---|
| Tokens | `python3 tools/check-tokens.py` | Form von `tokens/luna.json` inkl. Varianten |
| Token-Prüfer | `python3 tests/test-check-tokens.py` | dass der Prüfer kaputte Tokens wirklich ablehnt |
| Farbschemata | `python3 tests/test-gen-colors.py` | aktuell gegenüber den Tokens, vollständig, WCAG-Kontraste |
| Mauszeiger | `python3 tests/test-cursors.py` | Xcursor-Dateien (Größen, Hotspots, Frames), SVG-Zeiger (`metadata.json`), Aliase; mit PySide6 zusätzlich Qt-SVG-Prüfung |
| Plasma-Style | `python3 tests/test-plasma-style.py` | aktuell gegenüber den Tokens, alle von Plasma 6.8.4 angefragten Rahmen-Elemente, passende Teilgrößen, keine Qt-untauglichen SVG-Funktionen, Kontraste (Taskleiste, Task-Knöpfe, Popups); mit PySide6 zusätzlich Qt-SVG-Prüfung (`QT_PYTHON=<python mit PySide6>`) |
| Eigene Widgets | `python3 tests/test-plasmoids.py` | XP-Taskleiste und XP-Startmenü: Paketaufbau, Lizenzköpfe der KDE-Abzweige, `qmldir` mit Singleton, Texte aus Kickers Übersetzungskatalog, angeforderte SVG-Elemente vorhanden; mit `qmllint` (`QMLLINT=…`, z. B. `pyside6-qmllint`) zusätzlich QML-Syntax |
| Taskleisten-Layout | `./tests/test-layout.sh` | Plasma-Skript mit nachgebauter Skript-API (braucht `node`): Reihenfolge, 30 px, deckend, Schnellstart-Pfade, belegter Rand, `--replace`; `apply-layout.sh` mit `qdbus6`-Platzhalter: Probelauf ändert nichts, Sicherung vorher |
| Vorschau Plasma-Style | `python3 tools/preview-plasma-style.py` | zeichnet Taskleiste, Popup, Tooltips und alle vier Ränder nach KSvg-Regeln mit Qt (PySide6) – gezeichnete Vorschau, kein Plasma-Screenshot |
| Qt-SVG | `python3 tools/qt-svg-check.py <ordner>` | rendert SVGs mit Qt (wie Plasma/KWin) und meldet Warnungen |
| Installieren/Entfernen | `./tests/test-install.sh` | Manifest, Upgrade, Aktivieren (mit Platzhaltern statt Plasma-Befehlen; der Zeiger-Platzhalter sucht wie Plasma 6.8.4), Upgrade vom alten Zeiger-Ort, fremde Dateien bleiben, `--restore` |
| Sichern/Zurückspielen | `./tests/test-backup-restore.sh` | Sicherung, Probelauf, Zurückspielen, Entfernen neu angelegter Dateien, Symlinks, `pre-restore`, Rückgängigmachen, abgelehnte Pfade mit `..` – alles in einem temporären Home, das echte Home bleibt unberührt |

Alle laufen ohne Plasma. Der Backup-Test hält plasmashell nie an (`--no-restart`).

## Phase 0 – Abnahme auf dem echten Rechner

1. `./scripts/check-env.sh` in der Plasma-Sitzung ausführen, `docs/ENVIRONMENT.md` durchsehen.
2. `./tests/test-backup-restore.sh` → „0 fehlgeschlagen“.
3. `./scripts/backup-config.sh` → Ordner unter `~/.local/share/plasma-xp-overlay/` angelegt.
4. `./scripts/restore-config.sh --dry-run` → meldet „keine“ Änderungen.
5. Im **Testbenutzer**: Farbschema in den Systemeinstellungen ändern, dann `./scripts/restore-config.sh` → altes Farbschema ist nach Neuanmeldung zurück.

## Phase 1 – Abnahme im Testbenutzer `xptest`

1. Als `xptest` anmelden, Repo klonen: `git clone https://github.com/jeyjey12347/plasma-xp-overlay.git && cd plasma-xp-overlay`
2. `./tests/test-install.sh` → „0 fehlgeschlagen“ (baut beim ersten Mal ca. 20 s).
3. `./scripts/install.sh --apply` → Hintergrundbild, beiges Farbschema, eigene Zeiger.
4. Ansehen: Dolphin, Kate, Systemeinstellungen. Zeiger: über Text (Strich), Link (Hand), Fensterrand (Doppelpfeile), Programmstart (Sanduhr).
5. Varianten: `./scripts/install.sh --apply --no-build --variant olive` bzw. `--variant silver`.
6. Screenshot je Variante: `spectacle -b -n -o tests/screenshots/phase1/plasma-<variante>.png`
7. `./scripts/uninstall.sh --restore` → Ausgangszustand zurück (nach Neuanmeldung prüfen).

Erwartet in Phase 1: Fensterleisten bleiben noch Breeze (kommt in Phase 3), Buttons/Scrollbalken noch Breeze (Phase 4), Taskleiste noch Breeze (Phase 2).

Hinweis: Bis Commit `9d68455` landeten die Zeiger in `~/.local/share/icons`, wo Plasma sie zum Aktivieren nicht findet. Seit `796b27a` liegen sie in `~/.icons`; ein erneutes `install.sh` zieht sie automatisch um.

## Phase 2 – Abnahme im Testbenutzer `xptest`

1. Als `xptest` anmelden, im Projektordner `git pull`.
2. `./tests/test-install.sh` und `./tests/test-layout.sh` → je „0 fehlgeschlagen“.
3. `./scripts/install.sh --apply` → zusätzlich zu Phase 1 wird der Plasma-Stil „Luna Blau“ aktiv; der Mauszeiger sollte jetzt ebenfalls umschalten.
4. `./scripts/apply-layout.sh` (Probelauf), dann `./scripts/apply-layout.sh --apply --replace` → neue Taskleiste unten.
5. Prüfen:
   - Task-Knöpfe: normal, Maus darüber, aktives Fenster (eingedrückt), minimiert; Aufmerksamkeit z. B. mit `kdialog --passivepopup` oder einem Konsole-Tab mit Glocke.
   - Popups: Uhr anklicken (Kalender), Systemabschnitt öffnen, Startmenü öffnen – alles lesbar?
   - Tooltip über einem Task-Knopf.
   - Taskleiste per Rechtsklick → „Bearbeitungsmodus“ an den oberen, linken und rechten Rand ziehen.
6. Screenshots: `spectacle -b -n -o tests/screenshots/phase2/plasma-taskleiste.png`, dazu je ein Bild mit offenem Kalender und offenem Kickoff.
7. Zurück: `./scripts/restore-config.sh <backup-…-vor-layout>` bzw. `./scripts/uninstall.sh --restore`.

Erwartet in Phase 2: Fensterleisten noch Breeze (Phase 3). Start-Knopf und Systemabschnitt: siehe Phase 2b.

## Phase 2b – Abnahme im Testbenutzer `xptest` (Start-Knopf, Systemabschnitt)

1. `git pull`, dann `./tests/test-install.sh`, `./tests/test-layout.sh`, `python3 tests/test-plasmoids.py` → je „0 fehlgeschlagen“.
2. `./scripts/install.sh --apply` (installiert zusätzlich XP-Taskleiste und XP-Startmenü), dann `./scripts/apply-layout.sh --apply --replace`. In der Ausgabe darf kein „HINWEIS: … fehlt“ stehen.
3. Prüfen:
   - Grüner Start-Knopf ganz links, volle Höhe, ohne Lücke zum Bildschirmrand; heller beim Darüberfahren, dunkel solange das Menü offen ist.
   - Menü: öffnet per Klick und per Meta-Taste; Rechtsklick auf ein Programm zeigt ein Kontextmenü (prüft das `qmldir`-Singleton); deutsche Texte.
   - Task-Knöpfe mit Luft oben/unten und zwischen den Knöpfen.
   - Systemabschnitt und Uhr auf hellerem Blau mit Trennkante links, bis zum rechten Rand.
   - Schrift: Menüs, Taskleiste, Dolphin in Tahoma 8 pt (Systemeinstellungen → Text und Schriftarten zeigt „Tahoma 8“).
   - Bearbeitungsmodus: Uhr vor den Systemabschnitt ziehen, Startmenü in die Mitte ziehen → Hintergrund und Einzug passen sich an; Leiste an den linken Rand ziehen → Start-Knopf wird zum runden Zeichen.
4. Screenshots: `spectacle -b -n -o tests/screenshots/phase2b/plasma-taskleiste.png`, dazu eines mit offenem Startmenü.
5. Falls das Startmenü nur eine Fehlermeldung zeigt: Text abschreiben bzw. `journalctl --user -b | grep -i xpoverlay` und mir schicken.

Gezeichnete Vorschau dazu: `tests/screenshots/phase2b/`.

## Testmatrix (ab Phase 1)

- Skalierung **120 % (Hauptfall: Laptop 1920×1080, Faktor 1,2)**, dazu 100 % und 150 %
- ein Monitor (Laptop); zwei Monitore nur, falls einer angeschlossen wird
- jede Variante: Blau, Olivgrün, Silber (Blau zuerst abnehmen, dann die beiden anderen)
- Hell/Dunkel-Schalter darf das Theme nicht zerstören (Theme ist bewusst nur hell)
- KDE-Apps: Dolphin, Kate, Konsole, Systemeinstellungen
- GTK: Firefox (genau: Tabs, Symbolleiste, Menüs, Dialoge, Fensterleiste), übrige GTK-Programme „passend genug“
- Flatpak: derzeit nicht installiert, entfällt. Falls später genutzt: sieht Benutzer-Themes nicht automatisch – dokumentieren

## Einzeltests je Schicht

`plasmoidviewer`, `plasmawindowed`, Kvantum-Vorschau, `kcmshell6 kwindecoration`, `kcmshell6 colors`, `kcmshell6 cursortheme`.

Screenshots: `spectacle -b -n -o tests/screenshots/phaseN/<name>.png`

## Nach jedem Plasma-Update

1. `./scripts/check-env.sh` erneut ausführen, Unterschied in `docs/ENVIRONMENT.md` per `git diff` ansehen.
2. Bekannte Bruchstellen prüfen: Aurorae, Kicker-QML-Modell, Plasma-Style-SVG-IDs.
3. Abzweige mit dem neuen Original vergleichen (Plasma-Quelltext, Tag der neuen Version):
   `containments/panel/*` ↔ `src/plasmoids/org.xpoverlay.panel/contents/ui/`,
   `applets/kicker/*` ↔ `src/plasmoids/org.xpoverlay.startmenu/contents/ui/`.
   Geänderte Stellen sind mit `XP-Overlay:` markiert; den Rest aus dem Original übernehmen.

## Nach jedem Firefox-Update (ab Phase 4b)

`userChrome.css` hängt an internen Element-Namen von Firefox. Nach einem Update: Tab-Leiste, Symbolleiste, Adressleiste, Hauptmenü und Kontextmenü ansehen; bei Fehlern `about:support` → Firefox-Version in `docs/DECISIONS.md` notieren und CSS anpassen.
