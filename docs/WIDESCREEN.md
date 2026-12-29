# Wide screens (both builds)

> **Status: ✅ tested on a OnePlus 13 (3168×1440, ColorOS / Android 16).** The game
> fills the window up to 2:1, draws under the camera cut-out, and sits in a centred 2:1
> box with clean black bars on wider screens.

Two patches, run in this order:

1. [`patches/patch_widescreen.py`](../patches/patch_widescreen.py): gets the game a
   wider window (manifest and theme).
2. [`patches/patch_letterbox.py`](../patches/patch_letterbox.py): draws the game in a
   centred 2:1 box when the window is wider than that.

## 1. Getting a wider window

Apps that target Android 4.x (FLOW's targetSdk is 16/17) get a **maximum aspect ratio
of about 1.86:1** unless their manifest says otherwise. On a 20:9 phone that means
16:9-ish letterboxing.

`patch_widescreen.py` changes the manifest:

```xml
<application ...>
    <meta-data android:name="android.max_aspect" android:value="2.0"/>
    <activity android:name="spaceware.monkey.flow....FlowActivity" ...
              android:maxAspectRatio="2.0" android:theme="@style/ReflowFullscreen"/>
```

The ad SDK activities are left alone. The game activities also get a small theme of
their own: the same stock fullscreen theme, plus these items in `res/values-v28`:

- `windowLayoutInDisplayCutoutMode=shortEdges`, so the window covers the camera
  cut-out instead of Android blacking that side out.
- `windowTranslucentStatus` and `windowTranslucentNavigation` = true. For an old app
  these mean "lay content out edge to edge". Without them the window covers the
  cut-out, but the game's SurfaceView is still padded 160 px away from it.

### OnePlus / ColorOS: one manual switch

ColorOS overrides the manifest with a per-app list. Turn FLOW on under **Settings >
Display & brightness > More display settings > Full-screen apps**. Writing the
underlying `key_display_*_local_apps` settings over adb does not take effect.

With the switch on, ColorOS gives the app the **whole** screen and ignores
`maxAspectRatio`. With it off, the app gets 16:9. There is no in-between, which is why
part 2 exists.

## 2. The centred 2:1 box

### Why not just fill 20:9?

The engine scales scenes by the screen's short side, and the backgrounds are 2.67:1,
so scenes alone would be fine. But much of FLOW's UI is sized **from the width**: the
pads, menus, the planet map, story text and character sizes. Across about 150 width
reads, the game mixes width, height and the long side in several different ways. At
full 20:9 width everything is zoomed in by width / (16/9 × height), about 24% on a
3168×1440 phone. The bottom story text runs off-screen and the planets clip.

Capping individual size reads was tried and abandoned: it broke the proportions
(stretched arms, misplaced text). At 2:1 the zoom drops to about 12%, which looks
right.

### What `patch_letterbox.py` does

The margin is m = max(0, (width − 2 × height) / 2), so a 3168×1440 screen gets a
2880×1440 box with 144 px bars.

| Where | Change |
|---|---|
| Game view `onDraw` / `setSceneSize` | stored widths become width − 2m |
| Layout code that reads the view's width (pads, menus, …) | gets the box width too. Two calls keep the full width: a slide-in animation and a debug string |
| Draw thread | `save()`, `translate(m, 0)`, `clipRect(box)` around `view.onDraw(canvas)`, then `restoreToCount` |
| `Activity.onTouchEvent` (both activity classes) | touches shifted by (view x in window + m) before the game sees them, and shifted back after |
| `Canvas.setMatrix(M)` on a canvas the game was handed | becomes `Canvas.concat(M)`. With an identity canvas the result is the same, and with the box's shift it keeps mirrored aliens and the tilted Accumulus text inside the box |

On a screen 2:1 or narrower, m = 0 and nothing changes. The camera hole and rounded
corners fall inside the bars, so the HUD needs no corner handling.

## Things tried and dropped

- **Manifest only, at 2.5:1.** No effect on ColorOS until the Full-screen apps switch
  was on. With it on: full width, but 24% zoom.
- **Safe-area margins** (shrink the layout away from the cut-out and corners). Scenes
  drawn as a box exactly as wide as the game area left black strips at the edges.
- **HUD-only corner inset.** Moved the score text but not the energy bar or beat boxes,
  which take their position from other elements.
- **Capping the long side / layout heights at 16:9.** Broke character proportions.
