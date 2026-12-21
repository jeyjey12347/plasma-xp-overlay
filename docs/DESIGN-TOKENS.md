# Design-Tokens

Die Quelle der Wahrheit ist `tokens/luna.json`. Diese Seite erklärt das Format; die Werte selbst stehen nur in der JSON-Datei, damit es keine zwei Stände gibt.

## Status

Alle Werte sind **Startwerte** aus dem Strukturplan (Abschnitt 5), aus dem Gedächtnis geschätzt. Bevor in Phase 1 daraus `.colors`, Kvantum- und GTK-Dateien generiert werden, gleichen wir sie gegen eine Referenzskizze oder einen eigenen Screenshot von dir ab.

Werte mit `"status": "ungeprueft"` stehen nicht im Plan, sondern wurden in Phase 0 ergänzt, weil die Generatoren sie brauchen werden (z. B. Hintergrund von Listen, deaktivierter Text, Button-Kontur).

## Aufbau von `luna.json`

| Abschnitt | Form | Beispiel |
|---|---|---|
| `colors` | `{ "value": "#RRGGBB", "use": "…" }` | `window.background` |
| `gradients` | `{ "direction": "vertical", "stops": [{ "offset": 0..1, "color": "#RRGGBB" }] }` | `titlebar.active` |
| `metrics` | `{ "value": Zahl, "unit": "px" }` | `titlebar.height` |
| `fonts` | `{ "family_chain": [...], "size_pt": …, "weight": … }` | `font.ui` |

Schlüssel, die mit `_` beginnen, sind Kommentare.

## Prüfen

```bash
python3 tools/check-tokens.py
```

Prüft Hex-Format, Verlaufsstopps (aufsteigend, 0..1), positive Maße, Pflicht-Tokens und dass jede Schriftkette mit einer generischen Familie endet. Ob die Farben richtig *aussehen*, prüft es nicht.

## Offene Punkte

- Verlaufsrichtung und Stopp-Positionen sind geschätzt (gleichmäßig verteilt).
- Der Start-Button-Verlauf ist im Plan als „grün → hellgrün“ angegeben; ob hell oben oder unten liegt, klären wir an der Referenz.
- Schriften: Tahoma und Trebuchet MS stehen nur als „falls legal vorhanden“ vorn in der Kette; mitgeliefert werden sie nie.
