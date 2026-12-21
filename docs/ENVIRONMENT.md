# Umgebung

**Noch nicht geprüft.**

Phase 0 wurde in einer Cloud-Sitzung erstellt, die keinen Zugriff auf den CachyOS-Rechner hatte. Diese Datei wird von `scripts/check-env.sh` überschrieben, sobald das Skript auf dem Rechner in der Plasma-Sitzung läuft:

```bash
./scripts/check-env.sh
```

Bis dahin gelten alle Annahmen aus Abschnitt 2 des Strukturplans als **unbestätigt** (CachyOS, Plasma 6.x, Qt 6, Wayland, SDDM oder Plasma Login Manager, Grafiktreiber).
