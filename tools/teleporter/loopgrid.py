#!/usr/bin/env python3
"""Analyse 2-bar FLOW loops on a 16th-note grid at a given BPM.

For each loop: decode to mono 44.1k, then per 16th step compute onset strength in
three bands (low = kick, mid = snare/clap body, high = hats/noise), plus RMS and
spectral centroid for the whole loop. Prints a grid per band (32 steps = 2 bars).
"""
import subprocess, sys, json
import numpy as np

SR = 44100

def decode(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

def band_env(x, lo, hi, hop=256, n=2048):
    win = np.hanning(n).astype(np.float32)
    frames = 1 + (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    spec = np.abs(np.fft.rfft(x[idx] * win, axis=1))
    f = np.fft.rfftfreq(n, 1 / SR)
    sel = (f >= lo) & (f < hi)
    e = np.log1p(spec[:, sel].sum(axis=1) * 10)
    flux = np.maximum(0, np.diff(e, prepend=e[0]))
    t = (np.arange(frames) * hop + n / 2) / SR
    return t, flux, spec, f

def analyse(path, bpm=135.0, steps=32, offset=0.025):
    x0 = decode(path)
    step = 60.0 / bpm / 4
    # loops are seamless: analyse the 2nd copy of loop-trimmed audio so step 0 has real context
    n2 = int(round(steps * step * SR))
    core = x0[int(offset * SR):int(offset * SR) + n2]
    x = np.concatenate([core, core, core])
    offset = n2 / SR
    out = {'dur': len(x0) / SR, 'rms': float(np.sqrt((core ** 2).mean()))}
    bands = {'low': (35, 110), 'mid': (180, 2500), 'high': (6000, 16000)}
    for name, (lo, hi) in bands.items():
        t, flux, spec, f = band_env(x, lo, hi, hop=128, n=1024)
        g = []
        for k in range(steps):
            c = offset + k * step
            m = (t >= c - 0.02) & (t < c + 0.02)
            g.append(float(flux[m].max()) if m.any() else 0.0)
        g = np.array(g)
        out[name] = (g / (np.percentile(g, 90) + 1e-9)).round(2).tolist()
    _, _, spec, f = band_env(core, 0, 22050)
    p = spec.mean(axis=0)
    out['centroid'] = float((p * f).sum() / p.sum())
    return out

def grid(vals, thr):
    return ''.join('X' if v >= thr else ('x' if v >= thr * 0.6 else '.') for v in vals)

if __name__ == '__main__':
    bpm = float(sys.argv[1])
    for p in sys.argv[2:]:
        a = analyse(p, bpm)
        name = p.split('/')[-1].replace('song_', '').replace('.mp3', '')
        print(f"{name:22s} dur={a['dur']:.3f} rms={a['rms']:.3f} cen={a['centroid']:5.0f}")
        for b in ('low', 'mid', 'high'):
            g = grid(a[b], 0.7)
            print(f"   {b:4s} {g[:16]} {g[16:]}")
