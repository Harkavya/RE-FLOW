#!/usr/bin/env python3
"""
patch_widescreen.py  -  FLOW: A Space Drum Saga revival  (both builds)

Lets the game fill modern tall/wide phone screens instead of being letterboxed.

FLOW targets Android 4.x (targetSdk 16/17). Android caps such apps to a maximum
aspect ratio of about 1.86:1 unless the manifest says otherwise, so on a 20:9
(2.2:1) phone the game runs with black bars on both sides.

The engine itself is resolution-independent: spaceware/{b,c}/o.onDraw reads the
real view size every frame, scales the scene by the shorter side and centres it,
and the backgrounds are authored at 2.67:1 (e.g. 960x360, 1920x720). So a wider
window simply shows more of each scene - nothing is stretched.

This patch edits AndroidManifest.xml only:
  * <application>: adds  <meta-data android:name="android.max_aspect" android:value="2.0"/>
    (the switch Android reads for pre-API-26 apps)
  * every game <activity> (not the ad SDK ones): adds android:maxAspectRatio="2.0"

2.0:1 (18:9) is a deliberate compromise. FLOW sizes much of its UI from the
screen width, so the wider the window, the more zoomed in menus, pads and
characters get (about 24% on a 20:9 phone at full width). At 2.0 the zoom is
about 12%, and taller phones get thin black bars at the sides instead.

It also lets the game draw under the camera cut-out (notch/punch-hole). The game
activities get a tiny theme of their own - the same stock fullscreen theme, plus
windowLayoutInDisplayCutoutMode=shortEdges on Android 9+ (res/values-v28) - instead
of Android's default, which blacks out the cut-out side in landscape. The v28 theme
also sets windowTranslucentStatus/Navigation: for an old app those imply "lay the
content out edge to edge", otherwise the window covers the cut-out but the game's
view is still padded away from it.

Note for OnePlus / OPPO / realme (ColorOS) phones: the system keeps its own per-app
"Full-screen apps" list. Switch FLOW on there once (Settings > Display & brightness >
More display settings > Full-screen apps), or the phone still letterboxes it to 16:9.

Usage:
    python patch_widescreen.py <decoded_apk_dir>

Idempotent: safe to run twice. Preserves line endings.
"""

import pathlib
import re
import sys

RATIO = "2.0"
META = f'<meta-data android:name="android.max_aspect" android:value="{RATIO}"/>'
ACTIVITY_TAG = re.compile(r'<activity\b[^>]*?(/?>)')


STYLE_NAMES = {
    "@android:style/Theme.Black.NoTitleBar.Fullscreen": "ReflowFullscreen",
    "@android:style/Theme.NoTitleBar.Fullscreen": "ReflowFullscreenNoTitle",
}


def add_styles(res: pathlib.Path) -> bool:
    """Create the cut-out-aware themes (base + v28). Returns True if anything changed."""
    changed = False
    for folder, extra in (("values", ""),
                          ("values-v28", '\n        <item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>'
                                         '\n        <item name="android:windowTranslucentStatus">true</item>'
                                         '\n        <item name="android:windowTranslucentNavigation">true</item>\n    ')):
        f = res / folder / "styles.xml"
        f.parent.mkdir(parents=True, exist_ok=True)
        text = f.read_text(encoding="utf-8") if f.exists() else '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n</resources>\n'
        add = ""
        for parent, name in STYLE_NAMES.items():
            if f'name="{name}"' in text:
                continue
            add += f'    <style name="{name}" parent="{parent}">{extra}</style>\n'
        # upgrade v28 styles written by an earlier version of this patch
        if "windowLayoutInDisplayCutoutMode" in text and "windowTranslucentStatus" not in text:
            text = text.replace(
                '<item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>',
                '<item name="android:windowLayoutInDisplayCutoutMode">shortEdges</item>\n'
                '        <item name="android:windowTranslucentStatus">true</item>\n'
                '        <item name="android:windowTranslucentNavigation">true</item>')
            changed = True
            f.write_text(text, encoding="utf-8")
        if add:
            text = text.replace("</resources>", add + "</resources>", 1)
            f.write_text(text, encoding="utf-8")
            changed = True
    return changed


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    man = pathlib.Path(sys.argv[1]) / "AndroidManifest.xml"
    if not man.exists():
        sys.exit(f"patch_widescreen: ERROR: {man} not found")
    raw = man.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    t = raw.replace("\r\n", "\n")
    if "spaceware.monkey.flow" not in t:
        sys.exit("patch_widescreen: ERROR: not a FLOW manifest")

    changed = []
    if "android.max_aspect" not in t:
        m = re.search(r"<application\b[^>]*>", t)
        if not m:
            sys.exit("patch_widescreen: ERROR: <application> tag not found")
        indent = re.search(r"\n([ \t]*)<activity", t)
        ind = indent.group(1) if indent else "        "
        t = t[:m.end()] + "\n" + ind + META + t[m.end():]
        changed.append("android.max_aspect meta-data")

    def add_ratio(m):
        tag = m.group(0)
        if not re.search(r'android:name="(spaceware\.|com\.android\.libso\.)', tag) or "maxAspectRatio" in tag:
            return tag
        end = m.group(1)
        return tag[: -len(end)] + f' android:maxAspectRatio="{RATIO}"' + end

    # only the game's own activities (incl. the 1.2.3 loader), not the ad/Tapjoy ones
    new = ACTIVITY_TAG.sub(add_ratio, t)
    if new != t:
        t = new
        changed.append("maxAspectRatio on game activities")

    # cut-out-aware themes on the game's own activities
    def swap_theme(m):
        tag = m.group(0)
        if not re.search(r'android:name="(spaceware\.|com\.android\.libso\.)', tag):
            return tag
        for parent, name in STYLE_NAMES.items():
            tag = tag.replace(f'android:theme="{parent}"', f'android:theme="@style/{name}"')
        return tag

    new = ACTIVITY_TAG.sub(swap_theme, t)
    if new != t:
        t = new
        changed.append("cut-out-aware theme on game activities")
    if add_styles(man.parent / "res"):
        changed.append("ReflowFullscreen styles (values + values-v28)")

    if changed:
        man.write_bytes(t.replace("\n", nl).encode("utf-8"))
        print("patch_widescreen: OK (" + ", ".join(changed) + ")")
    else:
        print("patch_widescreen: already applied")


if __name__ == "__main__":
    main()
