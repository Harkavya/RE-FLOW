#!/usr/bin/env python3
"""RE-FLOW patch: count Bluetooth headphones (AirPods etc.) as headphones.

Works on a decoded (apktool) FLOW build, 1.2.3 DLX or 1.2.6 (same code in both).

Why
  FLOW decides "headphones on" from one global flag, monkey/a/f.f. Only a
  receiver for android.intent.action.HEADSET_PLUG (wired headsets) sets it.
  Trip Drive (the headphone bonus level), the tutorial's "you are using
  headphones" lines and the other headphone checks all read that flag, so
  Bluetooth headphones never count.

What it does
  1. Adds spaceware/reflow/ReflowHeadphones.smali: bt(Context) returns true when
     a Bluetooth audio output is connected (AudioManager.getDevices on API 23+:
     A2DP, SCO or LE Audio headset; isBluetoothA2dpOn() on older phones).
  2. The HEADSET_PLUG receiver (monkey/a/d): if no wired headset is reported,
     it also asks bt() before setting the flag.
  3. Activity.onResume (monkey/a/g): after registering the receiver, sets the
     flag when Bluetooth audio is connected. HEADSET_PLUG is only sticky once
     something has been plugged in since boot, so the receiver alone may never
     run.
  Connect the headphones before opening the game, or switch away and back, so
  onResume re-checks.

Idempotent. Each file is written to a temp copy first and swapped in.

Usage: python3 patch_bt_headphones.py <decoded-apk-dir>
"""
import os
import sys

HELPER = "Lspaceware/reflow/ReflowHeadphones;"
FLAG = "Lspaceware/monkey/a/f;->f:Z"

HELPER_SMALI = r""".class public final Lspaceware/reflow/ReflowHeadphones;
.super Ljava/lang/Object;
.source "ReflowHeadphones.java"

# RE-FLOW (patch_bt_headphones.py): is a Bluetooth audio output connected?


.method public static bt(Landroid/content/Context;)Z
    .locals 6

    const/4 v5, 0x0

    if-nez p0, :cond_ctx

    return v5

    :cond_ctx
    const-string v0, "audio"

    invoke-virtual {p0, v0}, Landroid/content/Context;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/media/AudioManager;

    if-nez v0, :cond_am

    return v5

    :cond_am
    sget v1, Landroid/os/Build$VERSION;->SDK_INT:I

    const/16 v2, 0x17

    if-lt v1, v2, :cond_old

    const/4 v1, 0x2

    invoke-virtual {v0, v1}, Landroid/media/AudioManager;->getDevices(I)[Landroid/media/AudioDeviceInfo;

    move-result-object v1

    array-length v2, v1

    const/4 v3, 0x0

    :loop
    if-ge v3, v2, :cond_none

    aget-object v4, v1, v3

    invoke-virtual {v4}, Landroid/media/AudioDeviceInfo;->getType()I

    move-result v4

    const/16 v0, 0x8

    if-eq v4, v0, :cond_yes

    const/4 v0, 0x7

    if-eq v4, v0, :cond_yes

    const/16 v0, 0x1a

    if-eq v4, v0, :cond_yes

    add-int/lit8 v3, v3, 0x1

    goto :loop

    :cond_yes
    const/4 v0, 0x1

    return v0

    :cond_none
    return v5

    :cond_old
    invoke-virtual {v0}, Landroid/media/AudioManager;->isBluetoothA2dpOn()Z

    move-result v0

    return v0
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
    dp = os.path.join(sw, "monkey", "a", "d.smali")
    gp = os.path.join(sw, "monkey", "a", "g.smali")
    d, dcr = read(dp)
    g, gcr = read(gp)
    report = []

    hp = os.path.join(sw, "reflow", "ReflowHeadphones.smali")
    if not os.path.exists(hp) or read(hp)[0] != HELPER_SMALI:
        os.makedirs(os.path.dirname(hp), exist_ok=True)
        write(hp, HELPER_SMALI)
        report.append("helper ReflowHeadphones.smali written")

    if HELPER not in d:
        old = "    :goto_0\n    iput-boolean v0, v2, %s\n" % FLAG
        if d.count(old) != 1:
            sys.exit("headset receiver: flag store not found")
        new = ("    :goto_0\n"
               "    if-nez v0, :rf_hp\n\n"
               "    invoke-static {p1}, %s->bt(Landroid/content/Context;)Z\n\n"
               "    move-result v0\n\n"
               "    :rf_hp\n"
               "    iput-boolean v0, v2, %s\n") % (HELPER, FLAG)
        write(dp, d.replace(old, new), dcr)
        report.append("receiver monkey/a/d: Bluetooth counts when no wired headset")

    if HELPER not in g:
        i = g.find(".method public onResume()V")
        j = g.find(".end method", i)
        body = g[i:j]
        k = body.rfind("    return-void\n")
        if i < 0 or k < 0 or "HEADSET_PLUG" not in body:
            sys.exit("onResume with the HEADSET_PLUG receiver not found")
        add = ("    sget-object v0, Lspaceware/monkey/a/f;->a:Lspaceware/monkey/a/f;\n\n"
               "    if-eqz v0, :rf_nobt\n\n"
               "    invoke-static {p0}, %s->bt(Landroid/content/Context;)Z\n\n"
               "    move-result v1\n\n"
               "    if-eqz v1, :rf_nobt\n\n"
               "    iput-boolean v1, v0, %s\n\n"
               "    :rf_nobt\n") % (HELPER, FLAG)
        body = body[:k] + add + body[k:]
        write(gp, g[:i] + body + g[j:], gcr)
        report.append("activity monkey/a/g: onResume sets the flag for Bluetooth audio")

    print("\n".join(report) if report else "already patched, nothing to do")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
