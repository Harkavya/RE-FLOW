# Smali Patches — copy-pasteable reference

Every smali edit used in the revival, with exact before/after. **All of them are
automated** by the Python scripts in this folder (and run in order by
[`../install.bat`](../install.bat)). This file is the human-readable reference.
Paths are relative to the decoded APK directory.

> **Rebuild reminder:** after any edit, `rm -rf <decoded>/build` before
> `apktool b`, or apktool will reuse its cached dex and silently ship the old code.

---

## A. 64-bit loader crack (v1.2.3 only) — automated by `patch_64bit_loader.py`

### A1 — `smali/com/android/libso/AndroidLoadLib.smali`
Remove the native library load from the static initialiser.

**Before:**
```smali
.method static constructor <clinit>()V
    .locals 1

    const-string v0, "AndroidLoadLib"

    invoke-static {v0}, Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V

    return-void
.end method
```

**After:**
```smali
.method static constructor <clinit>()V
    .locals 0

    return-void
.end method
```

### A2 — `smali/com/android/libso/AndroidLoadLibActivity.smali`
In `onCreate`, replace the native key lookup with the recovered key constant.

**Before:**
```smali
    invoke-static {v5}, Lcom/android/libso/AndroidLoadLib;->loadAndroidLib(Landroid/content/res/AssetManager;)Ljava/lang/String;

    move-result-object v4
```

**After:**
```smali
    const-string v4, "www.d.cn/!(**!@&<>:{c*?}:-=/.,';[v]/@~$%^dadweadafp099823"
```

> The leading `getAssets()` line that produced `v5` can stay; it's harmless.

### A3 — delete native libs
```bash
rm -rf lib/
```
With no `System.loadLibrary` left and no `.so`, the app is pure Java and installs
on arm64-only devices. See [../docs/64BIT-FIX.md](../docs/64BIT-FIX.md) for how the
key was recovered.

---

## B. Bitmap-crash fix (both builds) — automated by `patch_bitmap_crash.py`

### B1 — neutralise every recycle (all files)
Replace each occurrence (keep indentation):
```smali
    invoke-virtual {vX}, Landroid/graphics/Bitmap;->recycle()V
```
with:
```smali
    nop
```

### B2 — draw guard on the rotating-sprite class
`v1.2.3`: `smali/spaceware/b/c.smali` · `v1.2.6`: `smali/spaceware/c/c.smali`
(identical shape; substitute the class descriptor `Lspaceware/b/c;` ↔ `Lspaceware/c/c;`).

**Before (tail of `a(Landroid/graphics/Canvas;)V`):**
```smali
    iget-object v0, p0, Lspaceware/c/c;->N:Landroid/graphics/Bitmap;

    iget-object v1, p0, Lspaceware/c/c;->ai:Landroid/graphics/Paint;

    invoke-virtual {p1, v0, v2, v1}, Landroid/graphics/Canvas;->drawBitmap(Landroid/graphics/Bitmap;Landroid/graphics/Matrix;Landroid/graphics/Paint;)V

    return-void
```

**After:**
```smali
    iget-object v0, p0, Lspaceware/c/c;->N:Landroid/graphics/Bitmap;

    if-eqz v0, :skip_draw

    invoke-virtual {v0}, Landroid/graphics/Bitmap;->isRecycled()Z

    move-result v1

    if-nez v1, :skip_draw

    iget-object v1, p0, Lspaceware/c/c;->ai:Landroid/graphics/Paint;

    invoke-virtual {p1, v0, v2, v1}, Landroid/graphics/Canvas;->drawBitmap(Landroid/graphics/Bitmap;Landroid/graphics/Matrix;Landroid/graphics/Paint;)V

    :skip_draw
    return-void
```
The method already declares enough locals (`.locals 5`); no header change needed.

---

## C. Unlock all levels (v1.2.6) — automated by `unlock_all_levels.py`

For each record class — `smali/spaceware/monkey/flow/c/b.smali` (drumkit),
`c/d.smali` (planet), `c/f.smali` (song) — make `a()Z` return true.

