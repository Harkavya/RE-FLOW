# Sound remaster

Goal: the same sounds, crisper. No new samples, no EQ, no compression, no timing change.

## What was wrong with the originals

FLOW's 388 MP3s (1.2.3) are mostly 128 kbps:

- **Treble.** 284 files stop dead near 16 kHz.
- **Peaks.** 202 files peak above full scale (up to +3.1 dB), so a normal decode chops
  them flat.
- **Padding.** 13 ms of silence up front on the phone, see [LATENCY.md](LATENCY.md).

## What `patch_sound_remaster.py` does

1. Decodes each original in floating point, so peaks survive.
2. Finds the edge where the encoder cut the treble. No clear cut: the sound is left alone.
3. Copies the 5.3 kHz below the edge up into the gap, continuing the file's own slope,
   never louder than the treble just below the edge, and only as far as energy is missing.
4. Removes the padding.
5. Turns every sound down by the same 3.5 dB, so nothing clips and the mix is unchanged.
6. Saves drums as WAV and the rest as Ogg Vorbis (q9).

The rebuilt treble is an estimate; the real one is gone.

## Checks

| Check | Result |
|---|---|
| Timing against the original, every file, both builds | 0 samples of shift |
| Level change below the edge, before encoding | at most 0.16 dB |
| Match to the original below 13 kHz, after encoding | 36 dB SNR median, 22 dB worst (`fx_electrocute`) |
| Files that clip | 0 (highest peak 0.956) |
| Rebuilt treble against the real one, in 86 files that still have it | within 2 dB (medians, 16-20 kHz) |
| Its 10 ms envelope against the real one, same files | 0.53 median correlation |

## Going back

`patch_sound_padding.py` alone gives the un-remastered sounds. The repo state before the
remaster is tagged `before-remaster`. Neither the sounds nor the APKs are in this repo,
because they are Spaceware's.
