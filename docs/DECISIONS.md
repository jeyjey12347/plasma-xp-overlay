# Entscheidungen

Neueste oben. Jeder Eintrag: was, warum, welche Alternative verworfen wurde.

## Abschluss ohne Versions-Tag – 2026-12-24

- **Stand:** alle Phasen und alle drei Farben sind vom Nutzer anhand der Vorschaubilder freigegeben.
- **Prüfung am Zielrechner:** Ein Bildschirmfoto vom 2026-12-24 zeigte dort noch den Stand von Phase 2, die früheren Freigaben bezogen sich also auf Vorschaubilder. Nach der Anleitung zum Upgrade auf den aktuellen Stand meldete der Nutzer für Blau: „Sieht aus wie XP“ (ohne neues Bildschirmfoto).
- **Firefox-Stil und Anmeldebildschirm am Zielrechner:** vom Nutzer bestätigt („Beides klappt“).
- **Am Zielrechner noch nicht belegt:** Olivgrün und Silber.
- **Kein Tag `v1.0`:** Das Hochladen klappte nicht, der Nutzer hat entschieden, es ohne Version zu lassen.
- **Paketversion** bleibt deshalb bei `0.9.r<Commits>.g<Commit>`. Gibt es später ein Tag `v…`, nimmt `packaging/PKGBUILD` von selbst dieses (z. B. `1.0.r0.g…`).

## Olivgrün und Silber vollständig – 2026-12-24

**Wunsch des Nutzers:** „Oliv und Silber bauen“. **Abgenommen** vom Nutzer („Oliv und Silber passen“).

- **Farbquellen:** `classic-stylesheets` 2.1.3 (nielssp, MIT) und die WPF-Themes „Luna“ aus `dotnet/wpf` (MIT). Übernommen wurden nur Farbwerte. In `tokens/luna.json` steht bei jedem Wert `abgeglichen` mit `quelle` oder `ungeprueft`.
- **Geschätzt (`ungeprueft`):** Task-Knöpfe, Popups, Systemabschnitt und Startmenü in beiden Farben, dazu in Oliv die Leiste (aus der Titelleiste abgeleitet) und die Knopfzustände „Maus darüber“ und „gedrückt“. Oliv und der Startmenü-Kopf in Silber behalten die Form der gemessenen blauen Verläufe, nur Farbton und Helligkeit sind anders. Ein XP-Bildschirmfoto in Oliv oder Silber würde diese Teile prüfbar machen.
- **Oliv, Titel und Leiste dunkler als die Quelle:** XP legte einen Schatten unter die weiße Schrift, Aurorae und die Fensterliste können das nicht. Der Verlauf ist deshalb nur so weit abgedunkelt, bis Weiß 3:1 erreicht.
- **Oliv, Markierung weiß auf `#93A070` (2,8:1) wie im Original.** Das ersetzt die Entscheidung aus Phase 1 (schwarze Schrift), weil der Nutzer „1 zu 1“ möchte. Die Tests haben dafür genau diese eine Ausnahme.
- **Silber, dunkle Schrift** in Titel, Leiste und Popups; Minimieren/Maximieren mit dunklem Zeichen und weißer Kante, Schließen weiß.
- **Namen:** Blau behält alle bisherigen Namen (`Luna`, `luna-switcher`, `org.xpoverlay.luna`), damit ein Upgrade nichts umbenennt. Neu sind `LunaOlive`/`LunaSilver` und die Zusätze `-olive`/`-silver`.
- **Startmenü:** ein Widget für alle Farben. Die Stile `luna-olive` und `luna-silver` tragen in `xp-startbutton.svg` eine unsichtbare Marke, an der das Menü seine Farben erkennt (`KSvg.Svg.hasElement`). So folgt es dem Plasma-Stil auch, wenn man ihn in den Systemeinstellungen wechselt.
- **Blau ist unverändert:** Alle erzeugten blauen Dateien sind Byte für Byte gleich geblieben; nur `XpTheme.qml` enthält jetzt alle drei Farben.
- **Nur mit Attrappen getestet:** das Umschalten; in einer echten Plasma-Sitzung ist es nicht belegt.

## Phase 9 – Paket, README, Deinstallationstest – 2026-12-24

- **Das Paket legt nur bereit** (`/usr/share/plasma-xp-overlay`, Befehl `plasma-xp-overlay`) und installiert die Themes nicht systemweit. So bleibt es ein Overlay: Jeder Benutzer aktiviert selbst, Sicherung und Rücknahme laufen über dieselben Skripte wie aus dem Projektordner.
  - **Folge:** `pacman -R` nimmt nichts zurück, was Benutzer aktiviert haben; das Paket weist darauf hin.
- **`plasma-xp-overlay-git`** statt fester Version: Es gibt keinen Versions-Tag.
- **Deinstallationstest** vergleicht das ganze Home vorher und nachher. Übrig bleiben die Sicherungen und leere Standardordner (z. B. `~/.config/gtk-4.0`), die auch Plasma anlegt.
- **Geprüft:** mit `makepkg` gebaut (Ubuntu-Container, `-d`, weil die Arch-Pakete dort fehlen), mit `pacman` in einen Testordner installiert und entfernt; der Test läuft auch mit dem Inhalt dieses Pakets.
- **Ungeprüft:** Bauen mit Abhängigkeiten auf CachyOS und die Abnahme in einem frischen Plasma-Konto. Plasma-Befehle waren im Test Attrappen.
- **Damals offen:** Olivgrün und Silber (seitdem ergänzt, siehe oben).

## Phase 8 – Anmeldebildschirm für SDDM – 2026-12-24

**Abgenommen** vom Nutzer auf dem Zielrechner („Eingerichtet und passt“).

Nachgelesen in SDDM 0.21.0 (Greeter, Konfiguration, Theme-Dateien).

- **Eigenes Skript** `scripts/sddm-theme.sh` statt eines Schritts in `install.sh`: Es ist der einzige Teil, der root braucht und für alle Benutzer gilt. Ohne Option ist es ein Probelauf. Das Skript ruft `sudo` nie selbst auf.
- **Zwei eigene Pfade, nichts Fremdes geändert:** der Theme-Ordner und `/etc/sddm.conf.d/zz-plasma-xp-overlay.conf`. SDDM liest `/usr/lib/sddm/sddm.conf.d`, dann `/etc/sddm.conf.d` (alphabetisch), zuletzt `/etc/sddm.conf`; der Wert der letzten Datei gilt. `zz-` steht deshalb hinter `kde_settings.conf` der Systemeinstellungen. Setzt eine spätere Datei das Theme, bricht das Skript mit Hinweis ab.
  - **Folge:** Solange die Datei liegt, wirkt eine Theme-Auswahl in den Systemeinstellungen nicht.
- **SDDM wird nicht neu gestartet,** das würde die laufende Sitzung beenden.
- **Alles liegt im Theme-Ordner** (Schrift, Bilder als PNG): Der Benutzer `sddm` sieht `~/.local/share` nicht. Der XP-Mauszeiger fehlt deshalb hier, er bräuchte eine weitere Änderung unter `/usr`.
- **Sicherheitsnetz:** Kann SDDM das QML nicht laden, zeigt es seine eingebaute Oberfläche. Fehler, die erst beim Bedienen auftreten, fängt es nicht ab; dafür die Bedientests.
- **Auf jedem Bildschirm** steht die Anmeldung (XP: nur auf dem ersten). SDDM meldet den Hauptbildschirm nur beim Start, ein leerer Bildschirm wäre das größere Übel.
- **Mehr als XP:** Sitzungsauswahl, Tastaturbelegung und „Anderer Benutzer“ unten rechts, weil man sich sonst aussperren könnte.

**Geprüft** im echten `sddm-greeter-qt6` 0.21.0, hier mit Qt 6.4 gebaut, unter X11 mit einem nachgebildeten Dienst: Anmelden, Fehlversuch, Benutzerwechsel, Ausschalten. Dabei fiel ein Fokusfehler auf, den die Attrappen nicht zeigten.
**Ungeprüft:** Qt 6.12 im echten Greeter, Wayland-Greeter, echte PAM-Anmeldung. Farben und Maße sind Näherungen aus dem Gedächtnis.

## Phase 7 – Alt-Tab, Klänge, Willkommen-Bildschirm, globales Design – 2026-12-24

**Abgenommen** vom Nutzer („Phase 7 passt, weiter“).

Schnittstellen nachgelesen in KWin, plasma-workspace (6.8.4), knotifications, frameworkintegration (6.33) und libcanberra 0.30.

- **Alt-Tab** (`src/kwin/tabbox/luna-switcher`): KWin sucht unter `kwin/tabbox/<Name>` und liest `kwinrc [TabBox] LayoutName`. Sieben Symbole je Zeile, höchstens drei Zeilen, dann wird gerollt. `HighlightWindows=false`, weil XP die übrigen Fenster nicht ausblendet. Fehlt das Paket, nimmt KWin seinen Standard.
- **Klänge** (`tools/make-sounds.py`): 18 eigene, beim Bauen synthetisierte Töne; keine Windows-Melodien nachgespielt.
  - **WAV statt OGA** (Abweichung vom Plan): libcanberra liest beides, WAV braucht kein ffmpeg.
  - **Kein `Inherits`:** libcanberra 0.30 verwirft das ganze Theme, wenn ein geerbtes fehlt. Dafür sind alle Namen abgedeckt, die Plasma benutzt.
  - **An- und Abmeldeklang:** Plasma hat beide ab Werk stumm. `install.sh --apply` schaltet sie in `plasma_workspace.notifyrc` ein; die Datei wird jetzt mitgesichert. „Systemklänge an/aus“ bleibt unangetastet.
- **Willkommen-Bildschirm** (`Splash.qml`): blaue Fläche, dunkle Streifen, Schriftzug, laufender Balken; kein Windows-Logo. Nur QtQuick, damit er früh in der Anmeldung lädt.
- **Globales Design** `org.xpoverlay.luna`: `install.sh --apply` ruft zuerst `plasma-apply-lookandfeel --apply` auf und setzt danach jeden Teil einzeln, weil das globale Design GTK, Klänge, Hintergrundbild vorhandener Arbeitsflächen und die Farbvarianten nicht abdeckt. Allein angewendet fehlen genau diese Teile.
  - **Leisten-Layout:** liegt bei, läuft aber nur mit `--resetLayout` bzw. dem Häkchen in den Systemeinstellungen. Dann löscht Plasma **alle** Leisten und Widgets. `install.sh` tut das nie.
  - **„Entfernen“ in den Systemeinstellungen** würde auch Dateien anderer Teile löschen; zum Entfernen `scripts/uninstall.sh` benutzen.

