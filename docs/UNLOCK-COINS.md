# Unlocking Coin/Support-Gated Levels (v1.2.6)

## The gate

v1.2.6 adds a currency the older build didn't have: **"support coins" / "Space
Coins"**, earned via Tapjoy offers or by posting a support link. Later planets show:

> *"Unlock for %d support coins or get FLOW DELUXE"*

## Why not just give infinite coins?

The coin balance is **server-backed**. The `"spacecoins"` value is read out of a
parsed server-response XML node (in `k/bg.smali`), not kept as a simple local
integer you can set to a billion. Patching that path is fragile and would fight the
networking code. So instead of faking the currency, patch the **lock**.

## The lock

The SQLite layer lives in `smali/spaceware/monkey/flow/c/`. The schema
(`c/g.smali`, `SQLiteOpenHelper`):

```sql
CREATE TABLE planet  (id VARCHAR PRIMARY KEY, unlocked INTEGER, supporterUnlocked INTEGER);
CREATE TABLE song    (id VARCHAR PRIMARY KEY, unlocked INTEGER);
CREATE TABLE drumkit (id VARCHAR PRIMARY KEY, unlocked INTEGER);
```

Record classes and their stored booleans:

| Class | Record | Fields | `a()Z` returns |
|---|---|---|---|
| `c/d` | planet | `b:Z` = unlocked, `c:Z` = supporterUnlocked | `b` (unlocked) |
| `c/f` | song | `b:Z` = unlocked | `b` |
| `c/b` | drumkit | `b:Z` = unlocked | `b` |

Static analysis showed the planet gate reads **only `c/d.a()Z`** (there's no getter
for the `supporterUnlocked` field that's actually used in the lock decision). So the
unlock decision collapses to these three `a()Z` getters.

## The fix

Force each getter to return `true`:

```smali
.method public a()Z
    .locals 1
    const/4 v0, 0x1
    return v0
.end method
```

applied to `c/b.smali`, `c/d.smali`, `c/f.smali`. Now every planet, song and drumkit
reports as unlocked → all self-contained content is free.

Automated by [`patches/unlock_all_levels.py`](../patches/unlock_all_levels.py); exact
smali in [SMALI_PATCHES.md §C](../patches/SMALI_PATCHES.md#c-unlock-all-levels-v126--automated-by-unlock_all_levelspy).

## What this does *not* unlock

The DLX reflection-loaded levels — **Teleporter**, **Ultra Funds**, **Electro
Crash** — still fail, because their level/chart classes (`spaceware.monkey.flow.song.*`)
were never shipped in any free build. The lock isn't what's stopping them; the data
simply isn't there. (Teleporter *can* be restored from v1.2.3 DLX, which still has
its music. See [TELEPORTER.md](TELEPORTER.md).)

## The coin wallet itself — fixing the "5 coins then limbo"

Unlocking levels isn't the whole story. In-game you also start with a tiny coin
balance (≈5) that, once spent, sends you to a "get more coins" flow that hits
Spaceware's **dead server** and dumps you in a network-error limbo.

The wallet is `spaceware/monkey/flow/bk.smali`:

| Member | Meaning |
|---|---|
| `a:I` | coins from the support link |
| `b:I` | coins from Tapjoy |
| `c()I` | returns `a + b` — the balance (HUD + the pre-spend check both call it) |
| `a(I)Z` | "spend N" — deducts, then calls `b()` → `neo/wallet?a=spend&…` on the server |
| `b()V` | the dead-server sync — reachable **only** via the spend path |

The catch: the *act of spending* is the dead-server call, so a literal
"count down, reset at 1" scheme can't avoid the limbo. The clean fix is to make
the balance effectively infinite and short-circuit spends:

```smali
c()I  -> const/16 v0, 0x2710 / return v0   # always 10000
a(I)Z -> const/4  v0, 0x1    / return v0   # spend always succeeds, b() never runs
```

Result: the HUD always shows ~10000 coins, every spend silently succeeds, and the
wallet never contacts the (dead) server — no more limbo. Automated alongside the
unlock in [`patches/unlock_all_levels.py`](../patches/unlock_all_levels.py); exact
smali in [SMALI_PATCHES.md §C2](../patches/SMALI_PATCHES.md#c2-unlimited-coins-v126--automated-by-unlock_all_levelspy).

## Bonus: the game's own cheat

Even without patching, FLOW has a built-in developer cheat — enter **`CAPTAINCHEAT`**
as your highscore name to unlock all planets and special drums (and **`UNDERACHIEVER`**
for all Simulator achievements). See [LEVELS.md](LEVELS.md). The patch above is just
the permanent, no-typing version of the same outcome.
