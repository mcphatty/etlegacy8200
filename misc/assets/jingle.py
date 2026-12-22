#!/usr/bin/env python3
# etlegacy8200, based on ET: Legacy
# Copyright (C) 2026 etlegacy8200 contributors
# Licensed under the GNU GPL v3 or later, see COPYING.txt.
#
# Synthesizes the bells for started and won rounds (etmain/sound/etl8200/,
# 22050 Hz mono 16 bit WAV). The melody is the chorus of "Jingle Bells" (James
# Pierpont, 1857, public domain), the sound is computed here, no samples. The
# outputs are committed, rerun this script after changing it:
#
#   python3 misc/assets/jingle.py

import math
import os
import random
import struct
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "etmain", "sound", "etl8200")
RATE = 22050
BEAT = 0.23   # seconds
NOTES = {"C": 1046.5, "D": 1174.7, "E": 1318.5, "F": 1396.9, "G": 1568.0}

# (note, beats)
FIRST_LINE = [("E", 1), ("E", 1), ("E", 2), ("E", 1), ("E", 1), ("E", 2), ("E", 1), ("G", 1), ("C", 1.5), ("D", 0.5), ("E", 4)]
LAST_LINE = [("F", 1), ("F", 1), ("F", 1.5), ("F", 0.5), ("F", 1), ("E", 1), ("E", 1), ("E", 0.5), ("E", 0.5),
             ("G", 1), ("G", 1), ("F", 1), ("D", 1), ("C", 4)]
# partials of a small bell: (frequency factor, level, decay per second)
PARTIALS = ((1.0, 1.0, 4.0), (2.0, 0.45, 6.0), (3.01, 0.30, 9.0), (4.17, 0.20, 13.0), (5.43, 0.12, 18.0))


def add_bell(samples, start, freq, level):
    first = int(start * RATE)
    for i in range(min(int(1.2 * RATE), len(samples) - first)):
        t = i / RATE
        samples[first + i] += level * min(1.0, t * 400) * sum(
            a * math.exp(-d * t) * math.sin(2 * math.pi * freq * f * t) for f, a, d in PARTIALS)


def add_shake(samples, start, level, rnd):
    """sleigh bells: many high rings with random pitch"""
    rings = [(rnd.uniform(5200, 9000), rnd.uniform(0, 6.3), rnd.uniform(0.0, 0.02)) for _ in range(9)]
    first = int(start * RATE)
    for i in range(min(int(0.16 * RATE), len(samples) - first)):
        t = i / RATE
        samples[first + i] += level * sum(
            math.exp(-32 * (t - d)) * math.sin(2 * math.pi * f * t + p) for f, p, d in rings if t >= d) / 3


def render(melody, path):
    rnd = random.Random(8240)
    beats = sum(b for _, b in melody)
    samples = [0.0] * int((beats * BEAT + 0.5) * RATE)
    pos = 0.0
    for note, length in melody:
        add_bell(samples, pos * BEAT, NOTES[note], 0.5)
        add_bell(samples, pos * BEAT, NOTES[note] / 2, 0.2)
        pos += length
    for i in range(int(beats) - 2):
        add_shake(samples, i * BEAT, 0.30 if i % 2 == 0 else 0.18, rnd)
    fade = int(0.4 * RATE)
    for i in range(fade):
        samples[-1 - i] *= i / fade
    peak = max(abs(s) for s in samples)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", int(s / peak * 26000)) for s in samples))
    print("wrote %s, %.1f s" % (path, len(samples) / RATE))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    render(FIRST_LINE, os.path.join(OUT_DIR, "jingle_start.wav"))
    render(FIRST_LINE + LAST_LINE, os.path.join(OUT_DIR, "jingle_win.wav"))


if __name__ == "__main__":
    main()
