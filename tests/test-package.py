#!/usr/bin/env python3
"""Frische Installation und Deinstallation (Phase 9): Paketinhalt bauen, einrichten, aktivieren, entfernen.

Zweimal in einem künstlichen Home: ganz leer (neuer Benutzer) und mit vorhandener Konfiguration. Nach
„uninstall --restore“ muss das Home Datei für Datei aussehen wie vorher; übrig bleiben dürfen nur die
Sicherungen und leere Standardordner. Die Plasma-Befehle sind Attrappen, die ihre Einstellungen wirklich in Dateien schreiben.
Voraussetzung: ./tools/build.sh. Nicht als root (install.sh verweigert das).

Aufruf: python3 tests/test-package.py [PAKETORDNER]    ohne Angabe wird packaging/stage.sh benutzt
"""
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ".local/share/plasma-xp-overlay"
passed = failed = 0


def ok(cond, msg):
    global passed, failed
    passed, failed = passed + bool(cond), failed + (not cond)
    if not cond:
        print(f"  FAIL  {msg}")


def same(got, want, msg):
    ok(got == want, f"{msg}\n        erwartet: {want}\n        erhalten: {got}")


# Eine Datei für alle Attrappen; der Name des Aufrufs entscheidet
STUB = r'''#!/usr/bin/env python3
import os, sys
from pathlib import Path
home, name, args = Path(os.environ["HOME"]), Path(sys.argv[0]).name, sys.argv[1:]
config = home / ".config"

def write(file, group, key, value):
    path = Path(file) if os.path.isabs(file) else config / file
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = path.read_text().splitlines() if path.exists() else []
    head = f"[{group}]"
    if head not in lines:
        lines += [head]
    i = lines.index(head) + 1
    while i < len(lines) and not lines[i].startswith("["):
        if lines[i].startswith(key + "="):
            del lines[i]
            break
        i += 1
    lines.insert(lines.index(head) + 1, f"{key}={value}")
    path.write_text("\n".join(lines) + "\n")

def option(flag, default=None):
    return args[args.index(flag) + 1] if flag in args else default

if name == "kwriteconfig6":
    write(option("--file"), option("--group"), option("--key"), args[-1])
elif name == "kreadconfig6":
    path = config / option("--file")
    group = None
    for line in path.read_text().splitlines() if path.exists() else []:
        if line.startswith("["):
            group = line[1:-1]
        elif group == option("--group") and line.startswith(option("--key") + "="):
            print(line.split("=", 1)[1])
elif name == "plasma-apply-lookandfeel":
    pkg = home / ".local/share/plasma/look-and-feel" / args[-1]
    if "--resetLayout" in args or not (pkg / "contents/defaults").is_file():
        sys.exit(1)
    write("kdedefaults/kdeglobals", "General", "ColorScheme", "LunaBlue")
    write("kdeglobals", "KDE", "LookAndFeelPackage", args[-1])
elif name == "plasma-apply-colorscheme":
    if not (home / ".local/share/color-schemes" / (args[0] + ".colors")).is_file():
        sys.exit(1)
    write("kdeglobals", "General", "ColorScheme", args[0])
elif name == "plasma-apply-cursortheme":
    if not (home / ".icons" / args[0] / "cursors").is_dir():
        sys.exit(1)
    write("kcminputrc", "Mouse", "cursorTheme", args[0])
elif name == "plasma-apply-desktoptheme":
    write("plasmarc", "Theme", "name", args[0])
elif name == "plasma-apply-wallpaperimage":
    write("plasma-org.kde.plasma.desktop-appletsrc", "Containments", "Image", args[0])
elif name == "plasma-changeicons":
    write("kdeglobals", "Icons", "Theme", args[0])
elif name == "gsettings":
    store = Path(os.environ["GSET"]) / args[2]
    if args[0] == "get":
        if not store.exists():
            sys.exit(1)
        print(store.read_text().strip())
    else:
        v = args[3]
        store.write_text((v if v in ("true", "false") or v.startswith("'") else f"'{v}'") + "\n")
elif name == "dbus-send":
    sys.exit(1 if "GtkConfig" in " ".join(args) else 0)      # Dienst fehlt: install.sh schreibt selbst
elif name == "fc-list":
    print("Fira Sans")
'''
COMMANDS = ("kwriteconfig6 kreadconfig6 plasma-apply-lookandfeel plasma-apply-colorscheme plasma-apply-cursortheme "
            "plasma-apply-desktoptheme plasma-apply-wallpaperimage gsettings dbus-send fc-list fc-cache kbuildsycoca6").split()


