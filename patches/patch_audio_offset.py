#!/usr/bin/env python3
"""RE-FLOW patch: audio offset (latency compensation) with two profiles.

Works on a decoded (apktool) FLOW build, 1.2.3 DLX or 1.2.6.

Why
  FLOW judges a tap against the moment it *scheduled* a note. Through Bluetooth
  the music is heard 150-250 ms after that, so playing in time to what you hear
  is judged late.

What it does
  Settings > Drumming gets two swipe rows, saved in FLOW's own settings database;
  the one in use follows the connected audio device:
    Bluetooth      automatic: the delay Android reports for the output the game's
                   own sounds play on, minus LEAD, asked every 2 s while the
                   game is open, plus a -300..+150 ms fine-tune
                   (never below 0 ms in total)
    Speaker/Wired  a fixed -100..+400 ms
  AudioManager.getOutputLatency() is not usable for this: it answers for the
  slower deep-buffer output (349 ms on a OnePlus 13 with AirPods) while SoundPool
  plays on the primary one (281 ms). So an idle AudioTrack is opened the way
  SoundPool opens its own, and asked instead. LEAD is the difference between that
  report and the offset that felt right by ear on the same phone (240 ms).
  The report follows the sound: while scrcpy forwards it to a PC, Bluetooth is
  still connected but the delay is small, and so is the offset.
  If Android gives no usable answer (0 or over 940 ms) the last good one is
  kept; before the first one, 240 ms. Changes are logged as "ReflowAudio".

  The judge then works on a clock that runs "offset" ms behind:
    - a tap counts as made at (tap time - offset)
    - the missed-note sweep waits "offset" ms longer
    - a tap is matched against the pattern that was playing at that earlier
      moment, so notes at the end of a bar are not lost when the engine has
      already moved on to the next one
  The notes on screen follow along: the cards, the white flash and the number on a
  pad come "offset" ms later, so a card lands when its beat is heard and when a tap
  on it is perfect. Drum sounds the game plays itself are not delayed.
  The pad's own tap time is left alone (it also drives the pad animation and the
  flam / roll detection). With an offset of 0 every helper returns exactly what
  the original code used.

  Needs patch_bt_headphones.py to have run first (it uses ReflowHeadphones).

Idempotent. Everything is prepared in memory first, so a build that does not
match is left untouched; each file is then written to a temp copy and swapped in.

Usage: python3 patch_audio_offset.py <decoded-apk-dir>
"""
import os
import re
import sys

LO, HI, STEP = -100, 400, 10        # speaker / wired
LEAD = 40                            # report minus what feels on the beat
TRIM_LO, TRIM_HI = -300, 150         # Bluetooth fine-tune; low enough to reach 0 ms

BUILDS = {
    # pattern package, settings screen, its container field, and FLOW's widgets
    "123": dict(N="l", SCREEN="j/eh", BOX="O", UI="Lspaceware/b/e/f/", CAR="n", TXT="v",
                PANE="t", LISTENER="Lspaceware/b/e/e/a/b;"),
    "126": dict(N="m", SCREEN="k/ej", BOX="Q", UI="Lspaceware/c/e/g/", CAR="m", TXT="u",
                PANE="s", LISTENER="Lspaceware/c/e/f/a/b;"),
}

