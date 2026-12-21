# Tests

## Grundregel

Nie zuerst im echten Profil. Erst im zweiten Benutzerkonto oder in einer VM, dann im eigenen Profil. Vor jeder Änderung an der echten Konfiguration: `./scripts/backup-config.sh`.

## Automatische Tests

| Test | Befehl | prüft |
|---|---|---|
| Tokens | `python3 tools/check-tokens.py` | Form von `tokens/luna.json` inkl. Varianten |
| Token-Prüfer | `python3 tests/test-check-tokens.py` | dass der Prüfer kaputte Tokens wirklich ablehnt |
| Sichern/Zurückspielen | `./tests/test-backup-restore.sh` | Sicherung, Probelauf, Zurückspielen, Entfernen neu angelegter Dateien, Symlinks, `pre-restore`, Rückgängigmachen, abgelehnte Pfade mit `..` – alles in einem temporären Home, das echte Home bleibt unberührt |

Beide laufen ohne Plasma. Der Backup-Test hält plasmashell nie an (`--no-restart`).

## Phase 0 – Abnahme auf dem echten Rechner

1. `./scripts/check-env.sh` in der Plasma-Sitzung ausführen, `docs/ENVIRONMENT.md` durchsehen.
2. `./tests/test-backup-restore.sh` → „0 fehlgeschlagen“.
3. `./scripts/backup-config.sh` → Ordner unter `~/.local/share/plasma-xp-overlay/` angelegt.
4. `./scripts/restore-config.sh --dry-run` → meldet „keine“ Änderungen.
5. Im **Testbenutzer**: Farbschema in den Systemeinstellungen ändern, dann `./scripts/restore-config.sh` → altes Farbschema ist nach Neuanmeldung zurück.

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

## Nach jedem Firefox-Update (ab Phase 4b)

`userChrome.css` hängt an internen Element-Namen von Firefox. Nach einem Update: Tab-Leiste, Symbolleiste, Adressleiste, Hauptmenü und Kontextmenü ansehen; bei Fehlern `about:support` → Firefox-Version in `docs/DECISIONS.md` notieren und CSS anpassen.
