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
  * <application>: adds  <meta-data android:name="android.max_aspect" android:value="2.5"/>
    (the switch Android reads for pre-API-26 apps)
  * every game <activity> (not the ad SDK ones): adds android:maxAspectRatio="2.5"

2.5:1 covers 20:9, 21:9 and similar phones. The punch-hole camera side may still
get a thin bar (Android's default cutout handling for fullscreen apps).

Usage:
    python patch_widescreen.py <decoded_apk_dir>

Idempotent: safe to run twice. Preserves line endings.
"""

import pathlib
import re
import sys

RATIO = "2.5"
META = f'<meta-data android:name="android.max_aspect" android:value="{RATIO}"/>'
ACTIVITY_TAG = re.compile(r'<activity\b[^>]*?(/?>)')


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

    if changed:
        man.write_bytes(t.replace("\n", nl).encode("utf-8"))
        print("patch_widescreen: OK (" + ", ".join(changed) + ")")
    else:
        print("patch_widescreen: already applied")


if __name__ == "__main__":
    main()
