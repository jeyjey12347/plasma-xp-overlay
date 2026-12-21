# strukturplan: windows-xp-look (luna) als theme-overlay für kde plasma auf cachyos

arbeitstitel des projekts: `plasma-xp-overlay`
zielgruppe dieses dokuments: claude code (agentisch, im projektordner), plus der nutzer als auftraggeber.

---

## 0. kurzfassung

wir bauen ein komplettes, rein user-seitiges theme-bundle, das plasma wie windows xp (luna, blau) aussehen lässt: taskbar unten, grüner start-button, zweispaltiges startmenü, blaue fensterleisten mit abgerundeten oberen ecken, beiges fenster-grau, xp-artige icons, cursor, sounds und wallpaper.
"overlay" heißt hier: eine schicht, die sich über das normale plasma legt. nichts am system wird überschrieben, alles liegt unter `~/.local/share` bzw. `~/.config` und lässt sich mit einem befehl zurücknehmen.

---

## 1. ziele, nicht-ziele, leitplanken

### ziele
- erkennbar xp-luna: farben, formen, taskbar, startmenü, fensterleisten, buttons, scrollbars, menüs.
- installierbar mit einem skript (`./install.sh`) und rückgängig machbar (`./uninstall.sh`).
- alles als eigene, saubere plasma-pakete, damit man sie einzeln in den systemeinstellungen auswählen kann.
- ein globales theme (look-and-feel), das alles auf einmal aktiviert.
- als arch-paket baubar (PKGBUILD), damit es auf cachyos sauber installiert werden kann.

### nicht-ziele (zumindest für v1)
- kein nachbau des xp-verhaltens (kein "classic" explorer, keine xp-dateidialoge).
- keine wine-/windows-kompatibilität.
- keine änderung an kernel, bootloader, plymouth (boot-animation ist optional in phase 9).
- keine gtk-perfektion: gtk-apps sollen "passend genug" aussehen, nicht pixelgenau.

### anti-ziele (wäre ein fehlschlag, auch wenn es technisch läuft)
- plasma wird instabil oder startet nicht mehr.
- der nutzer kommt nicht mehr zurück zu seinem alten setup.
- microsoft-urheberrechtlich geschützte dateien landen im repo.

### rechtliche leitplanke (wichtig)
- **keine originalen microsoft-assets**: keine icons, cursor, sounds, schriften, bliss-wallpaper, startbutton-grafik aus windows xp oder aus einer windows-installation.
- alles wird als **eigene vektorgrafik / eigene synthese im xp-stil** neu gezeichnet. look-alike ja, kopie nein.
- schriften: tahoma und trebuchet sind proprietär → ersatz wählen (siehe 6.10), lizenz im repo dokumentieren.
- vor dem übernehmen von drittthemes (kde store, github): lizenz prüfen und in `LICENSES/` + `CREDITS.md` eintragen. nur gpl/lgpl/cc-by/mit u. ä. übernehmen.
- projektlizenz: gpl-2.0-or-later für code (weil das startmenü von plasma-desktop-code abgeleitet wird), cc-by-sa-4.0 für eigene grafiken.

---

## 2. umgebung und annahmen

claude code muss diese annahmen **zuerst prüfen** und im ergebnis in `docs/ENVIRONMENT.md` festhalten:

| annahme | prüfbefehl |
|---|---|
| cachyos, arch-basis, pacman | `cat /etc/os-release` |
| plasma 6.x (stand dezember 2026 vermutlich 6.7.x) | `plasmashell --version` |
| qt 6, frameworks 6 | `qmake6 --version` bzw. `pacman -Q qt6-base` |
| session ist wayland (cachyos-standard) | `echo $XDG_SESSION_TYPE` |
| login-manager: sddm **oder** plasma login manager | `systemctl status display-manager` |
| grafik-treiber (wichtig für blur/transparenz) | `lspci -k | grep -A3 VGA` |

