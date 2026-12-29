#!/usr/bin/env python3
"""RE-FLOW patch: fix the tilted monitor text in "Le Big F**kup Of Accumulus"
(level alpha8) running off the screen.

Works on a decoded (apktool) FLOW build, 1.2.3 DLX or 1.2.6.

The cause
  The level draws its monitor messages ("If everything worked, you should be
  able to read this...") through a perspective Matrix, so the text looks
  like it sits on the tilted screen at the right. The perspective term is a
  fixed -0.0011 per pixel. That suits a 2013 phone ~800 px wide: the text
  panel (18% of the scene width) is ~144 px, and its far edge ends up ~1.2x
  larger. On a 1440p phone the panel is ~520 px, the same constant blows the
  far edge up ~2.3x, and the end of every line is pushed off-screen.

The fix
  Scale the perspective term with the panel's real width:
      p = -0.0011 * 144 / panelWidth   (= -0.1584 / panelWidth)
  so the tilt looks the same as on an 800 px screen, at any resolution.
  Everything else (scale 0.77, skew -0.07, position) is untouched.

Idempotent. The file is written to a temp copy first and swapped in.

Usage: python3 patch_accumulus_monitor.py <decoded-apk-dir>
"""
import os
import re
import sys

OLD = "-0x456fd220"          # -0.0011f
NEW = "-0x41ddcc64"          # -0.1584f
TAG = "# RE-FLOW: perspective scaled to panel width"


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        s = f.read()
    crlf = "\r\n" in s
    return s.replace("\r\n", "\n"), crlf


def write(p, s, crlf):
    if crlf:
        s = s.replace("\n", "\r\n")
    tmp = p + ".reflow-tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(s)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def main(root):
    d = os.path.join(root, "smali", "spaceware", "monkey", "flow", "g", "c")
    hits = 0
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".smali"):
            continue
        p = os.path.join(d, fn)
        s, crlf = read(p)
        if TAG in s:
            print("%s: already patched" % fn)
            hits += 1
            continue
        m = re.search(r"\n    const (v\d+), " + OLD + r"    # -0\.0011f\n", s)
        if not m:
            continue
        # the panel width: register loaded with 0.18f and multiplied by the scene width
        w = None
        for wm in re.finditer(r"\n    const (v\d+), 0x3e3851ec    # 0\.18f\n\n    iget-object", s[:m.start()]):
            w = wm.group(1)
        if not w:
            sys.exit("%s: panel width register not found" % fn)
        reg = m.group(1)
        new = "\n    %s\n    const %s, %s    # -0.1584f\n\n    div-float/2addr %s, %s\n" % (TAG, reg, NEW, reg, w)
        s = s[:m.start()] + new + s[m.end():]
        write(p, s, crlf)
        print("%s: perspective now %s / panel width (%s)" % (fn, NEW, w))
        hits += 1
    if not hits:
        sys.exit("monitor perspective not found")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
