# The Worm-Chase Bitmap Crash (both builds)

## Symptom

During the **Swamps of Shimmer** level, when the chasing worm hits the boulder, the
game dies with `SIGABRT`. `logcat`:

```
A/libc    : Fatal signal 6 (SIGABRT)
... libhwui ... CanvasJNI::drawBitmapMatrix ...
... Error, cannot access an invalid/free'd bitmap here!
```

Render-thread stack (v1.2.3):
```
spaceware.b.r.run                 (render loop)
 -> spaceware.monkey.flow.i.onDraw
 -> spaceware.monkey.flow.i.a
 -> spaceware.b.c.a               (sprite draw, line ~37)
 -> Canvas.drawBitmap(Bitmap, Matrix, Paint)
 -> abort
```

## Root cause

Android's Java `Canvas.drawBitmap` path null/`isRecycled`-checks the bitmap *before*
calling into native `libhwui`. The abort fires anyway — which means the bitmap was
valid at the check and freed **before** the native draw completed. That's a
**data race**: a game-logic thread (`Thread-13`/`Thread-16` in the dump) recycles a
sprite during the worm/boulder collision cleanup while the render thread
(`Thread-3`) is mid-draw on it.

Confirmed abort message in the unfiltered log:
`Error, cannot access an invalid/free'd bitmap here!`

## Fix

### Layer 1 — never free bitmaps (the actual fix)
Replace every `Bitmap.recycle()` invocation with `nop`. If bitmaps are never
recycled, the race can't free one mid-draw. The memory cost is trivial for a small
2-D game on a modern phone.

- **v1.2.3:** 19 calls across 11 files.
- **v1.2.6:** 20 calls across 12 files.

`nop` is used instead of deleting the line so that calls sitting alone inside a
`try/catch` range don't leave an empty block that fails reassembly.

### Layer 2 — defensive draw guard (belt & suspenders)
In the rotating-sprite class' `a(Canvas)` method, guard the matrix `drawBitmap`
with a null + `isRecycled()` check so any stray bad frame is skipped rather than
aborting the process.

- **v1.2.3:** `spaceware/b/c.smali`
- **v1.2.6:** `spaceware/c/c.smali` (same structure — the engine package was
  re-lettered from `b` to `c` between versions; both have a `N:Bitmap` field, a
  `postTranslate`/`postRotate` matrix, and an `ai:Paint`).

Both layers are applied automatically by
[`patches/patch_bitmap_crash.py`](../patches/patch_bitmap_crash.py); exact smali in
[SMALI_PATCHES.md §B](../patches/SMALI_PATCHES.md#b-bitmap-crash-fix-both-builds--automated-by-patch_bitmap_crashpy).

## Trade-off

Bitmaps are never released during a session, so memory use grows slowly. On the
target hardware this is a non-issue; if you ever ran this on a very memory-
constrained device and saw slowdowns after many levels, you'd want a narrower fix
that only removes the `recycle()` calls on the worm/boulder code path rather than
globally. For modern phones, the global `nop` is simplest and robust.
