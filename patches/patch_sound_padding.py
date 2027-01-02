#!/usr/bin/env python3
"""RE-FLOW patch: remove the MP3 start-up silence from FLOW's sounds.

Works on a decoded (apktool) FLOW build, 1.2.3 DLX or 1.2.6. Needs ffmpeg.

Why
  Every MP3 starts with encoder padding, and FLOW's files carry no LAME/Xing tag,
  so a player cannot know to skip it. A plain decode starts 1105 samples (25 ms)
  late; Android's own MP3 decoder drops 529 of those, which leaves 576 samples
  (13 ms) of silence in front of every drum hit and loop on the phone.

What it does
  Decodes the sound, drops the 1105 samples and stores it in a format without
  padding: WAV for drums (dk*), Ogg Vorbis for everything else. The resource name
  stays the same, so no code changes. The cut keeps a 32-sample (0.7 ms) fade-in
  so a loop that starts mid-wave cannot click. All sounds lose the same amount,
  so drums and loops stay aligned with each other once everything is converted.
  The MP3s are moved to <decoded-apk-dir>/_to_delete/raw, not deleted.

  Without ffmpeg the step is skipped and the MP3s stay as they are.

Idempotent.

Usage: python3 patch_sound_padding.py <decoded-apk-dir> [--prefix dk1_]
"""
import array
import os
import shutil
import subprocess
import sys
import wave

PAD = 1105
FADE = 32


def run(cmd, data=None):
    r = subprocess.run(cmd, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        sys.exit("ffmpeg failed: %s\n%s" % (" ".join(cmd), r.stderr.decode(errors="replace")))
    return r.stdout


def decode(p):
    info = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                "stream=sample_rate,channels", "-of", "csv=p=0", p]).decode().strip().split(",")
    rate, ch = int(info[0]), int(info[1])
    # skip_manual: hand over every decoded sample, so PAD is always the same
    raw = run(["ffmpeg", "-v", "error", "-flags2", "+skip_manual", "-i", p, "-f", "s16le", "-"])
    pcm = array.array("h")
    pcm.frombytes(raw)
    if sys.byteorder == "big":
        pcm.byteswap()
    return rate, ch, pcm


def trim(pcm, ch):
    out = pcm[(PAD - FADE) * ch:]
    for i in range(FADE):
        for c in range(ch):
            out[i * ch + c] = int(out[i * ch + c] * i / FADE)
    return out


def write_wav(p, rate, ch, pcm):
    tmp = p + ".reflow-tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    os.replace(tmp, p)


def write_ogg(p, rate, ch, pcm):
    tmp = p + ".reflow-tmp"
    run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(rate), "-ac", str(ch), "-i", "-",
         "-c:a", "libvorbis", "-q:a", "7", "-f", "ogg", tmp], pcm.tobytes())
    os.replace(tmp, p)


def keep_uncompressed(root, ext):
    """SoundPool can only open sounds that are stored, not deflated, in the APK."""
    p = os.path.join(root, "apktool.yml")
    with open(p, encoding="utf-8", newline="") as f:
        s = f.read()
    nl = "\r\n" if "\r\n" in s else "\n"
    lines = s.split(nl)
    if "- " + ext in lines:
        return False
    if lines.count("doNotCompress:") != 1:
        sys.exit("apktool.yml: no doNotCompress list - nothing changed")
    lines.insert(lines.index("doNotCompress:") + 1, "- " + ext)
    tmp = p + ".reflow-tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(nl.join(lines))
    os.replace(tmp, p)
    return True


def main(root, prefix):
    raw = os.path.join(root, "res", "raw")
    names = sorted(n for n in os.listdir(raw) if n.endswith(".mp3") and n.startswith(prefix))
    if not names:
        print("already converted, nothing to do")
        return
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        print("ffmpeg not found - skipped, sounds stay MP3 (13 ms later per hit)")
        return
    for ext in sorted({"wav" if n.startswith("dk") else "ogg" for n in names}):
        if keep_uncompressed(root, ext):
            print("apktool.yml: .%s stored uncompressed" % ext)
    old = os.path.join(root, "_to_delete", "raw")
    os.makedirs(old, exist_ok=True)
    before = after = 0
    for n in names:
        src = os.path.join(raw, n)
        rate, ch, pcm = decode(src)
        if len(pcm) <= (PAD + FADE) * ch:
            print("skipped (too short): " + n)
            continue
        pcm = trim(pcm, ch)
        ext, save = (".wav", write_wav) if n.startswith("dk") else (".ogg", write_ogg)
        dst = os.path.join(raw, n[:-4] + ext)
        save(dst, rate, ch, pcm)
        before += os.path.getsize(src)
        after += os.path.getsize(dst)
        os.replace(src, os.path.join(old, n))
    print("%d sounds converted, %.1f MB -> %.1f MB" % (len(names), before / 1e6, after / 1e6))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 1:
        main(a[0], "")
    elif len(a) == 3 and a[1] == "--prefix":
        main(a[0], a[2])
    else:
        sys.exit(__doc__)
