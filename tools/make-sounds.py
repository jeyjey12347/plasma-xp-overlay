#!/usr/bin/env python3
"""Synthetisiert das Klang-Theme „Luna“: eigene kurze Töne, keine Microsoft-Klänge und keine
nachgespielten Windows-Melodien.

Aufruf:
  python3 tools/make-sounds.py --out ORDNER       # schreibt index.theme und stereo/*.wav
  python3 tools/make-sounds.py --list             # zeigt Klänge, Länge und weitere Namen

Format WAV statt OGA: libcanberra (spielt alle Plasma-Klänge ab) liest beides, WAV braucht kein
ffmpeg und fällt überall gleich aus. Die Dateien entstehen beim Bauen und liegen nicht im Git.
Namen nach der freedesktop-Benennung; benutzt werden sie von Plasma 6.8.4 laut plasma_workspace.notifyrc,
powerdevil.notifyrc, devicenotifications.notifyrc und kcm_soundtheme. Das Theme erbt nichts: fehlt ein
geerbtes Theme, verwirft libcanberra 0.30 sonst das ganze Theme.
"""
import array
import math
import sys
import wave
from pathlib import Path

RATE = 44100
PEAK = 0.5        # lauteste Stelle; Plasma-Klänge sollen nicht erschrecken
# Klangfarben: (Vielfaches der Grundfrequenz, Lautstärke, Abklingfaktor)
BELL = ((1, 1.0, 1.0), (2, 0.35, 1.6), (3.01, 0.16, 2.6), (4.98, 0.06, 4.0))
SOFT = ((1, 1.0, 1.0), (2, 0.18, 1.3), (3, 0.05, 1.8))
WOOD = ((1, 1.0, 1.0), (2.76, 0.4, 3.0), (5.4, 0.15, 6.0))

NOTES = {n: i for i, n in enumerate(("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"))}


def hertz(note):
    return 440.0 * 2 ** ((NOTES[note[:-1]] + 12 * (int(note[-1]) - 4) - 9) / 12)


# Klang: Liste aus (Beginn s, Ton, Abklingzeit s, Lautstärke, Klangfarbe, Ort -1…1, Anschwellen s)
SOUNDS = {
    "desktop-login": (2.4, [(0.0, "D3", 1.1, 0.5, SOFT, 0, 0.35), (0.0, "A3", 1.1, 0.4, SOFT, -0.4, 0.45), (0.0, "F#4", 1.0, 0.35, SOFT, 0.4, 0.55),
                            (0.35, "A5", 0.55, 0.4, BELL, -0.5, 0.004), (0.55, "B5", 0.55, 0.35, BELL, 0.5, 0.004),
                            (0.75, "E5", 0.6, 0.35, BELL, -0.2, 0.004), (1.0, "F#5", 0.7, 0.45, BELL, 0.2, 0.004)]),
    "desktop-logout": (1.3, [(0.0, "F#5", 0.35, 0.45, BELL, 0.4, 0.004), (0.16, "D5", 0.35, 0.4, BELL, -0.4, 0.004),
                             (0.32, "A4", 0.45, 0.45, SOFT, 0, 0.01), (0.32, "D3", 0.5, 0.4, SOFT, 0, 0.05)]),
    "dialog-error": (0.75, [(0.0, "D#4", 0.2, 0.7, WOOD, 0, 0.002), (0.0, "A3", 0.25, 0.7, SOFT, 0, 0.004), (0.13, "C4", 0.3, 0.6, SOFT, 0, 0.004)]),
    "dialog-warning": (0.65, [(0.0, "G4", 0.2, 0.6, BELL, 0, 0.003), (0.12, "C#5", 0.28, 0.5, BELL, 0, 0.003)]),
    "dialog-information": (0.6, [(0.0, "E5", 0.25, 0.6, BELL, 0, 0.003), (0.0, "B4", 0.25, 0.35, SOFT, 0, 0.003)]),
    "dialog-question": (0.6, [(0.0, "B4", 0.16, 0.5, SOFT, 0, 0.004), (0.12, "E5", 0.25, 0.5, SOFT, 0, 0.004)]),
    "bell": (0.4, [(0.0, "A5", 0.14, 0.7, BELL, 0, 0.002)]),
    "message": (0.6, [(0.0, "C#6", 0.18, 0.4, BELL, -0.3, 0.002), (0.09, "G#5", 0.25, 0.45, BELL, 0.3, 0.002)]),
    "device-added": (0.55, [(0.0, "A4", 0.14, 0.55, WOOD, -0.2, 0.002), (0.13, "E5", 0.22, 0.55, WOOD, 0.2, 0.002)]),
    "device-removed": (0.55, [(0.0, "E5", 0.14, 0.55, WOOD, 0.2, 0.002), (0.13, "A4", 0.22, 0.55, WOOD, -0.2, 0.002)]),
    "battery-caution": (0.8, [(0.0, "F4", 0.2, 0.55, SOFT, 0, 0.004), (0.22, "F4", 0.3, 0.55, SOFT, 0, 0.004)]),
    "battery-low": (1.0, [(0.0, "F4", 0.18, 0.6, SOFT, 0, 0.004), (0.2, "D4", 0.18, 0.6, SOFT, 0, 0.004), (0.4, "A#3", 0.35, 0.65, SOFT, 0, 0.004)]),
    "power-plug": (0.4, [(0.0, "D5", 0.1, 0.35, WOOD, 0, 0.002), (0.07, "A5", 0.15, 0.3, SOFT, 0, 0.002)]),
    "power-unplug": (0.4, [(0.0, "A5", 0.1, 0.3, SOFT, 0, 0.002), (0.07, "D5", 0.15, 0.35, WOOD, 0, 0.002)]),
    "trash-empty": (0.5, [(0.03 * i, n, 0.05, 0.35 - 0.03 * i, WOOD, (-1) ** i * 0.4, 0.001)
                          for i, n in enumerate(("C6", "G5", "A5", "E5", "F5", "C5", "D5", "A4"))]),
    "complete": (0.9, [(0.0, "D5", 0.2, 0.45, BELL, -0.2, 0.003), (0.12, "A5", 0.2, 0.4, BELL, 0.2, 0.003), (0.24, "F#5", 0.4, 0.45, BELL, 0, 0.003)]),
    "audio-volume-change": (0.2, [(0.0, "E5", 0.06, 0.5, SOFT, 0, 0.002)]),
    "alarm-clock-elapsed": (1.4, [(0.35 * k + d, n, 0.12, 0.5, BELL, 0, 0.002) for k in range(3) for d, n in ((0.0, "B5"), (0.12, "E6"))]),
}
ALIASES = {
    "desktop-login": ["service-login", "theme-demo"],
    "desktop-logout": ["service-logout"],
    "dialog-error": ["dialog-error-serious", "dialog-error-critical", "completion-fail", "outcome-failure"],
    "dialog-warning": ["dialog-warning-auth", "completion-partial"],
    "bell": ["bell-window-system"],
    "message": ["message-new-instant", "message-new-email", "message-attention"],
    "complete": ["completion-success", "completion-rotation", "outcome-success", "battery-full"],
}
INDEX = """[Sound Theme]
Name=Luna (XP)
Comment=Eigene, synthetisierte Klänge von plasma-xp-overlay (CC-BY-SA-4.0)
Directories=stereo
Example=theme-demo

[stereo]
OutputProfile=stereo
"""


