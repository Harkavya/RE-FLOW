#!/usr/bin/env python3
"""
restore_teleporter.py  -  FLOW: A Space Drum Saga revival  (v1.2.3 DLX only)

Brings the "Teleporter" level (planet Beta2) back from the dead.

Spaceware's shipped 1.2.3 build still contains the level's code (g/c/ej + its
cutscene classes ek..ep), art, dialogue and all 24 "Step1" music loops, but three
pieces were stripped:
  * the song/chart class  spaceware.monkey.flow.song.Step1   (loaded by reflection)
  * the level's constructor (ej had none at all -> "LEVEL NOT AVAILABLE!")
  * the level's goal class ("Teleport to the village")

This script:
  1. copies in the rebuilt classes from patches/teleporter/:
       song/Step1.smali         - the song (135 BPM, "Teleporter")
       l/Step1Chart.smali       - the rebuilt 7-section chart (see tools/teleporter)
       g/c/TeleporterGoal.smali - the level goal
  2. gives ej a constructor modelled on its sibling levels (Swamps dy, Beat
     Conductor eq) plus a tiny accessor the goal needs
  3. fixes an original Spaceware bug in ej's drawing code: it restored a canvas
     state it never saved (ignored by 2013 Android, an exception on Android 9+)

Usage:
    python restore_teleporter.py <decoded_1.2.3_dir>

Idempotent: safe to run twice. Preserves CRLF line endings.
"""

import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE / "teleporter"

EJ = "spaceware/monkey/flow/g/c/ej.smali"
COPIES = {
    "Step1.smali": "spaceware/monkey/flow/song/Step1.smali",
    "Step1Chart.smali": "spaceware/monkey/flow/l/Step1Chart.smali",
    "TeleporterGoal.smali": "spaceware/monkey/flow/g/c/TeleporterGoal.smali",
}

CTOR_SIG = ".method public constructor <init>(Lspaceware/monkey/flow/f/t;)V"

CTOR_AND_ACCESSOR = """.method public constructor <init>(Lspaceware/monkey/flow/f/t;)V
    .locals 6

    # Rebuilt (RE-FLOW): the original body was stripped. Mirrors the sibling
    # levels dy (Beta1, Swamps) and eq (Beta3, Beat Conductor).
    invoke-direct {p0, p1}, Lspaceware/monkey/flow/g/d;-><init>(Lspaceware/monkey/flow/f/t;)V

    const/high16 v0, 0x43070000    # 135.0f

    iput v0, p0, Lspaceware/monkey/flow/g/c/ej;->c:F

    new-instance v0, Lspaceware/monkey/flow/d/a;

    invoke-direct {v0}, Lspaceware/monkey/flow/d/a;-><init>()V

    iput-object v0, p0, Lspaceware/monkey/flow/g/c/ej;->d:Lspaceware/monkey/flow/d/j;

    const/4 v1, 0x0

    iput-boolean v1, v0, Lspaceware/monkey/flow/d/j;->d:Z

    new-instance v1, Lspaceware/monkey/flow/song/Step1;

    invoke-direct {v1, v0}, Lspaceware/monkey/flow/song/Step1;-><init>(Lspaceware/monkey/flow/d/j;)V

    iput-object v1, p0, Lspaceware/monkey/flow/g/c/ej;->e:Lspaceware/monkey/flow/l/k;

    const-wide/32 v1, 0x3e418

    iput-wide v1, p0, Lspaceware/monkey/flow/g/c/ej;->g:J

    const/4 v1, 0x0

    iput-boolean v1, p0, Lspaceware/monkey/flow/g/c/ej;->m:Z

    const/4 v1, 0x1

    iput-boolean v1, v0, Lspaceware/monkey/flow/d/j;->d:Z

    new-array v0, v1, [I

    sget v1, Lspaceware/monkey/flow/as;->song_trance2_fx_start6:I

    const/4 v2, 0x0

    aput v1, v0, v2

    iput-object v0, p0, Lspaceware/monkey/flow/g/c/ej;->k:[I

    const/4 v0, 0x0

    iput-boolean v0, p0, Lspaceware/monkey/flow/g/c/ej;->h:Z

    new-instance v0, Lspaceware/monkey/flow/g/c/TeleporterGoal;

    sget v3, Lspaceware/monkey/flow/at;->planet_beta2_goal1:I

    const v4, 0x2bf20

    const v5, 0x38270

    move-object v1, p0

    move-object v2, p0

    invoke-direct/range {v0 .. v5}, Lspaceware/monkey/flow/g/c/TeleporterGoal;-><init>(Lspaceware/monkey/flow/g/c/ej;Lspaceware/monkey/flow/g/d;III)V

    const/4 v1, 0x2

    new-array v1, v1, [Lspaceware/monkey/flow/g/ai;

    const/4 v2, 0x0

    aput-object v0, v1, v2

    const/4 v2, 0x1

    aput-object v0, v1, v2

    iput-object v1, p0, Lspaceware/monkey/flow/g/c/ej;->i:[Lspaceware/monkey/flow/g/ai;

    return-void
.end method

.method static synthetic d(Lspaceware/monkey/flow/g/c/ej;)Z
    .locals 1

    iget-boolean v0, p0, Lspaceware/monkey/flow/g/c/ej;->K:Z

    return v0
.end method
"""

