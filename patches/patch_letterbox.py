#!/usr/bin/env python3
"""RE-FLOW patch: draw FLOW in a centred 2:1 box on screens wider than 2:1.

Works on a decoded (apktool) FLOW build, 1.2.3 DLX or 1.2.6. Run it after
patch_widescreen.py.

Why
  FLOW sizes much of its UI from the screen width, so on a 20:9 phone at full
  width everything is zoomed in by ~24%. At 2:1 that drops to ~12%, a good
  compromise between filling the screen and keeping the original proportions.
  patch_widescreen.py asks Android for at most 2:1 (maxAspectRatio=2.0), but
  some phones ignore that: OnePlus/ColorOS gives an app either the full
  screen or 16:9. So the game draws the 2:1 box itself.

What it does
  1. Adds spaceware/reflow/Letterbox.smali, which works out the side margin
     m = max(0, (width - 2 * height) / 2).
  2. Game view: widths stored for layout become width - 2m.
  3. Other layout code that asks the game view for its width gets the box
     width too. Two kinds of call are left alone: the view slide-in animation
     and a debug string.
  4. Draw thread: around view.onDraw(canvas) the canvas is saved, shifted
     right by m and clipped to the box, so the bars stay clean black.
  5. Touch: Activity.onTouchEvent is wrapped, and touches are shifted by the
     view's x position in the window plus m.
  6. Canvas.setMatrix(m) on a canvas the game was handed becomes
     Canvas.concat(m). With an identity canvas the result is the same, and
     with the box's shift it keeps mirrored aliens and perspective text
     inside the box.
  On a screen 2:1 or narrower, m = 0 and nothing changes.

Idempotent. Each file is written to a temp copy first and swapped in.

Usage: python3 patch_letterbox.py <decoded-apk-dir>
"""
import os
import re
import sys

MARK = "# RE-FLOW letterbox"
HELPER = "Lspaceware/reflow/Letterbox;"

LETTERBOX_SMALI = r""".class public final Lspaceware/reflow/Letterbox;
.super Ljava/lang/Object;
.source "Letterbox.java"

# RE-FLOW letterbox helper (patch_letterbox.py). m: side margin in view
# pixels that keeps the game in a centred 2:1 box. dx: touch shift (view x
# in window + m).

.field public static m:I
.field public static dx:I
.field private static lastW:I
.field private static lastH:I
.field private static saved:I
.field private static loc:[I


.method static constructor <clinit>()V
    .locals 1

    const/4 v0, 0x2

    new-array v0, v0, [I

    sput-object v0, Lspaceware/reflow/Letterbox;->loc:[I

    return-void
.end method

.method public static update(Landroid/view/View;)V
    .locals 4

    invoke-virtual {p0}, Landroid/view/View;->getWidth()I

    move-result v0

    invoke-virtual {p0}, Landroid/view/View;->getHeight()I

    move-result v1

    if-lez v0, :cond_done

    if-lez v1, :cond_done

    sget v2, Lspaceware/reflow/Letterbox;->lastW:I

    if-ne v0, v2, :cond_go

    sget v2, Lspaceware/reflow/Letterbox;->lastH:I

    if-ne v1, v2, :cond_go

    :cond_done
    return-void

    :cond_go
    sput v0, Lspaceware/reflow/Letterbox;->lastW:I

    sput v1, Lspaceware/reflow/Letterbox;->lastH:I

    mul-int/lit8 v2, v1, 0x2

    sub-int v2, v0, v2

    div-int/lit8 v2, v2, 0x2

    const/4 v3, 0x0

    invoke-static {v2, v3}, Ljava/lang/Math;->max(II)I

    move-result v2

    sput v2, Lspaceware/reflow/Letterbox;->m:I

    sget-object v1, Lspaceware/reflow/Letterbox;->loc:[I

    invoke-virtual {p0, v1}, Landroid/view/View;->getLocationInWindow([I)V

    aget v3, v1, v3

    add-int/2addr v3, v2

    sput v3, Lspaceware/reflow/Letterbox;->dx:I

    return-void
.end method

.method public static safeW(Landroid/view/View;I)I
    .locals 1

    invoke-static {p0}, Lspaceware/reflow/Letterbox;->update(Landroid/view/View;)V

    sget v0, Lspaceware/reflow/Letterbox;->m:I

    sub-int/2addr p1, v0

    sub-int/2addr p1, v0

    return p1
.end method

.method public static safeWi(I)I
    .locals 1

    sget v0, Lspaceware/reflow/Letterbox;->m:I

    sub-int/2addr p0, v0

    sub-int/2addr p0, v0

    return p0
.end method

.method public static begin(Landroid/graphics/Canvas;Landroid/view/View;)V
    .locals 5

    invoke-static {p1}, Lspaceware/reflow/Letterbox;->update(Landroid/view/View;)V

    invoke-virtual {p0}, Landroid/graphics/Canvas;->save()I

    move-result v0

    sput v0, Lspaceware/reflow/Letterbox;->saved:I

    sget v0, Lspaceware/reflow/Letterbox;->m:I

    if-lez v0, :cond_0

    int-to-float v1, v0

    const/4 v2, 0x0

    invoke-virtual {p0, v1, v2}, Landroid/graphics/Canvas;->translate(FF)V

    invoke-virtual {p1}, Landroid/view/View;->getWidth()I

    move-result v3

    sub-int/2addr v3, v0

    sub-int/2addr v3, v0

    int-to-float v3, v3

    invoke-virtual {p1}, Landroid/view/View;->getHeight()I

    move-result v4

    int-to-float v4, v4

    invoke-virtual {p0, v2, v2, v3, v4}, Landroid/graphics/Canvas;->clipRect(FFFF)Z

    :cond_0
    return-void
.end method

.method public static end(Landroid/graphics/Canvas;)V
    .locals 1

    sget v0, Lspaceware/reflow/Letterbox;->saved:I

    if-lez v0, :cond_0

    invoke-virtual {p0, v0}, Landroid/graphics/Canvas;->restoreToCount(I)V

    const/4 v0, 0x0

    sput v0, Lspaceware/reflow/Letterbox;->saved:I

    :cond_0
    return-void
.end method

.method public static touch(Landroid/view/MotionEvent;Z)V
    .locals 2

    sget v0, Lspaceware/reflow/Letterbox;->dx:I

    if-eqz v0, :cond_1

    int-to-float v0, v0

    if-eqz p1, :cond_0

    neg-float v0, v0

    :cond_0
    const/4 v1, 0x0

    invoke-virtual {p0, v0, v1}, Landroid/view/MotionEvent;->offsetLocation(FF)V

    :cond_1
    return-void
.end method
"""

