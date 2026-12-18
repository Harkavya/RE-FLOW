# Smali Patches — copy-pasteable reference

Every manual smali edit used in the revival, with exact before/after. The two
Python scripts in this folder automate the repetitive ones (recycle→nop, draw
guard, unlock getters); the edits here are either done by those scripts or done
by hand. Paths are relative to the decoded APK directory.

> **Rebuild reminder:** after any edit, `rm -rf <decoded>/build` before
> `apktool b`, or apktool will reuse its cached dex and silently ship the old code.

---

## A. 64-bit loader crack (v1.2.3 only)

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

## D. Teleporter constructor graft (v1.2.3) — necessary but NOT sufficient

`smali/spaceware/monkey/flow/g/c/ej.smali` shipped with **no constructor**. Add one
(place it under the `# direct methods` header, before the first method):

```smali
.method public constructor <init>(Lspaceware/monkey/flow/f/t;)V
    .locals 0

    invoke-direct {p0, p1}, Lspaceware/monkey/flow/g/d;-><init>(Lspaceware/monkey/flow/f/t;)V

    return-void
.end method
```

This makes `ej` instantiable again, but the level still fails because its song/chart
class `spaceware.monkey.flow.song.Step1` is absent from all free builds. Keep this
edit only if you later supply the missing `song.*` classes from a DLX build.
See [../docs/TELEPORTER.md](../docs/TELEPORTER.md).