**Before:**
```smali
.method public a()Z
    .locals 1

    iget-boolean v0, p0, Lspaceware/monkey/flow/c/d;->b:Z

    return v0
.end method
```

**After:**
```smali
.method public a()Z
    .locals 1

    const/4 v0, 0x1

    return v0
.end method
```
(Substitute the class descriptor per file: `c/b;`, `c/d;`, `c/f;`.)

---

## C2. Unlimited coins (v1.2.6) — automated by `unlock_all_levels.py`

The coin wallet is `smali/spaceware/monkey/flow/bk.smali`: fields `a:I`
(support-link coins) + `b:I` (Tapjoy coins), `c()I` returns their sum (the
balance), and `a(I)Z` spends N coins and then syncs to Spaceware's dead server
(`neo/wallet?a=spend&…`) — the source of the "network error" limbo. Because the
*spend itself* is the dead-server call, a literal count-down-and-reset can't avoid
it; force the balance high and make spends no-op instead.

### C2a — `bk.c()I` → always 10000
**Before:**
```smali
.method public c()I
    .locals 2

    iget v0, p0, Lspaceware/monkey/flow/bk;->b:I

    iget v1, p0, Lspaceware/monkey/flow/bk;->a:I

    add-int/2addr v0, v1

    return v0
.end method
```
**After:**
```smali
.method public c()I
    .locals 1

    const/16 v0, 0x2710

    return v0
.end method
```

### C2b — `bk.a(I)Z` → always true (no deduction, no server sync)
Replace the entire method body with:
```smali
.method public a(I)Z
    .locals 1

    const/4 v0, 0x1

    return v0
.end method
```
Returning true at entry means the deduction and the `b()` → `neo/wallet` network
call are never reached. HUD shows 10000, every spend succeeds, the dead server is
never contacted.

---

## D. Teleporter restoration (v1.2.3) — automated by `restore_teleporter.py`

The old "constructor graft" in this section (a bare `super()` call) was **necessary but not
sufficient**. The real constructor also sets BPM, drumkit, song and goal; without them,
`g/a.<init>` hits a null drumkit and the level stays *LEVEL NOT AVAILABLE!*. The full
restoration is now scripted. It does the following:

| File | Change |
|---|---|
| `smali/spaceware/monkey/flow/song/Step1.smali` | **new**: the song class the game loads by reflection (`b="Step1"`, `c="Teleporter"`, 135 BPM), delegating its chart to `l/Step1Chart` |
| `smali/spaceware/monkey/flow/l/Step1Chart.smali` | **new**: the rebuilt 7-section chart (generated by `tools/teleporter/gen_step1.py`) |
| `smali/spaceware/monkey/flow/g/c/TeleporterGoal.smali` | **new**: "Teleport to the village" goal, done when `ej.K` is set |
| `smali/spaceware/monkey/flow/g/c/ej.smali` | add constructor `<init>(Lspaceware/monkey/flow/f/t;)V` (BPM 135, drumkit `d/a`, `song.Step1`, length 255 s, FX `song_trance2_fx_start6`, goals); add `static synthetic d(ej)Z` returning `K`; record `canvas.save()` in field `RFsave` and replace the unmatched `canvas.restore()` with `restoreToCount(RFsave)` |

The new files are in [`patches/teleporter/`](teleporter/). Rationale for every value:
[../docs/TELEPORTER.md](../docs/TELEPORTER.md).

---

## E. GPU rendering (both builds) — automated by `patch_gpu_canvas.py`

In the draw loop `run()` of `spaceware/b/r.smali` (1.2.3) or `spaceware/c/r.smali`
(1.2.6), replace

```smali
    invoke-interface {v0, v1}, Landroid/view/SurfaceHolder;->lockCanvas(Landroid/graphics/Rect;)Landroid/graphics/Canvas;
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_2

    move-result-object v1
```

with

