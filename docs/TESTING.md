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
| Startmenü | `python3 tests/test-startmenu.py` | führt das echte Menü mit nachgebildeten Plasma-Modulen aus (braucht PySide6, sonst `QT_PYTHON=…`): Inhalt beider Spalten, Öffnen/Schließen, Tastatur, Maus, Untermenüs, Kontextmenü, Suche, Einstellungen, fehlende Programme, Farben; `--preview DATEI.png` zeichnet es. Startet nichts und beendet keine Sitzung |
| Taskleisten-Layout | `./tests/test-layout.sh` | Plasma-Skript mit nachgebauter Skript-API (braucht `node`): Reihenfolge, 30 px, deckend, Schnellstart-Pfade, belegter Rand, `--replace`; `apply-layout.sh` mit `qdbus6`-Platzhalter: Probelauf ändert nichts, Sicherung vorher |
| Fensterdekoration | `python3 tests/test-aurorae.py` | aktuell gegenüber den Tokens, `metadata.desktop`, nur Schlüssel, die Aurorae 6.8.4 liest, Titelhöhe/Rahmen/Knöpfe = Tokens, alle Rahmen- und Knopf-Elemente, keine 1-px-Streifen in gestreckten Teilen, unterer Teil hält 4 px aus, Kontrast des Titels; mit PySide6 zusätzlich Qt-SVG-Prüfung und Pixelprüfung der Knöpfe (weißer Rand, weißes Zeichen, Zustände verschieden, Schließen rot) |
| Qt-Stil (Kvantum) | `python3 tests/test-kvantum.py` | aktuell gegenüber den Tokens, nur Sektionen und Schlüssel, die Kvantum 1.1.9 liest, jede Sektion selbst festgelegt, jedes angefragte Element vorhanden (sonst nimmt Kvantum die dunkle Standardgrafik), Palette = Farbschema LunaBlue, Kontraste; mit PySide6 zusätzlich Qt-SVG-Prüfung und Pixelprüfung (Knopfrand, oranger Hover, grünes Häkchen, Bildlaufknopf, Reiter, Menü, Tooltip) |
| Vorschau Fensterdekoration | `python3 tools/preview-aurorae.py [--variant …] [--title-font-file …]` | zeichnet aktives und inaktives Fenster, alle Knopf-Zustände und ein maximiertes Fenster nach den Regeln von Aurorae v2 und KSvg (gezeichnete Vorschau, kein KWin-Screenshot) |
| Vorschau Plasma-Style | `python3 tools/preview-plasma-style.py [--variant …]` | zeichnet Taskleiste, Popup, Tooltips und alle vier Ränder nach KSvg-Regeln mit Qt (PySide6) – gezeichnete Vorschau, kein Plasma-Screenshot |
| Qt-SVG | `python3 tools/qt-svg-check.py <ordner>` | rendert SVGs mit Qt (wie Plasma/KWin) und meldet Warnungen |
| GTK-Theme | `python3 tests/test-gtk.py` | aktuell gegenüber den Tokens, alle Bilder da und benutzt, jede Regel mit Vorrang, Kontraste; mit PyGObject liest zusätzlich echtes GTK 3/4 die Dateien, mit Xvfb auch Pixelprüfung (Knopfhöhe, Rand, Hover, Häkchen, Fortschrittsblöcke) |
| Symbole | `python3 tests/test-icons.py` | aktuell, `index.theme`, Aliase, alle Namen aus Plan, Startmenü, Dolphin-Seitenleiste und Infobereich, keine ungewollte Übernahme fremder Namen, nur Qt-sichere SVG-Mittel; mit PySide6 (`QT_PYTHON=…`) zeichnet und sucht zusätzlich Qt, mit PyGObject (`GI_PYTHON=…`) GTK 4 |
| Alt-Tab, Klänge, Willkommen, globales Design | `python3 tests/test-lookandfeel.py` | Pakete aktuell; `defaults` und `install.sh` stellen dasselbe ein; alle Klangnamen von Plasma, WAV-Format, Lautstärke, kein Knacken; mit PySide6 laufen Fensterwechsler (Tasten, Maus, 0–30 Fenster) und Willkommen-Bildschirm in vier Größen. `--preview ORDNER` zeichnet beide |
| Anmeldebildschirm | `python3 tests/test-sddm.py` | Paket; `sddm-theme.sh` in einem künstlichen Wurzelverzeichnis (ändert nichts Fremdes, Rücknahme, Vorrang anderer Dateien); mit PySide6 wird die echte Oberfläche bedient: Kennwort, Fehler, Benutzerwechsel, Sitzung, Ausschalten, sechs Bildschirmgrößen. `--preview ORDNER` zeichnet drei Bilder |
| Frische Installation und Deinstallation | `python3 tests/test-package.py` | Paketinhalt; einrichten, aktivieren, Variante wechseln, entfernen – einmal mit leerem Home, einmal mit vorhandener Konfiguration. Danach ist jede Datei wie vorher |
| Vorschau Symbole | `python3 tools/preview-icons.py` | zeichnet eine Übersicht aller Symbole mit Qt (PySide6) |
| Firefox | `python3 tests/test-firefox.py` | Stil aktuell, nur normale Fenster, Kontraste; `firefox-theme.py` in künstlichen Profilen: Probelauf, Einrichten, Upgrade, Zurücknehmen (Profil danach wie vorher), fremde Dateien, laufendes Firefox, mehrere Profile. Prüft **nicht**, ob Firefox jede Regel anwendet |
| Vorschau Firefox | `node tools/preview-firefox.js [DATEI.png] [FARBE]` | nachgebautes Browserfenster in Chromium (braucht playwright), kein Firefox-Screenshot |
| Installieren/Entfernen | `./tests/test-install.sh` | Manifest, Upgrade, Aktivieren (mit Platzhaltern statt Plasma-Befehlen; der Zeiger-Platzhalter sucht wie Plasma 6.8.4), Upgrade vom alten Zeiger-Ort, Kvantum-Theme und Qt-Stil (mit und ohne installiertes Kvantum), GTK-Theme (mit und ohne Plasmas Dienst), fremde Dateien bleiben, `--restore` |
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

