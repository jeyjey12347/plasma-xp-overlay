#!/usr/bin/env bash
# stage.sh – legt den Paketinhalt unter ZIEL ab (für PKGBUILD und tests/test-package.py).
#
# Aufruf: ./packaging/stage.sh ZIEL [VERSION]      vorher ./tools/build.sh
#
#   ZIEL/usr/bin/plasma-xp-overlay                 Startbefehl
#   ZIEL/usr/share/plasma-xp-overlay/              fertig gebautes Theme und Skripte
#   ZIEL/usr/share/doc, ZIEL/usr/share/licenses

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
die() { echo "FEHLER: $*" >&2; exit 1; }
[[ $# -ge 1 && -n "$1" ]] || die "Aufruf: $0 ZIEL [VERSION]"
[[ -f "$ROOT/build/sddm/luna-sddm/Main.qml" ]] || die "Erst bauen: ./tools/build.sh"
dest="$1"
version="${2:-unbekannt}"
share="$dest/usr/share/plasma-xp-overlay"

install -Dm755 "$ROOT/packaging/launcher.sh" "$dest/usr/bin/plasma-xp-overlay"
install -d "$share/scripts" "$share/src/layout" "$share/src/firefox"
# --no-preserve=ownership: Eigentümer ist der Bauende (unter fakeroot: root)
cp -a --no-preserve=ownership "$ROOT/build" "$share/build"
cp "$ROOT"/src/layout/*.js "$share/src/layout/"
cp -R "$ROOT"/src/firefox/. "$share/src/firefox/"
for f in install.sh uninstall.sh apply-layout.sh backup-config.sh restore-config.sh sddm-theme.sh firefox-theme.py; do
    install -m755 "$ROOT/scripts/$f" "$share/scripts/$f"
done
install -m644 "$ROOT/scripts/backup-files.txt" "$share/scripts/"
echo "$version" > "$share/VERSION"
install -Dm644 -t "$dest/usr/share/doc/plasma-xp-overlay" "$ROOT/README.md" "$ROOT/CREDITS.md"
install -Dm644 -t "$dest/usr/share/licenses/plasma-xp-overlay" "$ROOT"/LICENSES/*.txt
find "$share" -name .gitkeep -type f -delete
chmod -R u=rwX,go=rX "$share"