**wichtig zum login-bildschirm:** der neue plasma login manager unterstützt laut kde keine beliebigen qml-themes mehr, nur wallpaper-plugin und plasma-style. sddm-themes gehen nur, solange sddm genutzt wird. → login-screen-theme ist deshalb **optional und kommt zuletzt** (phase 8). nicht blockierend.

**wichtig zu fensterdekoration:** aurorae (svg-basiert) ist der einfache weg, hat aber in plasma 6.7 laut kde-forum bekannte macken (titelleiste bei maximierten fenstern, kleine vertikale verschiebung beim titelwechsel). → in phase 3 zuerst aurorae probieren, bei problemen auf ein c++-plugin mit kdecoration3 wechseln (fallback-plan steht in 6.3).

---

## 3. architektur: die schichten

| # | schicht | technik | was sie macht | schwierigkeit |
|---|---|---|---|---|
| 1 | farbschema | `.colors`-datei | fenster-beige, titelblau, auswahlblau `#316AC5` | leicht |
| 2 | wallpaper | png/jpg im wallpaper-paket | eigene "grüne wiese + blauer himmel"-landschaft | leicht |
| 3 | cursor | xcursor-theme | pfeil, sanduhr, text, hand im xp-stil | mittel (vektor → xcursor) |
| 4 | icons | svg-icon-theme (erbt von einem fallback) | ordner, laufwerke, papierkorb, system-icons | aufwendig |
| 5 | plasma-style | svg-set in `desktoptheme` | taskbar, tray, kalender, tooltips, widget-hintergründe | mittel |
| 6 | fensterdekoration | aurorae-svg oder kdecoration3-plugin | blaue titelleiste, runde ecken, min/max/close | mittel bis schwer |
| 7 | widget-style (qt) | kvantum-svg-theme | buttons, tabs, checkboxen, scrollbars, menüs | mittel |
| 8 | gtk-theme | gtk3/gtk4-css | gtk-apps (firefox, ggf. gimp) angleichen | mittel |
| 9 | start-button + startmenü | qml-plasmoid (fork von kicker) | grüner start-button, zweispaltiges menü | schwer |
| 10 | taskbar-layout | plasma layout-script | panel unten, 30 px, start links, tray + uhr rechts | leicht |
| 11 | alt-tab | kwin-switcher (qml) | xp-artiger fensterwechsler | mittel |
| 12 | sounds | freedesktop-sound-theme | start, anmelden, fehler, benachrichtigung (eigene töne) | leicht |
| 13 | splash | qml in look-and-feel | "willkommen"-bildschirm nach dem login | leicht |
| 14 | globales theme | look-and-feel-paket | bündelt 1–13, ein klick | mittel |
| 15 | login-screen | sddm-theme (optional) | xp-anmeldebildschirm | mittel, optional |
| 16 | packaging | install.sh, uninstall.sh, PKGBUILD | verteilung | leicht |

---

## 4. repo-struktur

