# Patch Log

A chronological record of every problem hit while reviving **FLOW – A Space Drum Saga**, the diagnosis, and the fix. Two builds were worked on: **v1.2.3** and **v1.2.6**.

Target device throughout: **OnePlus 13**, Snapdragon 8 Elite (**arm64-only** — no 32-bit ARM execution state), Android 16.

---

## 0. Background

`FLOW – A Space Drum Saga` is a rhythm game built on the doodlemobile/libGDX-era stack. The free builds were distributed as APKs; the studio (Spaceware) is defunct. The goal: get it installing, running, and fully playable on a modern 64-bit phone.

Two builds behave very differently under the hood:

- **v1.2.3** — pure-Java game logic, but wrapped in an obfuscated **native loader stub** that ships a 32-bit `.so`. This is what blocks 64-bit devices.
- **v1.2.6** — **pure Java, no native code at all**. Runs on 64-bit out of the box, but adds a **coin/support unlock** gate on later levels.

---

## 1. [1.2.3] Game won't run on 64-bit-only device

### Symptom
The app targets a 32-bit ABI and refuses to run on the OnePlus 13. The APK ships `lib/armeabi/` and `lib/armeabi-v7a/` but **no `arm64-v8a`**.

### Investigation
The APK is *mostly* pure Java, but the launcher is an obfuscated stub: `com.android.libso.AndroidLoadLibActivity`. Its `<clinit>` does `System.loadLibrary("AndroidLoadLib")`, loading `lib/armeabi/libAndroidLoadLib.so`.

Decompiling the stub's smali showed the native lib does almost nothing load-bearing:
- `loadAndroidLib(AssetManager)` → returns a **String** used as an **XOR key**.
- That key decrypts `assets/libAndroidclass.so` (not a real `.so` — misleadingly named data) into a `package#activity` string: the real game entry point.
- It also decrypts `assets/libAndroidmrqs.so` (the splash image) and unpacks `libAndroidcopy.so` / `libAndroidexternal.so` (zip payloads).

So the only thing the 32-bit lib *had* to provide was the XOR key — everything else is Java. Recover the key, hardcode it, drop the native lib.

