#!/usr/bin/env python3
"""
patch_64bit_loader.py  -  FLOW: A Space Drum Saga revival  (v1.2.3 DLX only)

Automates the 64-bit fix described in docs/64BIT-FIX.md / SMALI_PATCHES.md section A.

v1.2.3 starts through a tiny 32-bit native loader stub whose only real job is to
hand over a constant XOR key. With the key recovered, the native library is dead
weight, so this script:
  A1. removes System.loadLibrary("AndroidLoadLib") from AndroidLoadLib.<clinit>
  A2. replaces the native loadAndroidLib(AssetManager) call in
      AndroidLoadLibActivity.onCreate with the recovered key string
  A3. deletes lib/ (32-bit-only .so files that block install on arm64-only phones)

Usage:
    python patch_64bit_loader.py <decoded_1.2.3_dir>

Idempotent: safe to run twice. Preserves CRLF line endings.
"""

import pathlib
import re
import shutil
import sys

KEY = "www.d.cn/!(**!@&<>:{c*?}:-=/.,';[v]/@~$%^dadweadafp099823"
LIB = "com/android/libso/AndroidLoadLib.smali"
ACT = "com/android/libso/AndroidLoadLibActivity.smali"

LOADLIB_RE = re.compile(
    r'[ \t]*const-string (v\d+), "AndroidLoadLib"\r?\n(?:[ \t]*\r?\n)*'
    r'[ \t]*invoke-static \{\1\}, Ljava/lang/System;->loadLibrary\(Ljava/lang/String;\)V\r?\n'
)
NATIVE_KEY_RE = re.compile(
    r'([ \t]*)invoke-static \{v\d+\}, Lcom/android/libso/AndroidLoadLib;->loadAndroidLib'
    r'\(Landroid/content/res/AssetManager;\)Ljava/lang/String;\r?\n(?:[ \t]*\r?\n)*'
    r'[ \t]*move-result-object (v\d+)'
)


def find(root: pathlib.Path, rel: str) -> pathlib.Path:
    for d in sorted(root.glob("smali*")):
        if (d / rel).exists():
            return d / rel
    print(f"patch_64bit_loader: ERROR: {rel} not found (is this a decoded v1.2.3 DLX APK?)")
    sys.exit(1)


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    root = pathlib.Path(sys.argv[1])

    lib = find(root, LIB)
    t = lib.read_bytes().decode("utf-8")
    t2, n = LOADLIB_RE.subn("", t)
    if n:
        lib.write_bytes(t2.encode("utf-8"))
        print("  A1 removed System.loadLibrary(\"AndroidLoadLib\")")
    elif "loadLibrary" in t:
        print("patch_64bit_loader: ERROR: unexpected loadLibrary form in " + LIB)
        sys.exit(1)

    act = find(root, ACT)
    t = act.read_bytes().decode("utf-8")
    t2, n = NATIVE_KEY_RE.subn(lambda m: f'{m[1]}const-string {m[2]}, "{KEY}"', t)
    if n:
        act.write_bytes(t2.encode("utf-8"))
        print("  A2 hardcoded the recovered XOR key")
    elif KEY not in t:
        print("patch_64bit_loader: ERROR: native key call not found in " + ACT)
        sys.exit(1)

    libdir = root / "lib"
    if libdir.exists():
        shutil.rmtree(libdir)
        print("  A3 deleted lib/ (32-bit-only native libraries)")

    print("patch_64bit_loader: OK")


if __name__ == "__main__":
    main()
