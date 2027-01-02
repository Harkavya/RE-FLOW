#!/usr/bin/env python3
"""RE-FLOW patch: faithful remaster of FLOW's sounds (optional).

Works on a decoded (apktool) FLOW build, 1.2.3 DLX or 1.2.6.
Needs ffmpeg and numpy. Replaces patch_sound_padding.py (it removes the MP3
padding too); run it instead of, or before, that patch.

What the MP3s lost, and what this does about it
  - Treble: most files stop dead near 16 kHz. Only there, the 5.3 kHz just below
    the edge are copied up into the gap, levelled to continue the file's own
    slope, and added only as far as energy is missing. It follows every hit by
    itself, because it is made from that hit. Files that still have their treble
    get none.
  - Peaks: half the files peak above full scale and are chopped flat by a normal
    decode. Here they are decoded in floating point and every sound in the game
    is turned down by the same GAIN_DB, so nothing clips and the mix between
    drums, loops and effects stays as it was.
  Below the edge the sound is otherwise left alone: no EQ, no compression, no
  noise reduction, and no change in timing (the filters are zero-phase).

  Drums (dk*) become 16-bit WAV, the rest Ogg Vorbis. Resource names stay.

Source
  By default the original MP3s in res/raw. If they were already converted, give
  the folder that holds the originals with --source.

Usage: python3 patch_sound_remaster.py <decoded-apk-dir> [--source <dir>]
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch_sound_padding as base  # noqa: E402

GAIN_DB = -3.5
QUALITY = "9"
SHIFT = 5300.0          # Hz the copied band moves up


def decode(np, p):
    info = base.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                     "stream=sample_rate,channels", "-of", "csv=p=0", p]).decode().strip().split(",")
    rate, ch = int(info[0]), int(info[1])
    raw = base.run(["ffmpeg", "-v", "error", "-flags2", "+skip_manual", "-i", p, "-f", "f32le", "-"])
    return rate, np.frombuffer(raw, "<f4").reshape(-1, ch).astype(np.float64)


def spectrum(np, x, rate, n=4096):
    m = x.mean(1)
    if len(m) < n:
        m = np.pad(m, (0, n - len(m)))
    w = np.hanning(n)
    p = np.mean([np.abs(np.fft.rfft(m[i:i + n] * w)) ** 2
                 for i in range(0, len(m) - n + 1, n // 2)], 0)
    return np.fft.rfftfreq(n, 1 / rate), p + 1e-12


def level(np, f, p, a, b):
    return 10 * np.log10(p[(f >= a) & (f < b)].mean())


def edge(np, f, p):
    """Where the encoder's low-pass cut the treble off, or None."""
    drop, at = max((level(np, f, p, c - 1000, c - 250) - level(np, f, p, c + 250, c + 1000), c)
                   for c in range(14500, 20250, 250))
    if drop < 25 or at >= 17500:
        return None
    step, e = max((level(np, f, p, c - 250, c - 50) - level(np, f, p, c + 50, c + 250), c)
                  for c in range(at - 700, at + 700, 25))
    return float(e) if step > 10 else None