```smali
    sget v3, Landroid/os/Build$VERSION;->SDK_INT:I
    const/16 v4, 0x1a
    if-lt v3, v4, :rf_soft_lock
    invoke-interface {v0}, Landroid/view/SurfaceHolder;->lockHardwareCanvas()Landroid/graphics/Canvas;
    move-result-object v1
    goto :rf_locked
    :rf_soft_lock
    invoke-interface {v0, v1}, Landroid/view/SurfaceHolder;->lockCanvas(Landroid/graphics/Rect;)Landroid/graphics/Canvas;
    move-result-object v1
    :rf_locked
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_2
```

See [../docs/GPU-RENDERING.md](../docs/GPU-RENDERING.md).

---

## F. Widescreen (both builds) — automated by `patch_widescreen.py`

Manifest: `<meta-data android:name="android.max_aspect" android:value="2.0"/>` in
`<application>`, and `android:maxAspectRatio="2.0"` plus `android:theme="@style/ReflowFullscreen"`
(or `ReflowFullscreenNoTitle`) on the game's own activities. `res/values-v28/styles.xml`:

```xml
<style name="ReflowFullscreen" parent="@android:style/Theme.Black.NoTitleBar.Fullscreen">
    <item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>
    <item name="android:windowTranslucentStatus">true</item>
    <item name="android:windowTranslucentNavigation">true</item>
</style>
```

## G. Centred 2:1 box (both builds) — automated by `patch_letterbox.py`

New class `spaceware/reflow/Letterbox` (margin m = max(0, (w − 2h)/2)).

- Game view (`b/o` or `c/o`): after each `getWidth()` that's stored for layout,
  `invoke-static {p0, vN}, Letterbox->safeW(View;I)I`.
- External layout reads of the view's width: `safeW(View,I)`. When the width overwrote
  the view register, `safeWi(I)` is used instead.
- Draw thread (`b/r` / `c/r`): `Letterbox->begin(Canvas,View)` before `view.onDraw(canvas)`
  and `Letterbox->end(Canvas)` after (save, translate, clip / restoreToCount).
- `Activity.onTouchEvent` in `monkey/a/g` and `monkey/flow/e`: renamed to
  `reflowTouch_*`, wrapped by a new `onTouchEvent` that calls `Letterbox->touch(event, true/false)`.
- `invoke-virtual {pN, vM}, Canvas->setMatrix(Matrix)` → `Canvas->concat(Matrix)`.

## H. Accumulus monitor (both) — automated by `patch_accumulus_monitor.py`

In `g/c/cy` (1.2.3) / `g/c/dl` (1.2.6):

```smali
# before
const v7, -0x456fd220    # -0.0011f
# after
const v7, -0x41ddcc64    # -0.1584f
div-float/2addr v7, v2   # v2 = panel width (0.18 × scene width)
```

## I. Puppet shoulders / hips (both) — automated by `patch_puppet_shoulders.py`

In `monkey/b/a.a(Lspaceware/monkey/b/k;FFF)V`, four times (shoulders sin/cos, hips sin/cos):

```smali
# before
move/from16 v0, p4                     # extra × scale
# after
invoke-static/range {p4 .. p4}, Lspaceware/monkey/flow/ReflowPuppet;->k(F)F
move-result v0                         # scale × 800 / sceneWidth
```

## J. 1.2.6 menu frame pacing — automated by `patch_frame_pacing.py`

In `c/r.run()`, both `int-to-long vA, vA` + `Thread.sleep(J)` after `iget vA, …->U:I`
become `invoke-static {vA}, Lspaceware/reflow/ReflowFramePacer;->sleep(I)V`.

## K. Bluetooth headphones (both) — automated by `patch_bt_headphones.py`

`monkey/a/d.onReceive` (HEADSET_PLUG receiver), before storing the flag:

```smali
:goto_0
if-nez v0, :rf_hp
invoke-static {p1}, Lspaceware/reflow/ReflowHeadphones;->bt(Landroid/content/Context;)Z
move-result v0
:rf_hp
iput-boolean v0, v2, Lspaceware/monkey/a/f;->f:Z
```

`monkey/a/g.onResume`, before `return-void`: if `ReflowHeadphones.bt(this)`, set
`f.a.f = true`.