```
plasma-xp-overlay/
├── README.md                     # was ist das, screenshots, installation
├── CREDITS.md                    # fremdquellen + lizenzen
├── LICENSES/
├── docs/
│   ├── ENVIRONMENT.md            # geprüfte versionen (phase 0)
│   ├── DESIGN-TOKENS.md          # farben, maße, schriften (quelle der wahrheit)
│   ├── DECISIONS.md              # getroffene entscheidungen + begründung
│   └── TESTING.md                # wie man jede schicht prüft
├── tokens/
│   └── luna.json                 # farben/maße als daten, daraus werden .colors, qss, css generiert
├── tools/
│   ├── gen-colors.py             # luna.json -> .colors, kvantum-config, gtk-css
│   ├── svg-slice.py              # hilfsskript: svg -> 9-slice-teile prüfen
│   ├── build-cursors.sh          # svg -> png -> xcursorgen
│   └── make-sounds.py            # synthetisiert eigene töne (wav -> oga)
├── src/
│   ├── colors/LunaBlue.colors
│   ├── wallpaper/XP-Meadow/
│   │   ├── metadata.json
│   │   └── contents/images/{1920x1080,2560x1440,3840x2160}.png
│   ├── cursors/luna-cursors/
│   │   ├── index.theme
│   │   ├── src-svg/              # eigene zeichnungen
│   │   └── cursors/              # build-ausgabe (nicht im git)
│   ├── icons/luna-icons/
│   │   ├── index.theme           # Inherits=breeze (fallback)
│   │   └── scalable|16|22|32/{places,apps,mimetypes,actions,devices,status}/
│   ├── plasma-style/luna/
│   │   ├── metadata.json
│   │   ├── colors
│   │   ├── widgets/{panel-background,tasks,systemtray,tooltip,
│   │   │            clock,viewitem,button,scrollbar,line,...}.svg
│   │   └── dialogs/background.svg
│   ├── aurorae/LunaBlue/
│   │   ├── metadata.desktop
│   │   ├── LunaBluerc
│   │   └── decoration.svg + {close,maximize,restore,minimize}.svg
│   ├── kvantum/Luna/
│   │   ├── Luna.kvconfig
│   │   └── Luna.svg
│   ├── gtk/Luna/
│   │   ├── gtk-3.0/gtk.css
│   │   └── gtk-4.0/gtk.css
│   ├── plasmoids/
│   │   └── org.xpoverlay.startmenu/
│   │       ├── metadata.json
│   │       └── contents/ui/{main.qml,StartButton.qml,MenuPanel.qml,
│   │                        LeftColumn.qml,RightColumn.qml,BottomBar.qml}
│   ├── kwin/
│   │   └── tabbox/luna-switcher/    # alt-tab (pfad in phase 7 verifizieren)
│   ├── sounds/luna-sounds/
│   │   ├── index.theme
│   │   └── stereo/*.oga
│   ├── look-and-feel/org.xpoverlay.luna/
│   │   ├── metadata.json
│   │   └── contents/
│   │       ├── defaults                          # verweist auf alle teile oben
│   │       ├── layouts/org.kde.plasma.desktop-layout.js
│   │       ├── splash/Splash.qml
│   │       ├── lockscreen/ (nur falls sinnvoll)
│   │       └── previews/{preview.png,splash.png}
│   └── sddm/luna-sddm/              # optional, phase 8
├── scripts/
│   ├── install.sh                # kopiert alles nach ~/.local/share bzw. ~/.config
│   ├── uninstall.sh              # entfernt nur, was install.sh angelegt hat
│   ├── backup-config.sh          # sichert kdeglobals, kwinrc, plasma-org.kde.plasma.desktop-appletsrc ...
│   ├── restore-config.sh
│   └── preview.sh                # startet plasmoids/themes testweise
├── packaging/
│   └── PKGBUILD                  # arch/cachyos
└── tests/
    └── screenshots/              # referenz- und ergebnisbilder je phase
```

---

## 5. design-tokens (startwerte, in `tokens/luna.json` pflegen)

**die hex-werte sind näherungen aus dem gedächtnis des xp-looks. claude code soll sie gegen eine selbst erstellte referenz-skizze/screenshot des nutzers abgleichen und anpassen, nicht blind übernehmen.**

| token | startwert | verwendung |
|---|---|---|
| window.background | `#ECE9D8` | fensterfläche (beige) |
| window.text | `#000000` | normaler text |
| selection.background | `#316AC5` | markierung, menü-hover |
| selection.text | `#FFFFFF` | |
| titlebar.active | verlauf `#0058EE` → `#3593FF` → `#0054E3` | aktive fensterleiste |
| titlebar.inactive | verlauf `#7697E7` → `#7E9EE3` | inaktiv |
| titlebar.text | `#FFFFFF`, fett, mit leichtem schatten | |
| titlebar.height | 30 px | |
| window.radius.top | 8 px | oben abgerundet, unten eckig |
| window.border | 4 px, `#0831D9` | blauer rahmen links/rechts/unten |
| taskbar.height | 30 px | |
| taskbar.background | verlauf `#245EDC` → `#3F8CF3` → `#245EDC` | |
| startbutton.background | grün `#3C9A3C` → `#5CC15C` | |
| startbutton.text | "start", weiß, kursiv, fett | |
| tray.background | `#0F8CE8` → `#0C6AC9` | |
| font.ui | tahoma-ersatz, 8–9 pt | |
| font.title | trebuchet-ersatz, fett | |

