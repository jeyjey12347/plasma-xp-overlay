#!/usr/bin/env python3
"""Prüft Firefox-Stil und scripts/firefox-theme.py in künstlichen Profilen. Das echte Profil bleibt unberührt.

Aufruf:  python3 tests/test-firefox.py
Ob Firefox jede Regel wirklich anwendet, lässt sich hier nicht prüfen (docs/TESTING.md, Phase 4b).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts/firefox-theme.py"
STYLES = {v: (ROOT / f"src/firefox/{n}.css").read_text(encoding="utf-8") for v, n in (("blue", "luna"), ("olive", "luna-olive"), ("silver", "luna-silver"))}
CSS = STYLES["blue"]
passed = failed = 0


def check(ok, msg):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    print(f"  {'ok  ' if ok else 'FAIL'}  {msg}")


def luminance(color):
    v = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def css():
    print("1) Stil")
    r = subprocess.run([sys.executable, ROOT / "tools/make-firefox.py", "--check"], capture_output=True, text=True)
    check(r.returncode == 0, "aktuell gegenüber Tokens und Symbolen")
    for variant, text in STYLES.items():
        print(f"   {variant}")
        style(text, 2.7 if variant == "olive" else 4.5)      # Oliv: Markierung wie im XP-Original, siehe DECISIONS


def style(text, low):
    body = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    check(body.count("{") == body.count("}") > 20, "Klammern vollständig")
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", body)
    selectors = [s.strip() for sel, _ in rules for s in re.split(r",\n", sel)]
    check(all(s.startswith("#main-window:not([privatebrowsingmode])") for s in selectors), "nur normale Browserfenster, private unverändert")
    decl = [d.strip() for _, block in rules for d in block.split(";") if d.strip()]
    check(all(d.endswith("!important") for d in decl), "jede Angabe mit Vorrang")
    urls = set(re.findall(r'url\("([^"]+)"\)', body))
    check(urls == {p.name for p in (ROOT / "src/firefox").glob("*.svg")} and len(urls) == 5, "alle Symbole da und benutzt")
    check("http" not in body and "@import" not in body, "lädt nichts aus dem Netz")
    pairs = []
    for sel, block in rules:
        back = re.search(r"background(?:-color)?: (#[0-9A-F]{6})", block)
        text = re.search(r"(?<![-\w])color: (#[0-9A-F]{6})", block)
        if back and text:
            a, b = sorted((luminance(back[1]), luminance(text[1])), reverse=True)
            pairs.append((a + 0.05) / (b + 0.05))
    check(len(pairs) >= 5 and min(pairs) >= low, f"Text lesbar (kleinster Kontrast {min(pairs):.1f}:1)")


class Home:
    def __init__(self, tmp, name):
        self.home = Path(tmp) / name
        self.home.mkdir()
        self.state = self.home / ".local/share/plasma-xp-overlay"

    def profile(self, name="abc.default-release", base=".mozilla/firefox", ini=True, prefs=""):
        p = self.home / base / name
        p.mkdir(parents=True)
        (p / "prefs.js").write_text('// Mozilla\nuser_pref("a.b", 1);\n' + prefs + 'user_pref("z", "ü");\n', encoding="utf-8")
        if ini:
            (p.parent / "profiles.ini").write_text(f"[Install4F96]\nDefault={name}\nLocked=1\n\n[Profile1]\nName=alt\nIsRelative=1\nPath=alt.default\nDefault=1\n\n"
                                                   f"[Profile0]\nName=neu\nIsRelative=1\nPath={name}\n\n[General]\nVersion=2\n")
        return p

    def run(self, *args):
        env = {k: v for k, v in os.environ.items() if k != "XDG_DATA_HOME"} | {"HOME": str(self.home)}
        return subprocess.run([sys.executable, SCRIPT, *args], env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def snapshot(folder):
    return {str(p.relative_to(folder)): p.read_bytes() for p in folder.rglob("*") if p.is_file()} | {
        str(p.relative_to(folder)) + "/": b"" for p in folder.rglob("*") if p.is_dir()}


def as_firefox(p):
    """Beim Start übernimmt Firefox user.js nach prefs.js."""
    text = (p / "prefs.js").read_text(encoding="utf-8")
    for line in re.findall(r"^user_pref.*$", (p / "user.js").read_text(encoding="utf-8"), re.M):
        name = line.split('"')[1]
        text = re.sub(rf'^user_pref\("{re.escape(name)}".*\n', "", text, flags=re.M) + line + "\n"
    (p / "prefs.js").write_text(text, encoding="utf-8")


def script(tmp):
    print("2) Einrichten und Zurücknehmen")
    h = Home(tmp, "normal")
    p = h.profile()
    before = snapshot(h.home)
    r = h.run()
    check(r.returncode == 0 and "Probelauf" in r.stdout and snapshot(h.home) == before, "ohne --apply ändert sich nichts")
    check(str(p) in r.stdout and "browser.tabs.inTitlebar = 0" in r.stdout, "  … und es steht da, was passieren würde")
    check(h.run("--apply").returncode != 0 and snapshot(h.home) == before, "ohne Terminal und ohne --yes: Abbruch")
    r = h.run("--apply", "--yes")
    check(r.returncode == 0, f"einrichten {r.stderr.strip()}")
    check((p / "chrome/userChrome.css").read_text().count('@import url("plasma-xp-overlay/luna.css");') == 1, "userChrome.css lädt den Stil")
    check((p / "chrome/plasma-xp-overlay/luna.css").read_text(encoding="utf-8") == CSS, "Stil angelegt")
    prefs = re.findall(r'^user_pref\("([^"]+)", (.*)\);$', (p / "user.js").read_text(), re.M)
    check(prefs == [("toolkit.legacyUserProfileCustomizations.stylesheets", "true"), ("browser.tabs.inTitlebar", "0")], "user.js: genau zwei Einstellungen")
    backups = list(h.state.glob("firefox-backup-*"))
    check(len(backups) == 1 and (backups[0] / "prefs.js").is_file() and backups[0].stat().st_mode & 0o77 == 0, "Sicherung, nur für den Nutzer lesbar")
    as_firefox(p)
    check(h.run("--apply", "--yes").returncode == 0, "erneut einrichten (Upgrade)")
    style_file = p / "chrome/plasma-xp-overlay/luna.css"
    check(h.run("--apply", "--yes", "--variant", "silver").returncode == 0 and style_file.read_text(encoding="utf-8") == STYLES["silver"], "auf Silber umstellen")
    r = h.run("--apply", "--yes")
    check("Farbe: silver" in r.stdout and style_file.read_text(encoding="utf-8") == STYLES["silver"], "ohne --variant bleibt die gewählte Farbe")
    check(sorted(f.name for f in style_file.parent.glob("*.css")) == ["luna.css"], "nur ein Stil im Profil")
    check(h.run("--variant", "pink").returncode != 0, "unbekannte Farbe abgelehnt")
    r = h.run("--remove", "--yes")
    left = {k: v for k, v in snapshot(p).items()}
    check(r.returncode == 0 and left == {k.split("abc.default-release/", 1)[1]: v for k, v in before.items() if "abc.default-release/" in k and not k.endswith("release/")},
          "zurücknehmen: Profil wieder genau wie vorher")
    check("nicht eingerichtet" in h.run("--remove", "--yes").stdout, "zweites Zurücknehmen: nichts zu tun")

    h = Home(tmp, "prefs")
    p = h.profile(prefs='user_pref("browser.tabs.inTitlebar", 1);\n')
    old = (p / "prefs.js").read_text(encoding="utf-8")
    h.run("--apply", "--yes")
    (p / "prefs.js").write_text(old.replace("inTitlebar\", 1", "inTitlebar\", 0"), encoding="utf-8")
    h.run("--remove", "--yes")
    check((p / "prefs.js").read_text(encoding="utf-8") == old, "eigener früherer Wert kommt zurück")

    print("3) Fremdes bleibt unberührt")
    h = Home(tmp, "fremd")
    p = h.profile()
    (p / "chrome").mkdir()
    (p / "chrome/userChrome.css").write_text("/* meins */\n")
    (p / "user.js").write_text('user_pref("x", 1);\n')
    before = snapshot(h.home)
    r = h.run("--apply", "--yes")
    check(r.returncode != 0 and snapshot(h.home) == before and "@import" in r.stdout, "vorhandene Dateien: Abbruch mit Anleitung")
    (p / "chrome/userChrome.css").write_text('@import url("plasma-xp-overlay/luna.css");\n/* meins */\n')
    with (p / "user.js").open("a") as f:
        f.write("".join(line.strip() + "\n" for line in r.stdout.splitlines() if "user_pref(" in line))
    mine = snapshot(p)
    r = h.run("--apply", "--yes")
    now = snapshot(p)
    check(r.returncode == 0 and all(now[k] == v for k, v in mine.items()) and "chrome/plasma-xp-overlay/luna.css" in now, "Zeilen selbst eingetragen: nur der Rest wird angelegt")
    r = h.run("--remove", "--yes")
    check(snapshot(p) == mine and "selbst entfernen" in r.stdout, "  … Zurücknehmen lässt die eigenen Dateien stehen")

    h = Home(tmp, "geaendert")
    p = h.profile()
    h.run("--apply", "--yes")
    with (p / "user.js").open("a") as f:
        f.write('user_pref("neu", 2);\n')
    r = h.run("--remove", "--yes")
    check((p / "user.js").is_file() and "bleibt stehen" in r.stdout and not (p / "chrome").exists(), "nachträglich geänderte Datei bleibt stehen")

    print("4) Profil finden und schützen")
    h = Home(tmp, "laeuft")
    p = h.profile()
    (p / "lock").symlink_to(f"127.0.1.1:+{os.getpid()}")
    before = snapshot(h.home)
    check(h.run("--apply", "--yes").returncode != 0 and snapshot(h.home) == before, "Firefox läuft: Abbruch")
    (p / "lock").unlink()
    (p / "lock").symlink_to("127.0.1.1:+999999999")
    check(h.run("--apply", "--yes").returncode == 0, "liegengebliebene Sperre nach einem Absturz stört nicht")

    h = Home(tmp, "zwei")
    a, b = h.profile(), h.profile("xyz.default", ".librewolf")
    r = h.run("--apply", "--yes")
    check(r.returncode != 0 and str(a) in r.stdout and str(b) in r.stdout, "zwei Browser: nachfragen statt raten")
    check(h.run("--apply", "--yes", "--profile", str(b)).returncode == 0 and (b / "user.js").exists() and not (a / "user.js").exists(), "--profile wählt aus")
    check(h.run("--apply", "--yes", "--profile", str(a)).returncode != 0, "zweites Profil erst nach --remove")
    h = Home(tmp, "neuer-ort")
    p = h.profile(base=".config/mozilla/firefox")
    check(h.run("--apply", "--yes").returncode == 0 and (p / "user.js").exists(), "Profil unter ~/.config/mozilla")
    h = Home(tmp, "leer")
    check("Kein Firefox-Profil" in h.run("--apply", "--yes").stderr, "kein Profil: verständliche Meldung")
    check(h.run("--apply", "--yes", "--profile", str(h.home)).returncode != 0, "beliebiger Ordner wird abgelehnt")
    h = Home(tmp, "manifest")
    p = h.profile()
    h.run("--apply", "--yes")
    m = h.state / "firefox-manifest.json"
    m.write_text(m.read_text().replace('"user.js"', '"../../../.bashrc"'))
    check(h.run("--remove", "--yes").returncode != 0 and (p / "user.js").exists(), "veränderte Liste mit fremdem Pfad wird abgelehnt")


if __name__ == "__main__":
    if os.getuid() == 0:
        # das Skript verweigert root zu Recht: Test als normaler Benutzer wiederholen
        user = next((u for u in ("tester", "nobody") if shutil.which("runuser") and subprocess.run(["id", u], capture_output=True).returncode == 0), None)
        sys.exit(subprocess.run(["runuser", "-u", user, "--", sys.executable, "-B", __file__]).returncode if user else "Bitte nicht als root ausführen.")
    css()
    with tempfile.TemporaryDirectory() as folder:
        script(folder)
    print(f"\nErgebnis: {passed} bestanden, {failed} fehlgeschlagen")
    sys.exit(failed > 0)
