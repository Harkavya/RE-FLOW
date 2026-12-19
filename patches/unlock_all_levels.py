#!/usr/bin/env python3
"""
unlock_all_levels.py  —  FLOW: A Space Drum Saga revival (v1.2.6)

Two fixes, both aimed at the same thing: make the game fully playable offline,
now that Spaceware's servers are gone.

1. UNLOCK ALL LEVELS
   FLOW 1.2.6 gates later planets behind "support coins" (earned via Tapjoy / a
   support link) or FLOW DELUXE. The coin balance is server-backed, so patching a
   local counter is unreliable. Instead this patches the lock: the SQLite layer
   (smali/spaceware/monkey/flow/c/) stores per-record unlock flags
       planet  (id, unlocked, supporterUnlocked)   -> record class c/d
       song    (id, unlocked)                       -> record class c/f
       drumkit (id, unlocked)                       -> record class c/b
   Each exposes `a()Z` returning its stored `unlocked` boolean; the planet gate
   reads c/d.a(). Forcing these getters true unlocks everything self-contained.

2. UNLIMITED COINS  (fixes the "5 coins then network-error limbo")
   The coin wallet is spaceware/monkey/flow/bk.smali:
       a:I = support-link coins, b:I = Tapjoy coins
       c()I  -> returns a+b, the balance shown in the HUD + checked before a spend
       a(I)Z -> "spend N": deducts, then calls b() -> `neo/wallet?a=spend&...`
                on Spaceware's dead server -> network error -> stuck.
   A literal "count down then reset" can't avoid that, because *spending itself*
   is the dead-server call. So instead:
       c()I  -> always return 10000   (balance never runs out; HUD shows 10000)
       a(I)Z -> always return true     (every spend silently succeeds; the
                                        dead-server sync b() is never reached)
   Net effect: you always have ~10000 coins and the wallet never contacts the
   (dead) server. The DLX reflection levels (Teleporter, Ultra Funds, Electro
   Crash) still can't run in 1.2.6 — their data was never shipped in this build
   (Teleporter is restorable in 1.2.3 DLX: see restore_teleporter.py) — but
   nothing else is gated anymore.

Usage:
    python unlock_all_levels.py <decoded_apk_dir>

Idempotent. Preserves CRLF. Targets v1.2.6's class lettering (c/b,c/d,c/f, bk).
If a future build re-letters these, confirm the classes first:
    grep -rl '"supporterUnlocked"' smali/spaceware/monkey/flow/c   # record classes
    grep -rln 'neo/wallet?a=spend'  smali                          # the wallet (bk)
"""

import re
import sys
import pathlib

RECORD_CLASSES = ("b", "d", "f")          # drumkit, planet, song
C_PKG = "spaceware/monkey/flow/c"
WALLET = "spaceware/monkey/flow/bk.smali"
COIN_VALUE = "0x2710"                      # 10000


def smali_roots(base):
    return [d for d in base.glob("smali*") if d.is_dir()]


def find(base, rel):
    for root in smali_roots(base):
        p = root / rel
        if p.exists():
            return p
    return None


def unlock_levels(base):
    patched = 0
    for cls in RECORD_CLASSES:
        p = find(base, f"{C_PKG}/{cls}.smali")
        if p is None:
            print(f"  c/{cls}.smali not found — skipping")
            continue
        t = p.read_bytes().decode("utf-8")
        m = re.search(r"(\.method public a\(\)Z.*?\.end method)", t, re.S)
        if not m:
            print(f"  c/{cls}: no a()Z — skipping")
            continue
        if "const/4 v0, 0x1" in m.group(1):
            print(f"  c/{cls}.a()Z already true")
            continue
        nb = re.sub(rf"iget-boolean v0, p0, Lspaceware/monkey/flow/c/{cls};->b:Z",
                    "const/4 v0, 0x1", m.group(1))
        if nb == m.group(1):
            print(f"  c/{cls}: unexpected a()Z shape — patch by hand (SMALI_PATCHES.md)")
            continue
        p.write_bytes((t[:m.start()] + nb + t[m.end():]).encode("utf-8"))
        print(f"  c/{cls}.a()Z -> return true")
        patched += 1
    return patched


def unlimited_coins(base):
    p = find(base, WALLET)
    if p is None:
        print(f"  {WALLET} not found — skipping coins")
        return 0
    t = p.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in t else "\n"
    def M(*ls): return nl.join(ls)

    new_c = M(".method public c()I",
              "    .locals 1",
              "",
              f"    const/16 v0, {COIN_VALUE}",
              "",
              "    return v0",
              ".end method")
    new_a = M(".method public a(I)Z",
              "    .locals 1",
              "",
              "    const/4 v0, 0x1",
              "",
              "    return v0",
              ".end method")

    changed = 0
    t, n1 = re.subn(r"\.method public c\(\)I.*?\.end method", lambda _: new_c, t, count=1, flags=re.S)
    t, n2 = re.subn(r"\.method public a\(I\)Z.*?\.end method", lambda _: new_a, t, count=1, flags=re.S)
    if n1:
        print("  bk.c()I  -> return 10000"); changed += 1
    else:
        print("  bk.c()I  not found (already patched or re-lettered?)")
    if n2:
        print("  bk.a(I)Z -> return true"); changed += 1
    else:
        print("  bk.a(I)Z not found (already patched or re-lettered?)")
    if changed:
        p.write_bytes(t.encode("utf-8"))
    return changed


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python unlock_all_levels.py <decoded_apk_dir>")
    base = pathlib.Path(sys.argv[1])
    if not smali_roots(base):
        sys.exit(f"no smali*/ directory under {base}")
    print("[1/2] unlocking all levels (c/b, c/d, c/f)")
    nl = unlock_levels(base)
    print(f"      {nl}/3 unlock getters patched")
    print("[2/2] unlimited coins (bk wallet)")
    nc = unlimited_coins(base)
    print(f"      {nc}/2 wallet methods patched")
    print("rebuild with: rm -rf <dir>/build && apktool b <dir> -o out.apk")


if __name__ == "__main__":
    main()
