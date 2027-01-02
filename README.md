# FLOW: A Space Drum Saga — 64-bit Revival

Reviving **FLOW – A Space Drum Saga** (Spaceware, ~2013), a libGDX-era Android rhythm game, so it installs and runs on modern **64-bit-only** Android devices — and fixing the bugs that made it crash or lock content along the way.

<img width="184" height="184" alt="image" src="https://github.com/user-attachments/assets/9f52a73a-99f8-4190-a85c-472db64317f4" />


> Tested target: **OnePlus 13 (Snapdragon 8 Elite, arm64-only)**, Android 16.

> ## 🎉 Teleporter restored — a lost level, playable for the first time
>
> **Teleporter** (planet Beta2, *"The Uko teleport"*) showed **LEVEL NOT AVAILABLE!** in every
> surviving build. Its song and chart class, its level constructor and its goal had all been
> stripped from the APKs.
>
> This project reverse-engineered the game's song engine and decoded all 14 surviving charts to
> learn Spaceware's charting style. It then analysed the level's **24 surviving music loops** and
> rebuilt the missing pieces around the game's own music, art, dialogue and cutscenes.
> The level is playable again (v1.2.3 DLX). Its tap patterns are a reconstruction,
> because the originals can't be recovered.
>
> ➡️ **[How the Teleporter was brought back](docs/TELEPORTER.md)**

This repository contains **patches, scripts, and documentation** — the full engineering trail of getting an abandoned game playable again. It is a preservation / reverse-engineering project. See [`LEGAL.md`](LEGAL.md) before redistributing any game binaries.

---

## What was broken, and what this fixes

Two builds were worked on — **v1.2.3 DLX** and **v1.2.6** — each with different internals.

| Problem | Build | Status | Write-up |
|---|---|---|---|
| Won't install / run on 64-bit-only phones (32-bit native loader stub) | 1.2.3 | ✅ Fixed | [docs/64BIT-FIX.md](docs/64BIT-FIX.md) |
| Hard crash during the "Swamps of Shimmer" worm chase (`invalid/free'd bitmap`) | 1.2.3 & 1.2.6 | ✅ Fixed | [docs/BITMAP-CRASH.md](docs/BITMAP-CRASH.md) |
| Coin-/support-gated levels unplayable | 1.2.6 | ✅ Unlocked | [docs/UNLOCK-COINS.md](docs/UNLOCK-COINS.md) |
| Starter coins run out → dead-server network-error limbo | 1.2.6 | ✅ Unlimited coins, no server calls | [docs/UNLOCK-COINS.md](docs/UNLOCK-COINS.md) |
| 64-bit support | 1.2.6 | ✅ Not needed (pure Java) | [docs/64BIT-FIX.md](docs/64BIT-FIX.md) |
|  **"Teleporter" level shows *LEVEL NOT AVAILABLE*** (song, chart, constructor and goal stripped) | 1.2.3 | ✅ **Restored: rebuilt around its surviving music** | [docs/TELEPORTER.md](docs/TELEPORTER.md) |
| Lag in effect-heavy scenes (software rendering at 1440p, one CPU core pegged) | both | ✅ GPU rendering (about 105% → 48% CPU) | [docs/GPU-RENDERING.md](docs/GPU-RENDERING.md) |
| Letterboxed on modern 20:9 phones (Android caps old apps at ~1.86:1) | both | ✅ Wider window, drawn in a centred 2:1 box (game sizes UI from width, so full 20:9 zooms ~24%) | [docs/WIDESCREEN.md](docs/WIDESCREEN.md) |
| Aliens' "dislocated, floating arms" (shoulders/hips scaled twice) | both | ✅ Fixed (original Spaceware bug, shows on any phone above ~800 px) | [docs/ORIGINAL-BUGS.md](docs/ORIGINAL-BUGS.md) |
| *Le Big F\*\*kup Of Accumulus*: tilted monitor text runs off-screen | both | ✅ Fixed (perspective was a fixed per-pixel constant) | [docs/ORIGINAL-BUGS.md](docs/ORIGINAL-BUGS.md) |
| Bluetooth headphones (AirPods…) don't count as headphones, so *Trip Drive* stays locked | both | ✅ Bluetooth audio now counts | [docs/ORIGINAL-BUGS.md](docs/ORIGINAL-BUGS.md) |
| Tiny skulls on the results screen | 1.2.3 | 🧪 pulse keeps the icon's size (as in 1.2.6) | [docs/ORIGINAL-BUGS.md](docs/ORIGINAL-BUGS.md) |
| Bluetooth delay makes on-beat taps count as late | both | ✅ audio offset in Settings > Drumming for judge and cards, follows Android's live delay report | [docs/LATENCY.md](docs/LATENCY.md) |
| Every sound starts with MP3 padding (13 ms on the phone) | both | ✅ sounds converted without padding | [docs/LATENCY.md](docs/LATENCY.md) |
| Sounds cut off at 16 kHz and clipped by the MP3 encoder | both | 🧪 faithful remaster, same timing and mix | [docs/SOUND-REMASTER.md](docs/SOUND-REMASTER.md) |
| Menus run at 2× speed (planets, shooting stars, ships) | 1.2.6 | ✅ Menus held at 60 fps, levels keep full refresh rate | [docs/ORIGINAL-BUGS.md](docs/ORIGINAL-BUGS.md) |
| Spacepacks (downloadable menu songs) dead with the server | both | 🔍 Researched: client intact, no packs survive | [docs/SPACEPACKS.md](docs/SPACEPACKS.md) |
| *Ultra Funds* level | — | ❌ Not recoverable: no chart or audio exists in any build | [docs/TELEPORTER.md](docs/TELEPORTER.md) |

