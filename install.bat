@echo off
setlocal EnableExtensions EnableDelayedExpansion
title RE-FLOW auto-patcher
cd /d "%~dp0"

echo ============================================================
echo   RE-FLOW  -  FLOW: A Space Drum Saga revival auto-patcher
echo ============================================================
echo.
echo  Put your own FLOW APK(s) in the "input" folder:
echo    - v1.2.3 DLX  (spaceware.monkey.flow.deluxe)  - gets 64-bit fix,
echo      crash fix, restored Teleporter level, GPU rendering, widescreen
echo    - v1.2.6      (spaceware.monkey.flow)         - gets crash fix,
echo      all levels unlocked, unlimited coins, GPU rendering, widescreen
echo  Patched + signed APKs are written to the "output" folder.
echo.

if not exist "input" mkdir "input"
if not exist "output" mkdir "output"
if not exist "work" mkdir "work"
if not exist "tools" mkdir "tools"

rem ---------------------------------------------------------------- tools
set "FAIL="
where java >nul 2>&1 || (echo [X] Java not found. Install Java 17+ ^(e.g. Adoptium Temurin^) and re-run. & set FAIL=1)

set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY where python >nul 2>&1 && set "PY=python"
if not defined PY (echo [X] Python 3 not found. Install it from python.org and re-run. & set FAIL=1)