def snapshot(home):
    out = {}
    for p in sorted(home.rglob("*")):
        rel = str(p.relative_to(home))
        if rel == STATE or rel.startswith(STATE + "/"):
            continue
        out[rel] = ("link", os.readlink(p)) if p.is_symlink() else ("dir",) if p.is_dir() else (oct(stat.S_IMODE(p.stat().st_mode)), p.read_bytes())
    return out


def package(pkg):
    print("1) Paketinhalt")
    names = {str(p.relative_to(pkg)) for p in pkg.rglob("*") if not p.is_dir() or p.is_symlink()}
    names = {n for n in names if not n.startswith(".")}         # .PKGINFO usw. von makepkg
    allowed = ("usr/share/plasma-xp-overlay/", "usr/share/doc/plasma-xp-overlay/", "usr/share/licenses/plasma-xp-overlay/")
    same([n for n in names if n != "usr/bin/plasma-xp-overlay" and not n.startswith(allowed)], [], "liegt nur in eigenen Ordnern")
    ok(not [n for n in names if n.endswith((".gitkeep", ".pyc")) or "/tests/" in n], "keine Entwicklungsdateien")
    broken = [str(p) for p in pkg.rglob("*") if p.is_symlink() and not p.exists()]
    same(broken, [], "keine toten Verweise")
    same([str(p) for p in pkg.rglob("*") if p.is_symlink() and os.readlink(p).startswith("/")], [], "keine absoluten Verweise")
    ok(all(p.is_symlink() or p.stat().st_mode & 0o022 == 0 for p in (pkg / "usr").rglob("*")), "nur für den Eigentümer schreibbar")
    ok(all(p.is_symlink() or p.stat().st_mode & 0o004 for p in (pkg / "usr").rglob("*")), "für alle lesbar")
    leak = [n for n in names if str(ROOT).encode() in ((pkg / n).read_bytes() if (pkg / n).is_file() else b"")]
    same(leak, [], "keine Pfade vom Baurechner")
    recipe = (ROOT / "packaging/PKGBUILD").read_text(encoding="utf-8")
    ok("@" not in recipe, "PKGBUILD ohne E-Mail-Adresse")
    for lic in re.search(r"license=\((.*?)\)", recipe)[1].replace("'", "").split():
        ok((pkg / f"usr/share/licenses/plasma-xp-overlay/{lic}.txt").is_file(), f"Lizenztext {lic}")


EXISTING = {
    ".config/kdeglobals": "[General]\nColorScheme=BreezeDark\n\n[Icons]\nTheme=breeze-dark\n",
    ".config/kwinrc": "[Windows]\nFocusPolicy=ClickToFocus\n",
    ".config/kcminputrc": "[Mouse]\ncursorTheme=breeze_cursors\n",
    ".config/plasma-org.kde.plasma.desktop-appletsrc": "[Containments][1]\nplugin=org.kde.panel\n",
    ".config/plasma_workspace.notifyrc": "[Event/startkde]\nAction=Popup\n",
    ".config/gtk-3.0/settings.ini": "[Settings]\ngtk-theme-name=Breeze\n",
    ".config/Kvantum/kvantum.kvconfig": "[General]\ntheme=KvFlat\n",
    ".config/Kvantum/Eigenes/Eigenes.kvconfig": "[x]\n",
    ".icons/anderer/index.theme": "[Icon Theme]\nName=x\n",
    ".local/share/color-schemes/Eigenes.colors": "[General]\n",
    ".local/share/themes/Eigenes/index.theme": "[x]\n",
    "Dokumente/brief.txt": "Hallo\n",
}