## Phase 3 – Abnahme im Testbenutzer `xptest` (Fensterrahmen)

1. `git pull`, dann `./tests/test-install.sh` → „0 fehlgeschlagen“.
2. `./scripts/install.sh --apply` – setzt zusätzlich Fensterdekoration, Knopf-Anordnung, Rahmengröße „Klein“ und die Titelschrift. KWin lädt sofort neu; falls nicht: ab- und wieder anmelden.
3. Prüfen (Skalierung 120 %, dann 100 % und 150 %):
   - Dolphin, Kate, Konsole, Systemeinstellungen: blaue Titelleiste mit runden Ecken oben, links Programmsymbol, weißer fetter Titel, rechts drei Knöpfe (Minimieren, Maximieren, rotes Schließen).
   - Maus über den Knöpfen: heller; gedrückt halten: dunkler.
   - Zweites Fenster anklicken: das erste wird blassblau, Titel hellblau.
   - Maximieren: Titelleiste ohne Rand und Ecken, Knopf zeigt „Wiederherstellen“ (zwei Fenster). Doppelklick auf den Titel stellt wieder her.
   - Systemeinstellungen → Fensterverwaltung → Fensterdekorationen zeigt „Luna Blau (XP-Stil)“; Systemeinstellungen → Text und Schriftarten → Fenstertitel zeigt „Fira Sans 10, fett“.
   - Rahmen links, rechts, unten: 3 px, Fenster lassen sich daran in der Größe ändern.
4. Screenshots: `spectacle -b -n -o tests/screenshots/phase3/plasma-fenster.png`, dazu eines mit maximiertem Fenster.
5. Zurück: `./scripts/restore-config.sh <Sicherung>` (Name steht in der Ausgabe von Schritt 2).

Gezeichnete Vorschau dazu: `tests/screenshots/phase3/` (Titel dort in Fira Sans Fett aus dem npm-Paket `@fontsource/fira-sans`, OFL – nur zum Zeichnen, nicht im Repo).

## Phase 4a – Abnahme im Testbenutzer `xptest` (Qt-Programme, Kvantum)

