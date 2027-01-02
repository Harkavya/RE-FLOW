#!/usr/bin/env python3
"""RE-FLOW patch: tiny skulls on the results screen (1.2.3 DLX only).

Works on a decoded (apktool) FLOW 1.2.3 build. 1.2.6 is left alone: Spaceware
fixed this there.

Why
  The three skulls are 100 px bitmaps scaled to the row height (flow/h/d.draw).
  Once a goal's skull has popped in, it pulses with the beat, and that branch
  sets its scale to 1 + 0.1 * sin(...) without the row's own scale. So it falls
  back to about 100 px, which is tiny on a 1440p screen.

What it does
  Multiplies the pulse by the row's scale, as 1.2.6 does.

Idempotent.

Usage: python3 patch_result_skulls.py <decoded-apk-dir>
"""
import os
import sys

OLD = ("    add-double/2addr v8, v10\n\n"
       "    double-to-float v2, v8\n\n")
FIX = "    # RE-FLOW: keep the row's scale\n    mul-float/2addr v2, v4\n\n"


def main(root):
    p = os.path.join(root, "smali", "spaceware", "monkey", "flow", "h", "d.smali")
    if not os.path.exists(p):
        sys.exit("results screen flow/h/d.smali not found - nothing written")
    with open(p, encoding="utf-8", newline="") as f:
        s = f.read()
    crlf = "\r\n" in s
    s = s.replace("\r\n", "\n")
    if FIX in s:
        print("already patched, nothing to do")
        return
    if "Ljava/lang/Math;->sin(D)D" not in s or s.count(OLD) != 1:
        print("no unscaled pulse here (1.2.6 is fine as it is), nothing to do")
        return
    s = s.replace(OLD, OLD + FIX)
    if crlf:
        s = s.replace("\n", "\r\n")
    tmp = p + ".reflow-tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(s)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)
    print("results screen h/d: skulls keep their size while pulsing")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