**Ungeprüft:** Farben des Willkommen-Bildschirms und Maße des Fensterwechslers sind Näherungen aus dem Gedächtnis, nicht an XP gemessen. Getestet ist beides mit nachgebildeten Modulen, nicht in echtem KWin/KSplash; die Klänge wurden rechnerisch geprüft, nicht angehört.

## Phase 4b – Firefox – 2026-12-24

**Abgenommen** vom Nutzer („Firefox passt, weiter“); Browser und Version sind nicht notiert.

Freigegeben vom Nutzer („Symbole passen, weiter“). Das betrifft das Bauen des Stils. In ein Profil kommt er erst, wenn der Nutzer `scripts/firefox-theme.py --apply` selbst startet; `install.sh` fasst Firefox nicht an.

- **Stil** (`tools/make-firefox.py` → `src/firefox/`): beige Leisten, XP-Registerkarten mit orangem Rand, eckige Adressleiste, weiße Menüs mit blauer Markierung, fünf Symbole aus Phase 6.
- **Private Fenster bleiben unverändert**, damit sie erkennbar sind. Ebenso senkrechte Tabs und Webseiten.
- **Eigener Ordner im Profil:** Der Stil liegt in `chrome/plasma-xp-overlay/`; `userChrome.css` enthält nur eine Ladezeile. Vorhandene `userChrome.css`/`user.js` werden nie verändert: Das Skript bricht ab und nennt die Zeilen zum Selbsteintragen.
- **Zurücknehmen:** Firefox schreibt Werte aus `user.js` dauerhaft in `prefs.js`. `--remove` setzt dort nur unsere zwei Einstellungen auf den früheren Wert zurück und nur, wenn sie noch unseren Wert haben. Deshalb muss Firefox geschlossen sein.
- **Profil:** aus `profiles.ini` (auch `~/.config/mozilla`, CachyOS-Browser, LibreWolf). Bei mehreren fragt das Skript nach, statt zu raten. `ENVIRONMENT.md` nennt bisher weder Browser noch Profil.
- **Variante:** bisher nur Blau.

**Ungeprüft:** Die Element-Namen und Variablen von Firefox stammen aus Kenntnis früherer Versionen. Weder der Quelltext der installierten Version noch ein echtes Firefox standen beim Bauen zur Verfügung. Trifft ein Name nicht zu, bleibt diese Stelle voraussichtlich beim normalen Firefox-Aussehen. Die Vorschau (`tests/screenshots/phase4b/`) ist ein nachgebautes Fenster in Chromium mit der echten CSS-Datei, kein Firefox-Screenshot.

## Phase 6 – Symbole – 2026-12-24

Freigegeben vom Nutzer („Startmenü passt weiter“).

### Aufbau

- **Eigenes Theme `luna-icons`, alles Fehlende aus Breeze.** `tools/make-icons.py` zeichnet alle Symbole selbst (leicht schräg von oben, weiche Verläufe, dunkle Kontur). Keine Microsoft-Grafik, nichts nachgezeichnet. Alle sechs Stufen aus dem Plan sind abgedeckt, dazu Werkzeugleiste (Zurück, Vorwärts, Kopieren …) und Meldungen.
- **Zwei Zeichnungen**, wo klein und groß nötig sind: 16er-Raster bis 22 px, 48er-Raster ab 23 px. Einfache Zeichen haben eine Zeichnung für alle Größen.
- **Aliase** sind Symlinks, wie bei Breeze.
- `FollowsColorScheme=true` steht im Theme, obwohl unsere Symbole feste Farben haben: KDE färbt sonst auch die geerbten einfarbigen Breeze-Symbole nicht mehr um (`KIconLoaderPrivate::createIconImage` fragt nur das aktive Theme). Auf der blauen Taskleiste wären sie dunkel.
- Ort: `~/.local/share/icons/luna-icons`. Anders als bei den Zeigern findet Plasma Symbole dort.

### Regel für neue Namen

KDE und Qt kürzen einen Namen Stück für Stück am „-“ und suchen jede Kürzung zuerst **in unserem** Theme, erst danach in Breeze (`KIconLoaderPrivate::findMatchingIcon`, kiconthemes 6.33). Ein Name nimmt also alle längeren mit:

- **`preferences-system` gibt es deshalb bewusst nicht**: Es hätte Dutzenden Seiten der Systemeinstellungen dasselbe Bild gegeben. Die Systemsteuerung im Startmenü nutzt `systemsettings`.
- Ebenso fehlen `network-wireless` (hätte Bluetooth übernommen) und `battery`.
- Wo ein übernommener Name etwas anderes bedeutet, gibt es ein eigenes Bild: Schloss (`…-locked`), Warnung (`…-limited`), „Standby gesperrt“, Ruhezustand, neuer Ordner, farbige Ordner.
- Hingenommen: Sonderordner (Git, Docker, Spiele …) sehen wie normale Ordner aus; das Akkusymbol zeigt das Energieprofil nicht mehr an (steht im Tooltip); Quelltexte zeigen das Textsymbol.

`tests/test-icons.py` bildet diese Regel nach und prüft beide Richtungen.

### Infobereich

Plasma fragt dort `…-symbolic`. Fehlt das in unserem Theme, nimmt KDE dort dieselbe Datei ohne diesen Zusatz. Lautstärke, Netzwerk und Akku sind deshalb farbig wie in XP. Übrige Symbole im Infobereich (Zwischenablage, Bluetooth …) bleiben die weißen von Breeze.

### Programme

Dolphin, Konsole, KCalc und KWrite bekommen XP-artige Symbole (Explorer, Eingabeaufforderung, Rechner, Editor). Andere Programme (Firefox, Thunderbird, Kate …) behalten ihr eigenes Zeichen.

### Aktivieren und Zurücknehmen

- `install.sh --apply` nutzt `plasma-changeicons`, das Hilfsprogramm der Systemeinstellungen, und prüft das Ergebnis. Fehlt es, schreibt das Skript `kdeglobals` direkt mit `--notify`. Danach laden laufende Programme ihre Symbole neu.
- GTK-Programme übernehmen das Theme über Plasmas Dienst kde-gtk-config.
- Sichern und Zurückspielen umfassen jetzt auch das GTK-Symbolthema (`icon-theme`). Bei älteren Sicherungen gilt der Name aus der gesicherten `kdeglobals`.
- **Kein Symbol-Cache:** `gtk-update-icon-cache` läuft nur im Test. Ein Cache im Benutzerordner stünde nicht im Manifest und würde nach einem Update neue Symbole verstecken.
- Dabei gefunden und behoben: `uninstall.sh --dry-run` brach bei vielen Dateien ab (`printf | head` mit `pipefail`).

### Geprüft und offen

Mit Qt 6.12.1 und GTK 4 gezeichnet und gesucht, dazu nach dem Umschreiben, das KDE für Farbschemas macht. Kein Plasma verfügbar, daher am echten System zu prüfen: Wechsel in laufenden Programmen, Infobereich, Dolphin bei 120 %.

## Phase 5 – Zweispaltiges Startmenü – 2026-12-24

Freigegeben vom Nutzer („ja ok dann mach weiter“), vorgezogen vor Firefox (4b) und Symbole (6).

### Aufbau

- **Eigenes Fenster statt Plasmas Popup.** Plasmas normales Widget-Popup bringt Rahmen, Innenabstand und Trennlinie mit, die nicht zu XP passen und sich nicht abschalten lassen. Das Menü ist deshalb ein `PlasmaCore.Dialog` ohne Hintergrund (`XpMenuWindow.qml`). Kicker geht für sein Vollbild-„Dashboard“ denselben Weg: Der Start-Knopf ist die „volle“ Darstellung und öffnet das Fenster selbst. Ob das Menü offen ist, steht in `kicker.menuOpen`, nicht mehr in `expanded`.
- **Daten von Kicker, Aussehen von uns.** `KickerModel.qml` ist die einzige Datei neben `main.qml`, die Kickers private Modelle kennt (wie im Plan verlangt). Bricht ein Plasma-Update die Schnittstelle, ist dort die Stelle zum Anpassen.
- **Farben und Symbole** erzeugt `tools/make-startmenu.py` aus den Tokens. Das Menü hängt damit nicht am aktiven Plasma-Stil. Schlüssel, Ein/Aus-Zeichen, grüner Pfeil und Benutzerbild (Margerite) sind eigene Zeichnungen.
- Untermenüs („Alle Programme“, zuletzt verwendete Dokumente) nutzen Kickers Listen weiter, aber weiß mit Rand und blauer Markierung.
- Entfernt, weil nicht mehr benutzt: acht QML-Dateien aus Kicker (Dashboard, Raster, altes Menü, Seitenleiste).

### Maße

Gemessen am XP-Bild des Nutzers (verkleinert, auf 800×600 zurückgerechnet, Genauigkeit etwa ±1 px): Menü 380 × 478, Kopf 64, Fuß 41, Zeilen links 40 mit Symbol 32, rechts 32 mit Symbol 24, Spaltengrenze bei 190. Unser Menü ist 480 px hoch und mindestens 380 px breit; mit deutschen Texten wird die rechte Spalte breiter (425 px insgesamt), damit „Zuletzt verwendete Dokumente“ hineinpasst. Textfarbe rechts, Orange der Linie und Außenkanten sind im Bild verwischt und deshalb Schätzwerte (Status `ungeprueft`).

### Inhalt

