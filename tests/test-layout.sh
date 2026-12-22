#!/usr/bin/env bash
# test-layout.sh – testet src/layout/xp-panel.js und scripts/apply-layout.sh.
#
# Teil 1 (braucht node): führt das Plasma-Skript mit einer nachgebauten Skript-API aus
#   (Namen wie in plasma-workspace v6.8.4, shell/scripting) und prüft Reihenfolge,
#   Leisten-Eigenschaften, Schnellstart-Pfade und das Verhalten bei belegtem Rand.
# Teil 2: apply-layout.sh mit einem qdbus6-Platzhalter in einem künstlichen Home.
#
# Aufruf: ./tests/test-layout.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAYOUT="$ROOT/src/layout/xp-panel.js"
APPLY="$ROOT/scripts/apply-layout.sh"

pass=0; fail=0
ok()  { echo "  ok    $*"; pass=$((pass + 1)); }
bad() { echo "  FAIL  $*"; fail=$((fail + 1)); }
check() { local msg="$1"; shift; if "$@"; then ok "$msg"; else bad "$msg"; fi; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "1) Plasma-Skript mit nachgebauter Skript-API"
if command -v node >/dev/null 2>&1; then
    cat > "$TMP/run.js" <<'EOS'
// Nachbau der benötigten Teile der plasmashell-Skript-API
const fs = require("fs");
const [layoutPath, scenario] = process.argv.slice(2);
const log = { printed: [], panels: [], removed: 0 };
let existing = [];
function makePanel(location) {
    const p = { location, widgets: [], remove() { log.removed++; } };
    p.addWidget = (plugin) => {
        const w = { plugin, config: {}, group: null };
        w.writeConfig = (k, v) => { w.config[(w.currentConfigGroup || []).join("/") + "/" + k] = v; };
        p.widgets.push(w);
        return w;
    };
    return p;
}
const all = ["org.kde.plasma.kickoff", "org.kde.plasma.quicklaunch", "org.kde.plasma.taskmanager",
             "org.kde.plasma.systemtray", "org.kde.plasma.digitalclock"];
const api = {
    print: (s) => log.printed.push(String(s)),
    panels: () => existing,
    Panel: function (plugin) { const p = makePanel("top"); p.plugin = plugin || "org.kde.panel"; log.panels.push(p); return p; },
    knownWidgetTypes: scenario === "no-addons" ? all.filter((x) => !x.includes("quicklaunch"))
        : scenario === "xp" ? all.concat(["org.xpoverlay.panel", "org.xpoverlay.startmenu"]) : all,
    applicationExists: () => true,
    defaultApplication: (name, storage) => (name === "browser" && storage ? "firefox.desktop" : false),
    userDataPath: (type, path) => "/home/x/.local/share/" + path,
    fileExists: (p) => ["/usr/share/applications/org.kde.dolphin.desktop",
                        "/usr/share/applications/firefox.desktop"].includes(p),
};
if (scenario === "bottom-taken" || scenario === "replace") existing = [makePanel("bottom"), makePanel("left")];
let code = fs.readFileSync(layoutPath, "utf8");
if (scenario === "replace") code = "var replacePanels = true;\n" + code;
new Function(...Object.keys(api), code)(...Object.values(api));
const p = log.panels[0];
console.log(JSON.stringify({
    printed: log.printed, removed: log.removed, count: log.panels.length,
    panel: p && { plugin: p.plugin, location: p.location, height: p.height, floating: p.floating, opacity: p.opacity,
                  lengthMode: p.lengthMode, hiding: p.hiding,
                  widgets: p.widgets.map((w) => w.plugin),
                  config: Object.fromEntries(p.widgets.map((w) => [w.plugin, w.config])) },
}));
EOS
    run() { node "$TMP/run.js" "$LAYOUT" "$1"; }
    j() { python3 -c "import json,sys; d=json.load(sys.stdin); print($1)"; }

    out="$(run fresh)"
    check "eine Leiste angelegt" test "$(j 'd["count"]' <<< "$out")" = 1
    check "Reihenfolge Start → Schnellstart → Fensterliste → Tray → Uhr" \
        test "$(j '",".join(x.split(".")[-1] for x in d["panel"]["widgets"])' <<< "$out")" = "kickoff,quicklaunch,taskmanager,systemtray,digitalclock"
    check "unten, 30 px, deckend, nicht schwebend, volle Breite" \
        test "$(j '"%s %s %s %s %s %s" % tuple(d["panel"][k] for k in ("location","height","opacity","floating","lengthMode","hiding"))' <<< "$out")" = "bottom 30 opaque False fill none"
    check "Schnellstart: Dolphin und Standard-Browser als Dateipfad" \
        test "$(j '",".join(d["panel"]["config"]["org.kde.plasma.quicklaunch"]["General/launcherUrls"])' <<< "$out")" = "file:///usr/share/applications/org.kde.dolphin.desktop,file:///usr/share/applications/firefox.desktop"
    check "Fensterliste ohne angeheftete Programme" \
        test "$(j 'd["panel"]["config"]["org.kde.plasma.taskmanager"]["General/launchers"]' <<< "$out")" = "[]"
    check "Uhr ohne Datum" test "$(j 'd["panel"]["config"]["org.kde.plasma.digitalclock"]["Appearance/showDate"]' <<< "$out")" = "False"
    check "meldet OK" grep -q "OK: XP-Taskleiste angelegt" <<< "$out"

    check "ohne eigene Teile: Plasmas Standardleiste" test "$(j 'd["panel"]["plugin"]' <<< "$out")" = "org.kde.panel"
    check "  … mit Hinweis auf fehlendes Startmenü" grep -q "org.xpoverlay.startmenu fehlt" <<< "$out"

    out="$(run xp)"
    check "mit eigenen Teilen: Leiste org.xpoverlay.panel" test "$(j 'd["panel"]["plugin"]' <<< "$out")" = "org.xpoverlay.panel"
    check "  … Startmenü org.xpoverlay.startmenu statt Kickoff" \
        test "$(j '",".join(d["panel"]["widgets"])' <<< "$out")" = "org.xpoverlay.startmenu,org.kde.plasma.quicklaunch,org.kde.plasma.taskmanager,org.kde.plasma.systemtray,org.kde.plasma.digitalclock"
    check "  … ohne Hinweise auf fehlende Teile" bash -c "! grep -q 'fehlt' <<< '$out'"

    out="$(run bottom-taken)"
    check "unten belegt, ohne --replace: keine neue Leiste" test "$(j 'd["count"]' <<< "$out")" = 0
    check "  … und nichts entfernt" test "$(j 'd["removed"]' <<< "$out")" = 0
    check "  … und meldet FEHLER statt OK" bash -c "grep -q FEHLER <<< '$out' && ! grep -q 'OK:' <<< '$out'"

    out="$(run replace)"
    check "--replace entfernt beide vorhandenen Leisten" test "$(j 'd["removed"]' <<< "$out")" = 2
    check "  … und legt die neue an" test "$(j 'd["count"]' <<< "$out")" = 1

    out="$(run no-addons)"
    check "ohne kdeplasma-addons: Schnellstart übersprungen" \
        test "$(j '",".join(x.split(".")[-1] for x in d["panel"]["widgets"])' <<< "$out")" = "kickoff,taskmanager,systemtray,digitalclock"
    check "  … mit Hinweis" grep -q "kdeplasma-addons" <<< "$out"
else
    echo "  (übersprungen: node fehlt)"
fi

echo "2) apply-layout.sh"
export HOME="$TMP/home"
mkdir -p "$HOME/.config" "$TMP/bin"
unset XDG_DATA_HOME
echo "[General]" > "$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc"
QLOG="$TMP/qdbus.log"
# qdbus6-Platzhalter: protokolliert das Skript, antwortet wie plasmashell
cat > "$TMP/bin/qdbus6" <<EOS
#!/bin/bash
if [[ \$# -le 2 ]]; then exit 0; fi
printf '%s\n' "\$4" > "$QLOG"
if [[ -f "$TMP/fail" ]]; then echo "FEHLER: Am unteren Rand ist schon eine Leiste."; else echo "OK: XP-Taskleiste angelegt."; fi
EOS
chmod +x "$TMP/bin/qdbus6"
export PATH="$TMP/bin:$PATH"
DATA="$HOME/.local/share"

"$APPLY" >/dev/null
check "Probelauf ruft plasmashell nicht auf" test ! -e "$QLOG"
check "Probelauf legt keine Sicherung an" test ! -e "$DATA/plasma-xp-overlay"

"$APPLY" --apply >/dev/null
check "--apply schickt das Skript an plasmashell" grep -q "XP-Taskleiste" "$QLOG"
check "  … ohne Ersetzen" grep -qx "var replacePanels = false;" "$QLOG"
check "Sicherung vor-layout angelegt" bash -c "ls -d '$DATA'/plasma-xp-overlay/backup-*-vor-layout >/dev/null 2>&1"
check "  … mit der Panel-Datei" bash -c "ls '$DATA'/plasma-xp-overlay/backup-*-vor-layout/files/.config/plasma-org.kde.plasma.desktop-appletsrc >/dev/null 2>&1"

sleep 1
"$APPLY" --apply --replace >/dev/null
check "--replace wird weitergegeben" grep -qx "var replacePanels = true;" "$QLOG"

touch "$TMP/fail"
check "Fehler von plasmashell → Exit ≠ 0" bash -c "! '$APPLY' --apply >/dev/null 2>&1"
check "  … mit Hinweis auf restore-config.sh" bash -c "'$APPLY' --apply 2>&1 | grep -q restore-config.sh"
check "unbekannte Option abgelehnt" bash -c "! '$APPLY' --bla >/dev/null 2>&1"

echo
echo "Ergebnis: $pass bestanden, $fail fehlgeschlagen"
[[ $fail -eq 0 ]]