_CRLF = {}


def read(p):
    # Decoded trees can mix LF and CRLF files (edited on Windows). Work in LF
    # and write each file back with the line ending it had.
    with open(p, encoding="utf-8", newline="") as f:
        s = f.read()
    _CRLF[p] = "\r\n" in s
    return s.replace("\r\n", "\n")


def write(p, s):
    if _CRLF.get(p):
        s = s.replace("\n", "\r\n")
    tmp = p + ".reflow-tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(s)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def load_classes(smali_root):
    classes = {}
    for dp, _, fs in os.walk(smali_root):
        for fn in fs:
            if fn.endswith(".smali"):
                p = os.path.join(dp, fn)
                s = read(p)
                m = re.search(r"^\.class [^\n]*?(L[^;\s]+;)", s, re.M)
                sup = re.search(r"^\.super (L[^;\s]+;)", s, re.M)
                if m:
                    classes[m.group(1)] = (p, sup.group(1) if sup else None)
    return classes


def subclasses(classes, roots):
    out = set(roots)
    changed = True
    while changed:
        changed = False
        for c, (_, sup) in classes.items():
            if sup in out and c not in out:
                out.add(c)
                changed = True
    return out


def main(root):
    smali_root = os.path.join(root, "smali")
    classes = load_classes(smali_root)
    report = []

    # 1. helper
    hp = os.path.join(smali_root, "spaceware", "reflow", "Letterbox.smali")
    if not os.path.exists(hp) or read(hp) != LETTERBOX_SMALI:
        os.makedirs(os.path.dirname(hp), exist_ok=True)
        write(hp, LETTERBOX_SMALI)
        report.append("helper Letterbox.smali written")

    view = None
    for c, (p, sup) in classes.items():
        if sup == "Landroid/view/SurfaceView;" and "getSceneSize()F" in read(p):
            view = c
    if not view:
        sys.exit("game view class not found")
    views = subclasses(classes, [view])

    # 2. game view: widths it stores for layout (onDraw, setSceneSize)
    vp = classes[view][0]
    s = read(vp)
    pat = re.compile(
        r"(invoke-virtual \{p0\}, " + re.escape(view) + r"->getWidth\(\)I\n\n    move-result (v\d+)\n)"
        r"(?!\n    invoke-static \{)")
    s2, n = pat.subn(lambda m: m.group(1) + "\n    invoke-static {p0, %s}, %s->safeW(Landroid/view/View;I)I\n\n    move-result %s\n"
                     % (m.group(2), HELPER, m.group(2)), s)
    if n:
        write(vp, s2)
        report.append("view %s: %d width reads -> box width" % (view, n))

    # 3. layout code elsewhere that asks the game view for its width
    callrx = re.compile(
        r"(invoke-virtual \{(v\d+|p\d+)\}, (L[^;]+;)->getWidth\(\)I\n\n    move-result (v\d+)\n)"
        r"(?!\n    invoke-static \{)")
    skip_after = ("TranslateAnimation", "StringBuilder;->append(I)")
    for c, (p, _) in classes.items():
        if c in views or c == HELPER:
            continue
        s = read(p)
        if "->getWidth()I" not in s:
            continue

        def repl(m, s=s):
            if m.group(3) not in views:
                return m.group(0)
            if any(k in s[m.end():m.end() + 500] for k in skip_after):
                return m.group(0)
            if m.group(2) == m.group(4):
                # the width overwrote the view register: use the cached margin
                return m.group(1) + "\n    invoke-static {%s}, %s->safeWi(I)I\n\n    move-result %s\n" % (
                    m.group(4), HELPER, m.group(4))
            return m.group(1) + "\n    invoke-static {%s, %s}, %s->safeW(Landroid/view/View;I)I\n\n    move-result %s\n" % (
                m.group(2), m.group(4), HELPER, m.group(4))
        s2 = callrx.sub(repl, s)
        if s2 != s:
            write(p, s2)
            report.append("layout %s: box width" % c)

    # 4. draw thread: shift + clip around view.onDraw(canvas)
    drawrx = re.compile(
        r"(    iget-object (v\d+), p0, (L[^;]+;)->\w+:" + re.escape(view) + r"\n\n)"
        r"(    invoke-virtual \{\2, (v\d+)\}, " + re.escape(view) + r"->onDraw\(Landroid/graphics/Canvas;\)V\n)")
    for c, (p, _) in classes.items():
        s = read(p)
        if "lockCanvas" not in s or HELPER + "->begin" in s:
            continue
        s2, n = drawrx.subn(lambda m: m.group(1)
                            + "    invoke-static {%s, %s}, %s->begin(Landroid/graphics/Canvas;Landroid/view/View;)V\n\n" % (m.group(5), m.group(2), HELPER)
                            + m.group(4)
                            + "\n    invoke-static {%s}, %s->end(Landroid/graphics/Canvas;)V\n" % (m.group(5), HELPER), s)
        if n:
            write(p, s2)
            report.append("draw thread %s: canvas boxed around onDraw" % c)

    # 5. touch: wrap Activity.onTouchEvent overrides
    acts = subclasses(classes, ["Landroid/app/Activity;"])
    sig = "public onTouchEvent(Landroid/view/MotionEvent;)Z"
    for c in sorted(acts):
        if c not in classes:
            continue
        p = classes[c][0]
        s = read(p)
        if ".method " + sig not in s or HELPER + "->touch" in s:
            continue
        orig = "reflowTouch_" + re.sub(r"\W", "_", c[1:-1].split("/")[-1])
        s = s.replace(".method " + sig, ".method public %s(Landroid/view/MotionEvent;)Z" % orig, 1)
        s = s.rstrip("\n") + "\n" + """
.method public onTouchEvent(Landroid/view/MotionEvent;)Z
    .locals 2
    %s

    const/4 v1, 0x1

    invoke-static {p1, v1}, %s->touch(Landroid/view/MotionEvent;Z)V

    invoke-virtual {p0, p1}, %s->%s(Landroid/view/MotionEvent;)Z

    move-result v0

    const/4 v1, 0x0

    invoke-static {p1, v1}, %s->touch(Landroid/view/MotionEvent;Z)V

    return v0
.end method
""" % (MARK, HELPER, c, orig, HELPER)
        write(p, s)
        report.append("touch %s: wrapped" % c)

    # 6. setMatrix on a canvas that was passed in -> concat
    for c, (p, _) in classes.items():
        s = read(p)
        s2 = re.sub(r"invoke-virtual \{(p\d+), (v\d+)\}, Landroid/graphics/Canvas;->setMatrix\(Landroid/graphics/Matrix;\)V",
                    r"invoke-virtual {\1, \2}, Landroid/graphics/Canvas;->concat(Landroid/graphics/Matrix;)V", s)
        if s2 != s:
            write(p, s2)
            report.append("matrix %s: setMatrix -> concat" % c)

    print("\n".join(report) if report else "already patched, nothing to do")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