- Links: **Internet** = Standard-Browser, **E-Mail** = erstes installiertes Programm einer Liste (Thunderbird, Betterbird, KMail, Evolution, Geary). Plasma bietet keinen direkten Zugriff auf das Standard-Mailprogramm; die Liste steht in der Einstellung `mailApps`. Darunter angeheftete Programme („Zu Favoriten hinzufügen“ im Kontextmenü), dann die sechs meistbenutzten. Solange noch wenig benutzt wurde, füllen Standardprogramme auf, wie bei einem frischen XP.
- Rechts die Namen des deutschen XP. **Suchen** startet KFind, sonst KRunner; **Hilfe** das Hilfezentrum, sonst „Willkommen“; **Drucker** entfällt ohne Druckermodul. „Netzwerkumgebung“ und „Verbinden mit“ fehlen: Im gemessenen Bild kommen sie nicht vor.
- **Abmelden** und **Computer ausschalten** öffnen Plasmas Rückfrage; Neustart, Standby, Sperren und Benutzerwechsel stehen im Kontextmenü der beiden Knöpfe.
- Zusätzlich zu XP: Tippen startet sofort die Suche. Abgewogen gegen „genau wie XP“: ohne Tippen ist davon nichts zu sehen.

### Fettschrift

Die Fettschrift des Tahoma-Nachbaus ist kaum dicker als die normale (siehe Phase 3). Im Menü wird fetter Text deshalb zweimal gezeichnet, 0,8 px versetzt (`XpLabel.qml`). „My Recent Documents“ ist damit 123 px breit, im XP-Bild rund 126 px. Benutzername: Fira Sans Medium statt Franklin Gothic (proprietär).

### Grenzen

- Die Symbole sind bis Phase 6 die des eingestellten Themes (Breeze).
- Lange Programmlisten rollen; XP öffnete eine zweite Spalte.
- Programme lassen sich aus den Untermenüs ziehen, aus der linken Spalte nicht.
- Eigene Texte gibt es auf Deutsch und Englisch; die Kontextmenüs kommen aus Kickers Übersetzung.

### Geprüft und offen

Hier läuft kein Plasma. `tests/test-startmenu.py` führt die echten QML-Dateien mit Qt 6.12.1 (Version des Zielrechners) und nachgebildeten Plasma-Modulen aus: Öffnen/Schließen, Tastatur, Maus, Untermenüs, Kontextmenü, Suche, Pixel. Nicht damit prüfbar und am echten System zu prüfen: Lage direkt über der Leiste, Fokuswechsel durch KWin (öffnet und schließt das Menü zuverlässig?), Meta-Taste, echte Programmlisten, Leiste am oberen oder seitlichen Rand.

## Phase 4a – GTK-Programme – 2026-12-24

**Technik: GTK-Theme `Luna`** (`tools/make-gtk.py` → `src/gtk/Luna/`), installiert nach `~/.local/share/themes/Luna/`, für GTK 3 und GTK 4. Grundlage ist das in GTK eingebaute Theme; es wird per `@import` zur Laufzeit aus der GTK-Bibliothek geladen, nicht kopiert (GTK 3: `Adwaita/gtk-contained.css`, GTK 4: `Default/Default-light.css`; dessen Quelle gibt es laut GTK-Quelltext auch in 4.18, 4.20, 4.22 und im Hauptzweig). Verworfen: ein Theme ganz ohne Grundlage (jedes vergessene Bedienelement wäre unsichtbar).

**Zeichnungen** (Kästchen, Optionspunkte, Bildlaufknöpfe, Regler-Griff, Baum) kommen aus denselben Funktionen wie das Kvantum-Theme, Rahmen und Titelleiste aus denselben Farben wie die Fensterdekoration. Jedes Bild liegt auch doppelt groß bei (`-gtk-scaled`), sonst wäre es bei Skalierung unscharf.

**Eigenheiten von GTK, die das Theme berücksichtigt** (gemessen mit GTK 3.24.41 und 4.14.5):
- Jeder Selektor trägt `:not(#luna-xp)`. Das zählt wie ein ID-Selektor und gibt Vorrang vor den sehr speziellen Adwaita-Regeln. CSS eines Programms behält trotzdem Vorrang.
- **GTK malt mehrlagige `box-shadow` in umgekehrter Reihenfolge zum CSS-Standard** (letzte Lage oben; `gtkcssshadowvalue.c`, 3.24 bis 4.22). Der Generator schreibt sie wie XP.css und dreht sie beim Ausgeben um.
- Adwaita blendet gedrückte Kästchen mit `-gtk-icon-transform: scale(0)` aus; das setzen wir zurück.
- Griffrillen sind ein Verlauf mit harten Kanten; ein zentriertes Bild landet sonst auf halben Pixeln.

**Maße** wie XP: Schaltfläche 23 px, Eingabefeld, Auswahlliste und Drehfeld 21 px, Bildlaufleiste 17 px (bei Tahoma 8 pt).

**Geschätzt** (`ungeprueft`): Rand und Fläche deaktivierter Schaltflächen (`#C9C7BA`, `#F5F4EA`). Schalter und Pegelanzeigen gab es in XP nicht; sie sind nur in XP-Farben gehalten.

**Aktivieren:** wie die Systemeinstellungen über Plasmas Dienst (`org.kde.GtkConfig.setGtkTheme`, nachgelesen in kde-gtk-config v6.8.4); ist er nicht erreichbar, direkt in `settings.ini` und gsettings. `~/.config/gtk-*/gtk.css` und `colors.css` schreibt Plasma selbst, wir fassen sie nicht an. Zusätzlich `gtk-overlay-scrolling=false`, weil XP feste Bildlaufleisten hat.

**Sicherung erweitert:** Unter Wayland liest GTK gsettings (dconf). Das ist keine Datei, die sich kopieren ließe. `backup-config.sh` speichert darum `gtk-theme` und `overlay-scrolling` in `GSETTINGS.tsv`, `restore-config.sh` setzt sie zurück. Ältere Sicherungen ohne diese Liste: Theme-Name aus der gesicherten `settings.ini`, sonst Breeze.

**Fehler behoben:** `uninstall.sh --restore` nahm die neueste Sicherung `vor-install`. Nach mehrmaligem `--apply` enthielt die schon Luna. Jetzt gilt die neueste, in der noch kein Luna-Farbschema aktiv war.

**Grenzen (Abweichungen von XP):**
- **libadwaita-Programme** (neuere GNOME-Programme) ignorieren GTK-Themes. Umgehen ließe sich das nur mit CSS in `~/.config/gtk-4.0/gtk.css`; diese Datei gehört Plasma, und solche Eingriffe brechen bei Updates leicht. Deshalb nicht gemacht.
- GTK 4 hat keine Pfeilknöpfe an Bildlaufleisten mehr. Drehfeld-Knöpfe liegen nebeneinander (wie bei Kvantum).
- Programme mit eigener Titelleiste zeigen den Titel mittig, nicht links.
- GTK 2 bekommt kein Theme. Plasmas Dienst trägt „Luna“ auch in `~/.gtkrc-2.0` ein; GTK-2-Programme nehmen dann ihr eingebautes Standardaussehen.
- Symbole kommen aus dem Icon-Thema (Phase 6). Firefox übernimmt nur Teile (Phase 4b).

**Vorschau:** `tests/screenshots/phase4/gtk*.png` mit echtem GTK im Container gezeichnet, nicht in einer Plasma-Sitzung.

## Phase 4a – Qt-Programme mit Kvantum – 2026-12-24

**Technik: Kvantum-Theme `Luna`** (`tools/make-kvantum.py` → `src/kvantum/Luna/Luna.kvconfig` und `Luna.svg`), installiert nach `~/.config/Kvantum/Luna/`. Der Nutzer hat Kvantum gewählt („Nur kvantum“) und installiert das Paket `kvantum` selbst (root, Arbeitsregel 2). Verworfen: ein eigener Qt-Stil in C++ (kompilieren, an Qt-Versionen gebunden, als Benutzer schwer zu installieren) und Breeze mit unseren Farben (Formen bleiben Breeze, nicht XP).

**Format im Quelltext nachgelesen** (Kvantum 1.1.9, neuestes Tag: `doc/Theme-Config`, `doc/Theme-Making.pdf`, `style/Kvantum.cpp`, `style/rendering.cpp`, `style/themeconfig/`):
- Rahmen heißen `NAME-ZUSTAND-top|…|bottomright`, Flächen `NAME-ZUSTAND`, Zeichen `NAME-RICHTUNG-ZUSTAND`. Zustände: `normal`, `focused` (= unter der Maus), `pressed`, `toggled`, `disabled`. Fehlt ein Zustand, nimmt Kvantum `normal`.
- **Fehlt ein Element ganz, nimmt Kvantum die Grafik aus seinem eingebauten, dunklen Standard-Theme** (`renderElement`), und fehlende Sektionen erben dessen Werte. Darum legt `Luna.kvconfig` jede Sektion selbst fest, und `Luna.svg` enthält jedes Element, auf das sie verweist – auch absichtlich leere (z. B. Menüeinträge ohne Markierung). `tests/test-kvantum.py` leitet die angefragten Namen aus der Konfiguration ab und prüft sie.
- Ausrichtung: Bildlaufleiste und Regler werden senkrecht gezeichnet, Kvantum dreht sie für waagerecht.
- Schlüssel: nur solche, die `ThemeConfig.cpp` liest (der Test hat die Liste).
- Die Palette setzt Kvantum aus `[GeneralColors]`; sie ist gleich dem Farbschema LunaBlue (Test).

**Maße und Farben** (Status `abgeglichen`, Quelle XP.css 0.2.6, MIT – nur Zahlen):
- Schaltfläche: 1 px `#003C74`, Ecken r = 3, Verlauf `#FFFFFF` → `#ECEBE5` (86 %) → `#D8D0C4`. Unter der Maus der orange Innenschein, gedrückt der dunklere Verlauf, Standard-Schaltfläche und Tastaturfokus der blaue Innenschein.
- Kontrollkästchen/Optionsfeld 13 px, Rand `#1D5281`, Fläche diagonal `#DCDCD7` → weiß, unter der Maus orange Ringe, Häkchen und Punkt grün.
- Eingabefeld und Auswahlliste: 1 px `#7F9DB9`. Bildlaufleiste 17 px: hellblaue Pfeilknöpfe und Schieber (`#C8D6FB`) mit Griffrillen.
- Reiter: Rand `#919B9C`/`#91A7B4`, gewählt und unter der Maus mit orangem Streifen oben. Gruppenfeld: Rand `#D0D0BF` (r = 4), Titel `#0046D5`.
- Fortschritt: Rand `#686868` (r = 4), grüne 8-px-Blöcke mit 2 px Lücke. Regler: grauer Griff mit grünen Kanten und Spitze.
- Farben der Pfeilknöpfe, des Regler-Griffs, des Häkchens und des Optionspunkts: **Mittelwerte aus Pixelbereichen der XP.css-Symbolbilder** abgelesen. Die Bilder selbst wurden nicht übernommen und nicht nachgezeichnet (Arbeitsregel 9); alle Formen sind eigene Vektorzeichnungen.