---

## 6. komponenten im detail

### 6.1 farbschema `LunaBlue.colors`
- aus `tokens/luna.json` generieren (`gen-colors.py`).
- abschnitte: `[Colors:View]`, `[Colors:Window]`, `[Colors:Button]`, `[Colors:Selection]`, `[Colors:Tooltip]`, `[Colors:Complementary]`, `[WM]`, `[General]`.
- test: `plasma-apply-colorscheme LunaBlue` und systemeinstellungen sichtprüfen.

### 6.2 wallpaper
- eigenes bild: sanfte grüne hügel, blauer himmel, wolken — **nicht** das bliss-foto nachbauen/nachmalen, sondern frei erstellen (svg/prozedural oder generiert, lizenz klären).
- auflösungen 1080p, 1440p, 4k, 21:9 optional.

### 6.3 fensterdekoration
- **weg a (zuerst): aurorae-svg.** `decoration.svg` mit den vorgeschriebenen element-ids je seite (top, left, right, bottom, topleft, ...) für aktiv/inaktiv, dazu button-svgs. config in `LunaBluerc` (paddings, button-größen, titel-ausrichtung links).
- **abnahme a:** maximierte fenster, kacheln, wayland-fraktionale skalierung, titelwechsel ohne flackern, klickfläche reicht bis in die ecke.
- **weg b (fallback): c++-plugin mit kdecoration3.** eigenes cmake-projekt `src/kdecoration/`, gebaut gegen die installierten kwin/kdecoration-header; installiert nach `~/.local/lib/qt6/plugins/org.kde.kdecoration3/`. nur beginnen, wenn weg a nach klarer testmatrix scheitert, und das in `DECISIONS.md` begründen.

### 6.4 plasma-style (taskbar & co)
- svg-elemente nach plasma-konvention benennen (`panel-background.svg` mit `center`, `top`, `bottom`, `left`, `right` + ecken-ids).
- `widgets/tasks.svg`: zustände normal / hover / fokussiert (gedrückter look) / minimiert / aufmerksamkeit (orange blinken).
- `widgets/systemtray.svg`: der hellere blaue bereich rechts mit "tiefe".
- tooltip: gelb-beiger xp-tooltip `#FFFFE1` mit schwarzem 1-px-rand.

### 6.5 kvantum-theme
- svg-basiert; eigene svg zeichnen: buttons (normal/hover/pressed/disabled), checkbox, radio, combobox, tabs (xp-typische tab-reiter), progressbar (grüne blöcke), scrollbar (blau-grau mit grip), menüs (flach, beige, auswahl `#316AC5`), toolbar, headerviews.
- aktivierung: kvantum-manager bzw. `kvantummanager --set Luna`, plus qt-style "kvantum" in den systemeinstellungen. pakete: `kvantum`, `kvantum-qt5` ggf. nachinstallieren (nur nach rückfrage).

### 6.6 gtk-theme
- ausgehend von einem kleinen, lizenzkompatiblen basis-theme; farben aus den tokens.
- gtk4/libadwaita: nur über `~/.config/gtk-4.0/gtk.css` (importiert aus dem theme) — begrenzte wirkung, in der doku offen sagen.
- aktivierung über systemeinstellungen → anwendungsstil → gtk-design (bzw. `gsettings`/`xsettingsd` je nach session).

