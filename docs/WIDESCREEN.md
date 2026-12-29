# Widescreen (both builds)

> **Status: 🧪 new.** The patch is in both builds' installer pipeline, but no
> on-device playthrough has been logged yet. Please report any level that looks wrong
> at the edges.

Automated by [`patches/patch_widescreen.py`](../patches/patch_widescreen.py).

## The problem

On a modern 20:9 phone (2.2:1), FLOW runs letterboxed, with black bars on both sides.
That isn't the game's choice. Apps that target Android 4.x (FLOW's targetSdk is 16/17)
get a **maximum aspect ratio of about 1.86:1** from Android unless their manifest says
otherwise. Logcat on the OnePlus 13 shows `maxAspectRatio: 1.86`.

## Why the game can handle it

- **Resolution-independent engine.** The view's `onDraw` (`spaceware/b/o` in 1.2.3)
  re-reads `getWidth()`/`getHeight()` every frame. It scales the scene by the
  **shorter** side and centres it, so a wider window shows more of the scene to the
  left and right instead of stretching anything.
- **Wide backgrounds.** Scenery is authored at **2.67:1** (for example `bg_bank`
  960×360, `bg_village` 1920×720), which is wider than any current phone.

## The patch

This is a manifest-only change: no code, nothing else in the game is touched.

```xml
<application ...>
    <meta-data android:name="android.max_aspect" android:value="2.5"/>
    <activity android:name="spaceware.monkey.flow....FlowActivity" ... android:maxAspectRatio="2.5"/>
```

The `android.max_aspect` meta-data is what Android reads for pre-API-26 apps.
`maxAspectRatio` is the API 26+ form. 2.5:1 covers 20:9, 21:9 and similar phones. The
ad SDK activities are left alone.

## Things to watch for when testing

| Possible issue | Why | Fix if it happens |
|---|---|---|
| Props or effects bunched in the middle, or gaps at the edges in a specific level | some levels may place things using hard-coded or 16:9 assumptions | per-level smali fix |
| A thin bar on the camera side | Android's default cutout handling for fullscreen apps | optional: a theme change to draw under the cutout |
| UI too close to curved edges | corner-anchored HUD now sits at the real screen edge | inset tweak if needed |

**Fallback without patching:** some phones (OnePlus/ColorOS included) have a per-app
"full screen" or aspect-ratio setting under Display settings that has the same effect.