**Geschätzt** (`ungeprueft`, kein Vorbild in XP.css): Menürand `#ACA899`, Spaltenköpfe (weiß nach `#EBEAE4`, unten drei Schattenzeilen), Werkzeugknöpfe (flach, erst unter der Maus ein Knopf), Plus/Minus-Kästchen im Baum, Schieber unter der Maus/gedrückt, Regler-Zustände.

**Einstellungen:** keine Durchsichtigkeit, keine Schatten, keine Übergänge (XP hat keine); Bildlaufpfeile an; Reihenfolge der Dialogknöpfe `dialog_button_layout=4` („Windows“: OK, Abbrechen, Übernehmen).

**Grenzen von Kvantum (Abweichungen von XP):**
- Kontrollkästchen und Optionsfelder kennen keinen Zustand „gedrückt“; deaktivierte zeichnet Kvantum halb durchsichtig. XP hat dafür einen grauen Rand `#CAC8BB` auf Weiß; das sieht ähnlich, aber nicht gleich aus.
- **Drehfeld-Knöpfe liegen nebeneinander statt übereinander.** Übereinander (`vertical_spin_indicators`) zeichnet Kvantum nur das Zeichen, keinen Knopf, und Zeichen sind immer quadratisch.
- Pfeilknöpfe der Bildlaufleiste zeigt Kvantum am Anschlag als „abgeschaltet“ (blasser). XP lässt sie dort nach unserem Kenntnisstand normal (ungeprüft).
- Symbole in Werkzeugleisten und Menüs kommen aus dem Icon-Thema (XP-artige Symbole folgen in Phase 6).

**Aktivieren** (`install.sh --apply`): nur wenn das Kvantum-Modul für Qt 6 vorhanden ist (`styles/libkvantum.so` im Qt-Plugin-Ordner laut `qtpaths6`, sonst `/usr/lib/qt6/plugins`). Dann wird in `~/.config/Kvantum/kvantum.kvconfig` nur der Schlüssel `theme=Luna` gesetzt (andere Einträge bleiben; die Datei steht in `scripts/backup-files.txt`) und in `kdeglobals` `[KDE] widgetStyle=kvantum`. Ohne Kvantum: Hinweis mit dem Paketnamen, der Qt-Stil bleibt unverändert, `--apply` gilt trotzdem als erfolgreich. Qt-5-Programme bräuchten zusätzlich `kvantum-qt5`; das prüft das Skript nicht.

**Vorschau:** Die Bilder in `tests/screenshots/phase4/` sind **mit echtem Kvantum 1.1.9 gezeichnet**, das dafür im Container aus dem Quelltext gebaut wurde (Qt 6.12.1 von conda-forge, ohne KDE-Frameworks), mit einer kleinen Qt-Testanwendung, Skalierung 1,2 und dem Wine-Tahoma-Nachbau 8 pt. Testanwendung und Kvantum-Build liegen nicht im Repo. Unterschiede zum echten System sind möglich (Plasma-Integration, Schrift-Hinting); deshalb bleibt die Abnahme in `xptest` nötig.

## Phase 3 – Fensterrahmen und Titelleisten – 2026-12-22

**Technik: Aurorae-SVG-Theme `LunaBlue`** (`tools/make-aurorae.py` → `src/aurorae/LunaBlue/`), installiert nach `~/.local/share/aurorae/themes/LunaBlue/`. Alternative wäre eine eigene KDecoration3-Bibliothek in C++ gewesen: kompilieren, an jede KWin-Version gebunden, als Benutzer schwer zu installieren. Aurorae kann alles, was XP braucht, bis auf den Textschatten (siehe unten).

**Format im Quelltext nachgelesen** (aurorae v6.8.4, `v2/decorationtheme.cpp`, `decoration.cpp`, `decorationbutton.cpp`; kwin v6.8.4 `src/decorations/settings.cpp`, `src/kcms/decoration/`; plasma-integration v6.8.4 `kfontsettingsdata.cpp`, `kdeplatformtheme.cpp`):
- `metadata.desktop` ist Pflicht, sonst überspringt Aurorae den Ordner. Theme-Id: `__aurorae__svg__LunaBlue`, Bibliothek `org.kde.kwin.aurorae.v2` (KWin stellt alte v1-Einträge selbst um).
- Rahmen: KSvg-Präfixe `decoration` und `decoration-inactive`; maximiert `decoration-maximized(-inactive)`. **Maximiert malt Aurorae nur `-center`, gestreckt über das ganze Fenster.** Deshalb ist die maximierte Titelleiste eine Kachel mit `hint-tile-center`. KSvg kachelt in Gerätepixeln (Elementgröße ohne Skalierung), also liegt der Verlauf auf 30 Gerätepixeln = 25 logische px × Skalierung 1,2 (Hauptfall). Darunter ist die Kachel bis 60 px mit der dunklen Endfarbe gefüllt. **Andere Skalierung:** bei 100 % fehlen die letzten 5 Zeilen des Verlaufs (unten etwas weniger dunkel), bei 150 % ist die dunkle Endzone unten 7–8 px statt 1–2 px dick. Ohne diese Füllung würde sich bei mehr als 120 % der helle Anfang des Verlaufs als Streifen am unteren Rand wiederholen.
- Knöpfe: je Datei Elemente `active`, `hover`, `pressed`, `inactive`, `hover-inactive`, `pressed-inactive`, `deactivated`, `deactivated-inactive` (jeweils `-center`). Ohne `menu.svg` zeigt Aurorae links das Programmsymbol – wie XP.
- **Titelschrift** kommt aus `kdeglobals [WM] activeFont` (Qt `TitleBarFont`), Farbe aus der rc-Datei. **Ein Textschatten ist in Aurorae v2 nicht möglich**; XP hat einen dunklen 1-px-Schatten. Der Titel bleibt trotzdem gut lesbar (Kontrast weiß auf `#0050EE` ≈ 6,2).
- **Rahmenbreite:** KWin begrenzt die Ränder je nach „Rahmengröße“ (`borders()`): bei „Normal“ (Standard) mind. 4 px. XP hat 3 px. `install.sh --apply` setzt daher `BorderSize=Tiny`, `BorderSizeAuto=false` (wie die Systemeinstellungen es schreiben; ein Aurorae-Theme kann selbst keine Größe empfehlen, das kann nur das Plugin). Stellt jemand auf „Normal“ zurück, wird der Rahmen 4 px: die 4. Lage wiederholt die innerste Farbe, der untere SVG-Teil ist dafür 4 px hoch – es entsteht keine Lücke (geprüft in der Vorschau für 3 und 4 px).

**Maße und Farben** (Status `abgeglichen` in `tokens/luna.json`, Quelle XP.css 0.2.6, MIT):
- Titelleiste 28 px: 1 px Kante + 3 px + 21 px Knopf + 3 px (bisheriger Planwert 30 korrigiert). Ecken oben 8 px (links) / 7 px (rechts), unten eckig.
- Rahmen 3 Lagen: links/oben `#0831D9`, `#166AEE`, `#0855DD`; rechts/unten `#00138C`, `#001EA0`, `#003BDA` (bisheriger Planwert 4 px korrigiert).
- Knöpfe 21 × 21 px, 2 px Abstand, rechts 5 px Innenabstand + 1 px Kante. Weißer 1-px-Rand, Ecken r = 3, Fläche als Verlauf von oben links (hell) nach unten rechts (dunkel). Farben je Zustand: **Mittelwerte aus Pixelbereichen der XP.css-Knopfbilder abgelesen.** Diese Bilder sind erkennbar Pixel für Pixel vom Original abgezeichnet; sie wurden deshalb **nicht übernommen** (Arbeitsregel 9), auch nicht als Vorlage zum Nachzeichnen. Die Knöpfe sind eigene Vektorzeichnungen; aus den Bildern stammen nur Zahlen (Farben, Lage der Zeichen).
- Inaktive Fenster: Titel, Rahmen und Knöpfe werden zur Grundfarbe `window.inactive.base` gemischt (Titel 73 %, Knöpfe 55 %). So wird `#0050EE` zu ≈ `#7A9EEC`, nahe am bisherigen Token `titlebar.inactive`. **Geschätzt** (`ungeprueft`), nicht an einem echten XP gemessen.

**Titelschrift: Fira Sans Fett 10 pt statt Trebuchet MS Fett.** Trebuchet ist nicht frei (Arbeitsregel 9). Verglichen wurden die unter CachyOS vorhandenen freien Schriften (`docs/ENVIRONMENT.md`) mit dem XP.css-Vorschaubild (Trebuchet Fett 13 px): Gemessen an „My First Program“ bei 13 px (Vorlage 101,5 px breit): Fira Sans Fett 99 px (−2,5 %), Open Sans Fett 110 px (+8 %), DejaVu Sans Fett 126 px (+24 %). Fira Sans trifft Breite und den humanistischen Charakter am besten. Der **Wine-Tahoma-Nachbau eignet sich als Fettschrift nicht**: `tahomabd.ttf` ist breiter gesetzt, aber kaum dicker – auch seine eingebetteten Pixelschriften (9–16 px). Ist Fira Sans nicht installiert, nimmt `install.sh` Tahoma Fett und sagt es. Fira Sans wird nicht mitgeliefert (bei CachyOS vorinstalliert, Paket `ttf-fira-sans`).

**Nicht übernommen:** XP.css-Knopfbilder (siehe oben), Original-Programmsymbol in der Titelleiste (Aurorae zeigt das Symbol des jeweiligen Programms aus dem Icon-Thema; XP-Icons folgen in Phase 6 als eigene Zeichnungen).

**Offen, braucht ein Bildschirmfoto eines echten XP-Fensters:** inaktive Farben, Knopf-Zustände „gedrückt“ und „abgeschaltet“ im Detail, genaue Titel-Einrückung links.

## Abgleich mit echten XP-Bildschirmfotos – 2026-12-22

