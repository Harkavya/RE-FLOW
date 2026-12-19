# Levels, Story & Cheats

## The 20 planets

Internal id → in-game name, pulled from `res/values/strings.xml` (`planet_*_name`).

| # | Internal id | Name |
|---|---|---|
| 1 | `tutorial` | 50 Years In Hyperspace |
| 2 | `tutorial2` | Special Drums |
| 3 | `alpha1` | Liberty |
| 4 | `alpha2` | Twilight |
| 5 | `alpha3` | Gitmo |
| 6 | `alpha4` | Amiss |
| 7 | `alpha5` | Louise Boat Party |
| 8 | `alpha6` | Shiny Booty Bar |
| 9 | `fly1` | Asteroidfield |
| 10 | `fly2` | Asteroid Belt |
| 11 | `alpha7` | Sect Nutters? |
| 12 | `alpha8` | Le Big F**kup Of Accumulus |
| 13 | `beta1` | The Swamps Of Shimmer |
| 14 | `beta2` | **Teleporter** 🎉 *(restored in v1.2.3 DLX — see [TELEPORTER.md](TELEPORTER.md))* |
| 15 | `beta3` | The Beat Conductor |
| 16 | `alpha1b` | Ultra Funds |
| 17 | `alpha1c` | Bird Plains |
| 18 | `rescue1` | Ultrafunds |
| 19 | `phono2` | Trip Drive |
| 20 | `custom` | Simulator |

> Note: `alpha1b`/`alpha1c`/`rescue1` exist as strings but are new/partly-wired in
> v1.2.6; some are reflection/`song.*`-loaded and thus DLX-only (unplayable in free
> builds). `phono2` (Trip Drive) is self-contained and present in 1.2.3.

## Built-in cheat codes

Enter these as your **highscore name** (the game checks the entered name):

| Code | Effect |
|---|---|
| `CAPTAINCHEAT` | Unlocks all planets and special drums |
| `UNDERACHIEVER` | Grants all Simulator achievements |

Present in both 1.2.3 and 1.2.6. These are the developers' own cheats — the
[unlock patch](UNLOCK-COINS.md) is just the permanent version of `CAPTAINCHEAT`.

## Story (summary)

A tongue-in-cheek space opera about **drumming as rebellion** against a soulless
corporate-machine empire.

**Main arc — the Captain.** You wake from a 50-year hyperspace coma to find the
Ecstatica system ruled by "the machines" — robots who've conquered planet after
planet with computers, credit and cops, herding people into working camps. Their
bank/war-chest is a corporation literally called **Ultra Funds**. The one thing
machines can't grasp is rhythm — the **FLOW**, an ancient energy in all living
things, channelled through drums. You have the gift.

You answer a distress call on **Liberty** (pick up Leya), hunt down **Doctor Flow**
on **Twilight** (gain Kaos), and break him out of the prison planet **Gitmo**,
looting a guard-bot module that becomes the **Special Drums** — able to glitch
machine circuitry. You raid the central computer on **Amiss**, celebrate at the
**Louise Boat Party**, and recruit the hacker crew of **Hackbeard Celine** at the
**Shiny Booty Bar** to decrypt the looted data. It reveals a hidden **super
computer** in the asteroid belt that controls the whole system. You run the
**Asteroid Belt**, get shot down among the forgotten **Khyrim** tribe (the "Sect
Nutters"), whose shaman **Nora** keeps a prophecy of a drummer-hero. With no ship,
you rig archaic loudspeakers to beam your rhythm to **Accumulus** and drum it into
blowing itself up. The system is freed.

**Second arc — Evelyne Ether (unfinished).** The newer storyline the devs were still
building. **La Resistance** sends flowrider Evelyne to find the **Uko**, keepers of
the drum's ancient knowledge, in the **Swamps of Shimmer** — the level with the
worm (a "Chuka") that chases you until you ramp off a boulder (the exact crash this
project fixes). She finds the Uko, **teleports** to their village, and communes with
the mystical **Beat Conductor** — only for a vision to reveal the machines have
found the unfindable swamps. The tribe flees toward the Lair of the Chuka as machine
cops close in with *"Show mercy: disabled."* …and there it stops. The game itself
says the village is "still under construction" and asks players to wait for updates
that never came.

**Bonus levels.** *Bird Plains* (drum to attract the endangered "rhythm shagger";
mess up and they explode), *Ultra Funds / Ultrafunds* (raid the machine bank to
rescue its employees), *Asteroidfield* and *Trip Drive* (high-score runs), and the
*Simulator* sandbox (combine any unlocked drumkits, songs and modes).

The narrative text for even the never-shipped levels survives in
`res/values/strings.xml`, if you want to read the rest.