### 6.7 start-button und startmenü (`org.xpoverlay.startmenu`)
- basis: fork von `org.kde.plasma.kicker` aus plasma-desktop (gpl). nur die qml-oberfläche neu, das datenmodell (`org.kde.plasma.private.kicker`: apps, zuletzt benutzt, favoriten, orte, sitzungsbefehle) bleibt.
- layout des popups (ca. 380 × 480 px):
  - **kopfzeile** (blau, verlauf): rundes benutzerbild (avatar aus `~/.face`) + benutzername, weiß fett.
  - **linke spalte** (weiß): oben angeheftete programme (browser, mail), trennlinie, darunter zuletzt benutzte programme; unten "alle programme ▶" mit untermenü.
  - **rechte spalte** (hellblau `#D3E5FA`): orte (dokumente, bilder, musik, arbeitsplatz/dieser pc, systemeinstellungen, suche, ausführen).
  - **fußzeile** (blau): "abmelden" und "ausschalten" (jeweils mit kleinem icon), dahinter die sitzungsbefehle (neustart, ruhezustand).
- **start-button**: eigenes element im panel, grün, abgerundet rechts, text "start", hover-zustand heller, gedrückt dunkler.
- suche: tippen im geöffneten menü startet krunner-suche (nicht zwingend im xp-original, aber praktisch).
- tastatur: super-taste öffnet das menü; pfeiltasten und enter funktionieren.
- test: `plasmoidviewer -a org.xpoverlay.startmenu` bzw. `plasmawindowed`, danach im echten panel.

### 6.8 panel-layout
- `contents/layouts/org.kde.plasma.desktop-layout.js`: panel unten, 30 px, nicht schwebend, volle breite; reihenfolge: startmenü-plasmoid → "schnellstart" (icon-only-tasks) → task-manager (breite buttons mit text) → system-tray → digitale uhr (nur zeit, 12/24 h konfigurierbar).
- panel-hintergrund: opak (kein blur) für den authentischen look; optionale variante mit transparenz später.

### 6.9 alt-tab, sounds, splash
- alt-tab: qml-switcher mit icon-reihe in einem beigen kasten und fenstertitel darunter (xp-stil). pfad für kwin-switcher in plasma 6 am installierten system prüfen (`kpackagetool6 --list --type KWin/WindowSwitcher`).
- sounds: eigene kurze töne (start, anmeldung, abmelden, fehler, benachrichtigung) synthetisieren; als `ogg/oga` ins freedesktop-sound-theme (`index.theme` + `stereo/`).
- splash: `Splash.qml` mit blauem hintergrund, "willkommen"-schriftzug, animierter blauer balken — alles eigene gestaltung.

### 6.10 schriften
- tahoma/trebuchet sind proprietär → nicht ins repo.
- claude code soll geeignete freie ersatzschriften recherchieren (z. b. noto sans, dejavu sans, ggf. wine-eigene tahoma-ersatzschrift — lizenz prüfen) und im theme per fallback-kette setzen.
- optional: `install.sh` fragt, ob der nutzer eigene, legal besessene schriften verwenden möchte (nur pfad abfragen, nichts mitliefern).

### 6.11 icons
- strategie: kein komplettes set auf einmal. theme erbt von `breeze` (oder anderem fallback), man überschreibt nur das, was sofort ins auge fällt.
- reihenfolge: (1) ordner, ordner-offen, (2) laufwerk/hdd/usb, (3) papierkorb leer/voll, (4) start-menü-icons (dokumente, bilder, musik, einstellungen, suche, ausführen, ausschalten, abmelden), (5) dateitypen text/bild/audio/video/archiv, (6) system-tray-icons (netzwerk, lautstärke, batterie).
- stil: leicht schräg von oben, weiche verläufe, dunkle konturlinie — eigene svgs.
- test: `gtk-update-icon-cache` bzw. `kbuildsycoca6 --noincremental`.

### 6.12 login-screen (optional)
- nur wenn `sddm` aktiv: theme nach `/usr/share/sddm/themes/luna-sddm/` — **das braucht root, daher nur nach ausdrücklicher bestätigung des nutzers**. benutzerliste links im xp-stil, blauer hintergrund, "klicken sie auf ihren benutzernamen" (übersetzt/original-ähnlich, eigene formulierung).
- bei plasma login manager: stattdessen nur passendes plasma-style + wallpaper, in der doku erklären.