For the blow-by-blow chronological account (every error message and its fix), see **[PATCHLOG.md](PATCHLOG.md)**.

---

## Which build should I use?

- **v1.2.6**: it's **pure Java** (no native libraries), so it runs on 64-bit devices with *no* native patching. After the patches here it has the crash fixed and all self-contained levels unlocked.
- **v1.2.3 DLX** needs the 64-bit loader fix (automated), has no coin system, but is the **only build that can play the restored Teleporter level**. Its music only survives here.

---

## Quick start (Windows, one click)

You supply your own copy of the game APK (see [`LEGAL.md`](LEGAL.md)).

1. Install **Java 17+** and **Python 3.9+**.
2. Put **`apktool.jar`** (3.x, [apktool.org](https://apktool.org)) and **`uber-apk-signer-1.3.0.jar`**
   ([releases](https://github.com/patrickfav/uber-apk-signer/releases)) in a `tools\` folder next to `install.bat`.
3. Put your FLOW APK(s) in an `input\` folder (v1.2.3 DLX and/or v1.2.6).
4. Double-click **`install.bat`**.

It detects each build, applies every patch, then rebuilds and signs. Patched APKs land in
`output\`. Install them yourself with the command the script prints:

```
adb install -r --bypass-low-target-sdk-block output\<name>-reflow-aligned-debugSigned.apk
```

### Manual / Linux / macOS

```bash
apktool d flow-1.2.3.apk -o flow-src                 # decode your own APK

# v1.2.3 DLX
python patches/patch_64bit_loader.py flow-src        # 64-bit fix
python patches/patch_bitmap_crash.py flow-src        # worm-chase crash
python patches/restore_teleporter.py flow-src        # Teleporter
python patches/patch_gpu_canvas.py   flow-src        # GPU rendering
python patches/patch_widescreen.py   flow-src        # wider window, draw under the camera cut-out
python patches/patch_letterbox.py    flow-src        # centred 2:1 box (keeps proportions sane)
python patches/patch_accumulus_monitor.py flow-src   # Accumulus monitor text
python patches/patch_puppet_shoulders.py  flow-src   # aliens' floating arms
python patches/patch_frame_pacing.py flow-src        # 1.2.6 menu speed (no-op on 1.2.3)
python patches/patch_bt_headphones.py flow-src       # Bluetooth headphones count (Trip Drive)
python patches/patch_result_skulls.py flow-src       # 1.2.3: full-size skulls on the results screen
python patches/patch_audio_offset.py flow-src        # audio offset for Bluetooth / speaker
python patches/patch_sound_remaster.py flow-src      # optional remaster (needs ffmpeg + numpy)
python patches/patch_sound_padding.py flow-src       # sounds without MP3 padding (needs ffmpeg)
# v1.2.6 instead: patch_bitmap_crash, unlock_all_levels, patch_gpu_canvas, then the same six

rm -rf flow-src/build                                 # wipe apktool's cache (important!)
apktool b flow-src -o flow-patched.apk
java -jar uber-apk-signer-1.3.0.jar -a flow-patched.apk
adb install -r --bypass-low-target-sdk-block flow-patched-aligned-debugSigned.apk
```

Full details and gotchas: **[docs/BUILD.md](docs/BUILD.md)**.

> **OnePlus / ColorOS:** switch FLOW on under *Settings > Display & brightness > More display
> settings > Full-screen apps*, otherwise the phone forces 16:9 whatever the app asks for.

---

## Repository layout

```
RE-FLOW/
├── README.md               ← you are here
├── install.bat             ← one-click: patch + build + sign (Windows)
├── PATCHLOG.md             ← chronological log of every issue & fix
├── ROADMAP.md              ← what comes next: Spacepacks, Ultra Funds, level creator
├── LEGAL.md                ← copyright / redistribution notes
├── docs/
│   ├── TELEPORTER.md       ← how the lost Teleporter level was rebuilt
│   ├── GPU-RENDERING.md    ← software → GPU canvas, the lag fix
│   ├── WIDESCREEN.md       ← wide screens: window, cut-out, the 2:1 box
│   ├── ORIGINAL-BUGS.md    ← floating arms, Accumulus monitor, 1.2.6 menu speed
│   ├── SPACEPACKS.md       ← how the downloadable content worked
│   ├── BUILD.md            ← toolchain, rebuild, signing, install, common errors
│   ├── 64BIT-FIX.md        ← the 32-bit loader-stub crack (1.2.3)
│   ├── BITMAP-CRASH.md     ← the worm-chase "free'd bitmap" race & fix
│   ├── UNLOCK-COINS.md     ← unlocking levels + unlimited coins (1.2.6)
│   └── LEVELS.md           ← full level list, story, and built-in cheat codes
├── patches/
│   ├── patch_64bit_loader.py   ← removes the 32-bit native loader (1.2.3)
│   ├── patch_bitmap_crash.py   ← neutralises Bitmap.recycle() + adds a draw guard
│   ├── restore_teleporter.py   ← 🎉 restores the Teleporter level (1.2.3)
│   ├── patch_gpu_canvas.py     ← GPU rendering (both builds)
│   ├── patch_widescreen.py     ← wider window + camera cut-out (both builds)
│   ├── patch_letterbox.py      ← draws the game in a centred 2:1 box (both)
│   ├── patch_accumulus_monitor.py ← Accumulus monitor perspective (both)
│   ├── patch_puppet_shoulders.py  ← aliens' floating arms (both)
│   ├── patch_frame_pacing.py   ← 1.2.6 menus at 60 fps
│   ├── patch_bt_headphones.py  ← Bluetooth headphones count as headphones (both)
│   ├── patch_result_skulls.py  ← full-size results skulls (1.2.3)
│   ├── patch_audio_offset.py   ← audio offset, live Bluetooth delay (both)
│   ├── patch_sound_padding.py  ← removes MP3 start-up silence (both, ffmpeg)
│   ├── patch_sound_remaster.py ← faithful sound remaster (both, ffmpeg + numpy)
│   ├── unlock_all_levels.py    ← all levels free + unlimited coins (1.2.6)
│   ├── teleporter/             ← rebuilt Step1 song, chart and goal classes
│   └── SMALI_PATCHES.md        ← every smali edit, before/after
└── tools/teleporter/       ← chart interpreter, loop analyser, chart generator + verifier
```

---

## Credits

- **Original game:** FLOW – A Space Drum Saga, by **Spaceware** (studio now defunct). All game assets, code, characters and story are the original authors' work.
- **Revival work & documentation:** this repository.

## Disclaimer

This is an unofficial, non-commercial preservation effort with no affiliation to or endorsement from the original developers. No original source code is included — only patches and analysis. Nothing here is legal advice; see [`LEGAL.md`](LEGAL.md).
