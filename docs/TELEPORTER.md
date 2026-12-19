# The Teleporter Level — Restored 🎉

> **Status: playable again (v1.2.3 DLX).** Teleporter (planet `beta2`, "The Uko
> teleport") never worked in any surviving build: it showed **LEVEL NOT AVAILABLE!**
> This project rebuilt the missing pieces around the game's own surviving music,
> art, dialogue and level code. It plays on a OnePlus 13 running
> Android 16, with no errors in the log.
>
> Apply with [`patches/restore_teleporter.py`](../patches/restore_teleporter.py)
> (the one-click [`install.bat`](../install.bat) does it for you).

---

## What survived, and what was missing

Spaceware stripped parts of the DLX content out of the shipped APKs. A full teardown of
both builds (every smali class, all ~900 resources, every raw file) found the following.

| Piece | v1.2.3 DLX | v1.2.6 |
|---|---|---|
| Level code `g/c/ej` + cutscene classes `ek`–`ep` | ✅ present | ❌ |
| Planet art `planet_beta2`, swamp/village backgrounds | ✅ | ✅ |
| Dialogue strings `planet_beta2_*` (intro 5 lines, outro 3 lines, goal) | ✅ | ✅ |
| **All 24 music loops** `song_step1_*` | ✅ | ❌ (replaced by `song_rock2`) |
| Planet → song wiring (`ah.n` = proxy for `song.Step1`, "Teleporter", 135 BPM) | ✅ | ✅ |
| Song/chart class `spaceware.monkey.flow.song.Step1` | ❌ **stripped** | ❌ |
| Level constructor `ej.<init>(f/t)` | ❌ **stripped** (class had *no* constructor) | ❌ |
| Level goal class ("Teleport to the village") | ❌ **stripped** | ❌ |

So only **v1.2.3** can be restored, because it is the only build that still has the
music. *Ultra Funds* (`alpha1b`) is not recoverable: its song (Electro5) has no
chart and no audio anywhere.

## How the game loads a song (reverse-engineered)

A song is a subclass of `l/k`. Its `a()V` builds the chart in code:

- **Sections** (`l/s`). The level's *phase number* chooses the section. `q` is the
  length in bars (`q*16` sixteenth-steps) and `g` is the score target that advances
  the phase. Each section also has optional `c` (an FX sound at section start) and
  `d`@`e` (a one-shot FX).
- **Patterns** (`l/d`). There are 3 per section, one per difficulty (Noob, Normal,
  Pro). Each is 16 steps mapping step → drum pad(s).
- **Schedulers** (`l/ac`). These map step → sound. `a(II)` plays a fixed loop.
  `a(I[I)` plays a random variant, chosen with the song's per-cycle seed.

The Teleporter level (`ej`) reads `section.g` for its energy meter. It reads
`section.h` (beat complete) in **phase 6** to trigger the teleport jump. It needs
**7 sections**, one per phase:

| Phase | What the level does |
|---|---|
| 0 | intro dialogue (Uko chief), village scene |
| 1 | screen fades to night |
| 2 | cutscene: the drum circle forms, colour-flash mode starts |
| 3 | — |
| 4 | the "teleport field": the scene splits into a 3×3 grid of tiles |
| 5 | white flash, hue-flashes every half-bar (climax) |
| 6 | teleport charge; level ends when this section's target is reached and the outro plays |

## Reading Spaceware's charting style

A small symbolic interpreter
([`tools/teleporter/chartsim.py`](../tools/teleporter/chartsim.py)) executes the
chart-building smali of all **14 surviving songs** and dumps them as data. Their
shared conventions:

- Every pattern is 16 steps. **Pad 3 lands on the beat** (steps 0, 8) and **pad 0 on
  the backbeat** (4, 12). Pads 1–2 are fills, and both get harder with difficulty.
- Each audio loop is exactly **2 bars** (32 steps). A 4-bar section plays
  `loopN_1`, `loopN_2`; an 8-bar section plays `_1` to `_4`.
- **Loop numbers play in ascending order** through the song.
- **Letter-suffixed files (`5_1b`, `5_1c`) are random alternates**, picked via
  `a(I[I)`.

## Reading the music

All 24 Step1 loops measure **3.605 s**: 2 bars at 135 BPM, plus about 50 ms of MP3
padding. That confirms the 135 BPM recorded in the planet wiring. An analysis pass
([`tools/teleporter/loopgrid.py`](../tools/teleporter/loopgrid.py)) measured energy,
bass, brightness and per-16th accents for each loop:

| Part | Files | Character |
|---|---|---|
| loop1 | `1_1a`–`1_1d`, `1_2a`–`1_2b` | intro; the letter files are interchangeable variations (73–97% waveform match) |
| loop2 | `2_1`, `2_2` | breakdown: no bass, quiet, airy |
| loop3 | `3_1`–`3_4` | 8-bar build-up (loudness rises steadily `3_1` → `3_4`) |
| loop4 | `4_1`–`4_4` | drop; off-beat hats on steps 2/6/10/14 |
| loop5 | `5_1`–`5_4` | full groove |
| loop7 | `7_1`–`7_4` | peak: heaviest bass, rolling accents on 3/6/7/11 |

There is no `loop6` file in the game.

## The rebuilt chart

The music arc lines up with the level's phases:

| Section / phase | Music | Bars | Target | Hits per bar (Noob / Normal / Pro) |
|---|---|---|---|---|
| 0 intro | loop1, random a–d / a–b variants | 4 | 6,000 | 2 / 4 / 5 |
| 1 night falls | loop2 breakdown | 4 | 6,000 | 2 / 3 / 5 |
| 2 drums appear | loop3 build-up | 8 | 9,000 | 4 / 5 / 7 |
| 3 drop | loop4 | 8 | 12,000 | 4 / 6 / 8 |
| 4 teleport field | loop5 | 8 | 12,000 | 4 / 6 / 8 |
| 5 climax | loop7 | 8 | 15,000 | 5 / 6 / 9 |
| 6 teleport jump | loop7 (hardest patterns) | 8 | 16,000 | 5 / 7 / 10 |

All 24 loops are used. **The tap patterns are a reconstruction, not the originals**,
which can't be recovered. 10 of the 21 patterns are identical to patterns Spaceware
used in other songs (the basic beats). The other 11 are new, with fills placed on
each loop's measured accents.

The chart is generated by [`tools/teleporter/gen_step1.py`](../tools/teleporter/gen_step1.py).
It is round-trip verified by [`verify_step1.py`](../tools/teleporter/verify_step1.py),
which re-runs it through the interpreter and checks the following:

- every section, pattern and scheduler matches the design
- all 24 sound resources exist
- every referenced class, field and method exists in the game
- no register is outside the 4-bit range

**Why a separate `l/Step1Chart` class?** The chart must set `l/s.f`, `l/s.p`, `l/d.a`
and `l/d.b`. Those fields are `protected`, so only code in package
`spaceware.monkey.flow.l` may touch them, which is where every original chart lives.
`song/Step1` (the class name the game loads by reflection) delegates to it.

## The level constructor and goal

Every sibling level's constructor sets the same fields, so Teleporter's was rebuilt
to match Swamps (`dy`) and Beat Conductor (`eq`):

| Field | Value | Why |
|---|---|---|
| `c` BPM | 135.0 | song tempo |
| `d` drumkit | `new d/a()` | the drumkit the Beta2 planet is built with |
| `e` song | `new song.Step1(d)` | the rebuilt chart |
| `g` length | 255,000 ms | same as `dy` and `eq` |
| `k` preloaded FX | `song_trance2_fx_start6` | the outro's jump sound (also `eq`'s) |
| `i` goals | `TeleporterGoal` × 2 | see below |

