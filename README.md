# plasma-xp-overlay

Ein rein benutzerseitiges Theme-Paket, das KDE Plasma 6 (CachyOS) wie Windows XP „Luna“ aussehen lässt – in den drei Varianten Blau, Olivgrün und Silber: Taskleiste unten, grüner Start-Button, zweispaltiges Startmenü, Fensterleisten in der Variantenfarbe, beige bzw. silbergraue Fensterflächen.

„Overlay“ heißt: Nichts am System wird überschrieben. Alles liegt unter `~/.local/share` bzw. `~/.config` und lässt sich zurücknehmen.

> **Stand: Phase 0** – Gerüst, Design-Tokens, Umgebungsprüfung, Sicherung/Wiederherstellung. Noch keine sichtbaren Theme-Teile.

## Rechtliches in Kürze

Dieses Projekt enthält **keine** Dateien von Microsoft: keine Icons, Cursor, Sounds, Schriften, kein Bliss-Hintergrund. Alles wird im XP-Stil neu gezeichnet bzw. synthetisiert. Siehe `CREDITS.md`.

- Code: GPL-2.0-or-later (`LICENSES/GPL-2.0-or-later.txt`)
- Eigene Grafiken: CC-BY-SA-4.0 (`LICENSES/CC-BY-SA-4.0.txt`)

## Erste Schritte (Phase 0)

```bash
./scripts/check-env.sh                # prüft Versionen, schreibt docs/ENVIRONMENT.md (ändert nichts)
./scripts/backup-config.sh            # sichert deine aktuelle Plasma-Konfiguration
./scripts/restore-config.sh --list    # zeigt vorhandene Sicherungen
./tests/test-backup-restore.sh        # testet Sicherung/Wiederherstellung in einem Test-Home
python3 tools/check-tokens.py         # prüft tokens/luna.json
python3 tests/test-check-tokens.py    # testet den Token-Prüfer
```

Sicherungen liegen in `~/.local/share/plasma-xp-overlay/backup-<datum>/`.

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
