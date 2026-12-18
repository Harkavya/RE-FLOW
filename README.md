# FLOW: A Space Drum Saga — 64-bit Revival

Reviving **FLOW – A Space Drum Saga** (Spaceware, ~2013), a libGDX-era Android rhythm game, so it installs and runs on modern **64-bit-only** Android devices — and fixing the bugs that made it crash or lock content along the way.

<img width="184" height="184" alt="image" src="https://github.com/user-attachments/assets/9f52a73a-99f8-4190-a85c-472db64317f4" />


> Tested target: **OnePlus 13 (Snapdragon 8 Elite, arm64-only)**, Android 16.

This repository contains **patches, scripts, and documentation** — the full engineering trail of getting an abandoned game playable again. It is a preservation / reverse-engineering project. See [`LEGAL.md`](LEGAL.md) before redistributing any game binaries.

---

## What was broken, and what this fixes

Two builds were worked on — **v1.2.3 DLX** and **v1.2.6** — each with different internals.

| Problem | Build | Status | Write-up |
|---|---|---|---|
| Won't install / run on 64-bit-only phones (32-bit native loader stub) | 1.2.3 | ✅ Fixed | [docs/64BIT-FIX.md](docs/64BIT-FIX.md) |
| Hard crash during the "Swamps of Shimmer" worm chase (`invalid/free'd bitmap`) | 1.2.3 & 1.2.6 | ✅ Fixed | [docs/BITMAP-CRASH.md](docs/BITMAP-CRASH.md) |
| Coin-/support-gated levels unplayable | 1.2.6 | ✅ Unlocked | [docs/UNLOCK-COINS.md](docs/UNLOCK-COINS.md) |
| Starter coins run out → dead-server network-error limbo | 1.2.6 | ✅ Unlimited coins, no server calls | [docs/UNLOCK-COINS.md](docs/UNLOCK-COINS.md) |
| 64-bit support | 1.2.6 | ✅ Not needed (pure Java) | [docs/64BIT-FIX.md](docs/64BIT-FIX.md) |
| "Teleporter" level shows *LEVEL NOT AVAILABLE* | both | ⚠️ Partially diagnosed — content never shipped in free builds | [docs/TELEPORTER.md](docs/TELEPORTER.md) |

For the blow-by-blow chronological account (every error message and its fix), see **[PATCHLOG.md](PATCHLOG.md)**.

---

## Which build should I use?

- **v1.2.6** is the better target: it's **pure Java** (no native libraries), so it runs on 64-bit devices with *no* native patching. After the patches here it has the crash fixed and all self-contained levels unlocked.
- **v1.2.3** needs the 64-bit loader fix (below) but is otherwise lighter and has no coin system.

---

## Quick start

You supply your own copy of the game APK (see [`LEGAL.md`](LEGAL.md)), decode it with `apktool`, apply the patches, then rebuild and sign.

```bash
# 0. Tools: apktool 3.x (needs Java 17+), uber-apk-signer, Android platform-tools (adb)

# 1. Decode
apktool d flow-1.2.6.apk -o flow-src

# 2. Apply patches (see per-fix docs for the exact edits)
python patches/patch_bitmap_crash.py   flow-src      # worm-chase crash
python patches/unlock_all_levels.py     flow-src      # all levels free (1.2.6)
#   (1.2.3 also needs the manual smali edits in docs/64BIT-FIX.md)

# 3. Rebuild  — IMPORTANT: wipe apktool's cache first or edits won't compile in
rm -rf flow-src/build
apktool b flow-src -o flow-patched.apk

# 4. Sign (zipalign + sign in one step)
java -jar uber-apk-signer-1.3.0.jar -a flow-patched.apk

# 5. Install on a 64-bit device (targetSdk is ancient, so bypass the block)
adb install --bypass-low-target-sdk-block flow-patched-aligned-debugSigned.apk
```

Full details and gotchas: **[docs/BUILD.md](docs/BUILD.md)**.

---

## Repository layout

```
flow-revival/
├── README.md            ← you are here
├── PATCHLOG.md          ← chronological log of every issue & fix
├── LEGAL.md             ← copyright / redistribution notes
├── docs/
│   ├── BUILD.md         ← toolchain, rebuild, signing, install, common errors
│   ├── 64BIT-FIX.md     ← the 32-bit loader-stub crack (1.2.3)
│   ├── BITMAP-CRASH.md  ← the worm-chase "free'd bitmap" race & fix
│   ├── UNLOCK-COINS.md  ← making coin/support-gated levels free (1.2.6)
│   ├── TELEPORTER.md    ← the level that couldn't be recovered, and why
│   └── LEVELS.md        ← full level list, story, and built-in cheat codes
└── patches/
    ├── patch_bitmap_crash.py   ← neutralises Bitmap.recycle() + adds a draw guard
    ├── unlock_all_levels.py    ← forces DB unlock getters true (1.2.6)
    └── SMALI_PATCHES.md        ← every manual smali edit, copy-pasteable
```

---

## Credits

- **Original game:** FLOW – A Space Drum Saga, by **Spaceware** (studio now defunct). All game assets, code, characters and story are the original authors' work.
- **Revival work & documentation:** this repository.

## Disclaimer

This is an unofficial, non-commercial preservation effort with no affiliation to or endorsement from the original developers. No original source code is included — only patches and analysis. Nothing here is legal advice; see [`LEGAL.md`](LEGAL.md).
