#!/usr/bin/env python3
"""RE-FLOW patch: fix the aliens' "dislocated, floating arms".

Works on a decoded (apktool) FLOW build, 1.2.3 DLX or 1.2.6.

The cause (an original Spaceware bug)
  Puppets (monkey/b/a, method a(k, x, y, scale)) build their skeleton in
  model units and scale it once at the end with
      screen = model * scale + offset.
  Shoulders and hips are placed off the spine by a forward distance (A, E)
  and a sideways one (B, F). The sideways part is computed as
      sin/cos(angle) * scale * B
  and then goes through the same transform, which multiplies by scale again.
  So the sideways offset grows with scale squared. On the small phones FLOW
  was made for, scale was ~1 and nobody noticed. On a 1440p phone, scale is
  several times larger, so the shoulders (and hips) end up several times too
  far from the body: the arms start in mid-air beside the alien.

The fix
  The B/F values were tuned with that extra factor in place, on the phones
  of the day. So keep the factor, but freeze it at its value on an 800 px
  wide scene (800x480 was the most common phone screen in 2012-13): the
  extra factor becomes
      scale * 800 / sceneWidth
  instead of scale. On an 800 px scene nothing changes. 800 was checked on
  device: Dr. FLOW's arms start just inside his lab coat, and the teal
  alien's shoulder balls touch its spine (1280 still left a visible gap).
  On wider screens the shoulders keep the same proportions instead of
  drifting out. (Dropping
  the factor entirely, i.e. multiplying by 1, hides arms inside bodies such
  as Dr. FLOW's lab coat.) Four spots in one method: shoulders sin/cos and
  hips sin/cos, each calling the helper spaceware/monkey/flow/ReflowPuppet.smali.

Idempotent. The file is written to a temp copy first and swapped in.

Usage: python3 patch_puppet_shoulders.py <decoded-apk-dir>
"""
import os
import re
import sys

TAG = "    # RE-FLOW: extra scale frozen at an 800 px wide scene\n"
REF = 800.0

PUPPET_SMALI = """.class public final Lspaceware/monkey/flow/ReflowPuppet;
.super Ljava/lang/Object;
.source "ReflowPuppet.java"

# RE-FLOW puppet helper (patch_puppet_shoulders.py): the extra scale factor
# Spaceware's shoulder/hip offsets were tuned with, frozen at its value on an
# 800 px wide scene. The scene width comes from the activity's game view
# (FlowActivity.j), the same view whose width sets each character's scale.
# The helper sits in spaceware/monkey/flow because that field is protected.


.method public static k(F)F
    .locals 3

    sget-object v0, Lspaceware/monkey/flow/e;->i:Lspaceware/monkey/flow/e;

    if-eqz v0, :cond_0

    iget-object v0, v0, Lspaceware/monkey/flow/e;->j:L{view};

    if-eqz v0, :cond_0

    iget v1, v0, L{view};->L:I

    if-lez v1, :cond_0

    int-to-float v1, v1

    const v2, 0x44480000    # 800.0f

    mul-float/2addr v2, p0

    div-float p0, v2, v1

    :cond_0
    return p0
.end method
"""


def main(root):
    sw = os.path.join(root, "smali", "spaceware")
    ep = os.path.join(sw, "monkey", "flow", "e.smali")
    m = re.search(r"^\.field protected j:L(spaceware/monkey/flow/\w+);", open(ep, encoding="utf-8").read(), re.M)
    if not m:
        sys.exit("FlowActivity game view field not found")
    view = m.group(1)
    hp = os.path.join(sw, "monkey", "flow", "ReflowPuppet.smali")
    helper = PUPPET_SMALI.replace("{view}", view)
    if not os.path.exists(hp) or open(hp, encoding="utf-8").read() != helper:
        tmp = hp + ".reflow-tmp"
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(helper)
        os.replace(tmp, hp)
        print("helper ReflowPuppet.smali written (view %s)" % view)
    p = os.path.join(sw, "monkey", "b", "a.smali")
    with open(p, encoding="utf-8", newline="") as f:
        raw = f.read()
    crlf = "\r\n" in raw
    s = raw.replace("\r\n", "\n")
    if TAG in s:
        print("already patched, nothing to do")
        return
    head = ".method public a(Lspaceware/monkey/b/k;FFF)V"
    i = s.find(head)
    if i < 0:
        sys.exit("pose method not found")
    j = s.find(".end method", i)
    body = s[i:j]
    # every "scale -> double" right after a sin/cos, whose product is then multiplied by m.B or m.F
    rx = re.compile(r"(Ljava/lang/Math;->(?:sin|cos)\(D\)D\n\n    move-result-wide v\d+\n\n)"
                    r"    move/from16 v0, p4\n(?=(?:.*\n){1,14}?    iget v\d+, v\d+, Lspaceware/monkey/b/m;->[BF]:F\n)")
    call = TAG + ("    invoke-static/range {p4 .. p4}, Lspaceware/monkey/flow/ReflowPuppet;->k(F)F\n\n"
                  "    move-result v0\n")
    body2, n = rx.subn(lambda m: m.group(1) + call, body)
    if n != 4:
        sys.exit("expected 4 offset sites (shoulders + hips), found %d - not patching" % n)
    s = s[:i] + body2 + s[j:]
    if crlf:
        s = s.replace("\n", "\r\n")
    tmp = p + ".reflow-tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(s)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)
    print("puppet a.smali: %d sideways offsets (shoulders, hips) use the frozen extra scale" % n)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
