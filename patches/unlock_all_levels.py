#!/usr/bin/env python3
"""
unlock_all_levels.py  —  FLOW: A Space Drum Saga revival (v1.2.6)

Makes every coin-/support-gated level free to play.

FLOW 1.2.6 gates later planets behind "support coins" (earned via Tapjoy offers
or by posting a support link) or FLOW DELUXE. The coin balance is server-backed,
so patching a local counter is unreliable. Instead this patches the lock itself.

The SQLite layer (smali/spaceware/monkey/flow/c/) stores per-record unlock flags:
    planet  (id, unlocked, supporterUnlocked)   -> record class c/d
    song    (id, unlocked)                       -> record class c/f
    drumkit (id, unlocked)                       -> record class c/b
Each record class exposes `a()Z` returning its stored `unlocked` boolean
(`iget-boolean v0, p0, Lspaceware/monkey/flow/c/X;->b:Z / return v0`).
The planet gate reads c/d.a(); forcing these getters true unlocks everything
self-contained. (DLX reflection-loaded levels whose data was never shipped —
Teleporter, Ultra Funds, Electro Crash — still can't run; nothing to unlock.)

Usage:
    python unlock_all_levels.py <decoded_apk_dir>

Idempotent. Preserves CRLF. Targets v1.2.6's class lettering (c/b, c/d, c/f).
If a future build re-letters these, confirm the record classes first with:
    grep -rl '"supporterUnlocked"' smali/spaceware/monkey/flow/c
"""

import re
import sys
import pathlib

RECORD_CLASSES = ("b", "d", "f")  # drumkit, planet, song
C_PKG = "spaceware/monkey/flow/c"


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python unlock_all_levels.py <decoded_apk_dir>")
    base = pathlib.Path(sys.argv[1])
    roots = [d for d in base.glob("smali*") if d.is_dir()]
    if not roots:
        sys.exit(f"no smali*/ directory under {base}")

    patched = 0
    for cls in RECORD_CLASSES:
        target = None
        for root in roots:
            cand = root / C_PKG / f"{cls}.smali"
            if cand.exists():
                target = cand
                break
        if target is None:
            print(f"  c/{cls}.smali not found — skipping")
            continue

        t = target.read_bytes().decode("utf-8")
        m = re.search(r"(\.method public a\(\)Z.*?\.end method)", t, re.S)
        if not m:
            print(f"  c/{cls}: no a()Z method — skipping")
            continue
        body = m.group(1)
        if "const/4 v0, 0x1" in body:
            print(f"  c/{cls}.a()Z already returns true")
            continue
        new_body = re.sub(
            rf"iget-boolean v0, p0, Lspaceware/monkey/flow/c/{cls};->b:Z",
            "const/4 v0, 0x1",
            body,
        )
        if new_body == body:
            print(f"  c/{cls}: unexpected a()Z shape — apply manually (SMALI_PATCHES.md)")
            continue
        target.write_bytes((t[:m.start()] + new_body + t[m.end():]).encode("utf-8"))
        print(f"  c/{cls}.a()Z -> return true")
        patched += 1

    print(f"== patched {patched}/3 unlock getters ==")
    print("rebuild with: rm -rf <dir>/build && apktool b <dir> -o out.apk")


if __name__ == "__main__":
    main()
