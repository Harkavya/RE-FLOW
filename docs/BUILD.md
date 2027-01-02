# Building & Installing

How to decode, patch, rebuild, sign, and install a patched FLOW APK. Applies to
both v1.2.3 and v1.2.6 unless noted.

## Toolchain

| Tool | Version used | Notes |
|---|---|---|
| [apktool](https://apktool.org) | 3.0.3 | **Requires Java 17+.** Older Java silently breaks the build. |
| [uber-apk-signer](https://github.com/patrickfav/uber-apk-signer) | 1.3.0 | Does zipalign + signing in one step with a debug key. |
| Android platform-tools (`adb`) | any recent | For installing to the device. |
| Python | 3.9+ | Runs the patch scripts. |

> Decoding an APK with apktool 3.x records the version in `apktool.yml`; rebuild
> with a 3.x apktool to match.

## One-click (Windows): `install.bat`

1. Put your own FLOW APK(s) in `input\` (v1.2.3 DLX and/or v1.2.6; the script
   tells them apart by package name).
2. Put `apktool.jar` (3.x) and `uber-apk-signer-1.3.0.jar` in `tools\`, or have
   `apktool` on your PATH. Java 17+ and Python 3 must be installed.
3. Double-click `install.bat`.

It decodes each APK, applies every patch for that build, rebuilds, signs, and
writes `output\<name>-reflow-aligned-debugSigned.apk` along with a full
`output\patch_log.txt`. It does **not** install anything. It prints the `adb install`
command for you to run.

| Build | Patches applied, in order |
|---|---|
| v1.2.3 DLX | `patch_64bit_loader` → `patch_bitmap_crash` → `restore_teleporter` → `patch_gpu_canvas` → `patch_widescreen` → `patch_letterbox` → `patch_accumulus_monitor` → `patch_puppet_shoulders` → `patch_frame_pacing` → `patch_bt_headphones` → `patch_result_skulls` → `patch_audio_offset` → `patch_sound_remaster` (optional) → `patch_sound_padding` |
| v1.2.6 | `patch_bitmap_crash` → `unlock_all_levels` → `patch_gpu_canvas` → `patch_widescreen` → `patch_letterbox` → `patch_accumulus_monitor` → `patch_puppet_shoulders` → `patch_frame_pacing` → `patch_bt_headphones` → `patch_audio_offset` → `patch_sound_remaster` (optional) → `patch_sound_padding` |

## Manual steps

```bash
# 1. Decode (you supply the APK — see ../LEGAL.md)
apktool d flow-1.2.6.apk -o flow-src

# 2. Patch
#   v1.2.3 DLX:
python patches/patch_64bit_loader.py flow-src     # 64-bit fix (also deletes lib/)
python patches/patch_bitmap_crash.py flow-src     # worm-chase crash
python patches/restore_teleporter.py flow-src     # Teleporter level restored
python patches/patch_gpu_canvas.py   flow-src     # GPU rendering
python patches/patch_widescreen.py   flow-src     # wider window + camera cut-out
python patches/patch_letterbox.py    flow-src     # centred 2:1 box
python patches/patch_accumulus_monitor.py flow-src  # Accumulus monitor text
python patches/patch_puppet_shoulders.py  flow-src  # aliens' floating arms
python patches/patch_frame_pacing.py flow-src     # 1.2.6 menu speed (no-op on 1.2.3)
python patches/patch_bt_headphones.py flow-src    # Bluetooth headphones count (Trip Drive)
python patches/patch_result_skulls.py flow-src    # full-size results skulls (1.2.3 only)
python patches/patch_audio_offset.py flow-src     # audio offset (after bt_headphones)
python patches/patch_sound_remaster.py flow-src   # optional; needs ffmpeg + numpy, before padding
python patches/patch_sound_padding.py flow-src    # needs ffmpeg; skipped without it
#   v1.2.6:
python patches/patch_bitmap_crash.py flow-src     # worm-chase crash
python patches/unlock_all_levels.py  flow-src     # all levels free + unlimited coins
python patches/patch_gpu_canvas.py   flow-src     # GPU rendering
python patches/patch_widescreen.py   flow-src     # wider window + camera cut-out
python patches/patch_letterbox.py    flow-src     # centred 2:1 box
python patches/patch_accumulus_monitor.py flow-src  # Accumulus monitor text
python patches/patch_puppet_shoulders.py  flow-src  # aliens' floating arms
python patches/patch_frame_pacing.py flow-src     # 1.2.6 menu speed (no-op on 1.2.3)
python patches/patch_bt_headphones.py flow-src    # Bluetooth headphones count (Trip Drive)
python patches/patch_audio_offset.py flow-src     # audio offset (after bt_headphones)
python patches/patch_sound_remaster.py flow-src   # optional; needs ffmpeg + numpy, before padding
python patches/patch_sound_padding.py flow-src    # needs ffmpeg; skipped without it

# 3. Rebuild  —  wipe the cache first (critical, see below)
rm -rf flow-src/build
apktool b flow-src -o flow-patched.apk

# 4. Sign
java -jar uber-apk-signer-1.3.0.jar -a flow-patched.apk
#   -> produces flow-patched-aligned-debugSigned.apk

# 5. Install on a 64-bit device
adb uninstall spaceware.monkey.flow            # (or .deluxe for 1.2.3) if a copy exists
adb install --bypass-low-target-sdk-block flow-patched-aligned-debugSigned.apk
```

## Common errors & fixes

### `apktool b` prints "smali has not changed" and nothing changes
apktool caches the compiled dex under `flow-src/build/` and skips recompiling when
the cached dex is newer than your edited smali. **Delete the cache and rebuild:**
```bash
rm -rf flow-src/build
apktool b flow-src -o flow-patched.apk
```
This was the single most time-wasting gotcha in the whole project — edits looked
like they "didn't work" when really the old dex was being repackaged.

### `apktool b` throws a brut.*/Exception
Almost always Java version. Check `java -version` ≥ 17, or decode+build with a
matching apktool. On Windows the Java on `PATH` may differ from what you expect.

### `INSTALL_FAILED_OLDER_SDK` / target-sdk block
The game's `targetSdkVersion` is 16 (1.2.3) / 17 (1.2.6). Modern Android blocks
installs of very old target SDKs; add `--bypass-low-target-sdk-block` to `adb install`.

### `INSTALL_FAILED_UPDATE_INCOMPATIBLE` / signature mismatch
A re-signed APK can't update over a copy signed with a different key.
`adb uninstall <package>` first (this wipes save data).

### `INSTALL_FAILED_NO_MATCHING_ABIS`
A `lib/` folder with only 32-bit ABIs is still in the APK on a 64-bit-only device.
For 1.2.3, make sure `lib/` was deleted (see docs/64BIT-FIX.md). 1.2.6 has no `lib/`.

### Game installs but crashes immediately
Capture the reason:
```bash
adb logcat -c            # clear
# launch the game / reproduce
adb logcat -d > crash.txt
```
Search `crash.txt` for `FATAL`, `AndroidRuntime`, `System.err`, `libc`.

## Package names

| Build | Package |
|---|---|
| 1.2.3 | `spaceware.monkey.flow.deluxe` |
| 1.2.6 | `spaceware.monkey.flow` |
