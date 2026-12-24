#!/usr/bin/env bash
# sddm-theme.sh – XP-Anmeldebildschirm für SDDM: ansehen, einrichten, wieder entfernen.
#
# Aufruf:
#   ./scripts/sddm-theme.sh                  Probelauf: zeigt, was sich ändern würde, und ändert nichts
#   ./scripts/sddm-theme.sh --preview        zeigt den Anmeldebildschirm in einem Fenster (ohne root)
#   sudo ./scripts/sddm-theme.sh --apply     richtet ihn ein
#   sudo ./scripts/sddm-theme.sh --remove    entfernt genau das wieder
#
# Es legt nur Eigenes an und ändert keine vorhandene Datei:
#   /usr/share/sddm/themes/luna-sddm/              (Kopie von build/sddm/luna-sddm)
#   /etc/sddm.conf.d/zz-plasma-xp-overlay.conf     (zwei Zeilen: [Theme] Current=luna-sddm)
# SDDM wird nicht neu gestartet; der neue Bildschirm erscheint beim nächsten Abmelden oder Start.
#
# Not-Aus (Strg+Alt+F3, anmelden):  sudo rm /etc/sddm.conf.d/zz-plasma-xp-overlay.conf

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="$ROOT/build/sddm/luna-sddm"
PREFIX="${XPO_ROOT:-}"                      # nur für tests/test-sddm.py: künstliches Wurzelverzeichnis
NAME=luna-sddm
DEST="$PREFIX/usr/share/sddm/themes/$NAME"
CONF_DIR="$PREFIX/etc/sddm.conf.d"
CONF="$CONF_DIR/zz-plasma-xp-overlay.conf"
MARK=".plasma-xp-overlay"                   # Liste der von uns angelegten Dateien
CONF_TEXT="# angelegt von plasma-xp-overlay (scripts/sddm-theme.sh); löschen stellt das vorige Theme wieder her
[Theme]
Current=$NAME"

die() { echo "FEHLER: $*" >&2; exit 1; }
usage() { sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; }

mode=dry
case "${1:-}" in
    "") ;;
    --preview|--apply|--remove) mode="${1#--}" ;;
    -h|--help) usage; exit 0 ;;
    *) usage; die "Unbekannte Option: $1" ;;
