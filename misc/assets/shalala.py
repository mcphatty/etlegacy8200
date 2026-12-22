#!/usr/bin/env python3
# etlegacy8200, based on ET: Legacy
# Copyright (C) 2026 etlegacy8200 contributors
# Licensed under the GNU GPL v3 or later, see COPYING.txt.
#
# Synthesizes a small choir that sings "la la la la la, la la la laaa" when
# a team takes a flag (etmain/sound/etl8200/shalala.wav, 22050 Hz mono 16 bit).
# The melody is the refrain of "Deck the Halls" (traditional, 16th century,
# public domain). The voices are computed here (formant synthesis), no samples.
# The output is committed, rerun this script after changing it:
#
#   python3 misc/assets/shalala.py

import math
import os
import random
import struct
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, "etmain", "sound", "etl8200", "shalala.wav")
RATE = 22050
BEAT = 0.42       # seconds
LEAD_IN = 0.05    # seconds of silence at the start
TAIL = 0.7        # seconds of reverb after the last note
BLOCK = 32        # samples between two updates of pitch and formants

SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
BEATS = (0.5, 0.5, 0.5, 0.5, 1.5, 0.5, 1.0, 1.0, 3.0)
SOPRANO = ("D5", "E5", "F5", "D5", "E5", "D5", "C5", "B4", "C5")
ALTO = ("B4", "C5", "D5", "B4", "C5", "B4", "G4", "G4", "G4")
TENOR = ("G4", "G4", "G4", "G4", "G4", "F4", "E4", "D4", "E4")
BASS = ("G3", "G3", "G3", "G3", "C3", "G3", "G3", "G3", "C3")
# (notes, singers, level, formant scale: smaller heads have higher formants)
PARTS = ((SOPRANO, 3, 1.0, 1.14), (ALTO, 2, 0.6, 1.10), (TENOR, 2, 0.6, 1.0), (BASS, 2, 0.8, 0.95))

# formant frequencies and bandwidths of the vowel and the consonant
VOWEL_A = ((760, 90), (1220, 110), (2650, 170), (3500, 250), (4600, 300))
CONSONANT_L = ((340, 70), (1150, 120), (2700, 200), (3500, 260), (4600, 300))
L_TIME = 0.055    # seconds the tongue stays up
L_GLIDE = 0.045   # seconds to open to the vowel


def frequency(note):
    return 440.0 * 2 ** ((SEMITONES[note[0]] + 12 * (int(note[1]) - 4) - 9) / 12)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def note_starts():
    starts, pos = [], LEAD_IN
    for beats in BEATS:
        starts.append(pos)
        pos += beats * BEAT
    return starts, pos


def glottis(phase):
    """air flow pulse of the vocal folds, differentiated (Rosenberg) with a soft return, phase 0..1"""
    if phase < 0.40:
        return 0.5 * math.sin(math.pi * phase / 0.40)
    if phase < 0.56:
        return -1.25 * math.sin(math.pi / 2 * (phase - 0.40) / 0.16)
    if phase < 0.76:
        return -0.625 * (1 + math.cos(math.pi * (phase - 0.56) / 0.20))   # a hard edge here would hiss
    return 0.0


# one pulse as a table, the running sum allows exact averages over a sample (no aliasing noise)
TABLE = 4096
PULSE = [glottis((i + 0.5) / TABLE) for i in range(TABLE)]
MEAN = sum(PULSE) / TABLE
PULSE_SUM = [0.0]
for value in PULSE:
    PULSE_SUM.append(PULSE_SUM[-1] + (value - MEAN) / TABLE)


def pulse_sum(phase):
    x = (phase % 1.0) * TABLE
    i = int(x)
    return PULSE_SUM[i] + (PULSE_SUM[i + 1] - PULSE_SUM[i]) * (x - i)