set "APKTOOL="
if exist "tools\apktool.jar" set "APKTOOL=java -jar "%~dp0tools\apktool.jar""
if not defined APKTOOL where apktool >nul 2>&1 && set "APKTOOL=call apktool"
if not defined APKTOOL (echo [X] apktool not found. Put apktool.jar ^(3.x^) in the "tools" folder: https://apktool.org & set FAIL=1)

set "SIGNER="
for %%J in ("tools\uber-apk-signer*.jar") do set "SIGNER=%%~fJ"
if not defined SIGNER (echo [X] uber-apk-signer not found. Put uber-apk-signer-1.3.0.jar in the "tools" folder: https://github.com/patrickfav/uber-apk-signer/releases & set FAIL=1)

if defined FAIL goto :end_fail

set "COUNT=0"
for %%F in ("input\*.apk") do set /a COUNT+=1
if "%COUNT%"=="0" (echo [X] No .apk files in the "input" folder. & goto :end_fail)

set "LOG=%~dp0output\patch_log.txt"
echo RE-FLOW auto-patcher %DATE% %TIME% > "%LOG%"
set "BUILT="

rem ---------------------------------------------------------------- per APK
for %%F in ("input\*.apk") do (
    set "NAME=%%~nF"
    set "SRC=work\%%~nF"
    echo.
    echo ------------------------------------------------------------
    echo  %%~nxF
    echo ------------------------------------------------------------
    echo  [1/4] Decoding...
    if exist "!SRC!" rmdir /s /q "!SRC!"
    echo ==== decode %%~nxF ==== >> "%LOG%"
    %APKTOOL% d -f "%%~fF" -o "!SRC!" >> "%LOG%" 2>&1
    if errorlevel 1 (echo  [X] apktool could not decode %%~nxF - see output\patch_log.txt & goto :end_fail)

    set "KIND=126"
    findstr /c:"spaceware.monkey.flow.deluxe" "!SRC!\AndroidManifest.xml" >nul 2>&1 && set "KIND=123"
    findstr /c:"spaceware.monkey.flow" "!SRC!\AndroidManifest.xml" >nul 2>&1 || set "KIND=none"
    if "!KIND!"=="none" (echo  [X] %%~nxF is not a FLOW APK - skipped.) else (
        echo  [2/4] Patching ^(v1.2.!KIND:~2,1! build^)...
        echo ==== patch %%~nxF ^(!KIND!^) ==== >> "%LOG%"
        if "!KIND!"=="123" (
            %PY% patches\patch_64bit_loader.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] 64-bit patch failed & goto :end_fail)
            %PY% patches\patch_bitmap_crash.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] crash-fix patch failed & goto :end_fail)
            %PY% patches\restore_teleporter.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] Teleporter restore failed & goto :end_fail)
            %PY% patches\patch_gpu_canvas.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] GPU patch failed & goto :end_fail)
            %PY% patches\patch_widescreen.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] widescreen patch failed & goto :end_fail)
            %PY% patches\patch_letterbox.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] 2:1 box patch failed & goto :end_fail)
            %PY% patches\patch_accumulus_monitor.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] Accumulus monitor patch failed & goto :end_fail)
            %PY% patches\patch_puppet_shoulders.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] alien arm patch failed & goto :end_fail)
            %PY% patches\patch_frame_pacing.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] menu speed patch failed & goto :end_fail)
            %PY% patches\patch_bt_headphones.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] Bluetooth headphones patch failed & goto :end_fail)
            %PY% patches\patch_result_skulls.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] results skull patch failed & goto :end_fail)
            %PY% patches\patch_audio_offset.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] audio offset patch failed & goto :end_fail)
            %PY% patches\patch_sound_remaster.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] sound remaster failed & goto :end_fail)
            %PY% patches\patch_sound_padding.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] sound patch failed & goto :end_fail)
        ) else (
            %PY% patches\patch_bitmap_crash.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] crash-fix patch failed & goto :end_fail)
            %PY% patches\unlock_all_levels.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] unlock/coins patch failed & goto :end_fail)
            %PY% patches\patch_gpu_canvas.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] GPU patch failed & goto :end_fail)
            %PY% patches\patch_widescreen.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] widescreen patch failed & goto :end_fail)
            %PY% patches\patch_letterbox.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] 2:1 box patch failed & goto :end_fail)
            %PY% patches\patch_accumulus_monitor.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] Accumulus monitor patch failed & goto :end_fail)
            %PY% patches\patch_puppet_shoulders.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] alien arm patch failed & goto :end_fail)
            %PY% patches\patch_frame_pacing.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] menu speed patch failed & goto :end_fail)
            %PY% patches\patch_bt_headphones.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] Bluetooth headphones patch failed & goto :end_fail)
            %PY% patches\patch_audio_offset.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] audio offset patch failed & goto :end_fail)
            %PY% patches\patch_sound_remaster.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] sound remaster failed & goto :end_fail)
            %PY% patches\patch_sound_padding.py "!SRC!" >> "%LOG%" 2>&1 || (echo  [X] sound patch failed & goto :end_fail)
        )

        echo  [3/4] Building...
        if exist "!SRC!\build" rmdir /s /q "!SRC!\build"
        if exist "output\!NAME!-reflow.apk" del /q "output\!NAME!-reflow.apk"
        echo ==== build %%~nxF ==== >> "%LOG%"
        %APKTOOL% b "!SRC!" -o "output\!NAME!-reflow.apk" >> "%LOG%" 2>&1
        if not exist "output\!NAME!-reflow.apk" (echo  [X] build failed - see output\patch_log.txt & goto :end_fail)

        echo  [4/4] Signing...
        if exist "output\!NAME!-reflow-aligned-debugSigned.apk" del /q "output\!NAME!-reflow-aligned-debugSigned.apk"
        echo ==== sign %%~nxF ==== >> "%LOG%"
        java -jar "%SIGNER%" -a "output\!NAME!-reflow.apk" --out output >> "%LOG%" 2>&1
        if not exist "output\!NAME!-reflow-aligned-debugSigned.apk" (echo  [X] signing failed - see output\patch_log.txt & goto :end_fail)
        del /q "output\!NAME!-reflow.apk" >nul 2>&1
        echo  [OK] output\!NAME!-reflow-aligned-debugSigned.apk
        set "BUILT=1"
    )
)

if not defined BUILT goto :end_fail

echo.
echo ============================================================
echo  Done! Your patched APKs are in the "output" folder.
echo.
echo  Install them yourself with adb (USB debugging on, phone plugged in):
echo.
for %%A in ("output\*-reflow-aligned-debugSigned.apk") do echo    adb install -r --bypass-low-target-sdk-block "%%~fA"
echo.
echo  The flag is needed because the game targets a very old Android
echo  version. If adb says INSTALL_FAILED_UPDATE_INCOMPATIBLE, uninstall the
echo  old copy first (this wipes its save data):
echo    adb uninstall spaceware.monkey.flow.deluxe   ^(v1.2.3^)
echo    adb uninstall spaceware.monkey.flow          ^(v1.2.6^)
echo ============================================================
pause
exit /b 0

:end_fail
echo.
echo  Stopped. Fix the problem above and run install.bat again.
if exist "%LOG%" echo  Full log: output\patch_log.txt
pause
exit /b 1
