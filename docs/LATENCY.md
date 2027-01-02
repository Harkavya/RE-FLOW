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
| Bluetooth | automatic: Android's delay report, plus a -300..+150 ms fine-tune (never below 0 in total) |
| Speaker/Wired | fixed, -100..+400 ms |

The Bluetooth value is the delay Android reports for the output the game's own sounds
play on, minus 50 ms. A thread asks every 2 seconds while the game is open. Changes under
8 ms are ignored; without a usable answer the last one is kept (230 ms before the first). Each
change is logged: `adb logcat -s ReflowAudio`.

- **Don't use `AudioManager.getOutputLatency(STREAM_MUSIC)`.** It answers for the slower
  deep-buffer output: 349 ms on a OnePlus 13 with AirPods, while `SoundPool` plays on the
  primary output (281 ms). The first version did this, and judged every hit about 110 ms
  off. Instead an idle `AudioTrack` is opened like `SoundPool`'s (44.1 kHz, low latency)
  and asked through the hidden `getLatency()`, minus its own buffer. Needs Android 8.
- **Connected is not the same as playing.** While scrcpy forwards the sound to a PC, the
  headphones stay connected but play nothing. The track is therefore opened anew for each
  question, so the answer follows the output the sound really uses.
- **The 50 ms** is the gap between that 281 and the offset that played right on the
  same phone (about 230). It is tuned on one phone; the fine-tune row covers the rest.

The judge then runs on a clock that is *offset* ms behind. Moving the tap time alone is
not enough:

- **Bar ends.** The judge only knows the current and the next pattern. A late tap on the
  last notes of a bar arrives after the switch, so the previous pattern is kept and
  chosen by the tap's adjusted time.
- **Missed notes.** The sweep waits *offset* ms longer.
- **The pad's own tap time stays untouched**, because it also drives the pad animation
  and flam detection.

The notes on screen follow the same offset (`ReflowCue`). FLOW is played by the cards, so
moving only the judge made taps on a landing card count as early. Cards, white flash and
the number on a pad now come *offset* ms later; drum sounds the game plays itself do not.

Tested off-device by running both builds' judge code on a JVM with a virtual clock and a
scripted player (100 runs, 4 tempos):

| | Hits | Missed |
|---|---|---|
| on time, offset 0 (same as unpatched) | 13,746 | 2,594 |
| 200 ms late, offset 0 | 10,815 | 5,540 |
| 200 ms late, offset +200 | 13,746 | 2,593 |

With a player who taps when the card lands, offsets of 0 to 400 ms give the same result
as the unpatched game in 24 of 24 runs, in both builds, with no card, flash or drum sound
off by a millisecond.

**Not fixed by an offset:** you still hear your own drum hits late. Decorative beat
animations (aliens, HUD beat counter) still run on the game's clock.

## MP3 padding (`patch_sound_padding.py`)

The MP3s carry no LAME/Xing tag, so players can't skip the encoder padding. A plain
decode starts 1105 samples (25 ms) late. Android's `c2.android.mp3.decoder` removes its
own 529, which leaves 576 samples: **13 ms** in front of every sound.

Drums (`dk*`) become WAV, everything else Ogg Vorbis (q7), each cut by the same 1105
samples with a 32-sample fade-in. Every file was checked against its source: none moved
by even one sample. No sound is looped inside `SoundPool`, so the timing of the loops
doesn't change. `.wav` and `.ogg` are added to `doNotCompress`, because `SoundPool` can't
open compressed resources. The sounds themselves are not in this repo.
