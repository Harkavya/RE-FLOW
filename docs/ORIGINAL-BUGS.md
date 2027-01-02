# Original Spaceware bugs that show up on modern phones

> **Status: ✅ 1–3 tested on a OnePlus 13. 🧪 4 applied, on-device test pending.**

All three bugs share one root: values tuned on 2012–13 hardware (800 px wide screens,
slow software rendering) that break as resolution or frame rate goes up. None of them
comes from the RE-FLOW patches.

## 1. Aliens' "dislocated, floating arms" (both builds)

Automated by [`patches/patch_puppet_shoulders.py`](../patches/patch_puppet_shoulders.py).

**Symptom.** On aliens with shoulder balls, such as the teal stick alien and Dr. FLOW,
the shoulders float beside the spine and the arms start in mid-air. Players have seen
this on every modern phone, with or without any other patch.

**Cause.** Puppets (`spaceware/monkey/b/a`, method `a(k, x, y, scale)`) build their
skeleton in model units and scale it once at the end, `screen = model × scale + offset`.
Shoulders and hips sit off the spine by a forward distance (`m.A` / `m.E`) and a
sideways one (`m.B` / `m.F`). The sideways part is computed as
`sin/cos(angle) × scale × B`, so it **includes the scale already** and then gets scaled
again. The offset therefore grows with scale². Each character's scale is
`sceneWidth × sizeFactor` (Dr. FLOW: 2880 × 0.15 = 432), so the error grows with the
screen width.

**Fix.** The B/F values were tuned with the extra factor in place. Dropping it
completely (multiplying by 1) hides arms inside bodies, such as Dr. FLOW's coat. So the
factor is frozen at its value on an **800 px** wide scene: the extra factor becomes
`scale × 800 / sceneWidth`, and on an 800 px scene nothing changes. 800 was chosen on
device. 1280 still left a visible gap, while 800 puts Dr. FLOW's arms just inside his
coat and the teal alien's shoulder balls against its spine. Four spots get the change
(shoulders sin/cos, hips sin/cos). The helper `spaceware/monkey/flow/ReflowPuppet`
reads the scene width from the activity's game view (`FlowActivity.j`). It lives in
that package because the field is protected. An earlier version read the engine's
global view handle instead, and its numbers were wrong for 1.2.6.

*Known difference:* in 1.2.6, Dr. FLOW's idle pose keeps his arms mostly behind his
coat. The shoulder maths was checked at runtime and is identical in both builds
(scale 432, scene 2880), so this is 1.2.6's own animation.

## 2. *Le Big F\*\*kup Of Accumulus*: monitor text runs off-screen (both builds)

Automated by [`patches/patch_accumulus_monitor.py`](../patches/patch_accumulus_monitor.py).

**Symptom.** The messages on the tilted monitor at the right ("If everything worked,
you should be able to read this…") run off the right edge of the screen.

**Cause.** The level (`g/c/cy` in 1.2.3, `g/c/dl` in 1.2.6) draws the text through a
perspective `Matrix`: scale 0.77, skew −0.07 and a perspective term of **−0.0011 per
pixel**. The text panel is 18% of the scene width, about 144 px on an 800 px phone,
where that term makes the far edge about 1.2× larger. On a 1440p phone the panel is
about 520 px, the far edge grows about 2.3× and the end of every line is pushed
off-screen.

**Fix.** Scale the perspective term with the panel's real width:
`−0.0011 × 144 / panelWidth`, which is `−0.1584 / panelWidth`. The tilt then looks
the same as on an 800 px screen at any resolution. It's the only place in the game
that uses this constant.

## 3. 1.2.6 menus at double speed

Automated by [`patches/patch_frame_pacing.py`](../patches/patch_frame_pacing.py)
(on 1.2.3 it finds nothing to change).

**Symptom.** In 1.2.6 only, planets sway, shooting stars and ships fly, and the menu
bobs, all at 2× speed.

**Cause.** 1.2.6's draw thread (`spaceware/c/r`) sleeps for the `sleepTime` setting
(default 5 ms) after each frame. The menus apply it and levels set it to 0. Many menu
animations step once per frame, so they depended on that throttle plus slow software
rendering landing near 60 fps. With the GPU canvas patch a frame takes a few ms, and
the menus measured **122 fps** on a 120 Hz display. DLX's menus are time-based, so
they're unaffected.

**Fix.** Both `Thread.sleep(sleepTime)` calls become
`ReflowFramePacer.sleep(sleepTime)`, which sleeps for the longer of `sleepTime` and the
rest of a 1/60 s frame. The original code only sleeps when `sleepTime > 0`, so levels
keep the full refresh rate.

## 4. Bluetooth headphones don't count as headphones (both builds)

Automated by [`patches/patch_bt_headphones.py`](../patches/patch_bt_headphones.py).

**Symptom.** With AirPods or other Bluetooth headphones, the game still thinks
you have none. *Trip Drive*, the bonus level "because you are using headphones",
stays locked, and the tutorial's headphone lines never trigger.

**Cause.** One global flag, `monkey/a/f.f`, means "headphones on". Only a receiver
for `android.intent.action.HEADSET_PLUG` sets it (`monkey/a/d`, registered in
`monkey/a/g.onResume`), and that broadcast is for wired headsets only. Every
headphone check reads that flag.

**Fix.** A helper `spaceware/reflow/ReflowHeadphones.bt(Context)` reports whether a
Bluetooth audio output is connected (`AudioManager.getDevices` on API 23+: A2DP,
SCO or LE Audio headset; `isBluetoothA2dpOn()` before that). The receiver consults
it when no wired headset is reported, and `onResume` sets the flag when Bluetooth
audio is connected, because the sticky broadcast may never have been sent since
boot. Connect the headphones before opening the game, or switch away and back.

## 5. Tiny skulls on the results screen (1.2.3)

Automated by [`patches/patch_result_skulls.py`](../patches/patch_result_skulls.py).

**Symptom.** An earned skull pops in at full size, then shrinks to a small one in the
middle of its frame.

**Cause.** `flow/h/d.draw` scales the 100 px bitmaps to the row height. After the pop-in
the skull pulses with the beat, and that branch sets its scale to `1 + 0.1 * sin(...)`
without the row's own scale. At 2013 resolutions that was close to right; at 1440p it
isn't.

**Fix.** Multiply the pulse by the row's scale. Spaceware did the same in 1.2.6.
