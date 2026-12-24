#!/usr/bin/env python3
"""Legt den XP-Stil in ein Firefox-Profil – oder nimmt ihn wieder heraus.

  ./scripts/firefox-theme.py                    zeigt nur, was passieren würde (ändert nichts)
  ./scripts/firefox-theme.py --apply            einrichten (fragt vorher)
  ./scripts/firefox-theme.py --remove           alles zurücknehmen (fragt vorher)
      --variant NAME     Farbe: blue, olive oder silver (sonst die bisherige, beim ersten Mal blue)
      --profile ORDNER   bestimmtes Profil (nötig, wenn mehrere in Frage kommen)
      --yes              ohne Rückfrage

Angelegt werden im Profil nur:
  chrome/plasma-xp-overlay/   Stil und fünf eigene Symbole
  chrome/userChrome.css       eine Zeile, die den Stil lädt
  user.js                     zwei Einstellungen (Stil laden; Fensterleiste vom System)
Gibt es userChrome.css oder user.js schon, bricht das Skript ab und nennt die Zeilen zum
Selbsteintragen. Stehen sie dann darin, lässt es die Datei in Ruhe und richtet nur den Rest ein. Vorher wird gesichert nach ~/.local/share/plasma-xp-overlay/firefox-backup-…/.
Firefox muss geschlossen sein. Kein root.
"""
import argparse
import configparser
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "src" / "firefox"
HOME = Path.home()
STATE = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share") / "plasma-xp-overlay"
MANIFEST = STATE / "firefox-manifest.json"
BASES = (".mozilla/firefox", ".config/mozilla/firefox", ".cachy", ".librewolf", ".config/librewolf/librewolf")
MARK = "plasma-xp-overlay"
FOLDER = f"chrome/{MARK}"
IMPORT = f'@import url("{MARK}/luna.css");'
PREFS = {"toolkit.legacyUserProfileCustomizations.stylesheets": "true", "browser.tabs.inTitlebar": "0"}


def die(text):
    sys.exit(f"FEHLER: {text}")


def find_profiles():
    """Standardprofile aus allen gefundenen profiles.ini."""
    found = []
    for base in BASES:
        ini = HOME / base / "profiles.ini"
        if not ini.is_file():
            continue
        cfg = configparser.ConfigParser(interpolation=None, strict=False)
        cfg.read(ini, encoding="utf-8")
        profiles = [s for s in cfg.sections() if s.startswith("Profile") and cfg.has_option(s, "Path")]
        # Firefox merkt sich das Standardprofil je Installation; „Default=1“ ist die ältere Angabe
        wanted = [cfg[s]["Default"] for s in cfg.sections() if s.startswith("Install") and cfg.has_option(s, "Default")]
        wanted = wanted or [cfg[s]["Path"] for s in profiles if cfg.get(s, "Default", fallback="") == "1"]
        wanted = wanted or ([cfg[profiles[0]]["Path"]] if len(profiles) == 1 else [])
        found += [p for w in wanted if (p := (HOME / base / w).resolve()).is_dir() and p not in found]
    return found


def running(profile):
    """Firefox legt im Profil den Symlink „lock“ -> „IP:+PID“ an; nach einem Absturz bleibt er liegen."""
    lock = profile / "lock"
    if not lock.is_symlink():
        return False
    m = re.search(r"\+(\d+)$", os.readlink(lock))
    return not m or Path(f"/proc/{m[1]}").exists()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wanted_files(variant):
    """Im Profil heißt der Stil immer luna.css, egal in welcher Farbe."""
    style = SOURCE / ("luna.css" if variant == "blue" else f"luna-{variant}.css")
    if not style.is_file():
        die(f"{style} fehlt – bitte python3 tools/make-firefox.py ausführen.")
    files = {f"{FOLDER}/luna.css": style.read_bytes()}
    files.update({f"{FOLDER}/{p.name}": p.read_bytes() for p in sorted(SOURCE.glob("*.svg"))})
    files["chrome/userChrome.css"] = f"/* {MARK}: angelegt von scripts/firefox-theme.py */\n{IMPORT}\n".encode()
    files["user.js"] = (f"// {MARK}: angelegt von scripts/firefox-theme.py\n"
                        + "".join(f'user_pref("{k}", {v});\n' for k, v in PREFS.items())).encode()
    return files