### Recovering the key
Extracted printable strings from `libAndroidLoadLib.so` (Python regex over the bytes — `strings` wasn't installed). Two candidate strings with the same odd punctuation + `099823` suffix stood out. Brute-forcing each (and their substrings) as an XOR key against `assets/libAndroidclass.so` produced readable output for exactly one:

```
key = www.d.cn/!(**!@&<>:{c*?}:-=/.,';[v]/@~$%^dadweadafp099823
→ decrypts to: spaceware.monkey.flow.deluxe#spaceware.monkey.flow.deluxe.FlowActivity
```

(Cross-check available without the lib at all: XOR the first 16 bytes of the splash `libAndroidmrqs.so` against the known PNG header to reveal the first 16 key bytes.)

### Fix
1. In `AndroidLoadLibActivity.smali` → `onCreate`, replace the native call
   `invoke-static … AndroidLoadLib;->loadAndroidLib(AssetManager)String` + `move-result-object v4`
   with a hardcoded `const-string v4, "<key>"`.
2. In `AndroidLoadLib.smali` → `<clinit>`, delete the `const-string "AndroidLoadLib"` + `System.loadLibrary` lines (set `.locals 0`).
3. Delete the entire `lib/` folder (no native code needed anymore).
4. Rebuild, sign, install with `--bypass-low-target-sdk-block`.

Full details + exact smali: [docs/64BIT-FIX.md](docs/64BIT-FIX.md) and [patches/SMALI_PATCHES.md](patches/SMALI_PATCHES.md).

**Result:** game launches natively on the 64-bit device. ✅

---

## 2. [1.2.3 & 1.2.6] Hard crash during the "Swamps of Shimmer" worm chase

### Symptom
During the level where a worm chases the player and hits a boulder, the game crashes to desktop (SIGABRT). `logcat` shows:

```
A/libc: Fatal signal 6 (SIGABRT)
… CanvasJNI::drawBitmapMatrix …
Error, cannot access an invalid/free'd bitmap here!
```

Stack (1.2.3): `spaceware.b.r.run` (render thread) → `…flow.i.onDraw` → `…flow.i.a` → `spaceware.b.c.a(Canvas)` → `Canvas.drawBitmap(Bitmap, Matrix, Paint)`.

### Diagnosis
Android's Java layer already null/`isRecycled`-checks before the native draw, so the bitmap was freed **between that check and the native draw** — a thread race. The collision triggers a sprite swap/cleanup on a logic thread (`Thread-13/16`) while the render thread is still drawing the old sprite. Classic *recycle-while-drawing*.

### Fix
Two layers:
1. **Neutralise every `Bitmap.recycle()` call** → replace with `nop`. Bitmaps are simply never freed; on a modern phone the extra memory is irrelevant. This alone resolves the crash.
   - 1.2.3: **19** calls across 11 files.
   - 1.2.6: **20** calls across 12 files.
2. **Defensive draw guard** before the matrix `drawBitmap` in the rotating-sprite class, so a bad frame is skipped instead of aborting:
   - 1.2.3: `spaceware/b/c.smali` → `a(Canvas)`
   - 1.2.6: `spaceware/c/c.smali` → `a(Canvas)` (same structure; engine was re-lettered between versions)

Automated by [patches/patch_bitmap_crash.py](patches/patch_bitmap_crash.py). Deep-dive: [docs/BITMAP-CRASH.md](docs/BITMAP-CRASH.md).

**Result:** worm chase (and the rest of the game) no longer crashes. ✅

---

## 3. [1.2.3] "Teleporter" level → *LEVEL NOT AVAILABLE!*

### Symptom
Entering the Teleporter planet (internal id `beta2`) shows a red "LEVEL NOT AVAILABLE!" message instead of playing.

### Diagnosis (two layers deep)
`cj.smali`'s `run()`: `planet.b(index)` → `o.a(I)` reflectively does
`Class.forName("spaceware.monkey.flow.g.c.ej").getConstructors()[0].newInstance(planet)`.
If anything throws, it's caught and returns `null` → the "not available" message.

- **Layer 1:** `ej.smali` existed but had **no constructor at all** (stripped from the free build). `getConstructors()` returned an empty array → `[0]` threw `ArrayIndexOutOfBoundsException`. **Fixed** by grafting back a constructor `<init>(Lspaceware/monkey/flow/f/t;)V` that calls the `g/d` super ctor (every sibling level's ctor does exactly this; the rest initialises lazily).
- **Layer 2 (fatal):** with the ctor restored, the next error was
  `ClassNotFoundException: spaceware.monkey.flow.song.Step1`.
  The **entire `spaceware/monkey/flow/song/` package is empty** — the chart/song classes were never shipped in the free build. Songs load via `Class.forName("spaceware.monkey.flow.song." + name)`; the self-contained free levels (Swamps, Beat Conductor) keep their data inline, but the gated levels' charts were DLX-only content.

### Verdict (original)
Considered unrecoverable at first: the song class is gone from every build.

### Update: restored ✅ — see §8
A second, deeper teardown found that v1.2.3 still ships **all 24 Step1 music loops**. That was
enough to rebuild the missing song, chart, constructor and goal around the game's own assets.
Teleporter is now playable. See **§8** and [docs/TELEPORTER.md](docs/TELEPORTER.md).

---

## 4. [1.2.6] 64-bit support

Checked for native code: **zero `.so` files, zero `System.loadLibrary` calls.** v1.2.6 is 100% Java. It already runs on the 64-bit OnePlus 13 — **no fix needed.** (Install still requires `--bypass-low-target-sdk-block` because `targetSdkVersion` is 17.)

---

## 5. [1.2.6] Coin-/support-gated levels unplayable

### Symptom
Later planets are locked behind "support coins" (earned via Tapjoy offers / posting a support link) or FLOW DELUXE. Strings like *"Unlock for %d support coins or get FLOW DELUXE"*.

### Diagnosis
Coins are **server-backed** (Tapjoy / support links), so patching a local balance is fragile — the balance is read from parsed server XML (`"spacecoins"` node), not a simple local counter.

The robust choke point is the lock itself. The SQLite layer (`flow/c/`) stores per-record unlock flags:
- `CREATE TABLE planet (id, unlocked, supporterUnlocked)`, `song (id, unlocked)`, `drumkit (id, unlocked)`.
- Records: `c/d` = planet (`b:Z` unlocked, `c:Z` supporterUnlocked), `c/b` = drumkit, `c/f` = song. Each exposes `a()Z` returning the `unlocked` boolean.
- Only `c/d.a()Z` is actually read for the planet gate; `supporterUnlocked` has no getter used in the check.

### Fix
Force the three unlock getters to return `true`:
`c/b.a()Z`, `c/d.a()Z`, `c/f.a()Z` → `const/4 v0, 0x1 / return v0`.

Every self-contained level, song and drumkit now reads as unlocked = free to play. (The DLX reflection levels — Teleporter, Ultra Funds, Electro Crash — still can't run; their data was never shipped, same as §3.)

Automated by [patches/unlock_all_levels.py](patches/unlock_all_levels.py). Deep-dive: [docs/UNLOCK-COINS.md](docs/UNLOCK-COINS.md).

**Result:** all playable levels are free. ✅

---

## 6. Build / rebuild gotchas (both builds)

- **apktool 3.0.3 needs Java 17+.** An older Java silently breaks the build.
- **"smali has not changed"** — apktool caches the compiled `classes.dex` under `<decoded>/build/` and skips recompiling if the cached dex is newer than the smali. If a rebuild "does nothing", **delete `<decoded>/build/`** (or bump the edited smali's mtime) and rebuild. This caused an early false negative where edits appeared not to take effect.
- **Signature mismatch on install** — a re-signed APK won't update over a differently-signed copy. `adb uninstall <package>` first (package is `spaceware.monkey.flow.deluxe` for 1.2.3, `spaceware.monkey.flow` for 1.2.6).
- **`--bypass-low-target-sdk-block`** is required on modern Android because the game's `targetSdkVersion` is 16–17.

See [docs/BUILD.md](docs/BUILD.md).

---

## 7. [1.2.6] "5 coins then network-error limbo"

### Symptom
Even with levels unlocked, the game starts you with ~5 coins. Once they're spent,
it pushes you to buy more — which contacts Spaceware's **dead server** and leaves
you stuck on a network error.

### Diagnosis
The whole coin footprint in the game is tiny (nine references) and entirely
server-driven (Spaceware's "NeoCom"). The wallet class is
`spaceware/monkey/flow/bk.smali`:
- fields `a:I` (support-link coins) + `b:I` (Tapjoy coins)
- `c()I` returns `a + b` — the balance (HUD and the pre-spend check both read it)
- `a(I)Z` spends N, then calls `b()` → `neo/wallet?a=spend&…` on the dead server
- `b()V` (the failing network call) is reachable **only** through the spend path

So spending *is* the dead-server call — a literal "count down and reset at 1"
can't dodge it. There is no local integer balance to seed; the balance was server
state.

### Fix
Make the balance effectively infinite and short-circuit the spend:
```
c()I  -> always return 10000   (HUD shows 10000; the pre-spend check always passes)
a(I)Z -> always return true     (spend succeeds without deducting; b() never runs)
```
HUD always shows ~10000 coins, every spend silently succeeds, the dead server is
never contacted. Automated in
[patches/unlock_all_levels.py](patches/unlock_all_levels.py); deep-dive in
[docs/UNLOCK-COINS.md](docs/UNLOCK-COINS.md).

**Result:** no more coin limbo. ✅

---

## 8. [1.2.3] Teleporter restored 🎉

### What was missing
A full teardown of every file in both builds showed:
- **Survived (1.2.3):** the level code (`g/c/ej` + cutscenes `ek`–`ep`), art, dialogue,
  the planet→song wiring (`Step1`, "Teleporter", 135 BPM), and **all 24 `song_step1_*` loops**.
- **Stripped:** the song/chart class `song.Step1`, the level's constructor and its goal class.
- 1.2.6 has the strings and art but **not** the music, so only 1.2.3 can be restored.

### How it was rebuilt
1. **Song engine reverse-engineered.** This covers sections, the 3-difficulty 16-step
   patterns and the loop schedulers. The level's phase number selects the section, and
   `ej` needs 7.
2. **Charting conventions learned** by executing all 14 surviving charts in a small smali
   interpreter (`tools/teleporter/chartsim.py`). Pad 3 is on the beat, pad 0 on the
   backbeat. Each loop is 2 bars. Loops play in ascending order. Letter-suffixed loops are
   random alternates.
3. **Music analysed.** Every loop is exactly 2 bars at 135 BPM. The parts split into intro
   (variants), breakdown, 8-bar build, drop, groove and peak. Per-16th accents were measured.
4. **Chart generated** (`tools/teleporter/gen_step1.py`). It has 7 sections, one per phase,
   uses all 24 loops, and has 21 patterns. 10 of those are identical to stock Spaceware beats;
   the other 11 have fills on measured accents. It was **round-trip verified** against the
   interpreter. Because `l/s`/`l/d` fields are `protected`, the chart lives in package `l`
   (`l/Step1Chart`) and `song/Step1` delegates to it.
5. **Constructor rebuilt** to match the sibling levels `dy` (Swamps) and `eq` (Beat
   Conductor): 135 BPM, drumkit `d/a`, song, length, the outro FX, and the goal
   (`TeleporterGoal`, done when the outro plays).

### Bugs found while testing on the phone
- `LEVEL NOT AVAILABLE!` persisted after the chart was added. Logcat showed an NPE in
  `g/a.<init>`: the drumkit was null, because the *original* constructor (which sets
  BPM, drumkit, song and goal) had been stripped and the old graft only called `super`.
  → full constructor (step 5).
- `IllegalStateException: Underflow in restore` at the start of phase 4. This is an original
  Spaceware bug: `ej` restored a canvas it hadn't saved. Android 4.x ignored it; Android 9+
  throws. → restore only what was saved.

**Result:** Teleporter plays on a OnePlus 13 / Android 16 with no errors. ✅
Automated in [patches/restore_teleporter.py](patches/restore_teleporter.py).

---

## 9. [both] Lag in effect-heavy scenes

### Symptom
Teleporter dropped from about 57 fps to 20–37 fps from phase 2 onwards. This was measured by
counting distinct frames in a screen recording.

### Diagnosis
`top` showed the game pinned at about 100–114% CPU, which is one core. The game renders
through `SurfaceHolder.lockCanvas()`, the **software** canvas. The colour-flash phases rebuild
a colour filter every frame and apply it to every sprite, all rasterised on the CPU at 1440p.
More threads can't help: one frame can't be split across CPU threads.

### Fix
Use `SurfaceHolder.lockHardwareCanvas()` (API 26+). It is the same Canvas API, rendered by
the GPU. Older devices keep the software path. See [docs/GPU-RENDERING.md](docs/GPU-RENDERING.md).

**Result:** CPU about 48% average, no lag. ✅ Automated in
[patches/patch_gpu_canvas.py](patches/patch_gpu_canvas.py).

---

## 10. [both] Letterboxed on 20:9 phones

### Symptom
Black bars on both sides of the game on the OnePlus 13 (2.2:1 screen). Logcat shows
Android's compatibility layer capping the app: `maxAspectRatio: 1.86`.

### Diagnosis
Apps targeting pre-Android-8 SDKs get a maximum aspect ratio of about 1.86:1 unless the
manifest declares more. The engine itself copes with any size: `onDraw` re-reads the view
size every frame, scales the scene by the shorter side and centres it. The backgrounds are
authored at 2.67:1, wider than any phone.

### Fix
Two stages (see [docs/WIDESCREEN.md](docs/WIDESCREEN.md)):

1. **Window.** Declare `android.max_aspect` / `android:maxAspectRatio` = 2.0, and give the
   game activities a theme with `windowLayoutInDisplayCutoutMode=shortEdges` and
   translucent status/navigation, so the view goes edge to edge under the camera cut-out.
   On ColorOS the manifest is ignored until FLOW is switched on under *Full-screen apps*.
   ColorOS then gives the whole screen regardless of `maxAspectRatio`.
2. **2:1 box.** At full 20:9 width the game's UI zoomed in by about 24%, because pads,
   menus, text and characters are sized from the width. `patch_letterbox.py` draws the
   game in a centred 2:1 box: layout gets the box width, the draw thread translates and
   clips, touches are shifted, and `setMatrix` becomes `concat`.

Dropped on the way: safe-area margins (black strips in box-drawn scenes), a HUD-only corner
inset (the energy bar didn't follow), and capping size reads at 16:9 (broke proportions).

**Status:** ✅ tested on device, both builds.

---

## 11. [both] Aliens' floating arms (original Spaceware bug)

### Symptom
On aliens with shoulder balls (the teal alien, Dr. FLOW…) the shoulders float beside the
spine and the arms start in mid-air. Seen on every modern phone, with or without patches.

### Diagnosis
In the puppet pose (`monkey/b/a.a(k,FFF)`), the sideways shoulder/hip offset is computed
as `sin/cos × scale × B`, then goes through the model→screen transform, which scales it
again. The offset grows with scale², and each character's scale is
sceneWidth × sizeFactor. Confirmed at runtime: scale 432 = 2880 × 0.15 for Dr. FLOW,
identical in both builds.

### Fix
Freeze the extra factor at its value on an 800 px wide scene: `scale × 800 / sceneWidth`
(`patch_puppet_shoulders.py`). Multiplying by 1 hid Dr. FLOW's arms in his coat, and 1280
still left a gap. See [docs/ORIGINAL-BUGS.md](docs/ORIGINAL-BUGS.md).

---

## 12. [both] Accumulus monitor text off-screen (original Spaceware bug)

### Symptom
In *Le Big F\*\*kup Of Accumulus* the tilted monitor messages run off the right edge.

### Diagnosis
The perspective matrix uses a fixed −0.0011 per pixel. That suits a ~144 px panel on an
800 px phone (far edge ×1.2), but on a ~520 px panel the far edge is ×2.3.

### Fix
Perspective = −0.1584 / panelWidth (`patch_accumulus_monitor.py`).

---

## 13. [1.2.6] Menus at double speed

### Symptom
Planets, shooting stars, ships and menu bobbing all run 2× fast in 1.2.6 only.

### Diagnosis
Frame-stepped menu animations relied on the `sleepTime` throttle (5 ms) plus slow software
rendering to land near 60 fps. With GPU rendering the menus measured 122 fps at 120 Hz.
DLX's menus are time-based.

### Fix
`sleep(sleepTime)` → `ReflowFramePacer.sleep(sleepTime)`: sleep for the longer of
`sleepTime` and the rest of a 1/60 s frame (`patch_frame_pacing.py`). Levels set
`sleepTime` to 0, so they keep the full refresh rate.

---

## 14. [both] Bluetooth headphones not detected (Trip Drive locked)

### Symptom
AirPods connected, but the game acts as if there are no headphones. *Trip Drive* stays
locked.

### Diagnosis
The only source of the global "headphones on" flag (`monkey/a/f.f`) is a `HEADSET_PLUG`
receiver. That broadcast only covers wired headsets.

### Fix
`patch_bt_headphones.py`: the receiver and `onResume` also count a connected Bluetooth
audio output. See [docs/ORIGINAL-BUGS.md](docs/ORIGINAL-BUGS.md) §4.

**Status:** ✅ confirmed on device (Trip Drive unlocks with AirPods).

---

## 15. [both] Audio latency

### Symptom
Over Bluetooth, playing in time to what you hear is judged late.

### Diagnosis
Notes and taps are compared on the wall clock, which assumes sound is heard the moment
it is scheduled. The sounds are also untagged MP3s, so each starts with encoder padding.

### Fix
`patch_audio_offset.py` and `patch_sound_padding.py`. See [docs/LATENCY.md](docs/LATENCY.md).

**Status:** ✅ confirmed on device with AirPods Pro 2 (1.2.3). The first version moved only
the judge, not the cards, and compensated for AirPods even while scrcpy sent the sound to a PC; both are
fixed.

---

## 16. [both] Sound remaster

`patch_sound_remaster.py`: rebuilds the treble the MP3 encoder cut off, stops the
clipping and keeps timing and mix. See [docs/SOUND-REMASTER.md](docs/SOUND-REMASTER.md).
The version before it is commit `dcae834`.

**Status:** 🧪 applied, listening test on device pending.

---

## Summary

| # | Build | Issue | Outcome |
|---|---|---|---|
| 1 | 1.2.3 | 32-bit native loader blocks 64-bit | ✅ cracked + removed |
| 2 | both | worm-chase free'd-bitmap crash | ✅ fixed |
| 3 | 1.2.3 | Teleporter missing content | ✅ restored — see §8 |
| 4 | 1.2.6 | 64-bit | ✅ already pure Java |
| 5 | 1.2.6 | coin/support level locks | ✅ unlocked |
| 6 | both | build/sign/install pitfalls | ✅ documented |
| 7 | 1.2.6 | "5 coins then network-error limbo" | ✅ unlimited coins, no server calls |
| 8 | 1.2.3 | **Teleporter level rebuilt** (song, chart, constructor, goal) | ✅ playable |
| 9 | both | software-canvas lag at 1440p | ✅ GPU rendering |
| 10 | both | letterboxed / zoomed on 20:9 screens | ✅ wider window + centred 2:1 box |
| 11 | both | aliens' floating arms | ✅ shoulder/hip double-scaling fixed |
| 12 | both | Accumulus monitor text off-screen | ✅ perspective scaled to panel |
| 13 | 1.2.6 | menus at 2× speed | ✅ menus paced to 60 fps |
| 14 | both | Bluetooth headphones not detected | ✅ Bluetooth audio counts |
| 15 | both | Bluetooth / MP3 latency | ✅ audio offset, 🧪 live Bluetooth report; sounds without padding |
| 16 | both | dull / clipped MP3 sounds | 🧪 faithful remaster |
| 17 | 1.2.3 | tiny skulls on the results screen | 🧪 pulse multiplied by the icon scale |