AUDIO = r""".class public final Lspaceware/monkey/flow/ReflowAudio;
.super Ljava/lang/Object;
.source "ReflowAudio.java"

# RE-FLOW (patch_audio_offset.py): audio offset for the judge.


# static fields
.field public static volatile bt:Z

# Bluetooth: what Android reports, and the player's fine-tune on top
.field public static volatile auto:I = 0xf0

.field public static volatile msBt:I

.field public static volatile msOut:I

.field public static volatile off:I

.field private static watcher:Ljava/lang/Object;


# direct methods
.method public static key(I)Ljava/lang/String;
    .locals 1

    if-nez p0, :cond_out

    const-string v0, "reflowBluetoothTrim"

    return-object v0

    :cond_out
    const-string v0, "reflowOffsetSpeaker"

    return-object v0
.end method

# the range a settings row can show: profile (0 Bluetooth, 1 speaker/wired)
.method public static lo(I)I
    .locals 1

    if-nez p0, :cond_out

    const/16 v0, @TRIMLO@

    return v0

    :cond_out
    const/16 v0, @LO@

    return v0
.end method

.method public static hi(I)I
    .locals 1

    if-nez p0, :cond_out

    const/16 v0, @TRIMHI@

    return v0

    :cond_out
    const/16 v0, @HI@

    return v0
.end method

# the saved value of a profile, kept inside its range
.method private static load(I)I
    .locals 2

    invoke-static {p0}, Lspaceware/monkey/flow/ReflowAudio;->key(I)Ljava/lang/String;

    move-result-object v0

    const/4 v1, 0x0

    invoke-static {v0, v1}, Lspaceware/monkey/flow/c/a;->a(Ljava/lang/String;I)I

    move-result v0

    invoke-static {p0}, Lspaceware/monkey/flow/ReflowAudio;->lo(I)I

    move-result v1

    invoke-static {v0, v1}, Ljava/lang/Math;->max(II)I

    move-result v0

    invoke-static {p0}, Lspaceware/monkey/flow/ReflowAudio;->hi(I)I

    move-result v1

    invoke-static {v0, v1}, Ljava/lang/Math;->min(II)I

    move-result v0

    div-int/lit8 v0, v0, @STEP@

    mul-int/lit8 v0, v0, @STEP@

    return v0
.end method

# a new delay report from Android (ReflowLatency)
.method public static report(I)V
    .locals 3

    sget v0, Lspaceware/monkey/flow/ReflowAudio;->auto:I

    sub-int v0, p0, v0

    invoke-static {v0}, Ljava/lang/Math;->abs(I)I

    move-result v0

    # ignore small wobbles, they would make the cards jitter
    const/16 v1, 0x8

    if-lt v0, v1, :cond_same

    sput p0, Lspaceware/monkey/flow/ReflowAudio;->auto:I

    invoke-static {}, Lspaceware/monkey/flow/ReflowAudio;->apply()V

    :cond_same
    return-void
.end method

# Bluetooth: Android's report plus a fine-tune, never below 0
.method public static total(I)I
    .locals 1

    sget v0, Lspaceware/monkey/flow/ReflowAudio;->auto:I

    add-int/2addr p0, v0

    const/4 v0, 0x0

    invoke-static {p0, v0}, Ljava/lang/Math;->max(II)I

    move-result v0

    return v0
.end method

.method private static apply()V
    .locals 2

    sget-boolean v0, Lspaceware/monkey/flow/ReflowAudio;->bt:Z

    if-eqz v0, :cond_out

    sget v0, Lspaceware/monkey/flow/ReflowAudio;->msBt:I

    invoke-static {v0}, Lspaceware/monkey/flow/ReflowAudio;->total(I)I

    move-result v0

    goto :goto_set

    :cond_out
    sget v0, Lspaceware/monkey/flow/ReflowAudio;->msOut:I

    :goto_set
    sput v0, Lspaceware/monkey/flow/ReflowAudio;->off:I

    return-void
.end method

# which profile is active (called when an audio device comes or goes)
.method public static route(Landroid/content/Context;)V
    .locals 1

    invoke-static {p0}, Lspaceware/reflow/ReflowHeadphones;->bt(Landroid/content/Context;)Z

    move-result v0

    sput-boolean v0, Lspaceware/monkey/flow/ReflowAudio;->bt:Z

    invoke-static {}, Lspaceware/monkey/flow/ReflowAudio;->apply()V

    return-void
.end method

# Activity.onResume: load the saved offsets and watch the audio devices
.method public static init(Landroid/content/Context;)V
    .locals 2

    const/4 v0, 0x0

    invoke-static {v0}, Lspaceware/monkey/flow/ReflowAudio;->load(I)I

    move-result v1

    sput v1, Lspaceware/monkey/flow/ReflowAudio;->msBt:I

    const/4 v0, 0x1

    invoke-static {v0}, Lspaceware/monkey/flow/ReflowAudio;->load(I)I

    move-result v1

    sput v1, Lspaceware/monkey/flow/ReflowAudio;->msOut:I

    invoke-static {p0}, Lspaceware/monkey/flow/ReflowAudio;->route(Landroid/content/Context;)V

    invoke-static {}, Lspaceware/monkey/flow/ReflowLatency;->begin()V

    sget v0, Landroid/os/Build$VERSION;->SDK_INT:I

    const/16 v1, 0x17

    if-lt v0, v1, :cond_done

    sget-object v0, Lspaceware/monkey/flow/ReflowAudio;->watcher:Ljava/lang/Object;

    if-nez v0, :cond_done

    invoke-virtual {p0}, Landroid/content/Context;->getApplicationContext()Landroid/content/Context;

    move-result-object v0

    invoke-static {v0}, Lspaceware/monkey/flow/ReflowAudioWatcher;->start(Landroid/content/Context;)Ljava/lang/Object;

    move-result-object v0

    sput-object v0, Lspaceware/monkey/flow/ReflowAudio;->watcher:Ljava/lang/Object;

    :cond_done
    return-void
.end method

.method public static get(I)I
    .locals 1

    if-nez p0, :cond_out

    sget v0, Lspaceware/monkey/flow/ReflowAudio;->msBt:I

    return v0

    :cond_out
    sget v0, Lspaceware/monkey/flow/ReflowAudio;->msOut:I

    return v0
.end method

# from the settings rows: profile (0 Bluetooth, 1 speaker/wired), milliseconds
.method public static set(II)V
    .locals 1

    if-nez p0, :cond_out

    sput p1, Lspaceware/monkey/flow/ReflowAudio;->msBt:I

    goto :goto_save

    :cond_out
    sput p1, Lspaceware/monkey/flow/ReflowAudio;->msOut:I

    :goto_save
    invoke-static {}, Lspaceware/monkey/flow/ReflowAudio;->apply()V

    invoke-static {p0}, Lspaceware/monkey/flow/ReflowAudio;->key(I)Ljava/lang/String;

    move-result-object v0

    invoke-static {v0, p1}, Lspaceware/monkey/flow/c/a;->b(Ljava/lang/String;I)V

    return-void
.end method

# a clock reading, moved back by the offset
.method public static shift(J)J
    .locals 2

    sget v0, Lspaceware/monkey/flow/ReflowAudio;->off:I

    int-to-long v0, v0

    sub-long/2addr p0, v0

    return-wide p0
.end method

# the moment the player meant to hit this pad
.method public static tap(Lspaceware/monkey/flow/d/h;)J
    .locals 2

    iget-wide v0, p0, Lspaceware/monkey/flow/d/h;->m:J

    invoke-static {v0, v1}, Lspaceware/monkey/flow/ReflowAudio;->shift(J)J

    move-result-wide v0

    return-wide v0
.end method

# the song step that was next at a moment (the clock counts steps the same way)
.method public static stepAt(Lspaceware/monkey/flow/g/h;J)I
    .locals 6

    invoke-virtual {p0}, Lspaceware/monkey/flow/g/h;->c()F

    move-result v4

    const/4 v0, 0x0

    cmpg-float v1, v4, v0

    if-gtz v1, :cond_run

    return v0

    :cond_run
    invoke-virtual {p0, v0}, Lspaceware/monkey/flow/g/h;->b(I)J

    move-result-wide v0

    sub-long v0, p1, v0

    long-to-double v0, v0

    float-to-double v2, v4

    div-double/2addr v0, v2

    invoke-static {v0, v1}, Ljava/lang/Math;->floor(D)D

    move-result-wide v0

    double-to-int v0, v0

    add-int/lit8 v0, v0, 0x1

    # a step starts on a whole millisecond: same rounding as the clock itself
    invoke-virtual {p0, v0}, Lspaceware/monkey/flow/g/h;->b(I)J

    move-result-wide v1

    cmp-long v1, v1, p1

    if-gtz v1, :cond_exact

    add-int/lit8 v0, v0, 0x1

    :cond_exact
    const/4 v1, 0x0

    invoke-static {v0, v1}, Ljava/lang/Math;->max(II)I

    move-result v0

    return v0
.end method

# the pattern that was playing at a moment: the current one, the one before it if
# that moment is before the current pattern's first step, or (negative offset) the
# next one if it is after that one's first step
.method public static patternAt(Lspaceware/monkey/flow/g/e;J)Lspaceware/monkey/flow/@N@/a;
    .locals 4

    iget-object v0, p0, Lspaceware/monkey/flow/g/e;->a:Lspaceware/monkey/flow/@N@/a;

    if-eqz v0, :cond_cur

    sget v1, Lspaceware/monkey/flow/ReflowAudio;->off:I

    if-eqz v1, :cond_cur

    if-ltz v1, :cond_early

    iget-object v1, p0, Lspaceware/monkey/flow/g/e;->rfPrev:Lspaceware/monkey/flow/@N@/a;

    if-eqz v1, :cond_cur

    iget v2, v1, Lspaceware/monkey/flow/@N@/a;->a:I

    iget v3, v1, Lspaceware/monkey/flow/@N@/a;->b:I

    add-int/2addr v2, v3

    iget v3, v0, Lspaceware/monkey/flow/@N@/a;->a:I

    if-ne v2, v3, :cond_cur

    invoke-static {p0, v3}, Lspaceware/monkey/flow/ReflowAudio;->start(Lspaceware/monkey/flow/g/e;I)J

    move-result-wide v2

    cmp-long v2, p1, v2

    if-gez v2, :cond_cur

    return-object v1

    :cond_early
    iget-object v1, v0, Lspaceware/monkey/flow/@N@/a;->f:Lspaceware/monkey/flow/@N@/a;

    if-eqz v1, :cond_cur

    iget v3, v1, Lspaceware/monkey/flow/@N@/a;->a:I

    invoke-static {p0, v3}, Lspaceware/monkey/flow/ReflowAudio;->start(Lspaceware/monkey/flow/g/e;I)J

    move-result-wide v2

    cmp-long v2, p1, v2

    if-ltz v2, :cond_cur

    return-object v1

    :cond_cur
    return-object v0
.end method

.method private static start(Lspaceware/monkey/flow/g/e;I)J
    .locals 2

    iget-object v0, p0, Lspaceware/monkey/flow/g/e;->b:Lspaceware/monkey/flow/g/a;

    invoke-virtual {v0}, Lspaceware/monkey/flow/g/a;->u()Lspaceware/monkey/flow/g/h;

    move-result-object v0

    invoke-virtual {v0, p1}, Lspaceware/monkey/flow/g/h;->b(I)J

    move-result-wide v0

    return-wide v0
.end method

# the same two for a tap; with an offset of 0, exactly what the original code read
.method public static step(Lspaceware/monkey/flow/g/h;Lspaceware/monkey/flow/d/h;)I
    .locals 2

    sget v0, Lspaceware/monkey/flow/ReflowAudio;->off:I

    if-nez v0, :cond_shift

    invoke-virtual {p0}, Lspaceware/monkey/flow/g/h;->d()I

    move-result v0

    return v0

    :cond_shift
    invoke-static {p1}, Lspaceware/monkey/flow/ReflowAudio;->tap(Lspaceware/monkey/flow/d/h;)J

    move-result-wide v0

    invoke-static {p0, v0, v1}, Lspaceware/monkey/flow/ReflowAudio;->stepAt(Lspaceware/monkey/flow/g/h;J)I

    move-result v0

    return v0
.end method

.method public static cur(Lspaceware/monkey/flow/g/e;Lspaceware/monkey/flow/d/h;)Lspaceware/monkey/flow/@N@/a;
    .locals 2

    invoke-static {p1}, Lspaceware/monkey/flow/ReflowAudio;->tap(Lspaceware/monkey/flow/d/h;)J

    move-result-wide v0

    invoke-static {p0, v0, v1}, Lspaceware/monkey/flow/ReflowAudio;->patternAt(Lspaceware/monkey/flow/g/e;J)Lspaceware/monkey/flow/@N@/a;

    move-result-object v0

    return-object v0
.end method
"""