1. Kvantum installieren (root, selbst ausführen): `sudo pacman -S kvantum`
2. `git pull`, dann `./tests/test-install.sh` → „0 fehlgeschlagen“.
3. `./scripts/install.sh --apply` – setzt zusätzlich Kvantum-Theme „Luna“ und den Qt-Stil „kvantum“. Ohne Kvantum erscheint nur ein Hinweis.
4. Offene Programme schließen und neu starten (der Qt-Stil wirkt nur beim Programmstart). Prüfen (Skalierung 120 %):
   - Dolphin, Kate, Systemeinstellungen, `kvantumpreview` (aus dem Paket kvantum; zeigt alle Bedienelemente): beige Flächen, Schaltflächen mit dunkelblauem Rand und hellem Verlauf, unter der Maus orange, Standard-Schaltfläche mit blauem Schein.
   - Kontrollkästchen mit grünem Häkchen, Optionsfelder mit grünem Punkt; Eingabefelder mit blaugrauem Rand; Auswahllisten mit hellblauem Pfeilknopf.
   - Bildlaufleisten 17 px, hellblau, mit Pfeilknöpfen; Reiter mit orangem Streifen am gewählten; Menüs weiß mit blauer Markierung; Tooltips hellgelb.
   - Systemeinstellungen → Farben und Designs → Anwendungs-Design zeigt „kvantum“; `kvantummanager` zeigt „Luna“ als aktives Theme.
5. Screenshots: `spectacle -a -b -n -o tests/screenshots/phase4/plasma-dolphin.png` (aktives Fenster), dazu eines von `kvantumpreview`.
6. Zurück: `./scripts/restore-config.sh <Sicherung>` (Name steht in der Ausgabe von Schritt 3).

Vorschau dazu: `tests/screenshots/phase4/` – mit echtem Kvantum 1.1.9 gezeichnet (siehe `docs/DECISIONS.md`, Phase 4a), aber nicht in einer Plasma-Sitzung.

## Phase 4a – Abnahme im Testbenutzer `xptest` (GTK-Programme)

1. `git pull`, dann `./tests/test-install.sh` und `./tests/test-backup-restore.sh` → jeweils „0 fehlgeschlagen“.
2. `./scripts/install.sh --apply` – setzt zusätzlich das GTK-Theme „Luna“.
3. GTK-Programme neu starten und prüfen (z. B. GIMP, Inkscape oder `gtk3-widget-factory`, falls vorhanden): beige Flächen, blau umrandete Schaltflächen, grüne Häkchen, hellblaue Bildlaufleisten, die immer sichtbar sind. Programme mit eigener Titelleiste: blauer Balken mit XP-Knöpfen.
4. Systemeinstellungen → Farben und Designs → Anwendungs-Design → GNOME/GTK: „Luna“ ist gewählt.
5. Zurück: `./scripts/restore-config.sh <Sicherung>`; danach steht dort wieder das vorherige Theme.

Nicht betroffen: libadwaita-Programme (siehe `docs/DECISIONS.md`).

## Phase 5 – Abnahme im Testbenutzer `xptest` (Startmenü)

1. `git pull`, dann `./tests/test-install.sh` → „0 fehlgeschlagen“.
2. `./scripts/install.sh --apply`. Fehlt der grüne Start-Knopf noch: `./scripts/apply-layout.sh --apply --replace`.
3. Ab- und wieder anmelden (Plasma lädt geänderte Widgets erst beim Neustart).
4. Prüfen:
   - Klick auf „start“ und Meta-Taste öffnen das Menü; es steht unten links direkt auf der Taskleiste, ohne Lücke und ohne zusätzlichen Rahmen.
   - Es schließt bei erneutem Klick auf „start“, bei Klick daneben und mit Escape, bleibt aber offen, wenn die Maus in ein Untermenü fährt.
   - „Alle Programme“ klappt nach rechts auf, tiefere Ebenen auch; „Zuletzt verwendete Dokumente“ zeigt Dateien.
   - Jede Zeile rechts öffnet das Richtige. „Abmelden“ und „Computer ausschalten“ zeigen erst Plasmas Rückfrage (dort abbrechen).
   - Rechtsklick auf ein Programm: Kontextmenü; „Zu Favoriten hinzufügen“ heftet es oben an.
   - Tippen sucht, Eingabe startet den ersten Treffer.