Der Nutzer hat zwei Bildschirmfotos eines echten Windows XP (Luna Blau, 800 × 600, als JPEG auf 515 × 388 verkleinert) geschickt: eins mit offenem Startmenü, eins ohne. **Die Bilder kommen nicht ins Repo** (Windows-Oberfläche und Bliss sind urheberrechtlich geschützt); ins Repo kommen nur die abgelesenen Zahlen, gekennzeichnet mit `"status": "gemessen"` und `"quelle"` in `tokens/luna.json`.

**Messverfahren:** Bilder auf 800 × 600 zurückgerechnet (Lanczos). Je Pixelzeile der untersten 30 Zeilen der Median über eine Spaltengruppe: Leiste x 190–600 (beide Bilder gemittelt), Systemabschnitt x 785–798 (beide), Start-Knopf x 75–86 (normal aus Bild 2, gedrückt aus Bild 1, dort ist das Menü offen). Stützstellen, die sich auf ±2 linear erklären lassen, sind weggelassen. Zeile 0 ist im Bild mit dem Hintergrund vermischt und übernimmt Zeile 1.

**Ergebnis und Abgleich:** Die Vorschau, auf Skalierung 1,0 zurückgerechnet, weicht Zeile für Zeile im Median um 1 (Start), 2 (Leiste) und 3 (Systemabschnitt) von 255 Stufen ab; das liegt im JPEG-Rauschen. Größte Abweichung ist die jeweils oberste Zeile, deren Referenzwert unsicher ist.

**Geometrie (umgerechnet auf 800 × 600):**
- Leiste 30 px hoch. Oben eine dunkle Linie, darunter ein 3 px heller Streifen, der in eine Senke übergeht. Nach unten wird es leicht heller, die letzten 3 Zeilen dann deutlich dunkler.
- Start-Knopf **96 × 30** (bisher 100). Rechts kein Halbkreis, sondern ein flacher Bauch: oben bei 93 px, breiteste Stelle 96 px bei ~42 % der Höhe, unten wieder 93 px. Oben und unten keine dunkle Kante, nur rechts. Schriftzug ab x ≈ 34, Grundlinie bei y ≈ 20,5, etwa 36 px breit; daher die DejaVu-Bold-Umrisse auf 82 % gestaucht. Zeichen bei x ≈ 18.
- **Gedrückt verschiebt XP den Schriftzug nicht** (in beiden Bildern exakt dieselbe Lage); die 1-px-Verschiebung von Phase 2b ist entfernt. Der Glanz und die Senke stecken schon im gemessenen Verlauf; die zusätzliche Glanzschicht und der Innenschatten beim Drücken sind entfernt. Die Abdunklung nach rechts beginnt erst bei ~86 % der Breite.
- Systemabschnitt: links eine dunkle Linie, eine helle Linie (`#3AAEFF`) und ein Schein (`#1CA2EC`), der in die Fläche ausläuft.

**Randausgleich:** Plasma blendet bei der Leiste unten den unteren Rand aus und streckt die Mitte darüber. Dadurch fehlten die dunklen letzten Zeilen. `grad_bottom_edge()` legt den Verlauf so, dass nach dem Strecken jede Zeile die gemessene Farbe hat. Das ist auf die XP-Standardlage unten abgestimmt; bei Leiste oben oder seitlich ist der Verlauf um 2–3 px verschoben (kaum sichtbar).

**Kontrast:** Die gemessenen XP-Farben geben weißem Text weniger Kontrast als die WCAG-Grenzen: Uhr auf Systemabschnitt ≈ 3,4, „start“ auf Grün ≈ 2,8 (XP hilft mit dem dunklen Schatten). Auf Wunsch „1:1“ gehen XP-Treue und die gemessenen Werte vor; die Tests verlangen dort bewusst nur ≥ 3 bzw. ≥ 2,5 und prüfen den Schatten (≥ 7).

**Startmenü (für Phase 5, schon gemessen):** linke Spalte `#FFFFFF`, rechte `#D3E5FB` (bestätigt den Token `#D3E5FA`), Verläufe für Kopf und Fuß als `startmenu.header` / `startmenu.footer`.

**Nicht gemessen, weiter geschätzt (`ungeprueft`):** Start-Knopf unter der Maus (in keinem Bild; aus „normal“ 12 % aufgehellt), Task-Knöpfe (in den Bildern ist kein Fenster offen), die dunkle Oberkante der Leiste (`taskbar.edge.dark`, im Bild nur verwischt, ungefähr `#044CB6`). Für die Task-Knöpfe hilft ein weiteres Bildschirmfoto mit zwei, drei offenen Fenstern, eins davon aktiv, und der Maus über einem Knopf und über „start“.

## „1:1 wie XP“ – was geht, was nicht – 2026-12-22

Wunsch nach Phase 2b: „es soll 1 zu 1 aussehen wie Win XP“.

**Nicht 1:1 möglich (rechtlich, Arbeitsregel 9):** Windows-Logo im Start-Knopf (Marke), Bliss-Foto, Original-Icons, -Sounds, -Mauszeiger und die Original-Schriften Tahoma/Trebuchet MS (Microsoft-Dateien; das Repo ist öffentlich). Dafür gibt es eigene Nachzeichnungen im selben Stil.

**Neu: Schrift.** Ein großer Teil des XP-Eindrucks ist Tahoma 8 pt. Wine enthält einen freien, metrisch passenden Nachbau (LGPL-2.1-or-later), der laut `docs/ENVIRONMENT.md` auf dem Zielrechner fehlt (kein Wine installiert). Die beiden Dateien (`tahoma.ttf`, `tahomabd.ttf`) liegen in `src/fonts/wine-tahoma/` (aus dem Debian/Ubuntu-Paket `fonts-wine` 9.0, gebaut aus Wines `fonts/tahoma*.sfd`), werden nach `~/.local/share/fonts/plasma-xp-overlay/` installiert, und `install.sh --apply` setzt in `kdeglobals` `font`, `menuFont`, `toolBarFont` auf Tahoma 8 pt (`smallestReadableFont` 7 pt). Festbreitenschrift und Fensterleisten-Schrift (Phase 3, XP: Trebuchet MS fett) bleiben. Rückweg wie bisher über die Sicherung `vor-install`. Die Schriftdateien sind fremde Binärdateien, keine Build-Ausgaben; Arbeitsregel 5 gilt also nicht. Verworfen: aus den `.sfd`-Quellen selbst bauen (bräuchte FontForge als zusätzliches Paket).

**Geändert: Systemabschnitt wieder XP-hell.** In Phase 2b hatte ich `tray.background` abgedunkelt (Kontrast ≥ 4,5). Für „1:1“ jetzt wieder der Plan-Startwert `#0F8CE8 → #0C6AC9` mit heller Oberkante; die weiße Uhr hat dort nur Kontrast ≈ 3,6. Der Test verlangt für diese Fläche bewusst nur ≥ 3. (Inzwischen durch Messwerte ersetzt, siehe „Abgleich mit echten XP-Bildschirmfotos“.)

**Offen: genaue Maße und Farben.** Alle Luna-Werte außer denen aus XP.css sind Schätzungen (`ungeprueft`). Echte 1:1-Werte gehen nur mit einer Referenz: ein Bildschirmfoto eines echten XP (z. B. aus einer eigenen XP-VM), aus dem ich nur Zahlen ablese – das Bild selbst kommt nicht ins Repo. Ein Nachbau-Projekt als Referenz (winXP von ShizukuIchi) konnte ich in dieser Sitzung nicht öffnen.

## Phase 2b – näher an XP: Start-Knopf, Systemabschnitt, Task-Abstände – 2026-12-22

Rückmeldung nach Phase 2: „soll noch näher an Win XP“. Die drei auffälligsten Unterschiede waren der fehlende grüne Start-Knopf, der fehlende hellblaue Systemabschnitt und Task-Knöpfe ohne Luft. Alles wieder am Quelltext von Plasma 6.8.4 (Tag `v6.8.4`) geprüft.

### Befunde im Quelltext
| Befund | Fundstelle | Folge |
|---|---|---|
| Die Fensterliste meldet `Plasmoid.CanFillArea` und bekommt die **volle Leistenhöhe**; der Task-Rahmen füllt den ganzen Knopf. | `applets/taskmanager/qml/main.qml:47`, `Task.qml:467` | Die Knöpfe aus Phase 2 hätten oben und unten angestoßen. Jetzt steckt die Luft (3 px oben/unten, 3 px zwischen Knöpfen) als durchsichtiger Rand im Rahmen selbst (`tools/svgframe.py`, Parameter `pad`). |
| Die Leiste rückt Widgets am Anfang/Ende immer um Rand + `smallSpacing` ein. | `containments/panel/main.qml` (Anker von `dropArea`) | Ein Start-Knopf bündig am Bildschirmrand ist mit Plasmas Leiste nicht möglich. |
| Hinter dem Systemabschnitt zeichnet Plasma 6 nichts; ein Widget kann nicht hinter ein anderes zeichnen. | `applets/systemtray` (kein Hintergrund-SVG) | Die helle Tray-Fläche braucht eine eigene Leiste. |
| Paket-Leisten ohne C++ werden geladen; `new Panel("<id>")` nimmt jede Leiste vom Typ „Panel“. | `libplasma/src/plasma/pluginloader.cpp:89`, `shell/scripting/scriptengine_v1.cpp:429` | Eigene Leiste als reines QML-Paket im Benutzerordner ist möglich. |
| Übersetzungsdomäne eines Widgets ist `plasma_applet_<Id>`. | `libplasma/src/plasma/applet.cpp:920` | Abgezweigte Widgets hätten keine deutschen Texte; darum rufen sie ausdrücklich den Katalog des Originals auf (`i18nd("plasma_applet_org.kde.plasma.kicker", …)` bzw. `…org.kde.panel`). `X-Plasma-RootPath` wäre die Alternative, lädt aber die QML-Dateien des Originals aus dessen Ressourcen – verworfen. |

