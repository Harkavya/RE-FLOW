# RE-FLOW roadmap

Where the project goes after the revival fixes. Order matters: each phase makes the
next one easier.

## Phase 1: Spacepacks again

Background: [docs/SPACEPACKS.md](docs/SPACEPACKS.md). The game's pack screen
(download, update, uninstall) is intact. Only the server is gone.

1. **Packs from GitHub**
   - A separate public repo (working name `Harkavya/FLOW-Spacepacks`): one folder
     per pack, each with a small manifest (id, name, author, description, type,
     version) and its files.
   - People submit packs by pull request. A GitHub Action validates each pack and
     regenerates the pack list the game reads, so nobody hand-edits the index.
   - Point the game's single server string (`monkey/flow/l/a`) at the repo's raw
     URL. Pack files download straight from GitHub.
   - Patch the Neocom request so `?id=…` style URLs map to plain file paths. Static
     hosting ignores query strings. This also lets the old welcome / wiki pages
     come back as static files. Scores and medals stay offline.
   - Unknown to solve first: the Neocom page format. No real pack page survives, so
     rebuild it from the game's page parser and test on device before going public.
2. **Local import**
   - Proposed pack file: one zip (`.flowpack`) with the same manifest plus files.
   - The game scans a `FLOW/Spacepacks` folder on the phone at startup and registers
     what it finds, the same way it registers downloaded packs.
   - Later, optionally: an in-game "Import" button using Android's file picker.
3. **Pack types**
   - `menu_song` works from day one, since it's the only type the game consumes.
   - New types (drumkits, backgrounds, **levels**) need new code each.
   - Music packs must be shareable (free / Creative Commons tracks), in the spirit
     of Spaceware's own plan to feature free underground bands.

Open decisions: the pack repo's name, both builds or one (the pack code is the same
in both), and the `.flowpack` format.

## Phase 2: Ultra Funds

Rebuild the 1.2.5 DLX level from what survives in 1.2.6: the real script (26
dialogue lines and goal "Rescue the employees"), the unused bank / money-slave /
evil-boat art, and the orphan `song_rock2` loops (24 loops, 120 BPM, 2 bars each).
The chart and the original Electro song are lost, so this is a faithful rebuild,
not a restoration.

## Phase 3: Level generator / creator

Build on the Teleporter tooling (`tools/teleporter`: chart simulator, generator,
verifier, loop grid) to create playable levels from loops and a script. Output:
levels installable as `level` Spacepacks once that type exists.

## Phase 4: A new solar system

Continue the story in another solar system, as Spaceware's own 2013 "What's next?"
list wanted. Story sessions, then levels built with the creator.
