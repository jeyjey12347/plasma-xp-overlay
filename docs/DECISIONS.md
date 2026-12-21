# Entscheidungen

Neueste oben. Jeder Eintrag: was, warum, welche Alternative verworfen wurde.

## Phase 0 – 2026-12-21

### Umgebungsprüfung als Skript statt Direktprüfung
Phase 0 wurde in einer Cloud-Sitzung ohne Zugriff auf den CachyOS-Rechner erstellt. Die Prüfbefehle aus Plan-Abschnitt 2 stecken deshalb in `scripts/check-env.sh`, das auf dem Rechner in der Plasma-Sitzung läuft und `docs/ENVIRONMENT.md` schreibt. Es liest nur und lässt Benutzer- und Rechnernamen weg, damit die Datei ins Repo darf.

### Sicherung: feste Dateiliste, Manifest mit Prüfsummen
- Die Liste steht in `scripts/backup-files.txt`, damit Sichern und Zurückspielen garantiert dieselben Pfade nutzen.
- Neben dem Plan-Minimum (`kdeglobals`, `kwinrc`, `plasmarc`, Applet-Datei, `kcminputrc`, Kvantum, GTK) werden auch `plasmashellrc`, `kdedefaults/`, `ksplashrc`, `kscreenlockerrc`, `breezerc`, `auroraerc`, `kwinrulesrc`, GTK-`colors.css`, `xsettingsd`, die Cursor-`default`-Dateien und `fontconfig/fonts.conf` gesichert – das sind die Dateien, die ein globales Design bzw. die späteren Phasen anfassen.
- `MANIFEST.tsv` merkt sich auch, welche Dateien es **nicht** gab. Nur so kann das Zurückspielen Dateien entfernen, die erst das Theme angelegt hat.

### Zurückspielen ist selbst umkehrbar
`restore-config.sh` legt vor jeder Änderung eine `pre-restore`-Sicherung an. Dateien werden nur entfernt, wenn sie nachweislich darin liegen. Ohne Angabe wird die neueste Sicherung gewählt, die **keine** `pre-restore`-Sicherung ist – sonst würde ein zweiter Aufruf das erste Zurückspielen rückgängig machen.

### plasmashell wird beim Zurückspielen angehalten
plasmashell hält die Panel-Konfiguration im Speicher und kann `plasma-org.kde.plasma.desktop-appletsrc` beim Beenden überschreiben. Darum: `systemctl --user stop plasma-plasmashell`, Dateien zurück, wieder starten. Abschaltbar mit `--no-restart`.

### Symlinks bleiben erhalten
Wer Dotfiles per Symlink verwaltet (z. B. GNU Stow), behält die Links: gesichert wird der Inhalt, zurückgeschrieben wird durch den Link in dessen Ziel.

### Skripte verweigern root
Gesichert wird immer die Konfiguration des angemeldeten Benutzers. Mit `sudo` gestartet würde stattdessen `/root` gesichert – ein stiller Fehler, der im Notfall auffallen würde.

### Lizenztexte aus SPDX
`LICENSES/` enthält die Texte aus der SPDX License List, Dateinamen nach SPDX-Kennung (REUSE-kompatibel).