### Entscheidung: zwei Abzweige jetzt statt in Phase 5
- **`org.xpoverlay.panel`** – Kopie von `containments/panel` (v6.8.4), Änderungen mit `XP-Overlay:` markiert: kein Einzug vor dem XP-Startmenü und nach dem Systemabschnitt, dazu `XpTrayBackground.qml`, das `widgets/xp-tray` aus dem Plasma-Stil hinter Systemabschnitt und Uhr legt (vom Tray bis zum Leistenende, Kanten je nach Rand). Ist der aktive Stil kein Luna-Stil, fehlt die Datei → nichts wird gezeichnet, die Leiste verhält sich wie Plasmas eigene.
- **`org.xpoverlay.startmenu`** – Kopie von `applets/kicker` (v6.8.4). Ersetzt ist nur `CompactRepresentation.qml`: grüner Knopf `widgets/xp-startbutton` mit normal/hover/pressed (pressed auch solange das Menü offen ist), volle Leistenhöhe (`CanFillArea`), Breite nach Seitenverhältnis; in schmalen senkrechten Leisten nur das runde Zeichen (`compact-*`). Das **Menü selbst ist noch Kickers Kaskadenmenü**; das zweispaltige XP-Menü bleibt Phase 5 und baut auf diesem Abzweig auf. Meta-Taste öffnet es (`X-Plasma-Provides: org.kde.plasma.launchermenu`).
- Verworfen: Kicker mit eigenem Knopfbild (`useCustomButtonImage`) – nur ein starres Bild ohne Maus-darüber/gedrückt und wegen des Leisteneinzugs nicht bündig.
- Preis: Beide Abzweige hängen an Plasma 6.8.4. Nach einem Plasma-Update die Originaldateien mit den Kopien vergleichen (siehe `docs/TESTING.md`, „Nach jedem Plasma-Update“).

### Grafik
- Start-Knopf: eigene Zeichnung. Das Zeichen links (Hügel unter Himmel im weißen Ring) ist bewusst **kein** Microsoft-Logo. Der Schriftzug „start“ (wie im deutschen XP klein geschrieben) besteht aus Umrissen von DejaVu Sans Bold, um 12° geschert (`tools/make-glyphs.py` → `src/glyphs/start.json`); dadurch hängt nichts von installierten Schriften ab und es wird keine Schriftdatei mitgeliefert. Lizenz der Umrisse: Bitstream Vera (`LICENSES/Bitstream-Vera.txt`).
- Neue Tokens (alle `ungeprueft`): `startbutton.background/hover/pressed`, `startbutton.text`, `startbutton.text.shadow`, `startbutton.edge`, `tray.edge.dark/light`. Geändert: `tray.background` (dunkler als der Plan-Startwert, sonst hätte die weiße Uhr nur Kontrast 4,2), `taskbar.background` und `task.normal` mit hellerer Glanzkante oben.
- Kontraste getestet: Uhr auf Systemabschnitt ≥ 4,5; „start“ auf allen drei Knopf-Zuständen ≥ 3 (großer fetter Text).

### Offen, weil hier nicht prüfbar
Ein echtes Plasma ließ sich in dieser Umgebung nicht starten (Ubuntu-Container mit Plasma 5.27; ein heruntergeladenes Arch-Abbild mit Plasma 6.8.4 durfte ich nicht ausführen). Geprüft sind Syntax (qmllint), Paketaufbau und SVG-Elemente; **nicht** geprüft, nur aus dem Quelltext abgeleitet:
1. Findet Plasma das Singleton `ActionMenu` über die `qmldir` im Paket? (Im Original erledigt das CMake.) Wenn nicht: Rechtsklick auf einen Menüeintrag zeigt kein Kontextmenü.
2. Rechnet die Leiste Start-/Tray-Erkennung nach dem Verschieben von Widgets im Bearbeitungsmodus neu? (Gebunden an `AppletOrder`, Anzahl und Kinder der Leiste.)
3. Wie wirkt der durchsichtige Rand der Task-Knöpfe bei mehrzeiliger Fensterliste?
4. Rechts-nach-links-Sprachen: XP-Anpassungen sind dort bewusst aus.

## Phase 2 – Plasma-Style „Luna Blau“ und Taskleisten-Layout – 2026-12-22

Grundlage ist der Quelltext von Plasma 6.8.4 (plasma-desktop, plasma-workspace, libplasma, ksvg, kdeplasma-addons, jeweils Tag `v6.8.4` von GitHub), nicht Erinnerung. Daraus übernommen werden nur Namen und Regeln, kein Code.

### Was Plasma wo zeichnet
| Teil | Datei im Plasma-Style | Fundstelle |
|---|---|---|
| Taskleiste, deckend | `solid/widgets/panel-background.svg` | `desktoppackage/contents/views/Panel.qml` |
| Taskleiste, durchscheinend | `widgets/panel-background.svg` | ebd. |
| Task-Knöpfe | `widgets/tasks.svg`, Präfixe `normal`, `hover`, `focus`, `attention`, `minimized`, `progress`; zuerst mit Randpräfix (`south-focus` …), sonst ohne | `applets/taskmanager/qml/code/TaskTools.js` |
| Popups | `dialogs/background.svg` bzw. `solid/dialogs/background.svg` | `plasmaquick/plasmawindow.cpp` |
| Tooltips der Taskleiste | `widgets/tooltip.svg`, Farbgruppe **Window** | `core/tooltipdialog.cpp`, `DefaultToolTip.qml` |
| Tooltips in Popups | `solid/widgets/tooltip.svg`, Farbgruppe **Tooltip** | `plasmacomponents3/ToolTip.qml` |
| Fehlende Dateien | kommen aus Breeze und werden mit unserer `colors`-Datei eingefärbt | `theme_p.cpp` (Rückfall auf `default`) |

### Folgen für das Aussehen
- **Taskleiste, Popups und Taskleisten-Tooltips teilen sich die Farbgruppe Window.** Weiße Schrift auf der blauen Leiste heißt deshalb: Popups (Kalender, Systemabschnitt, vorläufig Kickoff) sind ebenfalls blau mit weißer Schrift, wie Kopf- und Fußzeile des XP-Startmenüs. Ein XP-gelber Tooltip über der Taskleiste ist nicht möglich (weiße Schrift auf Gelb wäre unlesbar); gelb sind nur Tooltips innerhalb von Popups.
- **Die Taskleiste hat kein Randpräfix** (anders als in Plasma 5). Plasma blendet nur die Kante am Bildschirmrand aus. Darum trägt jede Kante die XP-Lichtkante (dunkle Linie außen, helle innen); an jedem Rand zeigt nur die zur Bildschirmmitte. Der Verlauf der Fläche läuft immer von oben nach unten – an einer senkrechten Leiste wirkt sie daher fast einfarbig. Für den Hauptfall (unten) stimmt es.
- **Der hellere Systemabschnitt (Tray) von XP ist mit dem Plasma-Style allein nicht machbar**: Plasma 6 zeichnet hinter dem Systemabschnitt keine eigene Fläche mehr (`systemtray.svg` gibt es nicht). Kommt ggf. mit einem eigenen Plasmoid in Phase 5. *(Überholt: gelöst in Phase 2b mit einer eigenen Leiste.)*
- **Task-Knöpfe:** Kontraste sind getestet (weiße Schrift ≥ 4,5 auf normal/aktiv, ≥ 3 auf Maus-darüber/Aufmerksamkeit). Dafür wurden „normal“ und „Aufmerksamkeit“ dunkler, als ich XP in Erinnerung habe. Minimiert sieht aus wie normal (wie bei XP).
- **Taskleisten-Verlauf:** Der Plan-Startwert (`#245EDC → #3F8CF3 → #245EDC`, heller Mittelstreifen) wurde ersetzt: XP hatte oben eine helle Kante und wurde nach unten dunkler. Schätzung, Status `ungeprueft`.

### Technik
- Die SVGs entstehen aus `tools/make-plasma-style.py` mit dem Baukasten `tools/svgframe.py`: Ein Rahmen wird als Ganzes beschrieben (Fläche, Rahmenlinie, Lichtkante) und rechnerisch in die neun KSvg-Teile geschnitten – ohne `clipPath` (Qt-Regel aus Phase 1).
- **Haarlinien vermieden:** Beim Zerschneiden liegen Kanten zweier Teilflächen genau übereinander. Mit `fill-rule="evenodd"` ließ die Kantenglättung dort feine dunkle Linien stehen (in der Vorschau sichtbar). Jetzt laufen Löcher gegen die Fläche und es gilt `nonzero` – die Kanten heben sich exakt auf.
- `hint-stretch-borders` in jeder Datei: ohne ihn kachelt KSvg die Ränder, und Verläufe würden streifig.
- Ohne Unschärfe/Kontrast (`plasmarc`), deckend wie XP.
- `tools/preview-plasma-style.py` setzt die Teile wie KSvg zusammen (Gerätepixel, ganze Pixel, abgeschaltete Ränder) und zeichnet mit Qt SVG. Das ist eine **gezeichnete Vorschau, kein Plasma-Screenshot**; Symbole sind Platzhalter.
- Olivgrün und Silber: Generator ist vorbereitet, gebaut wird erst nach Abnahme von Blau (`BUILT_VARIANTS`). Bei `--variant olive/silver` bleibt der Plasma-Style unverändert, `install.sh` sagt das.

### Taskleisten-Layout
- `src/layout/xp-panel.js` (Plasma-Skript-API, Namen aus `shell/scripting/panel.h`): unten, 30 px, `opacity = "opaque"`, nicht schwebend, volle Breite. Reihenfolge Kickoff (vorläufig) → Schnellstart → Fensterliste mit Text → Systemabschnitt → Uhr ohne Datum.
- **Schnellstart** ist `org.kde.plasma.quicklaunch` aus kdeplasma-addons (statt einer zweiten Fensterliste nur mit Symbolen, die auch laufende Fenster doppelt zeigen würde). Er speichert **Dateipfade** zu `.desktop`-Dateien (`quicklaunch_p.cpp`), deshalb sucht das Skript die Dateien; vorbelegt sind Dolphin und der Standard-Browser. Fehlt das Paket, wird der Schnellstart mit Hinweis übersprungen.
- `scripts/apply-layout.sh` ändert Leisten nur mit `--apply`, sichert vorher (`vor-layout`) und ersetzt vorhandene Leisten nur mit `--replace`. Ohne `--replace` und mit belegtem unterem Rand passiert nichts.
- `install.sh --apply` aktiviert Farben, Zeiger, Hintergrund und Plasma-Style, aber **nicht** das Layout: Leisten umbauen ist ein größerer Eingriff und bleibt ein eigener Schritt.

