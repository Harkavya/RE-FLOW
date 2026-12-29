# GPU Rendering (both builds)

Automated by [`patches/patch_gpu_canvas.py`](../patches/patch_gpu_canvas.py).

## The problem

FLOW draws every frame on its own `SurfaceView` thread with `SurfaceHolder.lockCanvas()`.
That is Android's **software** canvas: every sprite, colour filter and scale is
rasterised by one CPU core. At 2013 resolutions this was fine. At a modern 1440p
screen, effect-heavy scenes saturate that core.

Measured on a OnePlus 13 in the restored Teleporter level (screen recording plus
`top` sampling):

| | Phases 0–1 | Phases 2–6 (colour-flash effects) |
|---|---|---|
| Before | 53–59 fps | **20–37 fps**, CPU about 100–114% (one core pegged) |
| After | smooth | **smooth**, CPU about 48% average |

## Why not "more threads"?

The game is already multi-threaded: drawing, game logic and audio run on separate
threads. The bottleneck is the *drawing* of a single frame, and Android's software
canvas cannot split one frame across CPU threads. The fix is to stop rasterising on
the CPU altogether.

## The fix

Android 8.0 (API 26) added `SurfaceHolder.lockHardwareCanvas()`. It offers the same
`Canvas` API and the same draw calls, but rendering goes through the GPU (hwui).
`unlockCanvasAndPost()` works for both kinds of canvas, so only the lock call changes:

```smali
    sget v3, Landroid/os/Build$VERSION;->SDK_INT:I
    const/16 v4, 0x1a                       # API 26
    if-lt v3, v4, :rf_soft_lock
    invoke-interface {v0}, Landroid/view/SurfaceHolder;->lockHardwareCanvas()Landroid/graphics/Canvas;
    move-result-object v1
    goto :rf_locked
    :rf_soft_lock
    invoke-interface {v0, v1}, Landroid/view/SurfaceHolder;->lockCanvas(Landroid/graphics/Rect;)Landroid/graphics/Canvas;
    move-result-object v1
    :rf_locked
```

Devices older than Android 8.0 keep the original software path.

The draw loop is `spaceware/b/r.smali` in v1.2.3 and `spaceware/c/r.smali` in
v1.2.6. The two are structurally identical, and the script patches whichever exists.

## Status

- **v1.2.3:** tested on device, including a full playthrough of Teleporter. No
  visual differences were spotted and there are no errors in logcat.
- **v1.2.6:** the same draw loop, patched identically. It builds and installs cleanly
  on the OnePlus 13. A full gameplay pass hasn't been logged yet. If you see a visual
  glitch, rebuild without this patch and open an issue.