CUE = r""".class public final Lspaceware/monkey/flow/ReflowCue;
.super Ljava/lang/Object;
.implements Ljava/lang/Runnable;
.source "ReflowCue.java"

# RE-FLOW (patch_audio_offset.py): the notes on screen follow the same offset as
# the judge. FLOW is played by the cards, so a card has to land when its beat is
# heard and when a tap on it counts as perfect.


# instance fields
.field private final kit:Lspaceware/monkey/flow/d/j;

.field private final pads:[Lspaceware/monkey/flow/d/h;

.field private final text:Ljava/lang/String;


# direct methods
.method private constructor <init>(Lspaceware/monkey/flow/d/j;[Lspaceware/monkey/flow/d/h;Ljava/lang/String;)V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lspaceware/monkey/flow/ReflowCue;->kit:Lspaceware/monkey/flow/d/j;

    iput-object p2, p0, Lspaceware/monkey/flow/ReflowCue;->pads:[Lspaceware/monkey/flow/d/h;

    iput-object p3, p0, Lspaceware/monkey/flow/ReflowCue;->text:Ljava/lang/String;

    return-void
.end method

# a note's moment has come: play its drum now, show it "offset" ms later
.method public static cue(Lspaceware/monkey/flow/d/j;[Lspaceware/monkey/flow/d/h;ZLjava/lang/String;)V
    .locals 6

    sget v5, Lspaceware/monkey/flow/ReflowAudio;->off:I

    if-gtz v5, :cond_later

    invoke-virtual {p0, p1, p2, p3}, Lspaceware/monkey/flow/d/j;->a([Lspaceware/monkey/flow/d/h;ZLjava/lang/String;)V

    return-void

    :cond_later
    if-eqz p2, :cond_show

    const/4 v0, 0x0

    :goto_pad
    array-length v1, p1

    if-ge v0, v1, :cond_show

    aget-object v1, p1, v0

    if-eqz v1, :cond_next

    sget-object v2, Lspaceware/monkey/a/f;->a:Lspaceware/monkey/a/f;

    iget-object v2, v2, Lspaceware/monkey/a/f;->e:Lspaceware/monkey/a/j;

    iget v3, v1, Lspaceware/monkey/flow/d/h;->d:I

    iget v1, v1, Lspaceware/monkey/flow/d/h;->e:F

    const/high16 v4, 0x3f000000    # 0.5f

    mul-float/2addr v1, v4

    invoke-virtual {v2, v3, v1}, Lspaceware/monkey/a/j;->a(IF)I

    :cond_next
    add-int/lit8 v0, v0, 0x1

    goto :goto_pad

    :cond_show
    new-instance v0, Lspaceware/monkey/flow/ReflowCue;

    invoke-direct {v0, p0, p1, p3}, Lspaceware/monkey/flow/ReflowCue;-><init>(Lspaceware/monkey/flow/d/j;[Lspaceware/monkey/flow/d/h;Ljava/lang/String;)V

    new-instance v1, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v2

    invoke-direct {v1, v2}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    int-to-long v2, v5

    invoke-virtual {v1, v0, v2, v3}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    return-void
.end method

# for the card renderer: what the judge calls "now"
.method public static now()J
    .locals 2

    invoke-static {}, Ljava/lang/System;->currentTimeMillis()J

    move-result-wide v0

    invoke-static {v0, v1}, Lspaceware/monkey/flow/ReflowAudio;->shift(J)J

    move-result-wide v0

    return-wide v0
.end method

.method public static pattern(Lspaceware/monkey/flow/g/e;)Lspaceware/monkey/flow/@N@/a;
    .locals 2

    invoke-static {}, Lspaceware/monkey/flow/ReflowCue;->now()J

    move-result-wide v0

    invoke-static {p0, v0, v1}, Lspaceware/monkey/flow/ReflowAudio;->patternAt(Lspaceware/monkey/flow/g/e;J)Lspaceware/monkey/flow/@N@/a;

    move-result-object v0

    return-object v0
.end method

# step within the bar (16 steps)
.method public static step(Lspaceware/monkey/flow/g/h;)I
    .locals 2

    sget v0, Lspaceware/monkey/flow/ReflowAudio;->off:I

    if-nez v0, :cond_shift

    invoke-virtual {p0}, Lspaceware/monkey/flow/g/h;->e()I

    move-result v0

    return v0

    :cond_shift
    invoke-static {}, Lspaceware/monkey/flow/ReflowCue;->now()J

    move-result-wide v0

    invoke-static {p0, v0, v1}, Lspaceware/monkey/flow/ReflowAudio;->stepAt(Lspaceware/monkey/flow/g/h;J)I

    move-result v0

    rem-int/lit8 v0, v0, 0x10

    return v0
.end method


# virtual methods
.method public run()V
    .locals 4

    :try_start
    iget-object v0, p0, Lspaceware/monkey/flow/ReflowCue;->kit:Lspaceware/monkey/flow/d/j;

    iget-object v1, p0, Lspaceware/monkey/flow/ReflowCue;->pads:[Lspaceware/monkey/flow/d/h;

    const/4 v2, 0x0

    iget-object v3, p0, Lspaceware/monkey/flow/ReflowCue;->text:Ljava/lang/String;

    invoke-virtual {v0, v1, v2, v3}, Lspaceware/monkey/flow/d/j;->a([Lspaceware/monkey/flow/d/h;ZLjava/lang/String;)V
    :try_end
    .catch Ljava/lang/RuntimeException; {:try_start .. :try_end} :catch_gone

    return-void

    # the level was closed in the meantime
    :catch_gone
    move-exception v0

    return-void
.end method
"""

