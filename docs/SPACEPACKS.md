# Spacepacks: FLOW's downloadable content

> **Status: 🔍 researched, not restored.** The client code survives intact in both
> builds (1.2.3 DLX and 1.2.6, identical logic). Every pack lived on Spaceware's server,
> which is gone. No pack, pack list or pack file has been found online or on a device.

The game advertises them in hints: *"Get additional content by downloading Spacepacks
from the Neocom."* and *"You should download Spacepacks to enhance the game."*
Settings has a **Spacepacks** page with **Delete Spacepacks**. The only pack-related
asset in the APKs is the icon `res/drawable/spacepack.png`.

## How it worked

### 1. The pack list: a Neocom page

The Neocom is FLOW's in-game web portal. The Spacepacks screen (1.2.3 `j/ef`, 1.2.6
`k/eh`) loads:

```
http://spaceware.3x6.de/flow/  +  neo/spacepacks?local=1
```

The base URL is `monkey/flow/l/a.a`. The meaning of `local=1` isn't clear from the
client. The server answered with a page in Spaceware's own XML UI markup, not HTML.
The page parser (1.2.3 `j/bh`, 1.2.6 `k/bg`) turns each `<spacepack>` element into a
pack widget (1.2.3 `j/ez`, 1.2.6 `k/fh`), which reads:

```xml
<spacepack id="…" name="…" desc="…" type="menu_song" size="…" version="…">
    <spacepackitem path="relative/or/http://absolute/file"/>
    …
</spacepack>
```

The widget shows **Download**, **Update** (when the server's `version` is newer than
the installed one) or **Uninstall**, "Downloading File n / m" progress, and the
errors "ERRENOUS ITEM!", ":-(" and "OUCH!".

### 2. Download and storage

Each `spacepackitem` path is fetched on a background thread (1.2.6 `k/fj` / `fk` /
`fl`). If the path doesn't start with `http`, it's taken as relative to the server
base. The file is streamed into the game's file cache, **SpaceCache**
(`c/b/i`, tracked by the `cache_item` table: id, url, path, type, size, version,
createdAt, validUntil, permanent). It uses external storage when mounted.

The SQLite database (`monkey/flow/c/g`) records installed packs:

```sql
CREATE TABLE spacepack (id VARCHAR(50) PRIMARY KEY, name VARCHAR(255) NOT NULL,
                        type VARCHAR(255) NOT NULL, size BIGINT NOT NULL, version INT NOT NULL);
CREATE TABLE spacepack_item (spacepack_id VARCHAR(50) NOT NULL, cache_item_id INTEGER NOT NULL,
                             path VARCHAR(1024) NOT NULL);
```

### 3. What packs were for: `menu_song`

The game reads exactly one pack type. At startup, `FlowActivity.e()` calls
`c/h.b("menu_song")`, collects the cached files of every installed `menu_song` pack,
picks one at random and plays it, looped, through `android.media.MediaPlayer`. The
log reads "Playing downloaded menu song …". Without any packs it logs "Playing default
menu song." No other type string is queried anywhere in either build.

## The rest of the Neocom, for context

All of these are relative to `http://spaceware.3x6.de/flow/`:

| Endpoint | Use |
|---|---|
| `neo/content?id=welcome` / `hyper` / `hyper_plain` / `wiki_pro_version` / `wiki_support_unlock` (1.2.3) / `wiki_space_coins` (1.2.6) | info pages |
| `neo/scores?a=dailyRanks&z=`, `neo/scores?a=medals[&d=±1]&z=` | online ranks and daily medals |
| `neo/achievements?z=`, `neo/achievements?a=purchase&id=` | achievements / purchases |
| `neo/stats`, `neo/stats?d=` | server stats |
| `neo/wallet?a=spend&value=` (1.2.6) | Space Coins |

`z=` carries the player's session / support id. 1.2.6 also contains a leftover
developer address, `http://192.168.2.107:8080/SpaceKitten2`, which looks like the
studio's internal server app on their LAN.

## Online traces

- FLOW was made by Stefan Mayr (Spaceware) and first released on 13 September 2012.
- **Wayback Machine, checked in full.** It holds 87 captures of `spaceware.3x6.de`
  and 176 of its later domain, `spacewarelabs.com`. **None is under `/flow/neo/`**, so
  no Spacepacks list, pack file or Neocom game page was ever archived. What survives:
  - the FLOW landing page (7 versions, 2013–2016), with the store text, a teaser
    (https://www.youtube.com/watch?v=d1-EV33lSYU) and a 1.2 preview video
    (http://youtu.be/xD6Pyecrr78). Its screenshots were not archived;
  - the 2013 page's "What's next?" list, which shows the plan behind Spacepacks: it
    wanted to *feature cool underground bands that release their stuff for free on
    the web*. It also lists continuing the story in another solar system, PvP / jam
    sessions, a level generator with web sharing, and a rewritten graphics engine;
  - the Spaceware news list, `neo/page?a=list&type=news` (2015–2016), served by the
    same Neocom system. Its 22 Feb 2013 entry: Spaceware "released the Neocom, that
    will replace slow and boring HTML content in cool apps like FLOW", the day FLOW
    1.2 shipped with its new menu. Other entries: 1.2.5 (12 Sep 2013: keyboard
    support, more free-to-play levels, a new planet for DLX), 1.2.6 (19 Jun 2014:
    Bird Plains). The DLX release was 30 Mar 2013;
  - three `flow/f?f=…` share links (all 404 by 2020), and the studio's other apps.
    The last homepage (2017) calls FLOW "still a gem" and lists Project VoidVR and
    the shelved Project Space Cloud.
- Store listings describe the online mode (world score comparison, daily medals, server
  stats). A 1.2.4b changelog lists "Bugfix for Neocom Images" and "Framerate Limiter".
  That limiter is the `sleepTime` throttle behind the 1.2.6 menu-speed bug, see
  [ORIGINAL-BUGS.md](ORIGINAL-BUGS.md).
- Nothing found online names an actual Spacepack or hosts a pack file. The packs
  were most likely free tracks by those featured bands, offered as menu music.

## What a revival would take

The client is complete, so packs could work again just by giving the game something
to download:

1. **A tiny replacement server** (or a local one in the APK), serving a
   `neo/spacepacks` page in the XML above and the item files. The base URL lives in
   one string (`monkey/flow/l/a`), so it can be pointed anywhere.
2. **New `menu_song` packs** work with no code changes: any audio format Android's
   MediaPlayer plays.
3. **New pack types** (drumkits, levels, …) would need new game code. Nothing in the
   client consumes anything but `menu_song`.