def sing(out, notes, level, scale, rnd):
    starts, end = note_starts()
    late = rnd.uniform(0.0, 0.025)                    # nobody is perfectly in time or in tune
    detune = 2 ** (rnd.uniform(-9, 9) / 1200)
    vibrato_rate, vibrato_phase = rnd.uniform(5.0, 5.9), rnd.uniform(0, 6.3)
    scale *= rnd.uniform(0.97, 1.03)
    phase = rnd.random()
    state = [[0.0, 0.0] for _ in VOWEL_A]
    drift = 0.0
    index = 0

    for first in range(int(LEAD_IN * RATE), len(out) - BLOCK, BLOCK):
        t = first / RATE - late
        while index + 1 < len(starts) and t >= starts[index + 1]:
            index += 1
        since = t - starts[index]
        if t > end + 0.15:
            break

        # pitch: slides over from the last note, long notes get vibrato
        freq = frequency(notes[index])
        if index > 0:
            freq = frequency(notes[index - 1]) * (freq / frequency(notes[index - 1])) ** smooth((since + 0.02) / 0.06)
        drift = 0.98 * drift + rnd.gauss(0, 0.0004)
        depth = 0.009 * smooth((since - 0.18) / 0.3)
        freq *= detune * (1 + drift + depth * math.sin(2 * math.pi * vibrato_rate * t + vibrato_phase))

        # mouth: 0 = tongue up (l), 1 = open (a). The l closes before the next note
        if index == 0:
            # starts gently: a soft l that opens and swells
            mouth = smooth((since - 0.06) / 0.08)
            loud = 0.30 * smooth(since / 0.07) + 0.70 * smooth((since - 0.05) / 0.14)
        else:
            mouth = smooth((since - L_TIME * 0.5) / L_GLIDE)
            loud = 0.40 + 0.60 * mouth
        if index + 1 < len(starts):
            closing = smooth((starts[index + 1] - t - L_TIME * 0.5) / L_GLIDE)
            mouth = min(mouth, closing)
            loud = min(loud, 0.40 + 0.60 * closing)
        else:
            loud *= 1.0 - smooth((t - end + 0.45) / 0.55)
        accent = 1.0 + (0.0 if index == 0 else 0.25) * math.exp(-max(0.0, since) * 6)

        filters = []
        for (fa, ba), (fl, bl) in zip(VOWEL_A, CONSONANT_L):
            f, b = (fl + (fa - fl) * mouth) * scale, bl + (ba - bl) * mouth
            r = math.exp(-math.pi * b / RATE)
            b1, b2 = 2 * r * math.cos(2 * math.pi * f / RATE), -r * r
            filters.append((1 - b1 - b2, b1, b2))

        step = freq / RATE
        gain = level * loud * accent
        for i in range(first, first + BLOCK):
            before, phase = phase, (phase + step) % 1.0
            x = (pulse_sum(phase) - pulse_sum(before)) / step
            for (a, b1, b2), s in zip(filters, state):
                x = a * x + b1 * s[0] + b2 * s[1]
                s[1] = s[0]
                s[0] = x
            out[i] += gain * x


def reverb(samples):
    out = list(samples)
    for delay, gain in ((0.0297, 0.30), (0.0411, 0.27), (0.0533, 0.24), (0.0719, 0.20)):
        n = int(delay * RATE)
        line = list(samples)
        for i in range(n, len(line)):
            line[i] += 0.62 * line[i - n]
        for i in range(n, len(out)):
            out[i] += gain * 0.5 * line[i - n]
    return out


def main():
    rnd = random.Random(8250)
    _, end = note_starts()
    out = [0.0] * int((end + TAIL) * RATE)
    for notes, singers, level, scale in PARTS:
        for _ in range(singers):
            sing(out, notes, level / singers, scale, rnd)

    # the pulses are a bit dull, lift the high frequencies
    out = [out[i] - 0.55 * out[max(i - 1, 0)] for i in range(len(out))]
    out = reverb(out)
    fade = int(0.3 * RATE)
    for i in range(fade):
        out[-1 - i] *= i / fade
    peak = max(abs(s) for s in out)
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with wave.open(PATH, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        # soft limiter: a choir has high peaks, otherwise it would be too quiet
        f.writeframes(b"".join(struct.pack("<h", int(20000 * math.tanh(1.6 * s / peak) / math.tanh(1.6))) for s in out))
    print("wrote %s, %.1f s" % (PATH, len(out) / RATE))


if __name__ == "__main__":
    main()