def pref_line(name):
    return re.compile(r'^user_pref\("' + re.escape(name) + r'",\s*(.*)\);[ \t]*\r?\n?', re.M)


def read_prefs(profile):
    path = profile / "prefs.js"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    return {k: (m[1] if (m := pref_line(k).search(text)) else None) for k in PREFS}


def restore_prefs(profile, before):
    """Firefox übernimmt user.js dauerhaft in prefs.js. Nur unsere zwei Zeilen zurücksetzen."""
    path = profile / "prefs.js"
    if not path.is_file():
        return
    text = old = path.read_text(encoding="utf-8")
    for name, value in before.items():
        m = pref_line(name).search(text)
        if name not in PREFS or not m or m[1] != PREFS[name]:
            continue            # inzwischen vom Nutzer geändert: so lassen
        line = "" if value is None else f'user_pref("{name}", {value});\n'
        text = text[:m.start()] + line + text[m.end():]
    if text != old:
        tmp = path.with_name(f"prefs.js.{MARK}")
        tmp.write_text(text, encoding="utf-8")
        shutil.copymode(path, tmp)
        tmp.replace(path)


def has_lines(profile, name):
    """Der Nutzer hat unsere Zeilen selbst in seine Datei eingetragen."""
    path = profile / name
    if name not in ("user.js", "chrome/userChrome.css") or not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    if name == "user.js":
        return all((m := pref_line(k).search(text)) and m[1] == v for k, v in PREFS.items())
    return re.search("^" + re.escape(IMPORT), text, re.M) is not None


def backup(profile):
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    dest = STATE / f"firefox-backup-{stamp}"
    dest.mkdir(parents=True, mode=0o700)
    for name in ("user.js", "prefs.js"):
        if (profile / name).is_file():
            shutil.copy2(profile / name, dest / name)
    if (profile / "chrome").is_dir():
        shutil.copytree(profile / "chrome", dest / "chrome", symlinks=True)
    (dest / "PROFIL.txt").write_text(f"{profile}\n", encoding="utf-8")
    return dest


def confirm(question, assume_yes):
    if assume_yes:
        return
    if not sys.stdin.isatty():
        die("Keine Rückfrage möglich (kein Terminal). Mit --yes bestätigen.")
    if input(f"{question} [j/N] ").strip().lower() not in ("j", "ja", "y"):
        sys.exit("Abgebrochen, nichts geändert.")


def load_manifest():
    if not MANIFEST.is_file():
        return None
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for name in data["files"]:
        if name not in ("user.js", "chrome/userChrome.css") and not re.fullmatch(re.escape(FOLDER) + r"/[a-z]+\.(css|svg)", name):
            die(f"Ungültiger Eintrag in {MANIFEST}: {name}")
    return data


def remove_files(profile, files):
    """Entfernt nur unveränderte eigene Dateien; liefert die stehen gelassenen."""
    kept = []
    for name, checksum in files.items():
        path = profile / name
        if path.is_symlink() or (path.is_file() and digest(path) != checksum):
            kept.append(name)
        elif path.is_file():
            path.unlink()
    for folder in (profile / FOLDER, profile / "chrome"):
        if folder.is_dir() and not folder.is_symlink() and not any(folder.iterdir()):
            folder.rmdir()
    return kept


