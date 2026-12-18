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

### Verdict
**Not recoverable from any free build.** The Teleporter's actual level content (`song.Step1`) does not exist in the APK and cannot be reconstructed from nothing. The constructor fix is kept (it's correct and harmless, and would be needed if the real `song.*` classes were ever supplied), but it is not sufficient on its own. Full analysis: [docs/TELEPORTER.md](docs/TELEPORTER.md).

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

## Summary

| # | Build | Issue | Outcome |
|---|---|---|---|
| 1 | 1.2.3 | 32-bit native loader blocks 64-bit | ✅ cracked + removed |
| 2 | both | worm-chase free'd-bitmap crash | ✅ fixed |
| 3 | 1.2.3 | Teleporter missing content | ⚠️ unrecoverable (DLX-only data) |
| 4 | 1.2.6 | 64-bit | ✅ already pure Java |
| 5 | 1.2.6 | coin/support level locks | ✅ unlocked |
| 6 | both | build/sign/install pitfalls | ✅ documented |
| 7 | 1.2.6 | "5 coins then network-error limbo" | ✅ unlimited coins, no server calls |
