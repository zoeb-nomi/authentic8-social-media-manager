"""Synthesise a short original music bed (no samples, nothing to license) for review copies of reels.
usage: python3 music.py out.wav --bpm 120 --seconds 16 --style drive|warm
"""
import argparse, numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 44100
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--bpm", type=float, default=120); ap.add_argument("--seconds", type=float, default=16)
ap.add_argument("--style", default="drive"); ap.add_argument("--seed", type=int, default=8)
a = ap.parse_args()
rng = np.random.default_rng(a.seed)
N = int(SR * (a.seconds + 1)); L = np.zeros(N); R = np.zeros(N)
beat = 60 / a.bpm
def lp(x, f): return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
def hp(x, f): return sosfilt(butter(2, f, "high", fs=SR, output="sos"), x)
def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
def add(buf, x, t, g=1.0):
    i = int(t * SR); j = min(N, i + len(x))
    if i < N: buf[i:j] += g * x[: j - i]
def env(n, a_, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a_, 1e-4)) * np.exp(-t / d)
def midi(m): return 440 * 2 ** ((m - 69) / 12)
def saw(f, n, det=0.0):
    t = np.arange(n) / SR
    return sum(2 * ((t * f * (1 + d)) % 1) - 1 for d in (-det, 0, det)) / 3

# parts
k_n = int(0.45 * SR); kt = np.arange(k_n) / SR
kick = np.sin(2 * np.pi * (45 * kt + 110 * 0.035 * (1 - np.exp(-kt / 0.035)))) * np.exp(-kt / 0.16)
clap = bp(rng.standard_normal(int(0.25 * SR)), 900, 3500) * env(int(0.25 * SR), 0.001, 0.06)
hat = hp(rng.standard_normal(int(0.08 * SR)), 7000) * env(int(0.08 * SR), 0.0005, 0.018)
prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [52, 55, 60]), (55, [55, 59, 62])]  # Am F C G
warm = a.style == "warm"
if warm:
    prog = [(50, [50, 53, 57, 60]), (46, [46, 50, 53, 57]), (53, [53, 57, 60, 64]), (48, [48, 52, 55, 60])]  # Dm9-ish Bb F C

bars = int(np.ceil(a.seconds / (4 * beat))) + 1
duck = np.ones(N)
for b in range(bars):
    t0 = b * 4 * beat
    root, chord = prog[b % 4]
    n = int(4 * beat * SR)
    # pad
    pad = sum(saw(midi(m), n, 0.004) for m in chord) / len(chord)
    pad = lp(pad, 1400 if not warm else 1100) * env(n, 0.25, 6.0)
    add(L, pad, t0, 0.20); add(R, np.roll(pad, 220), t0, 0.20)
    for s in range(4 if not warm else 2):
        sub_n = int((beat if not warm else 2 * beat) * SR)
        bt = np.arange(sub_n) / SR
        bass = np.sin(2 * np.pi * midi(root - 12) * bt) * env(sub_n, 0.005, 0.35)
        add(L, bass, t0 + s * sub_n / SR, 0.35); add(R, bass, t0 + s * sub_n / SR, 0.35)
    for q in range(4):
        tb = t0 + q * beat
        if b == 0 and q < 2 and not warm:
            continue  # breathe in
        if not warm or q in (0, 2):
            add(L, kick, tb, 0.9 if not warm else 0.55); add(R, kick, tb, 0.9 if not warm else 0.55)
            i = int(tb * SR)
            if i >= N: continue
            duck[i:i + int(0.22 * SR)] = np.minimum(duck[i:i + int(0.22 * SR)], np.linspace(0.45, 1, min(int(0.22 * SR), N - i)))
        if q in (1, 3):
            add(L, clap, tb, 0.35 if not warm else 0.18); add(R, clap, tb + 0.006, 0.35 if not warm else 0.18)
        for e in (0, 0.5):
            if warm and e == 0:
                continue
            add(L, hat, tb + e * beat, 0.10); add(R, hat, tb + e * beat + 0.003, 0.12)
    # pluck arpeggio on top
    for s in range(8):
        m = chord[s % len(chord)] + 12
        pn = int(0.4 * SR)
        pl = lp(saw(midi(m), pn), 2600) * env(pn, 0.002, 0.12 if not warm else 0.25)
        add(L if s % 2 else R, pl, t0 + s * beat / 2, 0.10 if not warm else 0.12)

L *= duck; R *= duck
mix = np.stack([L, R], 1)[: int(a.seconds * SR)]
fade = int(0.6 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix /= np.max(np.abs(mix)) + 1e-9
wavfile.write(a.out, SR, (mix * 0.85 * 32767).astype(np.int16))
print(a.out, a.bpm, a.style)