### Offen / am echten System zu prüfen
- Wirkt die Auswahlfarbe (`#316AC5`) in blauen Popups kräftig genug (Fokusrahmen, Schalter)? Die Hervorhebung von Listeneinträgen ist eigene, weiß-durchscheinende Grafik und sollte passen.
- Kickoff in Blau ist nur Übergang bis Phase 5.
- Tooltip-Schatten und Popup-Abstände bei 120 %.

## Phase 1 – Farbschema, Hintergrundbild, Mauszeiger – 2026-12-21

### Erzeugen statt von Hand pflegen
Alle drei Teile entstehen aus Skripten, damit die drei Farbvarianten nicht auseinanderlaufen und jede Änderung nachvollziehbar ist:
| Teil | Generator | im Git | gebaut nach `build/` |
|---|---|---|---|
| Farbschemata | `tools/gen-colors.py` | `src/colors/*.colors` (Text, gut im Diff) | Kopie |
| Hintergrundbild | `tools/make-wallpaper.py` | `meadow.svg` (Vektor) | PNG 1080p/1440p/4K |
| Mauszeiger | `tools/make-cursors.py` | nur das Skript | Xcursor-Dateien |
`tools/build.sh` baut alles; Binärdateien landen nie im Git (Arbeitsregel 5). Der Plan nannte `build-cursors.sh` – es wurde ein Python-Skript, weil Formen, Hotspots, Animation und Aliase zusammen in einer Tabelle stehen sollen.

### Farbschema: Lesbarkeit hat Vorrang
`tests/test-gen-colors.py` prüft WCAG-Kontraste. Das hat drei Schätzfehler aufgedeckt:
- **Oliv:** weißer Markierungstext auf `#93A070` hatte Kontrast 2,8 → schwarzer Text (7,5). Später wieder weiß, siehe „Olivgrün und Silber vollständig“.
- **Silber:** weißer Markierungstext auf `#B2B4BF` hatte Kontrast 2,1 → schwarzer Text.
- **Oliv-Titelleiste:** zu hell für weißen Text (1,8) → Verlauf dunkler geschätzt.
Zusätzlich mischt der Generator Link- und Statusfarben automatisch Richtung Textfarbe, bis sie auf jedem Hintergrund lesbar sind, und dunkelt den „Complementary“-Bereich (Sperrbildschirm, Abmelden) bis Kontrast 4,5 ab. **Ob Oliv und Silber so „nach XP“ aussehen, beurteilt der Nutzer am Bildschirm.**

### Hintergrundbild „Luna-Wiese“
Eigene Komposition: vier gestaffelte Hügelketten mit Luftperspektive, Sonnenlicht von links oben, Blumenwiese, Schleier- und Haufenwolken. Bewusst **kein** einzelner Hügel unter Wolken wie beim bekannten Foto. Deterministisch (fester Zufallswert). Paket-Id `XP-Meadow` wie im Plan, Anzeigename „Luna-Wiese“.

### Mauszeiger
- 13 eigene Zeiger: Pfeil, Text, Hand, Hilfe, Fadenkreuz, Verboten, Verschieben, vier Größenänderungen, Sanduhr (10 Bilder, Sand rieselt, dann Drehung) und Pfeil-mit-Sanduhr. 58 Aliasnamen (Qt, GTK, X11).
- Alles Übrige (z. B. Greifhand, Kopieren, Zoom) erbt das Theme von `breeze_cursors` (`Inherits=`). Ein vollständiger Satz kommt nur, wenn es im Alltag stört.
- Größen 24, 29, 30, 32, 36, 48, 58, 64, 72, 96 – 29 und 58 entsprechen 24/48 bei 120 %, damit KWin nicht hochskalieren muss.
- **SVG-Zeiger (`cursors_scalable/`) zusätzlich zu Xcursor.** Format am System des Nutzers geprüft (Breeze, Plasma 6.8.4): je Zeiger ein Ordner mit SVGs und `metadata.json` (`filename`, `hotspot_x`, `hotspot_y`, `nominal_size`, bei Animationen `delay`). Unsere SVGs sind 24×24 = `nominal_size`. Damit sind die Zeiger bei 120 % gestochen scharf; Xcursor bleibt als Rückfall für Programme ohne SVG-Unterstützung.

### Qt SVG ist nicht librsvg
KWin und Plasma zeichnen SVGs mit Qt SVG, die Vorschau entsteht mit librsvg. Ein Test mit Qt 6.12.1 (PySide6, gleiche Version wie beim Nutzer) zeigte zwei Fehler, die librsvg verdeckt hatte:
- `feComponentTransfer` kennt Qt nicht → Schatten fehlte. Ersetzt durch `feColorMatrix`.
- `clipPath` wurde für den Sand der Sanduhr nicht angewendet → gelbe Balken. Sand wird jetzt als Fläche entlang der Glaskurve berechnet, ohne `clipPath`.
Daraus folgt eine Regel für alle weiteren Phasen: **Jedes SVG, das Plasma oder KWin zeichnet (Zeiger, Plasma-Style, Aurorae), muss `tools/qt-svg-check.py` ohne Warnung bestehen.** `tests/test-cursors.py` macht das automatisch, wenn PySide6 installiert ist.

### Erster Test am echten System (eigenes Konto statt `xptest`)
- Farbschema und Hintergrundbild ließen sich aktivieren.
- `plasma-apply-cursortheme luna-cursors` meldete „nicht gefunden“, obwohl das Theme in `~/.local/share/icons/luna-cursors` lag. Gelistet wurden nur Themes aus `/usr/share/icons`.
- **Ursache (im Quelltext von Plasma 6.8.4 nachgelesen, 2026-12-22):**
  - `plasma-apply-cursortheme` und die Systemeinstellungen nutzen `CursorThemeModel::searchPaths()` (`plasma-workspace/kcms/cursortheme/xcursor/thememodel.cpp`). Ohne `XCURSOR_PATH` sucht es nur in `~/.icons:/usr/share/icons:/usr/share/pixmaps:/usr/X11R6/lib/X11/icons`, **nicht** in `~/.local/share/icons`.
  - `startplasma` setzt `XCURSOR_PATH` (mit `~/.local/share/icons`) nur, wenn Plasma *nicht* nach `/usr` installiert ist (`startkde/CMakeLists.txt`, `if(NOT CMAKE_INSTALL_PREFIX STREQUAL "/usr")`). CachyOS/Arch installieren nach `/usr` → Variable bleibt leer.
  - KWin selbst (`kwin/src/utils/cursortheme.cpp`) sucht in `~/.icons` **und** allen XDG-Datenordnern; dort wäre das Theme gefunden worden. Nur der Weg zum Aktivieren war blockiert.
- **Lösung:** Zeiger werden nach `~/.icons/luna-cursors` installiert. Diesen Ordner durchsuchen alle Beteiligten: Systemeinstellungen, `plasma-apply-cursortheme`, KWin, libXcursor (XWayland-Programme) und GTK. Kein root, keine Umgebungsvariable nötig.
- **Verworfen:** `XCURSOR_PATH` über `~/.config/plasma-workspace/env/` setzen – greift erst nach Neuanmeldung, betrifft alle Programme und ist schwerer rückgängig zu machen.
- `install.sh` warnt, wenn `XCURSOR_PATH` gesetzt ist und `~/.icons` nicht enthält. Ein Upgrade von der alten Installation entfernt die Zeiger unter `~/.local/share/icons` (laut Manifest) und legt sie unter `~/.icons` neu an. `uninstall.sh` löscht außerhalb von `~/.local/share` nur `~/.icons/luna-cursors` (und `~/.icons`, falls leer und von uns angelegt).
- Der Platzhalter für `plasma-apply-cursortheme` in `tests/test-install.sh` sucht jetzt genau wie das Original; mit dem alten Installationsort schlägt der Test mit derselben Meldung fehl wie beim Nutzer.
- `tests/test-install.sh` baute beim ersten Lauf ohne Ausgabe und wirkte deshalb hängend → meldet das Bauen jetzt.

### Installation
- `scripts/install.sh` installiert nur nach `~/.local/share` (Zeiger: `~/.icons`, siehe oben), schreibt `install-manifest.txt` und bricht ab, wenn ein Ziel existiert, das nicht von diesem Projekt stammt.
- Aktivieren nur mit `--apply`; vorher automatische Sicherung mit Label `vor-install`.
- `scripts/uninstall.sh` entfernt nur Manifest-Einträge und nur leere, selbst angelegte Ordner; `--restore` spielt danach die `vor-install`-Sicherung zurück.
- Der Plan empfiehlt `kpackagetool6`. Für Farbschemata, Hintergrundbilder und Zeiger ist das Kopieren in diese Ordner der übliche Weg (so macht es auch „Neue … holen“); `kpackagetool6` kommt bei Plasma-Style, Plasmoid und globalem Design zum Einsatz.

## Offene Entscheidungen 2–6 – 2026-12-21

### 2. Taskleiste: frei wählbar
Standard ist unten (wie XP), der Nutzer kann sie an jeden Rand ziehen. Folgen:
- Plasma-Style-SVGs (`panel-background`, `tasks`, `systemtray`) brauchen Varianten für alle vier Ränder (Plasma-Präfixe `north-`, `south-`, `west-`, `east-`) bzw. müssen symmetrisch funktionieren.
- Start-Button und Task-Knöpfe müssen auch in einer senkrechten Leiste gut aussehen (Text kann dort entfallen, nur Icon).
- Abnahme Phase 2 und 5 prüft alle vier Positionen, Schwerpunkt bleibt unten.

### 3. Startmenü: wie im XP-Original
Zweispaltiges Menü wie im XP-Standard (Plan 6.7). Das „klassische Startmenü“ war in XP nur eine Zusatzoption; es ist **nicht** Teil von v1 und kann später als eigenes Plasmoid dazukommen, falls gewünscht.