FIELD_LINE = ".field private RFsave:I"

SAVE_OLD = "    invoke-virtual/range {p1 .. p1}, Landroid/graphics/Canvas;->save()I\n\n    move-object/from16 v0, p0\n"
SAVE_NEW = ("    invoke-virtual/range {p1 .. p1}, Landroid/graphics/Canvas;->save()I\n\n"
            "    move-result v5\n\n"
            "    move-object/from16 v0, p0\n\n"
            "    iput v5, v0, Lspaceware/monkey/flow/g/c/ej;->RFsave:I\n\n"
            "    move-object/from16 v0, p0\n")

RESTORE_OLD = "    if-eqz v0, :cond_0\n\n    invoke-virtual {p1}, Landroid/graphics/Canvas;->restore()V\n"
RESTORE_NEW = ("    if-eqz v0, :cond_0\n\n"
               "    # RE-FLOW fix: only undo a save that a(Canvas) really made this frame.\n"
               "    # Old Android ignored the unmatched restore; Android 9+ throws and drops the frame.\n"
               "    iget v0, p0, Lspaceware/monkey/flow/g/c/ej;->RFsave:I\n\n"
               "    if-lez v0, :rf_no_restore\n\n"
               "    invoke-virtual {p1, v0}, Landroid/graphics/Canvas;->restoreToCount(I)V\n\n"
               "    iput v1, p0, Lspaceware/monkey/flow/g/c/ej;->RFsave:I\n\n"
               "    :rf_no_restore\n")


def die(msg):
    print("restore_teleporter: ERROR: " + msg)
    sys.exit(1)


def find_smali_root(root: pathlib.Path) -> pathlib.Path:
    for d in sorted(root.glob("smali*")):
        if (d / EJ).exists():
            return d
    die(f"{EJ} not found under {root}/smali*  (is this a decoded v1.2.3 DLX APK?)")


def patch_ej(text: str) -> tuple[str, list[str]]:
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    done = []

    # 1. bookkeeping field for the save/restore fix
    if FIELD_LINE not in t:
        anchor = t.index("\n.field ") + 1
        t = t[:anchor] + FIELD_LINE + "\n\n" + t[anchor:]
        done.append("added RFsave field")

    # 2. constructor + goal accessor
    if "TeleporterGoal" not in t:
        if CTOR_SIG in t:  # an earlier minimal graft (old SMALI_PATCHES.md section D) -> replace it
            s = t.index(CTOR_SIG)
            e = t.index(".end method", s) + len(".end method\n")
            t = t[:s] + CTOR_AND_ACCESSOR + t[e:]
            done.append("replaced minimal constructor with full one")
        else:
            anchor = t.index("# direct methods\n") + len("# direct methods\n")
            t = t[:anchor] + CTOR_AND_ACCESSOR + "\n" + t[anchor:]
            done.append("added constructor")

    # 3. canvas save/restore pairing
    if "->RFsave:I\n\n    move-object/from16 v0, p0" not in t:
        if t.count(SAVE_OLD) != 1:
            die("could not find ej's canvas save() site - unexpected ej.smali")
        t = t.replace(SAVE_OLD, SAVE_NEW)
        done.append("recorded canvas save")
    if ":rf_no_restore" not in t:
        if t.count(RESTORE_OLD) != 1:
            die("could not find ej's canvas restore() site - unexpected ej.smali")
        t = t.replace(RESTORE_OLD, RESTORE_NEW)
        done.append("guarded canvas restore")

    return t.replace("\n", nl), done


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    root = pathlib.Path(sys.argv[1])
    if not (root / "res/raw/song_step1_loop1_1a.mp3").exists():
        die("res/raw/song_step1_* not found - Teleporter's music only survives in v1.2.3 DLX")
    smali = find_smali_root(root)

    for src, rel in COPIES.items():
        dst = smali / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        data = (ASSETS / src).read_bytes()
        if not dst.exists() or dst.read_bytes() != data:
            dst.write_bytes(data)
            print(f"  + {rel}")

    ej = smali / EJ
    new, done = patch_ej(ej.read_bytes().decode("utf-8"))
    if done:
        ej.write_bytes(new.encode("utf-8"))
    for d in done:
        print(f"  ~ ej.smali: {d}")
    print("restore_teleporter: OK" + ("" if done else " (already applied)"))


if __name__ == "__main__":
    main()