5. Screenshots: `spectacle -b -n -d 4000 -o tests/screenshots/phase5/plasma-startmenue.png` (4 Sekunden Zeit, das Menü zu öffnen), dazu eines mit „Alle Programme“.
6. Zurück: `./scripts/restore-config.sh <Sicherung>`.

Gezeichnete Vorschau dazu: `tests/screenshots/phase5/`.

## Phase 4b – Abnahme im Testbenutzer `xptest` (Firefox)

1. `git pull`, Firefox einmal starten (legt das Profil an) und ganz schließen.
2. `./scripts/firefox-theme.py` → zeigt Profil und Dateien, ändert nichts.
3. `./scripts/firefox-theme.py --apply`, dann Firefox starten.
4. Prüfen:
   - blaue XP-Fensterleiste oben, keine zweiten Fensterknöpfe in der Tab-Leiste
   - Tabs, Adressleiste (auch beim Tippen: Vorschläge lesbar), farbige Knöpfe, Lesezeichenleiste
   - Rechtsklick-Menü und Hauptmenü ☰ lesbar, Häkchen sichtbar
   - privates Fenster sieht normal aus (dunkel)
5. Version aus `about:support` in `DECISIONS.md` notieren. Screenshot: `spectacle -a -b -n -d 4000 -o tests/screenshots/phase4b/plasma-firefox.png`.
6. Firefox schließen, `./scripts/firefox-theme.py --remove` → wieder wie vorher.

Sieht Firefox kaputt aus: schließen und `./scripts/firefox-theme.py --remove`.

## Phase 6 – Abnahme im Testbenutzer `xptest` (Symbole)

1. `git pull`, dann `./tests/test-install.sh` → „0 fehlgeschlagen“.
2. `./scripts/install.sh --apply`, danach ab- und wieder anmelden.
3. Prüfen:
   - Startmenü: rechts eigene Symbole in jeder Zeile.
   - Dolphin: Seitenleiste (Persönlicher Ordner, Dokumente, Musik, Bilder, Papierkorb, Festplatte) und Werkzeugleiste (grüne Pfeile).
   - Papierkorb leer und voll; Ordner, Text-, Bild-, Ton-, Video- und Zip-Dateien.
   - Infobereich: Lautstärke, Netzwerk und Akku farbig, die übrigen Symbole weiß und lesbar.
   - Systemeinstellungen: Seiten haben weiterhin **verschiedene** Symbole.
   - Ein GTK-Programm (falls vorhanden) zeigt dieselben Ordner.
4. Screenshot: `spectacle -a -b -n -d 4000 -o tests/screenshots/phase6/plasma-dolphin.png`.
5. Zurück: `./scripts/restore-config.sh <Sicherung>`.

Gezeichnete Vorschau dazu: `tests/screenshots/phase6/`.

## Phase 7 – Abnahme im Testbenutzer `xptest` (Alt-Tab, Klänge, Willkommen)

1. `git pull`, dann `./tests/test-install.sh` → „0 fehlgeschlagen“.
2. `./scripts/install.sh --apply`, danach ab- und wieder anmelden.
3. Prüfen:
   - Anmelden: blauer Willkommen-Bildschirm mit laufendem Balken, dazu der Anmeldeklang. Abmelden: Abmeldeklang.
   - Alt+Tab halten: beiger Kasten, blauer Rahmen um das gewählte Symbol, Titel darunter. Loslassen wechselt. Auch rückwärts (Alt+Umschalt+Tab), mit Pfeiltasten und Maus.
   - Alt+Tab ohne offenes Fenster und mit mehr als 21 Fenstern.
   - Systemeinstellungen → Klänge: „Luna (XP)“ gewählt, Hörproben spielen.
   - Systemeinstellungen → Globales Design: „Luna (XP)“ mit Vorschaubild.
   - Taskleiste ist unverändert.
4. Willkommen-Bildschirm ohne Abmelden ansehen: `ksplashqml --test org.xpoverlay.luna` (Esc oder Klick beendet).
5. Screenshot: Alt+Tab halten, `spectacle -f -b -n -d 4000 -o tests/screenshots/phase7/plasma-alttab.png` vorher starten.
6. Zurück: `./scripts/restore-config.sh <Sicherung>`.

