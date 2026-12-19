# Teleporter chart tooling

These scripts were used to rebuild the Teleporter level's song chart. You don't need
them to *apply* the restoration (that's `patches/restore_teleporter.py`). They're
here so the work can be checked, reproduced or improved, for example to tweak the tap
patterns.

| Script | What it does |
|---|---|
| `chartsim.py` | Symbolic smali interpreter. Executes a song class's chart-building `a()V` and prints the chart (sections, 3-difficulty patterns, loop schedulers) as JSON. Runs all 14 original charts. |
| `loopgrid.py` | Audio analysis. Decodes loops with ffmpeg and prints per-16th-step onset grids (low/mid/high bands), loudness and brightness at a given BPM. Needs `ffmpeg` and `numpy`. |
| `gen_step1.py` | Generates `song/Step1.smali` and `l/Step1Chart.smali` from the `CHART_SPEC` table at the top of the file. **Edit the spec to change the chart.** |
| `verify_step1.py` | Round-trip check. Runs the generated chart back through `chartsim.py` and compares it to the spec. Also checks that every sound resource and every referenced class, field and method exists in the decoded game, and that registers stay in the 4-bit range. |

## Typical use

```bash
# dump an original chart, e.g. Psycho2 "Woods With Worms" (same 135 BPM)
python chartsim.py <decoded_1.2.3>/smali/spaceware/monkey/flow/l/t.smali

# analyse the Teleporter loops
python loopgrid.py 135 <decoded_1.2.3>/res/raw/song_step1_loop4_*.mp3

# regenerate + verify after editing CHART_SPEC
python gen_step1.py out
python verify_step1.py out <decoded_1.2.3>/smali
cp out/spaceware/monkey/flow/song/Step1.smali out/spaceware/monkey/flow/l/Step1Chart.smali ../../patches/teleporter/
```

## Pattern notation (in `CHART_SPEC`)

The 16 characters are 16 sixteenth-steps (one bar). `.` is a rest, a digit is a drum
pad, and `*` means pads 0 and 3 together. Spaceware's convention: pad 3 on the beat
(0, 8), pad 0 on the backbeat (4, 12), pads 1–2 for fills.