### 4. GTK: Firefox bekommt mehr Aufmerksamkeit
Entscheidung des Nutzers: „Firefox genauer“. Übrige GTK-Programme bleiben bei „passend genug“. Phase 4 wird geteilt:
- **4a:** Kvantum (Qt) + GTK-Theme. Das GTK3-Theme wird gründlicher als im Plan vorgesehen, weil Firefox es für Menüs, Kontextmenüs, Dateidialoge und – bei Design „System“ – für die Farben von Tab- und Symbolleiste nutzt.
- **4b: Firefox-Feinschliff, nur nach ausdrücklicher Zustimmung**, weil dabei Dateien im Firefox-Profil angelegt werden:
  - `chrome/userChrome.css`: Tab-Leiste, Symbolleiste, Adressleiste und Menüs im Luna-Stil (beige Leisten, Luna-Buttons, blaue Markierung).
  - `user.js` mit genau zwei Einstellungen: `toolkit.legacyUserProfileCustomizations.stylesheets = true` (sonst lädt Firefox die CSS-Datei nicht) und `browser.tabs.inTitlebar = 0`. Die zweite ist wichtig: Firefox zeichnet sonst seine Titelleiste selbst, und die blaue XP-Fensterleiste aus Phase 3 erscheint nicht.
  - Vorher werden `chrome/` und `user.js` des Profils gesichert; die Deinstallation entfernt nur die eigenen Dateien.
- **Grenzen, offen dokumentiert:** Webseiten selbst (inkl. ihrer Formularelemente, die Firefox seit Version 89 selbst zeichnet) bleiben unverändert. `userChrome.css` ist keine offizielle Schnittstelle und kann bei Firefox-Updates brechen → nach jedem Firefox-Update prüfen (siehe `TESTING.md`).
- Welcher Browser installiert ist (Firefox, CachyOS-Browser, LibreWolf) und wo das Profil liegt, ermittelt `check-env.sh`.

### 5. Testumgebung: zweiter Benutzer
Ein eigener Testbenutzer (Vorschlag: `xptest`) auf demselben Rechner. Anlegen braucht root – das macht der Nutzer selbst. Darin wird das Repo separat geklont; das eigene Profil bleibt bis zur Abnahme jeder Phase unberührt.

### 6. Farbreferenz: Standard-Windows-XP
Es gibt keine eigene Skizze. Abgleich deshalb in zwei Stufen:
1. **Zahlenwerte** gegen XP.css (MIT-Lizenz, npm-Paket `xp.css` 0.2.6, `themes/XP/`), ein CSS-Nachbau des XP-Looks. Übernommen werden **nur Zahlenwerte** (Farben, Verlaufsstopps, Radius) – keine Dateien. XP.css enthält u. a. eine „MS Sans Serif“-Schrift unklarer Herkunft; davon wird nichts verwendet.
   - bestätigt: Fenster-Beige `#ECE9D8`, Rahmen `#0831D9`, Button-Kontur `#003C74`, Radius oben 8 px
   - präzisiert: Verlauf der aktiven Titelleiste (8 Stopps statt 3), Titeltext-Schatten `#0F1089`
   - neu: dunkle Rahmen-Innenkante, Eingabefeld-Rahmen, Button-Verlauf, Hover-/Fokus-Leuchtrand, Fortschrittsbalken-Grün
   - XP.css hat nur Blau: Oliv, Silber, Taskleiste, Infobereich und Startmenü bleiben Schätzungen.
2. **Sichtvergleich** mit Screenshots jeder Phase; der Nutzer beurteilt, ob es „nach XP“ aussieht, und wir passen die Tokens an.
Keine Windows-Screenshots oder -Dateien im Repo (Plan 1, Arbeitsregel 9).

## Offene Entscheidung 1: Farbvarianten – 2026-12-21

**Entscheidung des Nutzers:** alle drei Varianten wie im Original – Blau (Standard), Olivgrün, Silber.

Folgen für den Aufbau:
- **Tokens:** `tokens/luna.json` bleibt eine Datei. Die Basis ist Blau; unter `variants` stehen nur die Abweichungen von Oliv und Silber. `check-tokens.py` lehnt Abweichungen ab, die es in der Basis nicht gibt (Tippfehlerschutz).
- **Grafiken als Vorlagen:** Alles, was die Variantenfarbe trägt (Fensterdeko, Plasma-Style, Kvantum, Startmenü-Kopf/-Fuß), wird **einmal** als SVG-Vorlage mit Platzhaltern gezeichnet und je Variante generiert. Drei Sätze von Hand zu zeichnen wäre dreifache Arbeit und würde auseinanderlaufen.
- **Gleich in allen Varianten:** grüner Start-Button, Icons, Cursor, Sounds, Splash-Grundform.
- **Pakete je Variante:** Farbschema (`LunaBlue`, `LunaOlive`, `LunaSilver`), Aurorae-Theme, Plasma-Style, Kvantum-Theme und je ein globales Design (`org.xpoverlay.luna`, `…luna-olive`, `…luna-silver`), damit man die Variante mit einem Klick wechselt. Die genaue Paketaufteilung wird in der jeweiligen Phase festgelegt.
- **Reihenfolge:** Jede Phase wird zuerst mit Blau fertig und abgenommen. Oliv und Silber kommen danach über die Generatoren dazu.
- **Werte:** Die Oliv- und Silber-Farben sind Schätzungen aus dem Gedächtnis und alle als `ungeprueft` markiert – genau wie die Blau-Werte gegen eine Referenz abzugleichen.

## Phase 0 – Auswertung der Umgebung – 2026-12-21

Grundlage: `docs/ENVIRONMENT.md` vom 2026-12-21 (Commit „Umgebung geprüft“).

### Bestätigt bzw. abweichend vom Plan
| Annahme im Plan | Tatsächlich | Folge |
|---|---|---|
| CachyOS, pacman | ja | – |
| Plasma 6.7.x | **6.8.4** (KF 6.33, Qt 6.12.1) | Die Aurorae-Macken aus Plan 2/6.3 beziehen sich auf 6.7. In Phase 3 neu prüfen, nicht voraussetzen. |
| Wayland | ja | Screenshots mit `spectacle`, kein X11-Werkzeug. |
| SDDM oder Plasma Login Manager | **SDDM 0.21** | Phase 8 (Login-Screen) ist möglich, braucht aber root → nur nach Rückfrage. |
| Grafik | Intel UHD 620 (i915) | Panel ist ohnehin opak geplant; kein Blur nötig. |

### Wichtigster Prüffall: 120 % Skalierung
Einziger Bildschirm: 1920×1080 (Laptop) mit Skalierung 1,2. Bei fraktionaler Skalierung landen 1-px-Linien auf halben Pixeln und wirken unscharf. Darum gilt ab Phase 1:
- 120 % ist der Hauptprüffall, 100 %/150 % zusätzlich.
- SVG-Elemente mit dünnen Linien (Fensterrahmen, Tooltip-Rand, Taskbar-Kanten) bei 120 % sichtprüfen.
- Cursor: Plasma 6 kann neben Xcursor-Bitmaps auch skalierbare SVG-Cursor (`cursors_scalable/`, so macht es Breeze). Prüfen, ob wir beides liefern – Xcursor als Rückfall für Programme, die SVG-Cursor nicht kennen. **Ungeprüft, in Phase 1 am System verifizieren.**

### Fensterdekoration
Installiert sind `org.kde.kwin.aurorae.so` **und** `org.kde.kwin.aurorae.v2.so`. In Phase 3 klären, welches Plugin SVG-Themes aus `~/.local/share/aurorae/themes/` lädt und ob v2 die 6.7-Macken behebt.

### Startmenü-Basis
Das QML-Modell `org.kde.plasma.private.kicker` ist vorhanden (`/usr/lib/qt6/qml/org/kde/plasma/private/kicker`). Das Kicker-Plasmoid selbst lag nicht als QML-Ordner vor – in Plasma 6 sind viele Plasmoids als Plugin mit eingebettetem QML kompiliert. `check-env.sh` sucht jetzt auch dort. Für den Fork nehmen wir den QML-Quelltext aus plasma-desktop im Stand **v6.8.4** (passend zur installierten Version), Lizenz an den Dateiköpfen prüfen.

### Fehlende Werkzeuge
| Paket | Wofür | Phase | nötig? |
|---|---|---|---|
| `xorg-xcursorgen` | Cursor aus PNG bauen | 1 | ja |
| `kvantum` | Qt-Widget-Stil | 4 | ja |
| `plasma-sdk` | `plasmoidviewer` | 2, 5 | optional – `plasmawindowed` ist vorhanden |
| `inkscape` | – | – | nein, `rsvg-convert` reicht |
| `vorbis-tools` | – | 7 | voraussichtlich nein, falls ffmpeg libvorbis/libopus hat (prüft `check-env.sh` jetzt) |
| `kvantum-qt5` | Qt5-Apps | 4 | nur falls Qt5-Apps genutzt werden (`qt5-base` ist installiert) |

Installiert wird nichts automatisch (Arbeitsregel 2); der Nutzer entscheidet.

### Flatpak
Nicht installiert → Flatpak-Zeile der Testmatrix entfällt vorerst.

### Schriften (Hypothese, noch keine Entscheidung)
Keine Tahoma, Trebuchet oder Wine-Schriften vorhanden. Kandidaten unter den installierten Schriften:
- **UI (Tahoma-Ersatz):** *DejaVu Sans Condensed* – DejaVu stammt von Bitstream Vera ab, das Verdana ähnelt; Tahoma ist die schmale Schwester von Verdana. Alternativ Noto Sans.
- **Titel (Trebuchet-Ersatz):** *Fira Sans* oder *Open Sans* (beide humanistisch).
Entscheidung mit Vergleichs-Screenshot einer Fensterleiste bei 120 %, spätestens Phase 3.

### Ausgangszustand
Aktiv ist Breeze Dark (globales Design, Farben, Icons). Der Wechsel auf ein helles Theme ändert also fast alles – ein weiterer Grund, zuerst im Testbenutzer zu prüfen. Die erste echte Sicherung (`backup-20261221-124908`) ist angelegt und per `--dry-run` geprüft.

### check-env.sh korrigiert
- Kicker auch als kompiliertes Plugin suchen.
- `kpackagetool6 --global`, sonst werden nur Pakete im Benutzerordner gelistet (daher vorher „–“).
- Schriftliste auf Familiennamen gekürzt, DejaVu Sans Condensed und Liberation Sans Narrow ergänzt.
- ffmpeg-Encoder für Sounds prüfen; `qtpaths6` entfernt (unter Arch nicht im PATH, pacman-Version reicht).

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