Klänge stören? Nur das An- und Abmelden: Systemeinstellungen → Benachrichtigungen → Plasma-Arbeitsbereich. Alle: Systemeinstellungen → Klänge.

## Phase 8 – Abnahme (Anmeldebildschirm, braucht root)

Gilt für den ganzen Rechner, nicht nur für `xptest`. Vorher prüfen, dass `Strg+Alt+F3` eine Textanmeldung zeigt (zurück mit `Strg+Alt+F1` oder `F2`).

1. `./tools/build.sh`, dann `./scripts/sddm-theme.sh` (Probelauf) und `./scripts/sddm-theme.sh --preview`.
2. `sudo ./scripts/sddm-theme.sh --apply`, dann abmelden.
3. Prüfen: eigener Name und `xptest` in der Liste, Kennwortfeld sofort bereit, falsches Kennwort → gelbe Sprechblase, richtiges Kennwort → Anmeldung, Pfeiltasten wechseln den Benutzer, Sitzung unten rechts, Ausschalten-Dialog öffnen und abbrechen, Umlaute und Sonderzeichen im Kennwort.
4. Einmal neu starten und wieder anmelden.
5. Zurück: `sudo ./scripts/sddm-theme.sh --remove`.

## Phase 9 – Abnahme (Paket, sauberer Testbenutzer)

Den Testbenutzer neu anlegen (root) oder `xptest` vorher mit `./scripts/uninstall.sh --restore` aufräumen.

1. Im eigenen Konto: `cd packaging && makepkg -si`, danach `git restore PKGBUILD` (makepkg trägt dort die Version ein).
2. Als Testbenutzer in Plasma: `plasma-xp-overlay install --apply`, dann `plasma-xp-overlay layout --apply --replace`, ab- und anmelden, umsehen.
3. `plasma-xp-overlay uninstall --restore`, ab- und anmelden: Plasma sieht aus wie vorher, auch die Taskleiste.
4. Im eigenen Konto: `sudo pacman -R plasma-xp-overlay-git`.

## Abnahme Olivgrün und Silber

1. `./scripts/install.sh --apply --variant olive`, dann ab- und wieder anmelden.
2. Ansehen: Leiste, Kalender, Startmenü mit „Alle Programme“, aktives und inaktives Fenster, Dolphin, ein GTK-Programm, Alt-Tab. Alles in Oliv, nichts in Blau; Start-Knopf bleibt grün.
3. Dasselbe mit `--variant silver`: Schrift in Titel und Leiste schwarz.
4. Falls Firefox eingerichtet ist: Firefox schließen, `./scripts/firefox-theme.py --apply --variant silver`.
5. Zurück zu Blau: `./scripts/install.sh --apply --variant blue`, ab- und wieder anmelden.
6. Screenshots: `spectacle -b -n -o tests/screenshots/varianten/plasma-<farbe>.png`

## Testmatrix (ab Phase 1)

- Skalierung **120 % (Hauptfall: Laptop 1920×1080, Faktor 1,2)**, dazu 100 % und 150 %
- ein Monitor (Laptop); zwei Monitore nur, falls einer angeschlossen wird
- jede Variante: Blau, Olivgrün, Silber (Blau zuerst abnehmen, dann die beiden anderen)
- Hell/Dunkel-Schalter darf das Theme nicht zerstören (Theme ist bewusst nur hell)
- KDE-Apps: Dolphin, Kate, Konsole, Systemeinstellungen
- GTK: Firefox (genau: Tabs, Symbolleiste, Menüs, Dialoge, Fensterleiste), übrige GTK-Programme „passend genug“
- Flatpak: derzeit nicht installiert, entfällt. Falls später genutzt: sieht Benutzer-Themes nicht automatisch – dokumentieren

## Einzeltests je Schicht

`plasmoidviewer`, `plasmawindowed`, Kvantum-Vorschau, `kcmshell6 kcm_kwindecoration`, `kcmshell6 colors`, `kcmshell6 cursortheme`.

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