LATENCY = r""".class public final Lspaceware/monkey/flow/ReflowLatency;
.super Ljava/lang/Thread;
.source "ReflowLatency.java"

# RE-FLOW (patch_audio_offset.py): while the game is open and Bluetooth is
# connected, ask Android every 2 seconds how late the game's own sounds are heard.


# static fields
.field private static volatile now:Lspaceware/monkey/flow/ReflowLatency;


# direct methods
.method private constructor <init>()V
    .locals 1

    const-string v0, "ReflowLatency"

    invoke-direct {p0, v0}, Ljava/lang/Thread;-><init>(Ljava/lang/String;)V

    const/4 v0, 0x1

    invoke-virtual {p0, v0}, Lspaceware/monkey/flow/ReflowLatency;->setDaemon(Z)V

    return-void
.end method

# needs Android 8 (API 26); older phones keep the fixed 240 ms plus fine-tune
.method public static begin()V
    .locals 2

    sget v0, Landroid/os/Build$VERSION;->SDK_INT:I

    const/16 v1, 0x1a

    if-lt v0, v1, :cond_done

    new-instance v0, Lspaceware/monkey/flow/ReflowLatency;

    invoke-direct {v0}, Lspaceware/monkey/flow/ReflowLatency;-><init>()V

    sput-object v0, Lspaceware/monkey/flow/ReflowLatency;->now:Lspaceware/monkey/flow/ReflowLatency;

    invoke-virtual {v0}, Lspaceware/monkey/flow/ReflowLatency;->start()V

    :cond_done
    return-void
.end method

# Activity.onPause: the running thread ends at its next turn
.method public static end()V
    .locals 1

    const/4 v0, 0x0

    sput-object v0, Lspaceware/monkey/flow/ReflowLatency;->now:Lspaceware/monkey/flow/ReflowLatency;

    return-void
.end method

# a track that is never played, opened like SoundPool's: 44.1 kHz, low latency.
# The low-latency request is what keeps it off the deep-buffer output.
.method private static open()Landroid/media/AudioTrack;
    .locals 5

    const v4, 0xac44

    const/16 v1, 0xc

    const/4 v2, 0x2

    invoke-static {v4, v1, v2}, Landroid/media/AudioTrack;->getMinBufferSize(III)I

    move-result v3

    new-instance v0, Landroid/media/AudioFormat$Builder;

    invoke-direct {v0}, Landroid/media/AudioFormat$Builder;-><init>()V

    invoke-virtual {v0, v4}, Landroid/media/AudioFormat$Builder;->setSampleRate(I)Landroid/media/AudioFormat$Builder;

    invoke-virtual {v0, v1}, Landroid/media/AudioFormat$Builder;->setChannelMask(I)Landroid/media/AudioFormat$Builder;

    invoke-virtual {v0, v2}, Landroid/media/AudioFormat$Builder;->setEncoding(I)Landroid/media/AudioFormat$Builder;

    invoke-virtual {v0}, Landroid/media/AudioFormat$Builder;->build()Landroid/media/AudioFormat;

    move-result-object v1

    new-instance v0, Landroid/media/AudioTrack$Builder;

    invoke-direct {v0}, Landroid/media/AudioTrack$Builder;-><init>()V

    invoke-virtual {v0, v1}, Landroid/media/AudioTrack$Builder;->setAudioFormat(Landroid/media/AudioFormat;)Landroid/media/AudioTrack$Builder;

    invoke-virtual {v0, v3}, Landroid/media/AudioTrack$Builder;->setBufferSizeInBytes(I)Landroid/media/AudioTrack$Builder;

    const/4 v1, 0x1

    invoke-virtual {v0, v1}, Landroid/media/AudioTrack$Builder;->setPerformanceMode(I)Landroid/media/AudioTrack$Builder;

    invoke-virtual {v0}, Landroid/media/AudioTrack$Builder;->build()Landroid/media/AudioTrack;

    move-result-object v0

    return-object v0
.end method


# virtual methods
.method public run()V
    .locals 10

    # v0 track, v8 last report, v9 getLatency()
    const/4 v0, 0x0

    const/4 v8, -0x1

    :try_start
    const-class v2, Landroid/media/AudioTrack;

    const-string v3, "getLatency"

    const/4 v4, 0x0

    new-array v5, v4, [Ljava/lang/Class;

    invoke-virtual {v2, v3, v5}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v9

    :goto_turn
    sget-object v2, Lspaceware/monkey/flow/ReflowLatency;->now:Lspaceware/monkey/flow/ReflowLatency;

    if-ne v2, p0, :cond_end

    sget-boolean v2, Lspaceware/monkey/flow/ReflowAudio;->bt:Z

    if-eqz v2, :cond_wait

    # a new track every time: an idle one keeps answering for the output it was
    # opened on, even after the sound has moved (e.g. to a PC through scrcpy)
    invoke-static {}, Lspaceware/monkey/flow/ReflowLatency;->open()Landroid/media/AudioTrack;

    move-result-object v0

    const/4 v4, 0x0

    new-array v5, v4, [Ljava/lang/Object;

    invoke-virtual {v9, v0, v5}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/Integer;

    invoke-virtual {v2}, Ljava/lang/Integer;->intValue()I

    move-result v2

    # the answer includes this track's own buffer: take it out again
    invoke-virtual {v0}, Landroid/media/AudioTrack;->getBufferCapacityInFrames()I

    move-result v3

    mul-int/lit16 v3, v3, 0x3e8

    invoke-virtual {v0}, Landroid/media/AudioTrack;->getSampleRate()I

    move-result v4

    div-int/2addr v3, v4

    sub-int/2addr v2, v3

    invoke-virtual {v0}, Landroid/media/AudioTrack;->release()V

    const/4 v0, 0x0

    if-eq v2, v8, :cond_wait

    move v8, v2

    new-instance v3, Ljava/lang/StringBuilder;

    const-string v4, "Android reports Bluetooth latency "

    invoke-direct {v3, v4}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v3, v2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    const-string v4, "ReflowAudio"

    invoke-static {v4, v3}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    if-lez v2, :cond_wait

    add-int/lit8 v2, v2, -@LEAD@

    const/4 v3, 0x0

    invoke-static {v2, v3}, Ljava/lang/Math;->max(II)I

    move-result v2

    const/16 v3, 0x384

    if-gt v2, v3, :cond_wait

    invoke-static {v2}, Lspaceware/monkey/flow/ReflowAudio;->report(I)V

    :cond_wait
    const-wide/16 v2, 0x7d0

    invoke-static {v2, v3}, Ljava/lang/Thread;->sleep(J)V

    goto :goto_turn

    :cond_end
    if-eqz v0, :cond_done

    invoke-virtual {v0}, Landroid/media/AudioTrack;->release()V
    :try_end
    .catch Ljava/lang/Throwable; {:try_start .. :try_end} :catch_all

    :cond_done
    return-void

    :catch_all
    move-exception v2

    const-string v3, "ReflowAudio"

    const-string v4, "no latency report from Android, keeping the last value"

    invoke-static {v3, v4, v2}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-void
.end method
"""