`TeleporterGoal` has the same shape as `dz`/`es`. It is complete once the outro has
played (`ej.K`, set by the outro cutscene). Its two medal thresholds (180,000 /
230,000) are **estimates** scaled from the sibling levels, because the originals were
stripped.

## An original Spaceware bug, fixed

`ej.a(Canvas)` only calls `canvas.save()` when a flag is set. The phase-4 code can set
that flag *after* the save point, and `ej.b(Canvas)` then calls `restore()` with
nothing saved. Android 4.x ignored this. Android 9+ throws
`IllegalStateException: Underflow in restore` and drops the frame. The patch records
the save count and restores only to it.

## Performance

The colour-flash phases rebuild a colour filter every frame and apply it to every
sprite. On the game's original software renderer, at 1440p, that pinned one CPU core
(about 105%) and dropped to about 25 fps. The GPU patch
([`docs/GPU-RENDERING.md`](GPU-RENDERING.md)) brings it to about 48% CPU and smooth
playback.

## Verification on device

On a OnePlus 13 (Android 16) the level was played on device. A frame-by-frame review
of a screen recording, plus logcat, showed:

- the level loads and the music follows the phases
- the cutscenes and phase effects play
- the results screen lists the "Teleport to the village" goal
- after the fixes, the log has zero drawing errors and the CPU averages about 48%