---

## 7. phasen und abnahme

jede phase endet mit: screenshot in `tests/screenshots/phaseN/`, kurzer eintrag in `docs/DECISIONS.md`, git-commit.

| phase | inhalt | abnahme |
|---|---|---|
| 0 | umgebung prüfen, repo-gerüst, tokens, backup-skript, `docs/ENVIRONMENT.md` | versionen dokumentiert, `backup-config.sh` + `restore-config.sh` getestet |
| 1 | farbschema, wallpaper, cursor | beige fenster, blaue auswahl, eigener cursor aktiv |
| 2 | plasma-style + panel-layout (ohne eigenes startmenü, vorläufig kickoff) | taskbar sieht nach xp aus, tasks-zustände korrekt |
| 3 | fensterdekoration (aurorae, sonst fallback) | testmatrix in 6.3 bestanden |
| 4 | kvantum + gtk | qt- und gtk-apps (dolphin, kate, firefox) wirken stimmig, keine unlesbaren stellen |
| 5 | startmenü-plasmoid + start-button | alle bereiche aus 6.7 funktionieren, tastatur und suche inklusive |
| 6 | icons (stufe 1–4 aus 6.11) | start-menü und dolphin-seitenleiste zeigen die eigenen icons |
| 7 | alt-tab, sounds, splash, globales look-and-feel-paket | ein befehl aktiviert alles: `plasma-apply-lookandfeel -a org.xpoverlay.luna` |
| 8 | login-screen (optional, mit rückfrage) | siehe 6.12 |
| 9 | packaging (PKGBUILD), readme mit screenshots, uninstall-test | frische installation und deinstallation in sauberem testbenutzer erfolgreich |

---

## 8. install / uninstall / rollback

- alles in den **benutzerbereich**:
  - `~/.local/share/plasma/{desktoptheme,look-and-feel,plasmoids}/`
  - `~/.local/share/aurorae/themes/`
  - `~/.local/share/color-schemes/`
  - `~/.local/share/icons/` (icons + cursor)
  - `~/.local/share/wallpapers/`
  - `~/.local/share/sounds/`
  - `~/.local/share/themes/` (gtk)
  - `~/.config/Kvantum/`
  - kwin-switcher: pfad laut `kpackagetool6` (phase 7)
- pakete nach möglichkeit mit `kpackagetool6 --install/--upgrade` installieren, nicht von hand kopieren.
- vor der ersten änderung: `backup-config.sh` sichert in `~/.local/share/plasma-xp-overlay/backup-<datum>/` (mindestens `kdeglobals`, `kwinrc`, `plasmarc`, `plasma-org.kde.plasma.desktop-appletsrc`, `kcminputrc`, `kvantum.kvconfig`, gtk-einstellungen).
- `uninstall.sh` entfernt nur dateien, die in einer installationsliste (`install-manifest.txt`) stehen, und setzt auf wunsch das backup zurück.
- not-aus für den nutzer, falls die oberfläche kaputt aussieht: in einer tty (`ctrl+alt+f3`) `./scripts/restore-config.sh` ausführen, danach `systemctl --user restart plasma-plasmashell` bzw. neu anmelden.

---

## 9. test-strategie

- **nie zuerst im echten profil.** erst in einem zweiten benutzerkonto oder in einer vm mit cachyos testen, dann im eigenen profil.
- einzel-tests: `plasmoidviewer`, `plasmawindowed`, kvantum-vorschau, `kcmshell6 kwindecoration`, `kcmshell6 colors`, `kcmshell6 cursortheme`.
- screenshot-vergleich je phase: `spectacle -b -n -o <datei>` (wayland), referenz-skizzen des nutzers daneben legen.
- testmatrix:
  - skalierung 100 %, 125 %, 150 %
  - ein monitor / zwei monitore
  - hell/dunkel-schalter darf das theme nicht zerstören (theme ist bewusst nur hell)
  - kde-apps (dolphin, kate, konsole, systemeinstellungen), gtk-app (firefox), flatpak-app (falls vorhanden; flatpak sieht user-themes nicht automatisch → doku)