WATCHER = r""".class public final Lspaceware/monkey/flow/ReflowAudioWatcher;
.super Landroid/media/AudioDeviceCallback;
.source "ReflowAudioWatcher.java"

# RE-FLOW (patch_audio_offset.py): follow Bluetooth connecting / disconnecting.
# Only loaded on Android 6+ (API 23), where AudioDeviceCallback exists.


# instance fields
.field private final ctx:Landroid/content/Context;


# direct methods
.method private constructor <init>(Landroid/content/Context;)V
    .locals 0

    invoke-direct {p0}, Landroid/media/AudioDeviceCallback;-><init>()V

    iput-object p1, p0, Lspaceware/monkey/flow/ReflowAudioWatcher;->ctx:Landroid/content/Context;

    return-void
.end method

.method public static start(Landroid/content/Context;)Ljava/lang/Object;
    .locals 4

    const-string v0, "audio"

    invoke-virtual {p0, v0}, Landroid/content/Context;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/media/AudioManager;

    if-nez v0, :cond_am

    const/4 v0, 0x0

    return-object v0

    :cond_am
    new-instance v1, Lspaceware/monkey/flow/ReflowAudioWatcher;

    invoke-direct {v1, p0}, Lspaceware/monkey/flow/ReflowAudioWatcher;-><init>(Landroid/content/Context;)V

    new-instance v2, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v3

    invoke-direct {v2, v3}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    invoke-virtual {v0, v1, v2}, Landroid/media/AudioManager;->registerAudioDeviceCallback(Landroid/media/AudioDeviceCallback;Landroid/os/Handler;)V

    return-object v1
.end method


# virtual methods
.method public onAudioDevicesAdded([Landroid/media/AudioDeviceInfo;)V
    .locals 1

    iget-object v0, p0, Lspaceware/monkey/flow/ReflowAudioWatcher;->ctx:Landroid/content/Context;

    invoke-static {v0}, Lspaceware/monkey/flow/ReflowAudio;->route(Landroid/content/Context;)V

    return-void
.end method

.method public onAudioDevicesRemoved([Landroid/media/AudioDeviceInfo;)V
    .locals 1

    iget-object v0, p0, Lspaceware/monkey/flow/ReflowAudioWatcher;->ctx:Landroid/content/Context;

    invoke-static {v0}, Lspaceware/monkey/flow/ReflowAudio;->route(Landroid/content/Context;)V

    return-void
.end method
"""