def apply(profile, manifest, args):
    variant = args.variant or (manifest or {}).get("variant", "blue")
    files = wanted_files(variant)
    owned = manifest["files"] if manifest else {}
    manual = [n for n in files if (profile / n).is_file() and not (n in owned and digest(profile / n) == owned[n])
              and has_lines(profile, n)]
    for name in manual:
        del files[name]
    foreign = [n for n in files if (profile / n).is_symlink() or
               ((profile / n).exists() and not (n in owned and digest(profile / n) == owned[n]))]
    if (profile / FOLDER).is_symlink():
        foreign.append(FOLDER)
    print(f"Profil: {profile}\nFarbe: {variant}")
    if foreign:
        print("\nDiese Dateien gibt es schon oder sie wurden geändert; sie bleiben unberührt:")
        print("".join(f"  {n}\n" for n in foreign))
        print("Selbst eintragen – ganz oben in chrome/userChrome.css:\n  " + IMPORT)
        print("und in user.js:\n" + "".join(f'  user_pref("{k}", {v});\n' for k, v in PREFS.items()))
        die("Nichts geändert.")
    for name in manual:
        print(f"  {name} enthält die nötigen Zeilen schon und bleibt unverändert.")
    print("Angelegt wird darin:")
    print("".join(f"  {n}\n" for n in files))
    print("Einstellungen in user.js:")
    print("".join(f"  {k} = {v}\n" for k, v in PREFS.items()))
    if not args.apply:
        print("Probelauf: nichts geändert. Einrichten mit --apply")
        return
    if running(profile):
        die("Firefox läuft noch mit diesem Profil. Bitte schließen und noch einmal starten.")
    confirm("Einrichten?", args.yes)
    print(f"Sicherung: {backup(profile)}")
    before = manifest["prefs"] if manifest else read_prefs(profile)
    if manifest:
        remove_files(profile, owned)
    data = {"profile": str(profile), "variant": variant, "prefs": before, "manual": manual, "files": {n: hashlib.sha256(b).hexdigest() for n, b in files.items()}}
    # Liste zuerst: bricht etwas ab, kann --remove trotzdem aufräumen
    tmp = MANIFEST.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(MANIFEST)
    for name, content in files.items():
        (profile / name).parent.mkdir(parents=True, exist_ok=True)
        (profile / name).write_bytes(content)
    print(f"Fertig. Firefox starten. Zurücknehmen: {sys.argv[0]} --remove")


def remove(manifest, args):
    if not manifest:
        print("Der Firefox-Stil ist nicht eingerichtet.")
        return
    profile = Path(manifest["profile"])
    if not profile.is_dir():
        die(f"Das Profil gibt es nicht mehr: {profile}")
    if running(profile):
        die("Firefox läuft noch mit diesem Profil. Bitte schließen und noch einmal starten.")
    print(f"Profil: {profile}\nEntfernt werden:")
    print("".join(f"  {n}\n" for n in manifest["files"]))
    confirm("Zurücknehmen?", args.yes)
    print(f"Sicherung: {backup(profile)}")
    kept = remove_files(profile, manifest["files"])
    restore_prefs(profile, manifest["prefs"])
    MANIFEST.unlink()
    for name in manifest.get("manual", []):
        print(f"Hinweis: Die Zeilen in {name} hast du selbst eingetragen – bitte selbst entfernen.")
    for name in kept:
        print(f"Hinweis: {name} wurde nach dem Einrichten geändert und bleibt stehen.")
    print("Fertig. Firefox sieht beim nächsten Start wieder aus wie vorher.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true")
    group.add_argument("--remove", action="store_true")
    ap.add_argument("--variant", choices=("blue", "olive", "silver"))
    ap.add_argument("--profile")
    ap.add_argument("--yes", action="store_true")
    args = ap.parse_args()
    if os.getuid() == 0:
        die("Bitte nicht als root ausführen.")
    manifest = load_manifest()
    if args.remove:
        return remove(manifest, args)
    if args.profile:
        profiles = [Path(args.profile).expanduser().resolve()]
        if not ((profiles[0] / "prefs.js").is_file() or (profiles[0] / "times.json").is_file()):
            die(f"Das ist kein Firefox-Profil (keine prefs.js): {profiles[0]}")
    elif manifest:
        profiles = [Path(manifest["profile"])]
    else:
        profiles = find_profiles()
    if not profiles:
        die("Kein Firefox-Profil gefunden. Firefox einmal starten oder --profile ORDNER angeben "
            "(der Ordner steht in Firefox unter about:support → Profilordner).")
    if len(profiles) > 1:
        print("Mehrere Profile gefunden. Bitte eines auswählen:")
        for p in profiles:
            print(f"  --profile '{p}'")
        sys.exit(1)
    if not profiles[0].is_dir():
        die(f"Das Profil gibt es nicht mehr: {profiles[0]}")
    if manifest and Path(manifest["profile"]) != profiles[0]:
        die(f"Der Stil ist schon in einem anderen Profil eingerichtet ({manifest['profile']}). Dort zuerst --remove.")
    apply(profiles[0], manifest, args)


if __name__ == "__main__":
    main()
