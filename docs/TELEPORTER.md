# The Teleporter Level — Diagnosed, Not Recoverable

A full write-up of the one level that couldn't be revived, kept because the
investigation is the useful part.

## Symptom

Entering the **Teleporter** planet (internal id `beta2`) shows a red
**"LEVEL NOT AVAILABLE!"** instead of playing.

## The load path

`j/cj.smali`'s `run()` resolves the selected planet's level:

```
planet.b(index)              // f/t.b -> abstract a(I)
 -> f/o.a(I)                 // Teleporter's planet type
     Class.forName("spaceware.monkey.flow.g.c.ej")
       .getConstructors()[0]
       .newInstance(planet)
 -> new g/l(level, index)
 // any exception -> caught -> returns null -> "LEVEL NOT AVAILABLE!"
```

Teleporter is the **only** planet loaded by reflection; every other planet does a
direct `new g/c/<X>(...)`. Reflection is used precisely so a build that is *missing*
the class fails gracefully at runtime instead of refusing to verify at install time
— a textbook free/paid content split.

## Layer 1: the missing constructor

`g/c/ej.smali` was present (2,900+ lines of real level logic) but had **no
constructor at all**. `getConstructors()` returned an empty array, so `[0]` threw
`ArrayIndexOutOfBoundsException`, caught → `null`.

**Fix:** graft the constructor back. Every sibling level's ctor just calls the
`g/d` super ctor and lets the rest initialise lazily, so:

```smali
.method public constructor <init>(Lspaceware/monkey/flow/f/t;)V
    .locals 0
    invoke-direct {p0, p1}, Lspaceware/monkey/flow/g/d;-><init>(Lspaceware/monkey/flow/f/t;)V
    return-void
.end method
```

Verified statically that `ej`'s only abstract parent is `g/d` and `ej` implements
every one of `g/d`'s abstract methods, so with a constructor it is fully
instantiable. This got the load one stage further.

## Layer 2: the missing song (fatal)

With `ej` constructable, the next runtime error was:

```
java.lang.ClassNotFoundException: spaceware.monkey.flow.song.Step1
  at spaceware.monkey.flow.l.u.i   (forName "spaceware.monkey.flow.song." + name)
```

The **entire `spaceware/monkey/flow/song/` package is empty** — zero class files —
in *both* free builds (1.2.3 and 1.2.6). Teleporter's chart class `song.Step1`
simply does not exist in the APK. The self-contained free levels (Swamps `dy`, Beat
Conductor) keep their chart data inline and don't touch the `song.*` package at all;
only the gated levels load from it, and those classes were DLX-only.

## Verdict

**Not recoverable from any free build.** This isn't a code bug — it's absent paid
content. The audio loops (`song_step1_*.mp3`) are present in resources, but the class
that defines *when each note falls* is not, and a rhythm chart can't be
reconstructed from nothing.

The constructor graft (§ Layer 1) is kept in the patch reference because it is
correct and would be required the moment someone supplies the real `song.*` classes
from a DLX APK — but on its own it only moves the failure one stage later.

To actually play Teleporter you would need the **FLOW DELUXE** APK and to merge its
`spaceware.monkey.flow.song.*` classes (and any other stripped level ctors) into the
build.

## The 20 planets, by load type

- **Self-contained (playable in free builds):** the main-campaign and bonus planets
  whose level classes live in `g/c/*` and are instantiated directly.
- **Reflection/DLX (unplayable in free builds — data never shipped):** Teleporter,
  Ultra Funds, Electro Crash, and the other `song.*`-loaded planets.

Full list and story in [LEVELS.md](LEVELS.md).