def remaster(np, x, rate):
    """Returns the sound with its missing treble rebuilt, and the edge (or None)."""
    f, p = spectrum(np, x, rate)
    e = edge(np, f, p)
    if e is None:
        return x, None
    hi, lo = e - 300, e - SHIFT - 400
    slope = (level(np, f, p, hi - 2000, hi) - level(np, f, p, lo, lo + 2000)) / (hi - lo - 2000)
    slope = min(slope, -0.001)                          # dB per Hz, never rising
    n = len(x)
    size = 2 * n
    fr = np.fft.rfftfreq(size, 1 / rate)
    t = np.arange(size) / rate

    def up(a, b):
        return np.clip((fr - a) / (b - a), 0, 1)

    spec = np.fft.rfft(x, size, axis=0)
    half = np.zeros((size, x.shape[1]), complex)
    half[:len(fr)] = 2 * spec * (up(lo - 100, lo) * (1 - up(hi, hi + 100)))[:, None]
    moved = (np.fft.ifft(half, axis=0) * np.exp(2j * np.pi * SHIFT * t)[:, None]).real
    moved *= 10 ** (slope * SHIFT / 20)
    # never louder than the treble just below the edge
    fm, pm = spectrum(np, moved[:n], rate)
    over = level(np, fm, pm, e, e + 2000) - level(np, f, p, e - 2000, e - 300)
    moved *= 10 ** (-max(over, 0) / 20)

    # add only what is missing at each frequency, so the seam neither dips nor bumps
    def smooth(v):
        return np.convolve(np.pad(v, 7, "edge"), np.ones(15) / 15, "valid")

    want = smooth(spectrum(np, moved[:n], rate)[1])
    miss = np.sqrt(np.clip(1 - smooth(p) / want, 0, 1))
    miss = np.interp(fr, f, miss) * up(e - 300, e - 200) * (1 - up(20000, 21000))
    out = np.fft.irfft(spec + np.fft.rfft(moved, axis=0) * miss[:, None], size, axis=0)[:n]
    return out, e


def convert(np, src):
    """Original file -> (rate, final samples as float, edge)."""
    rate, x = decode(np, src)
    y, e = remaster(np, x, rate)
    if src.endswith(".mp3"):
        y = y[base.PAD - base.FADE:].copy()
        y[:base.FADE] *= (np.arange(base.FADE) / base.FADE)[:, None]
    return rate, y * 10 ** (GAIN_DB / 20), e


def save(np, dst, rate, y):
    tmp = dst + ".reflow-tmp"
    if dst.endswith(".wav"):
        pcm = np.clip(np.round(y * 32768), -32768, 32767).astype("<i2")
        with base.wave.open(tmp, "wb") as w:
            w.setnchannels(y.shape[1])
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(pcm.tobytes())
    else:
        base.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(rate),
                  "-ac", str(y.shape[1]), "-i", "-", "-c:a", "libvorbis", "-q:a", QUALITY,
                  "-f", "ogg", tmp], y.astype("<f4").tobytes())
    os.replace(tmp, dst)


def main(root, source=None):
    raw = os.path.join(root, "res", "raw")
    src = source or raw
    names = sorted(n for n in os.listdir(src) if n.endswith((".mp3", ".ogg")))
    if not any(n.endswith(".mp3") for n in names):
        print("no original MP3s in %s, nothing to do" % src)
        return
    try:
        import numpy as np
    except ImportError:
        print("numpy not found - remaster skipped")
        return
    if not (base.shutil.which("ffmpeg") and base.shutil.which("ffprobe")):
        print("ffmpeg not found - remaster skipped")
        return
    have = {n.rsplit(".", 1)[0] for n in os.listdir(raw)}
    missing = have ^ {n.rsplit(".", 1)[0] for n in names}
    if missing:
        sys.exit("source and res/raw do not hold the same sounds: %s - nothing changed"
                 % sorted(missing)[:5])
    for ext in ("ogg", "wav"):
        base.keep_uncompressed(root, ext)
    old = os.path.join(root, "_to_delete", "raw")
    os.makedirs(old, exist_ok=True)

    def one(n):
        rate, y, e = convert(np, os.path.join(src, n))
        stem = n.rsplit(".", 1)[0]
        ext = ".wav" if n.startswith("dk") else ".ogg"
        if n.endswith(".ogg") and src == raw:
            base.shutil.copyfile(os.path.join(raw, n), os.path.join(old, n))
        save(np, os.path.join(raw, stem + ext), rate, y)
        if os.path.exists(os.path.join(raw, stem + ".mp3")):
            os.replace(os.path.join(raw, stem + ".mp3"), os.path.join(old, stem + ".mp3"))
        return e is not None

    with ThreadPoolExecutor(4) as pool:
        rebuilt = sum(pool.map(one, names))
    print("%d sounds remastered, treble rebuilt in %d" % (len(names), rebuilt))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 1:
        main(a[0])
    elif len(a) == 3 and a[1] == "--source":
        main(a[0], a[2])
    else:
        sys.exit(__doc__)