def render(length, notes):
    total = int(length * RATE)
    left, right = [0.0] * total, [0.0] * total
    for start, note, decay, volume, timbre, place, attack in notes:
        first = int(start * RATE)
        gain_l, gain_r = volume * math.sqrt((1 - place) / 2), volume * math.sqrt((1 + place) / 2)
        for ratio, part, damping in timbre:
            step = 2 * math.pi * hertz(note) * ratio / RATE
            fall = math.exp(-damping / (decay * RATE))
            level = part
            for i in range(first, total):
                n = i - first
                level *= fall
                if level < 0.0005:
                    break
                value = level * math.sin(step * n)
                if n < attack * RATE:
                    value *= math.sin(math.pi / 2 * n / (attack * RATE))
                left[i] += gain_l * value
                right[i] += gain_r * value
    fade = int(0.03 * RATE)       # sauberes Ende ohne Knacken
    for k in range(fade):
        left[total - 1 - k] *= k / fade
        right[total - 1 - k] *= k / fade
    scale = 32767 * PEAK / max(max(map(abs, left)), max(map(abs, right)))
    data = array.array("h", (round(v * scale) for pair in zip(left, right) for v in pair))
    if sys.byteorder == "big":
        data.byteswap()
    return data.tobytes()


def write(out):
    stereo = out / "stereo"
    stereo.mkdir(parents=True, exist_ok=True)
    (out / "index.theme").write_text(INDEX, encoding="utf-8")
    for name, (length, notes) in SOUNDS.items():
        with wave.open(str(stereo / f"{name}.wav"), "wb") as f:
            f.setnchannels(2)
            f.setsampwidth(2)
            f.setframerate(RATE)
            f.writeframes(render(length, notes))
        for alias in ALIASES.get(name, ()):
            link = stereo / f"{alias}.wav"
            link.unlink(missing_ok=True)
            link.symlink_to(f"{name}.wav")


def main(argv):
    if "--list" in argv:
        for name, (length, _) in SOUNDS.items():
            print(f"{name:22} {length:.1f} s  {', '.join(ALIASES.get(name, []))}")
        return 0
    if len(argv) != 2 or argv[0] != "--out":
        print(__doc__)
        return 2
    write(Path(argv[1]))
    print(f"{len(SOUNDS)} Klänge nach {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
