#!/usr/bin/env python3
"""
patch_gpu_canvas.py  -  FLOW: A Space Drum Saga revival  (both builds)

Makes the game draw on the GPU instead of the CPU.

FLOW renders every frame on its own SurfaceView thread through
SurfaceHolder.lockCanvas(), i.e. Android's *software* rasteriser. On a 2013 phone
screen that was fine; at a modern 1440p resolution, effect-heavy levels
(Teleporter's colour-flash phases especially) pin one CPU core at 100% and drop to
~25 fps.

Android 8.0 (API 26) added SurfaceHolder.lockHardwareCanvas(): the same Canvas API,
the same draw calls, but rendered by the GPU. This patch switches the draw loop to
it on API 26+ and keeps the original software path on older devices.

Measured on a OnePlus 13 (Teleporter): ~105% CPU / 23-37 fps  ->  ~48% CPU, smooth.

The draw-loop class was re-lettered between versions:
  * v1.2.3 -> spaceware/b/r.smali
  * v1.2.6 -> spaceware/c/r.smali
The script finds whichever holds the SurfaceHolder.lockCanvas() call.

Usage:
    python patch_gpu_canvas.py <decoded_apk_dir>

Idempotent: safe to run twice. Preserves CRLF line endings.
"""

import pathlib
import re
import sys

CANDIDATES = ["spaceware/b/r.smali", "spaceware/c/r.smali"]

LOCK_RE = re.compile(
    r"(?P<ind>[ \t]*)invoke-interface \{(?P<h>v\d+), (?P<r>v\d+)\}, "
    r"Landroid/view/SurfaceHolder;->lockCanvas\(Landroid/graphics/Rect;\)Landroid/graphics/Canvas;\n"
    r"(?P<tryend>[ \t]*:try_end_\d+\n[ \t]*\.catchall [^\n]*\n)"
    r"\n?[ \t]*move-result-object (?P<c>v\d+)\n"
)

MARK = "RE-FLOW GPU patch"


def repl(m: re.Match) -> str:
    i, h, r, c = m["ind"], m["h"], m["r"], m["c"]
    # v3/v4 are free at this point of run() in both builds (v3 is only loaded
    # after the canvas is obtained, v4 is never live here).
    return (
        f"{i}# {MARK}: on Android 8.0+ (API 26) draw each frame with a\n"
        f"{i}# hardware-accelerated canvas instead of the CPU rasteriser. Older\n"
        f"{i}# devices keep the original software lockCanvas path.\n"
        f"{i}sget v3, Landroid/os/Build$VERSION;->SDK_INT:I\n\n"
        f"{i}const/16 v4, 0x1a\n\n"
        f"{i}if-lt v3, v4, :rf_soft_lock\n\n"
        f"{i}invoke-interface {{{h}}}, Landroid/view/SurfaceHolder;->lockHardwareCanvas()Landroid/graphics/Canvas;\n\n"
        f"{i}move-result-object {c}\n\n"
        f"{i}goto :rf_locked\n\n"
        f"{i}:rf_soft_lock\n"
        f"{i}invoke-interface {{{h}, {r}}}, Landroid/view/SurfaceHolder;->lockCanvas(Landroid/graphics/Rect;)Landroid/graphics/Canvas;\n\n"
        f"{i}move-result-object {c}\n\n"
        f"{i}:rf_locked\n"
        f"{m['tryend']}"
    )


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    root = pathlib.Path(sys.argv[1])
    for smali in sorted(root.glob("smali*")):
        for rel in CANDIDATES:
            f = smali / rel
            if not f.exists():
                continue
            raw = f.read_bytes().decode("utf-8")
            if "SurfaceHolder;->lockCanvas" not in raw and MARK not in raw:
                continue
            if MARK in raw:
                print(f"patch_gpu_canvas: already applied ({rel})")
                return
            nl = "\r\n" if "\r\n" in raw else "\n"
            t = raw.replace("\r\n", "\n")
            new, n = LOCK_RE.subn(repl, t)
            if n != 1:
                print(f"patch_gpu_canvas: ERROR: expected 1 lockCanvas site in {rel}, found {n}")
                sys.exit(1)
            f.write_bytes(new.replace("\n", nl).encode("utf-8"))
            print(f"patch_gpu_canvas: OK ({rel})")
            return
    print("patch_gpu_canvas: ERROR: draw loop (spaceware/{b,c}/r.smali) not found")
    sys.exit(1)


if __name__ == "__main__":
    main()