esac
[[ $# -le 1 ]] || die "Nur eine Option angeben."

# Greeter für Qt 6 (Theme verlangt QtVersion=6); fehlt er, nähme SDDM sein eingebautes Theme
GREETER="$PREFIX/usr/bin/sddm-greeter-qt6"

# Wert von [Theme] Current aus einer Datei, gelesen wie in SDDM (Kommentare ab #)
theme_in() {
    awk '{ sub(/#.*/, ""); gsub(/^[ \t]+|[ \t\r]+$/, "") }
         /^\[.*\]$/ { s = $0; next }
         s == "[Theme]" && /^Current[ \t]*=/ { sub(/^[^=]*=[ \t]*/, ""); v = $0; f = 1 }
         END { if (f) print v; else exit 1 }' "$1" 2>/dev/null
}
# Alle Dateien in der Reihenfolge von SDDM; die letzte gewinnt
conf_files() {
    local d f
    for d in "$PREFIX/usr/lib/sddm/sddm.conf.d" "$CONF_DIR"; do
        [[ -d "$d" ]] || continue
        while IFS= read -r f; do printf '%s\n' "$f"; done < <(find -L "$d" -maxdepth 1 -type f ! -name '.*' | sort)
    done
    [[ ! -f "$PREFIX/etc/sddm.conf" ]] || printf '%s\n' "$PREFIX/etc/sddm.conf"
}
show_effective() {
    local f v theme="(eingebautes Theme)" where="keine Einstellung"
    while IFS= read -r f; do
        if v="$(theme_in "$f")"; then theme="${v:-(eingebautes Theme)}"; where="${f#"$PREFIX"}"; fi
    done < <(conf_files)
    echo "$theme – aus: $where"
}
# Dateien, die nach unserer gelesen werden und das Theme ebenfalls setzen
overriding() {
    local f after
    while IFS= read -r f; do
        [[ "$f" != "$CONF" ]] || continue
        after=0
        if [[ "$f" == "$PREFIX/etc/sddm.conf" ]]; then
            after=1
        elif [[ "$f" == "$CONF_DIR/"* && "$(printf '%s\n%s\n' "$f" "$CONF" | sort | tail -n1)" == "$f" ]]; then
            after=1
        fi
        if [[ $after -eq 1 ]] && theme_in "$f" >/dev/null; then echo "${f#"$PREFIX"}"; fi
    done < <(conf_files)
}

check_source() {
    [[ -f "$SRC/Main.qml" && -f "$SRC/metadata.desktop" ]] || die "Erst bauen (ohne sudo): ./tools/build.sh"
    # als root nur gewöhnliche Dateien kopieren, keinen Verweisen folgen
    [[ -z "$(find "$SRC" ! -type f ! -type d)" ]] || die "Unerwartete Verweise in $SRC – bitte ./tools/build.sh erneut ausführen."
}
check_target() {
    [[ ! -L "$DEST" && ! -L "$CONF" ]] || die "$DEST oder $CONF ist ein Verweis und nicht von diesem Projekt."
    [[ ! -e "$DEST" || -f "$DEST/$MARK" ]] || die "$DEST gibt es schon und stammt nicht von diesem Projekt."
    [[ ! -e "$CONF" ]] || grep -q 'plasma-xp-overlay' "$CONF" || die "$CONF gibt es schon und stammt nicht von diesem Projekt."
}
check_system() {
    [[ -d "$PREFIX/usr/share/sddm" ]] || die "SDDM ist nicht installiert (/usr/share/sddm fehlt)."
    [[ -x "$GREETER" ]] || die "/usr/bin/sddm-greeter-qt6 fehlt; ohne ihn zeigt SDDM dieses Theme nicht an."
    local over; over="$(overriding)"
    [[ -z "$over" ]] || die "Diese Datei legt das Theme selbst fest und hat Vorrang: ${over//$'\n'/, }
  Ich ändere keine fremden Dateien. Dort die Zeile Current=… unter [Theme] mit # auskommentieren, dann erneut starten."
}
need_root() {
    [[ -n "$PREFIX" || $EUID -eq 0 ]] || die "Dafür sind root-Rechte nötig: sudo ./scripts/sddm-theme.sh --$mode"
}
# Entfernt die Dateien aus unserer Liste; Fremdes im Ordner bleibt liegen
remove_theme() {
    [[ -f "$DEST/$MARK" ]] || return 0
    local f
    while IFS= read -r f; do
        [[ -n "$f" && "$f" != /* && "$f" != *..* ]] || continue
        rm -f -- "${DEST:?}/${f:?}"
    done < "$DEST/$MARK"
    rm -f -- "${DEST:?}/${MARK:?}"
    # nur leere Ordner; ein nicht leerer bleibt
    find "${DEST:?}" -depth -type d -exec rmdir --ignore-fail-on-non-empty -- {} +
}

case "$mode" in
preview)
    check_source
    [[ -x "$GREETER" ]] || die "/usr/bin/sddm-greeter-qt6 fehlt (gehört zum Paket sddm)."
    echo "Vorschau – beenden mit Alt+F4 oder Strg+C hier im Terminal. Anmelden und Ausschalten sind ohne Funktion."
    exec "$GREETER" --test-mode --theme "$SRC"
    ;;
dry)
    check_source; check_target; check_system
    echo "Probelauf – es wird nichts geändert."
    echo
    echo "Aktuelles Theme: $(show_effective)"
    echo
    echo "Mit --apply würde angelegt:"
    echo "  ${DEST#"$PREFIX"}/  ($(find "$SRC" -type f | wc -l) Dateien, gehören root)"
    echo "  ${CONF#"$PREFIX"}  mit diesem Inhalt:"
    while IFS= read -r line; do echo "      $line"; done <<< "$CONF_TEXT"
    echo
    echo "Vorhandene Dateien werden nicht geändert, SDDM wird nicht neu gestartet."
    echo "Ansehen (ohne root):  ./scripts/sddm-theme.sh --preview"
    echo "Einrichten:           sudo ./scripts/sddm-theme.sh --apply"
    ;;
apply)
    need_root; check_source; check_target; check_system
    umask 022
    remove_theme
    mkdir -p "$DEST"
    # Liste zuerst: Bricht das Kopieren ab, räumt --remove trotzdem auf
    (cd "$SRC" && find . -type f -printf '%P\n' | sort) > "$DEST/$MARK"
    while IFS= read -r f; do install -D -m 644 -- "$SRC/$f" "$DEST/$f"; done < "$DEST/$MARK"
    mkdir -p "$CONF_DIR"
    printf '%s\n' "$CONF_TEXT" > "$CONF"         # zuletzt: erst jetzt benutzt SDDM das Theme
    echo "Eingerichtet. Aktuelles Theme: $(show_effective)"
    echo "Es erscheint beim nächsten Abmelden oder Neustart."
    echo "Zurück:  sudo ./scripts/sddm-theme.sh --remove"
    echo "Not-Aus: Strg+Alt+F3, anmelden, dann: sudo rm ${CONF#"$PREFIX"}"
    ;;
remove)
    need_root; check_target
    rm -f -- "${CONF:?}"                         # zuerst: danach benutzt SDDM wieder das vorige Theme
    remove_theme
    [[ ! -e "$DEST" ]] || echo "Hinweis: In ${DEST#"$PREFIX"} liegen noch fremde Dateien; sie bleiben."
    echo "Entfernt. Aktuelles Theme: $(show_effective)"
    ;;
esac
