# Audio latency

## How FLOW judges a tap

- All game sound goes through `SoundPool`; the song clock is `System.currentTimeMillis()`.
- A note's time is *song start + step x step length* (`flow/g/h.b(I)J`).
- A pad stores its tap time in `monkey/a/a.m`. The judge (`flow/g/e`, nearest note in
  `flow/l/a`, 1.2.6: `flow/m/a`) compares the two; the window is 2.4 sixteenth steps.

So the game assumes you hear a sound the moment it is scheduled. Over Bluetooth you
don't: a OnePlus 13 with AirPods Pro 2 (AAC) reports 241 ms.

## Audio offset (`patch_audio_offset.py`)

Settings > Drumming has two rows. The active one follows the connected device.

| Row | Value |
|---|---|
| Bluetooth | automatic: Android's delay report, plus a -150..+150 ms fine-tune |
| Speaker/Wired | fixed, -100..+400 ms |

The Bluetooth value is the delay Android reports for the output the game's own sounds
play on, minus 40 ms. A thread asks once a second while the game is open. Answers outside
40..900 ms are ignored and the last good one is kept (240 ms before the first). Each
change is logged: `adb logcat -s ReflowAudio`.

- **Don't use `AudioManager.getOutputLatency(STREAM_MUSIC)`.** It answers for the slower
  deep-buffer output: 349 ms on a OnePlus 13 with AirPods, while `SoundPool` plays on the
  primary output (281 ms). The first version did this, and judged every hit about 110 ms
  off. Instead an idle `AudioTrack` is opened like `SoundPool`'s (44.1 kHz, low latency)
  and asked through the hidden `getLatency()`, minus its own buffer. Needs Android 8.
- **The 40 ms** is the gap between that 281 and the offset that felt right by ear on the
  same phone (240). It is tuned on one phone; the fine-tune row covers the rest.

The judge then runs on a clock that is *offset* ms behind. Moving the tap time alone is
not enough:

- **Bar ends.** The judge only knows the current and the next pattern. A late tap on the
  last notes of a bar arrives after the switch, so the previous pattern is kept and
  chosen by the tap's adjusted time.
- **Missed notes.** The sweep waits *offset* ms longer.
- **The pad's own tap time stays untouched**, because it also drives the pad animation
  and flam detection.

Tested off-device by running both builds' judge code on a JVM with a virtual clock and a
scripted player (100 runs, 4 tempos):

| | Hits | Missed |
|---|---|---|
| on time, offset 0 (same as unpatched) | 13,746 | 2,594 |
| 200 ms late, offset 0 | 10,815 | 5,540 |
| 200 ms late, offset +200 | 13,746 | 2,593 |

**Not fixed by an offset:** you still hear your own drum hits late, and the pads flash
before you hear the pattern.

## MP3 padding (`patch_sound_padding.py`)

The MP3s carry no LAME/Xing tag, so players can't skip the encoder padding. A plain
decode starts 1105 samples (25 ms) late. Android's `c2.android.mp3.decoder` removes its
own 529, which leaves 576 samples: **13 ms** in front of every sound.

Drums (`dk*`) become WAV, everything else Ogg Vorbis (q7), each cut by the same 1105
samples with a 32-sample fade-in. Every file was checked against its source: none moved
by even one sample. No sound is looped inside `SoundPool`, so the timing of the loops
doesn't change. `.wav` and `.ogg` are added to `doNotCompress`, because `SoundPool` can't
open compressed resources. The sounds themselves are not in this repo.
