#!/usr/bin/env python3
"""RE-FLOW patch: stop 1.2.6's menus running at double speed on fast phones.

Works on a decoded (apktool) FLOW 1.2.6 build. On 1.2.3 DLX it finds nothing
to change and does nothing (DLX's menus are time-based).

The cause
  1.2.6's draw thread sleeps for "sleepTime" ms after every frame (setting
  default 5 ms). The menus switch that on, and levels set it to 0. Many menu
  animations step once per frame: planets swaying, shooting stars, ships,
  menu bobbing. On 2013 hardware, frame time plus the sleep came to roughly
  60 fps. With the GPU canvas patch a modern phone draws a frame in a few ms,
  so the menus run at the display's 120 Hz and every frame-stepped animation
  is 2x too fast.

The fix
  Each "sleep(sleepTime)" in the draw loop becomes
  ReflowFramePacer.sleep(sleepTime). It sleeps for the longer of sleepTime
  and whatever is left of a 1/60 s frame, so menus hold a steady 60 fps.
  The original code only sleeps when sleepTime > 0, so levels (sleepTime 0)
  are untouched and keep the full refresh rate.

Idempotent. Each file is written to a temp copy first and swapped in.

Usage: python3 patch_frame_pacing.py <decoded-apk-dir>
"""
import os
import re
import sys

HELPER = "Lspaceware/reflow/ReflowFramePacer;"

PACER_SMALI = r""".class public final Lspaceware/reflow/ReflowFramePacer;
.super Ljava/lang/Object;
.source "ReflowFramePacer.java"

# RE-FLOW (patch_frame_pacing.py): sleep for max(sleepTime, rest of a 1/60 s
# frame). Called only where the game itself sleeps after a frame.

.field private static last:J


.method public static sleep(I)V
    .locals 6

    invoke-static {}, Ljava/lang/System;->nanoTime()J

    move-result-wide v0

    sget-wide v2, Lspaceware/reflow/ReflowFramePacer;->last:J

    sub-long v2, v0, v2

    const-wide/32 v4, 0xfe502b    # 16666667 ns

    sub-long/2addr v4, v2

    const-wide/32 v2, 0xf4240    # 1000000 ns per ms

    div-long/2addr v4, v2

    int-to-long v2, p0

    cmp-long v0, v4, v2

    if-gez v0, :cond_0

    move-wide v4, v2

    :cond_0
    const-wide/16 v0, 0x0

    cmp-long v0, v4, v0

    if-lez v0, :cond_1

    invoke-static {v4, v5}, Ljava/lang/Thread;->sleep(J)V

    :cond_1
    invoke-static {}, Ljava/lang/System;->nanoTime()J

    move-result-wide v0

    sput-wide v0, Lspaceware/reflow/ReflowFramePacer;->last:J

    return-void
.end method
"""


def read(p):
    with open(p, encoding="utf-8", newline="") as f:
        s = f.read()
    return s.replace("\r\n", "\n"), "\r\n" in s


def write(p, s, crlf=False):
    if crlf:
        s = s.replace("\n", "\r\n")
    tmp = p + ".reflow-tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(s)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def main(root):
    sw = os.path.join(root, "smali", "spaceware")
    for pkg in ("b", "c"):
        rp = os.path.join(sw, pkg, "r.smali")
        op = os.path.join(sw, pkg, "o.smali")
        if os.path.exists(rp) and os.path.exists(op) and "getSceneSize()F" in read(op)[0]:
            break
    else:
        sys.exit("draw thread not found")
    view = "Lspaceware/%s/o;" % pkg
    s, crlf = read(rp)
    if HELPER in s:
        print("already patched, nothing to do")
        return
    # iget vA, vB, <view>->U:I ; int-to-long vA, vA ; invoke-static {vA, vA+1}, Thread.sleep(J)V
    rx = re.compile(r"(    iget (v\d+), v\d+, " + re.escape(view) + r"->U:I\n\n)"
                    r"    int-to-long \2, \2\n\n"
                    r"    invoke-static \{\2, v\d+\}, Ljava/lang/Thread;->sleep\(J\)V\n")
    s2, n = rx.subn(lambda m: m.group(1) + "    invoke-static {%s}, %s->sleep(I)V\n" % (m.group(2), HELPER), s)
    if n == 0:
        print("no sleepTime throttle in this build (1.2.3 DLX has none) - nothing to do")
        return
    hp = os.path.join(sw, "reflow", "ReflowFramePacer.smali")
    os.makedirs(os.path.dirname(hp), exist_ok=True)
    write(hp, PACER_SMALI)
    write(rp, s2, crlf)
    print("draw thread %s: %d sleepTime sleeps now hold 60 fps in menus" % (view, n))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