- nach jedem plasma-update (cachyos ist rolling): `docs/TESTING.md` durchgehen; bekannte bruchstellen sind aurorae, kicker-qml-modell, plasma-style-svg-ids.

---

## 10. risiken und gegenmaßnahmen

| risiko | gegenmaßnahme |
|---|---|
| aurorae-macken in plasma 6.7 | testmatrix früh (phase 3), fallback auf kdecoration3-plugin |
| plasma-update bricht theme (rolling release) | versionsangaben in `ENVIRONMENT.md`, schnelltest-skript, theme in git getaggt |
| login-manager ohne theme-support | login-screen bleibt optional |
| gtk4/libadwaita lässt sich kaum themen | erwartungen in readme klar benennen |
| urheberrecht | alle assets selbst erstellen, lizenzliste pflegen |
| startmenü-code driftet vom plasma-upstream | modell-api isolieren (eine datei `KickerModel.qml` als adapter) |
| nutzer sperrt sich aus | backup + restore-skript + tty-anleitung in phase 0 |

---

## 11. arbeitsregeln für claude code

1. **phase für phase** arbeiten, nach jeder phase stoppen, screenshot zeigen, auf freigabe warten.
2. **keine root-änderungen** (kein `sudo`, keine änderungen unter `/usr` oder `/etc`, keine paketinstallation) ohne ausdrückliche rückfrage mit begründung. fehlende pakete auflisten und den nutzer entscheiden lassen.
3. vor jeder änderung an der echten plasma-konfiguration: `backup-config.sh`.
4. nichts löschen, was nicht von diesem projekt angelegt wurde.
5. kleine commits mit klarer nachricht; keine binären build-ausgaben im git (`cursors/`, erzeugte `.oga`).
6. versions- und pfadannahmen immer am installierten system verifizieren (dokumentation und forenposts zu plasma 5 sind oft veraltet).
7. entscheidungen mit begründung in `docs/DECISIONS.md`; unsicherheiten offen benennen statt raten.
8. drittcode/-grafiken nur mit geprüfter lizenz und eintrag in `CREDITS.md`.
9. keine microsoft-originaldateien verwenden oder aus dem internet laden.
10. antworten und doku an den nutzer auf deutsch.

---

## 12. offene entscheidungen (für den nutzer, vor phase 2 klären)

1. **farbvariante:** nur luna-blau, oder zusätzlich olivgrün und silber?
2. **taskbar-position:** fest unten (xp-original) oder frei wählbar?
3. **startmenü:** zweispaltig wie xp (empfohlen) oder zusätzlich eine "klassisch"-variante?
4. **login-manager:** sddm oder plasma login manager aktiv? (bestimmt, ob phase 8 sinn hat)
5. **gtk-aufwand:** reicht "passend genug" oder soll firefox/gtk mehr aufmerksamkeit bekommen?
6. **test-umgebung:** vm, zweiter benutzer oder direkt im eigenen profil (nicht empfohlen)?
7. **verteilung:** nur privat nutzen oder später veröffentlichen (store.kde.org / aur)? bei veröffentlichung wird die lizenzprüfung strenger.

---

## 13. startprompt für claude code (zum kopieren)

> lies `plasma-xp-strukturplan.md` komplett. beginne mit phase 0: prüfe die umgebung, lege das repo-gerüst an, erstelle `tokens/luna.json` und die backup-/restore-skripte. ändere noch nichts an meiner echten plasma-konfiguration und nutze kein sudo. fasse am ende der phase zusammen, was du gefunden hast, und stelle mir die offenen entscheidungen aus abschnitt 12, bevor du phase 1 beginnst.
