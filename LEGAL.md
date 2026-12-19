# Legal & Redistribution Notes

**Not legal advice.** This is a good-faith summary to help you publish responsibly.

## What this repository contains

- **Original work:** patch scripts, smali diffs, build instructions, and analysis.
  These are authored by this project and are yours to license and publish.
- **No original game source code** is included. The patches describe *changes* to a
  game you supply yourself.
- **`patches/teleporter/*.smali`** are new code written by this project (a rebuilt
  song chart, constructor and goal for the Teleporter level). They reference the
  game's own resource and class names but contain no Spaceware code. The music they
  play comes from the APK you supply.

## About the game itself

FLOW – A Space Drum Saga and all of its code, assets, characters, music and story
are the copyright of the **original authors (Spaceware)**. A studio being defunct or
a game being "abandonware" does **not** remove copyright — "abandonware" has no
status in law, and copyright persists for decades regardless of whether the work is
still sold or the company still exists.

That means **redistributing the original APK (patched or not) is still
copyright distribution**, and it's a different act from publishing your own patches.

## Recommended: "bring your own APK"

The cleanest way to publish is to ship **only the patches and documentation**, and
have users supply their own copy of the game:

- Lowest legal exposure — you distribute only your own work.
- Users who own/obtain the APK apply the patches locally.
- This is how most ROM/game patch projects (e.g. IPS/xdelta patches) operate.

If you choose to also host the APK, understand that you'd be the one distributing a
copyrighted binary, and a rights-holder (or their successor) could object. The risk
is realistically low for a long-dead free game, but it is **not zero**, and it's
your call to make — not something to label "safe".

## Trademarks & attribution

- Don't present the project as official or endorsed by Spaceware.
- Credit the original developers clearly (the README does).
- Don't use the original studio/game logos as if they were yours.

## Suggested license for *your* work

Put your patches/docs under a permissive license (e.g. MIT) with a clear note that
it covers **only** the patch/documentation files, not the game. Example header:

> The contents of this repository (patches, scripts, documentation) are released
> under the MIT License. FLOW – A Space Drum Saga and all associated game assets
> remain the property of their original authors and are **not** covered by this
> license or included in this repository.

## Takedown courtesy

If anyone credibly claiming rights to the game asks you to take it down, do so
promptly. Preservation is a favour to the game, not a fight with its authors.