ROW = r""".class public final Lspaceware/monkey/flow/ReflowAudioRow;
.super @LISTENER@
.source "ReflowAudioRow.java"

# RE-FLOW (patch_audio_offset.py): the two offset rows in Settings > Drumming,
# built the same way as FLOW's own "Visual Feedback" row above them.


# instance fields
.field private final which:I


# direct methods
.method private constructor <init>(I)V
    .locals 0

    invoke-direct {p0}, @LISTENER@-><init>()V

    iput p1, p0, Lspaceware/monkey/flow/ReflowAudioRow;->which:I

    return-void
.end method

.method private static label(II)Ljava/lang/String;
    .locals 2

    new-instance v0, Ljava/lang/StringBuilder;

    invoke-direct {v0}, Ljava/lang/StringBuilder;-><init>()V

    if-nez p0, :cond_out

    const-string v1, "Auto"

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    if-eqz p1, :cond_total

    const-string v1, " "

    goto :goto_name

    :cond_out
    const-string v1, ""

    :goto_name
    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    if-lez p1, :cond_sign

    const-string v1, "+"

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    :cond_sign
    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    if-nez p0, :cond_ms

    :cond_total
    const-string v1, " ("

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-static {p1}, Lspaceware/monkey/flow/ReflowAudio;->total(I)I

    move-result v1

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v1, " ms)"

    goto :goto_end

    :cond_ms
    const-string v1, " ms"

    :goto_end
    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    return-object v0
.end method

.method public static addAll(@PANE@F)V
    .locals 1

    const/4 v0, 0x0

    invoke-static {p0, p1, v0}, Lspaceware/monkey/flow/ReflowAudioRow;->add(@PANE@FI)V

    const/4 v0, 0x1

    invoke-static {p0, p1, v0}, Lspaceware/monkey/flow/ReflowAudioRow;->add(@PANE@FI)V

    return-void
.end method

.method private static add(@PANE@FI)V
    .locals 9

    new-instance v0, @CAR@

    invoke-direct {v0}, @CAR@-><init>()V

    if-nez p2, :cond_out

    const-string v1, "Audio Offset (Bluetooth)"

    goto :goto_title

    :cond_out
    const-string v1, "Audio Offset (Speaker/Wired)"

    :goto_title
    invoke-virtual {v0, v1}, @CAR@->a(Ljava/lang/String;)V

    invoke-virtual {p0}, @PANE@->p()@BOX@

    move-result-object v1

    invoke-virtual {v1, v0}, @BOX@->b(@VIEW@)V

    const v1, 0x3ee66666    # 0.45f

    invoke-virtual {v0, v1}, @CAR@->b(F)V

    const-string v1, "0.02s"

    const-string v2, "0s"

    const-string v3, "0.98w"

    new-instance v4, Ljava/lang/StringBuilder;

    invoke-direct {v4}, Ljava/lang/StringBuilder;-><init>()V

    const v5, 0x3f99999a    # 1.2f

    mul-float/2addr v5, p1

    invoke-virtual {v4, v5}, Ljava/lang/StringBuilder;->append(F)Ljava/lang/StringBuilder;

    const-string v5, "h"

    invoke-virtual {v4, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v4}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v4

    move-object v5, p0

    invoke-virtual/range {v0 .. v5}, @CAR@->a(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;@VIEW@)V

    invoke-static {p2}, Lspaceware/monkey/flow/ReflowAudio;->lo(I)I

    move-result v6

    :goto_item
    invoke-static {p2}, Lspaceware/monkey/flow/ReflowAudio;->hi(I)I

    move-result v7

    if-gt v6, v7, :cond_items

    new-instance v1, @TXT@

    invoke-direct {v1}, @TXT@-><init>()V

    const/4 v2, 0x1

    invoke-virtual {v1, v2}, @TXT@->d(Z)V

    invoke-static {p2, v6}, Lspaceware/monkey/flow/ReflowAudioRow;->label(II)Ljava/lang/String;

    move-result-object v2

    invoke-virtual {v1, v2}, @TXT@->b(Ljava/lang/String;)V

    sget-object v2, Landroid/graphics/Paint$Align;->CENTER:Landroid/graphics/Paint$Align;

    invoke-virtual {v1, v2}, @TXT@->a(Landroid/graphics/Paint$Align;)V

    invoke-static {v6}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v2

    invoke-virtual {v0, v2, v1}, @CAR@->a(Ljava/lang/Object;@VIEW@)V

    add-int/lit8 v6, v6, @STEP@

    goto :goto_item

    :cond_items
    invoke-static {p2}, Lspaceware/monkey/flow/ReflowAudio;->get(I)I

    move-result v1

    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;

    move-result-object v1

    invoke-virtual {v0, v1}, @CAR@->a(Ljava/lang/Object;)V

    new-instance v1, Lspaceware/monkey/flow/ReflowAudioRow;

    invoke-direct {v1, p2}, Lspaceware/monkey/flow/ReflowAudioRow;-><init>(I)V

    invoke-virtual {v0, v1}, @CAR@->a(@LISTENER@)V

    return-void
.end method


# virtual methods
.method public a(@VIEW@Ljava/lang/Object;)V
    .locals 2

    iget v0, p0, Lspaceware/monkey/flow/ReflowAudioRow;->which:I

    check-cast p2, Ljava/lang/Integer;

    invoke-virtual {p2}, Ljava/lang/Integer;->intValue()I

    move-result v1

    invoke-static {v0, v1}, Lspaceware/monkey/flow/ReflowAudio;->set(II)V

    return-void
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


def hexlit(n):
    return "-0x%x" % -n if n < 0 else "0x%x" % n


def swap(s, pattern, repl, count, what):
    s, n = re.subn(pattern, repl, s)
    if n != count:
        sys.exit("%s: expected %d place(s), found %d - nothing written" % (what, count, n))
    return s


def in_method(s, header, fn):
    i = s.find(header + "\n")
    if i < 0 or s.find(header + "\n", i + 1) >= 0:
        sys.exit("method not found (or not unique): %s - nothing written" % header)
    j = s.index(".end method", i)
    return s[:i] + fn(s[i:j]) + s[j:]


def main(root):
    sw = os.path.join(root, "smali", "spaceware")
    flow = os.path.join(sw, "monkey", "flow")
    kinds = [k for k, b in BUILDS.items()
             if os.path.exists(os.path.join(flow, b["SCREEN"] + ".smali"))
             and "settings_drum_feedback_text:I" in read(os.path.join(flow, b["SCREEN"] + ".smali"))[0]]
    if len(kinds) != 1:
        sys.exit("not a FLOW 1.2.3 / 1.2.6 build I know - nothing written")
    b = BUILDS[kinds[0]]
    if not os.path.exists(os.path.join(sw, "reflow", "ReflowHeadphones.smali")):
        sys.exit("run patch_bt_headphones.py first - nothing written")

    n, ui = b["N"], b["UI"]
    names = {"N": n, "LISTENER": b["LISTENER"], "CAR": ui + b["CAR"] + ";",
             "TXT": ui + b["TXT"] + ";", "PANE": ui + b["PANE"] + ";",
             "BOX": ui + "ag;", "VIEW": ui + "af;",
             "LO": hexlit(LO), "HI": hexlit(HI), "STEP": hexlit(STEP), "TRIMLO": hexlit(TRIM_LO), "TRIMHI": hexlit(TRIM_HI),
             "LEAD": hexlit(LEAD)}
    todo = []

    def helper(name, text):
        text = re.sub(r"@([A-Z]+)@", lambda m: names[m.group(1)], text)
        p = os.path.join(flow, name + ".smali")
        if not os.path.exists(p) or read(p)[0] != text:
            todo.append((p, text, False, "helper %s written" % name))

    helper("ReflowAudio", AUDIO)
    helper("ReflowCue", CUE)
    helper("ReflowLatency", LATENCY)
    helper("ReflowAudioWatcher", WATCHER)
    helper("ReflowAudioRow", ROW)

    A = "Lspaceware/monkey/flow/ReflowAudio;"
    PAD = "Lspaceware/monkey/flow/d/h;"
    E = "Lspaceware/monkey/flow/g/e;"
    PAT = "Lspaceware/monkey/flow/%s/a;" % n
    CLOCK = "Lspaceware/monkey/flow/g/h;"
    TAP = r"    iget-wide (v\d+), (p\d), " + re.escape(PAD) + "->m:J\n"

    def tap(m):
        return ("    invoke-static {%s}, %s->tap(%s)J\n\n    move-result-wide %s\n"
                % (m.group(2), A, PAD, m.group(1)))

    def step(m):
        return ("    invoke-static {%s, %s}, %s->step(%s%s)I\n\n    move-result %s\n"
                % (m.group(2), step.pad, A, CLOCK, PAD, m.group(1)))

    STEP_RE = r"    iget (v\d+), (v\d+), " + re.escape(CLOCK) + "->h:I\n"

    # 1. the judge: g/e
    p = os.path.join(flow, "g", "e.smali")
    s, cr = read(p)
    if A not in s:
        s = swap(s, r"(\.field public a:" + re.escape(PAT) + "\n)",
                 r"\1\n.field public volatile rfPrev:" + PAT + "\n", 1, "judge field")

        def cur(body, count, what):
            return swap(body, r"    iget-object (v\d+), p0, " + re.escape(E + "->a:" + PAT) + "\n",
                        lambda m: ("    invoke-static {p0, p1}, %s->cur(%s%s)%s\n\n"
                                   "    move-result-object %s\n" % (A, E, PAD, PAT, m.group(1))),
                        count, what)

        def free(body):      # pads that take any note near the beat
            body = cur(body, 6, "free-pad judge pattern")
            step.pad = "p1"
            body = swap(body, STEP_RE, step, 1, "free-pad judge step")
            return swap(body, TAP, tap, 2, "free-pad judge tap time")

        def exact(body):     # normal pads
            body = cur(body, 7, "judge pattern")
            return swap(body, TAP, tap, 2, "judge tap time")

        def rollover(body):  # remember the pattern that just ended
            old = ("    if-gt v1, v0, :cond_1\n\n"
                   "    iget-object v1, p0, %s->a:%s\n" % (E, PAT))
            if body.count(old) != 1:
                sys.exit("judge rollover not found - nothing written")
            return body.replace(old, old + "\n    iput-object v1, p0, %s->rfPrev:%s\n" % (E, PAT))

        def sweep(body):
            return swap(body, r"(    invoke-static \{\}, Ljava/lang/System;->currentTimeMillis\(\)J\n\n"
                              r"    move-result-wide v3\n)",
                        r"\1\n    invoke-static {v3, v4}, " + A + r"->shift(J)J\n\n    move-result-wide v3\n",
                        1, "missed-note sweep")

        s = in_method(s, ".method protected b(%s)V" % PAD, free)
        s = in_method(s, ".method protected c(%s)V" % PAD, exact)
        s = in_method(s, ".method public c()V", rollover)
        s = in_method(s, ".method public e()V", sweep)
        todo.append((p, s, cr, "judge g/e: taps, bar ends and the miss sweep use the offset"))

    # 2. the nearest-note search
    p = os.path.join(flow, n, "a.smali")
    s, cr = read(p)
    if A not in s:
        s = swap(s, TAP, tap, 1, "nearest-note search")
        todo.append((p, s, cr, "judge %s/a: nearest note uses the offset" % n))

    # 3. timing bonus for extra drumming
    p = os.path.join(flow, "g", "l.smali")
    s, cr = read(p)
    if A not in s:
        def bonus(body):
            step.pad = "p2"
            body = swap(body, STEP_RE, step, 1, "extra-hit bonus step")
            return swap(body, TAP, tap, 2, "extra-hit bonus tap time")
        s = in_method(s, ".method public c(%s%s)V" % (PAT, PAD), bonus)
        todo.append((p, s, cr, "extra-hit bonus g/l uses the offset"))

    # 3b. the notes on screen
    Q = "Lspaceware/monkey/flow/ReflowCue;"
    KIT = "Lspaceware/monkey/flow/d/j;"
    SHOW = "([%sZLjava/lang/String;)V" % PAD
    for name in ("e", "f"):
        p = os.path.join(flow, "g", name + ".smali")
        s, cr = next(((t[1], t[2]) for t in todo if t[0] == p), read(p))
        if Q not in s:
            s = swap(s, r"    invoke-virtual \{(v\d+), (v\d+), (v\d+), (v\d+)\}, " + re.escape(KIT + "->a" + SHOW) + "\n",
                     r"    invoke-static {\1, \2, \3, \4}, " + Q + "->cue(" + KIT + SHOW[1:].replace("\\", "") + "\n",
                     2, "note flash in g/" + name)
            todo[:] = [t for t in todo if t[0] != p] + [(p, s, cr, next((t[3] for t in todo if t[0] == p), "")
                                                         + "; " * any(t[0] == p for t in todo)
                                                         + "g/%s: note flashes follow the offset" % name)]
    p = os.path.join(flow, "d", "l.smali")
    s, cr = read(p)
    if Q not in s:
        s = swap(s, r"    iget-object (v\d+), (v\d+), " + re.escape(E + "->a:" + PAT) + "\n",
                 lambda m: "    invoke-static {%s}, %s->pattern(%s)%s\n\n    move-result-object %s\n"
                 % (m.group(2), Q, E, PAT, m.group(1)), 1, "cards: pattern")
        s = swap(s, r"    invoke-virtual \{(v\d+)\}, " + re.escape(CLOCK + "->e()I") + "\n",
                 r"    invoke-static {\1}, " + Q + "->step(" + CLOCK + ")I\n", 1, "cards: step")
        i = s.find("Ljava/lang/System;->currentTimeMillis()J\n")
        if i < 0 or not re.match(r"Ljava/lang/System;->currentTimeMillis\(\)J\n\n    move-result-wide v(14|8)\n", s[i:i + 90]):
            sys.exit("card clock not found - nothing written")
        s = s[:i] + Q + "->now()J" + s[i + len("Ljava/lang/System;->currentTimeMillis()J"):]
        todo.append((p, s, cr, "cards d/l follow the offset"))

    # 4. load on resume, stop on pause
    msg4 = ""
    p = os.path.join(sw, "monkey", "a", "g.smali")
    s, cr = read(p)
    if A not in s:
        def resume(body):
            if "HEADSET_PLUG" not in body or body.count("    return-void\n") != 1:
                sys.exit("onResume does not look as expected - nothing written")
            return body.replace("    return-void\n",
                                "    invoke-static {p0}, %s->init(Landroid/content/Context;)V\n\n"
                                "    return-void\n" % A)
        s = in_method(s, ".method public onResume()V", resume)
        msg4 = "onResume loads the offsets"
    END = "Lspaceware/monkey/flow/ReflowLatency;->end()V"
    if END not in s:
        def pause(body):
            if body.count("    return-void\n") != 1:
                sys.exit("onPause does not look as expected - nothing written")
            return body.replace("    return-void\n", "    invoke-static {}, %s\n\n    return-void\n" % END)
        s = in_method(s, ".method public onPause()V", pause)
        msg4 = (msg4 + "; " if msg4 else "") + "onPause stops the latency reports"
    if msg4:
        todo.append((p, s, cr, msg4))

    # 5. the settings rows, right after FLOW's "Visual Feedback" row
    p = os.path.join(flow, b["SCREEN"] + ".smali")
    s, cr = read(p)
    R = "Lspaceware/monkey/flow/ReflowAudioRow;"
    if R not in s:
        i = s.index("settings_drum_feedback_display_none:I")
        call = "->a(%s)V\n" % b["LISTENER"]
        j = s.index(call, i) + len(call)
        h = re.search(r"const v1, 0x3f99999a    # 1\.2f\n\n(?:    \.line \d+\n)?    mul-float/2addr v1, (v\d+)\n",
                      s[s.index("settings_drum_feedback_text:I"):i])
        if not h or "new-instance v0," not in s[j:j + 80] or s.find(R) >= 0:
            sys.exit("settings screen does not look as expected - nothing written")
        screen = "Lspaceware/monkey/flow/%s;" % b["SCREEN"]
        add = ("\n    iget-object v0, p0, %s->%s:%s\n\n"
               "    invoke-static {v0, %s}, %s->addAll(%sF)V\n"
               % (screen, b["BOX"], names["PANE"], h.group(1), R, names["PANE"]))
        s = s[:j] + add + s[j:]
        todo.append((p, s, cr, "settings screen %s: two offset rows" % b["SCREEN"]))

    for p, s, cr, msg in todo:
        write(p, s, cr)
        print(msg)
    if not todo:
        print("already patched, nothing to do")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