def cycle(pkg, title, files, number):
    print(f"{number}) {title}")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        home, bin_, gset, libexec, plugins = (tmp / n for n in ("home", "bin", "gset", "libexec", "plugins/styles"))
        for d in (home, bin_, gset, libexec, plugins):
            d.mkdir(parents=True)
        (plugins / "libkvantum.so").touch()
        for name in [*COMMANDS, "plasma-changeicons"]:
            p = (libexec if name == "plasma-changeicons" else bin_) / name
            p.write_text(STUB)
            p.chmod(0o755)
        for key, value in (("gtk-theme", "'Breeze'"), ("icon-theme", "'breeze-dark'"), ("overlay-scrolling", "true")):
            (gset / key).write_text(value + "\n")
        for rel, text in files.items():
            (home / rel).parent.mkdir(parents=True, exist_ok=True)
            (home / rel).write_text(text)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "XPO_", "XCURSOR"))}
        env.update(HOME=str(home), PATH=f"{bin_}:{env['PATH']}", GSET=str(gset), XPO_LIBEXEC_DIRS=str(libexec),
                   XPO_QT_PLUGIN_DIRS=str(plugins.parent))

        def run(*args, code=0):
            r = subprocess.run([pkg / "usr/bin/plasma-xp-overlay", *args], env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            same(r.returncode, code, f"{' '.join(args)}: Rückgabewert\n{r.stdout[-600:]}{r.stderr[-600:]}")
            return r.stdout + r.stderr

        before, gbefore, pbefore = snapshot(home), snapshot(gset), snapshot(pkg)
        run("install")
        ok({k: v for k, v in snapshot(home).items() if k in before} == before, "install ohne --apply ändert nichts Vorhandenes")
        run("install", "--apply")
        glob = (home / ".config/kdeglobals").read_text()
        ok(all(x in glob for x in ("ColorScheme=LunaBlue", "Theme=luna-icons", "Theme=luna-sounds", "widgetStyle=kvantum")), "aktiviert")
        manifest = (home / STATE / "install-manifest.txt").read_text().splitlines()
        ok(all(os.path.lexists(home / line[2:]) for line in manifest if line[:2] == "f "), "alle Dateien der Liste sind da")
        ok("unbekannt" not in manifest[1], "Fassung steht in der Liste")
        run("install", "--apply", "--variant", "silver")
        ok("ColorScheme=LunaSilver" in (home / ".config/kdeglobals").read_text(), "zweites Mal, andere Variante")
        ok("theme=LunaSilver" in (home / ".config/Kvantum/kvantum.kvconfig").read_text(), "  … auch die Bedienelemente")
        run("uninstall", "--dry-run")
        out = run("uninstall", "--yes", "--restore")
        after = snapshot(home)
        # Leere Ordner, die auch Plasma selbst anlegt, dürfen stehen bleiben
        same(sorted(k for k in set(after) - set(before) if after[k] != ("dir",)), [], "nach uninstall --restore bleibt keine Datei zurück")
        left = {k for k in after if k not in before}
        same(sorted(left - {".config", ".config/Kvantum", ".config/gtk-3.0", ".config/gtk-4.0", ".local", ".local/share"}), [], "  … und kein eigener Ordner")
        same(sorted(set(before) - set(after)), [], "  … fehlt nichts")
        same(sorted(k for k in before if k in after and before[k] != after[k]), [], "  … ist keine Datei verändert")
        same(snapshot(gset), gbefore, "  … GTK-Einstellungen wie vorher")
        ok(list((home / STATE).glob("backup-*")), "  … die Sicherungen sind noch da")
        ok("Nichts installiert" in run("uninstall", "--yes"), f"zweites uninstall: nichts zu tun ({len(out)} Zeichen Ausgabe zuvor)")
        same(snapshot(pkg), pbefore, "das Paket selbst wird nie verändert")
        ok("install --apply" in run(), "ohne Angabe: Hilfe")
        run("quatsch", code=1)
        for part in ("install", "uninstall", "layout", "firefox", "login", "backup", "restore"):
            ok(len(run(part, "--help")) > 80, f"{part} --help")


def main():
    if os.geteuid() == 0:
        sys.exit("Bitte nicht als root ausführen.")
    with tempfile.TemporaryDirectory() as tmp:
        if len(sys.argv) > 1:
            pkg = Path(sys.argv[1]).resolve()
        else:
            pkg = Path(tmp) / "pkg"
            subprocess.run([ROOT / "packaging/stage.sh", pkg, "test"], check=True)
        package(pkg)
        cycle(pkg, "Neuer Benutzer mit leerem Home", {}, 2)
        cycle(pkg, "Benutzer mit vorhandener Konfiguration", EXISTING, 3)
    print(f"Ergebnis: {passed} bestanden, {failed} fehlgeschlagen")
    return failed > 0


if __name__ == "__main__":
    sys.exit(main())
