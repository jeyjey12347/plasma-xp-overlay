# plasma-xp-overlay

Ein rein benutzerseitiges Theme-Paket, das KDE Plasma 6 (CachyOS) wie Windows XP „Luna“ aussehen lässt – in den drei Varianten Blau, Olivgrün und Silber: Taskleiste unten, grüner Start-Button, zweispaltiges Startmenü, Fensterleisten in der Variantenfarbe, beige bzw. silbergraue Fensterflächen.

„Overlay“ heißt: Nichts am System wird überschrieben. Alles liegt unter `~/.local/share` bzw. `~/.config` und lässt sich zurücknehmen.

> **Stand: Phase 1** – Farbschemata (Blau, Olivgrün, Silber), Hintergrundbild „Luna-Wiese“, Mauszeiger. Fensterleisten, Taskleiste und Startmenü folgen in den nächsten Phasen.

![Farbvorschau der drei Varianten](tests/screenshots/phase1/farbvorschau-varianten.png)

## Installation

Benötigt: `python`, `librsvg`, `xorg-xcursorgen` (alle in den CachyOS-Paketquellen).

```bash
./scripts/install.sh --apply                    # bauen, installieren, aktivieren (Blau)
./scripts/install.sh --apply --variant olive    # oder: silver
./scripts/uninstall.sh --restore                # alles entfernen, vorherigen Zustand zurück
```

Ohne `--apply` wird nur installiert; aktivieren lässt sich dann auch in den Systemeinstellungen. Vor dem Aktivieren wird die aktuelle Konfiguration automatisch gesichert.

## Rechtliches in Kürze

Dieses Projekt enthält **keine** Dateien von Microsoft: keine Icons, Cursor, Sounds, Schriften, kein Bliss-Hintergrund. Alles wird im XP-Stil neu gezeichnet bzw. synthetisiert. Siehe `CREDITS.md`.

- Code: GPL-2.0-or-later (`LICENSES/GPL-2.0-or-later.txt`)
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
