#!/usr/bin/env python3
"""
patch_bitmap_crash.py  —  FLOW: A Space Drum Saga revival

Fixes the "Error, cannot access an invalid/free'd bitmap here!" SIGABRT that
crashes the game during the Swamps of Shimmer worm chase (and is a latent race
elsewhere).

Two layers:
  1. Replace every `Bitmap.recycle()` call with `nop` so a bitmap is never freed
     while another thread may still be drawing it. (`nop`, not line-deletion, so
     calls sitting alone inside try/catch ranges don't break the rebuild.)
  2. Insert a null + isRecycled() guard before the rotating-sprite matrix
     drawBitmap, so any bad frame is skipped instead of aborting the process.

Works on both builds; the sprite class was re-lettered between versions:
  * v1.2.3 -> spaceware/b/c.smali
  * v1.2.6 -> spaceware/c/c.smali
The script auto-detects whichever is present.

Usage:
    python patch_bitmap_crash.py <decoded_apk_dir>

Idempotent: safe to run twice. Preserves CRLF line endings.
"""

import re
import sys
import pathlib

# (class file under smali*, bitmap field) for the rotating-sprite draw method a(Canvas)V
SPRITE_CANDIDATES = [
    ("spaceware/b/c.smali", "Lspaceware/b/c;"),  # 1.2.3
    ("spaceware/c/c.smali", "Lspaceware/c/c;"),  # 1.2.6
]

RECYCLE_RE = re.compile(
    r"^([ \t]*)invoke-[a-z/]+ \{[^}]*\},\s*"
    r"Landroid/graphics/Bitmap;->recycle\(\)V[ \t]*(?=\r?$)",
    re.M,
)


def nl_of(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def neutralise_recycle(smali_roots):
    total = files = 0
    for root in smali_roots:
        for f in root.rglob("*.smali"):
            try:
                t = f.read_bytes().decode("utf-8")
            except UnicodeDecodeError:
                continue
            new, n = RECYCLE_RE.subn(r"\1nop", t)
            if n:
                f.write_bytes(new.encode("utf-8"))
                total += n
                files += 1
                print(f"  recycle->nop  x{n:<2d}  {f}")
    print(f"== neutralised {total} Bitmap.recycle() calls across {files} files ==")
    return total


def add_draw_guard(base: pathlib.Path):
    for rel, cls in SPRITE_CANDIDATES:
        for root in smali_dirs(base):
            f = root / rel
            if not f.exists():
                continue
            t = f.read_bytes().decode("utf-8")
            if ":skip_draw" in t:
                print(f"  guard already present in {rel}")
                return True
            nl = nl_of(t)
            # The tail of a(Canvas)V: load N (bitmap), load ai (paint), drawBitmap, return.
            old = nl.join([
                f"    iget-object v0, p0, {cls}->N:Landroid/graphics/Bitmap;",
                "",
                f"    iget-object v1, p0, {cls}->ai:Landroid/graphics/Paint;",
                "",
                "    invoke-virtual {p1, v0, v2, v1}, Landroid/graphics/Canvas;->"
                "drawBitmap(Landroid/graphics/Bitmap;Landroid/graphics/Matrix;Landroid/graphics/Paint;)V",
                "",
                "    return-void",
            ]) + nl
            new = nl.join([
                f"    iget-object v0, p0, {cls}->N:Landroid/graphics/Bitmap;",
                "",
                "    if-eqz v0, :skip_draw",
                "",
                "    invoke-virtual {v0}, Landroid/graphics/Bitmap;->isRecycled()Z",
                "",
                "    move-result v1",
                "",
                "    if-nez v1, :skip_draw",
                "",
                f"    iget-object v1, p0, {cls}->ai:Landroid/graphics/Paint;",
                "",
                "    invoke-virtual {p1, v0, v2, v1}, Landroid/graphics/Canvas;->"
                "drawBitmap(Landroid/graphics/Bitmap;Landroid/graphics/Matrix;Landroid/graphics/Paint;)V",
                "",
                "    :skip_draw",
                "    return-void",
            ]) + nl
            if t.count(old) != 1:
                print(f"  !! draw-guard anchor not found uniquely in {rel} "
                      f"(count={t.count(old)}); apply manually (see SMALI_PATCHES.md)")
                return False
            f.write_bytes(t.replace(old, new).encode("utf-8"))
            print(f"  draw guard inserted into {rel} a(Canvas)V")
            return True
    print("  !! no known sprite class found; skipping draw guard")
    return False


def smali_dirs(base: pathlib.Path):
    return [d for d in base.glob("smali*") if d.is_dir()]


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python patch_bitmap_crash.py <decoded_apk_dir>")
    base = pathlib.Path(sys.argv[1])
    roots = smali_dirs(base)
    if not roots:
        sys.exit(f"no smali*/ directory under {base}")
    print(f"[1/2] neutralising Bitmap.recycle() under {', '.join(str(r.name) for r in roots)}")
    neutralise_recycle(roots)
    print("[2/2] adding defensive draw guard")
    add_draw_guard(base)
    print("done. rebuild with: rm -rf <dir>/build && apktool b <dir> -o out.apk")


if __name__ == "__main__":
    main()
