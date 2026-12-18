# The 64-bit Fix (v1.2.3)

How a pure-Java game ended up blocked on 64-bit devices, and how the block was a
paper tiger.

## The problem

The OnePlus 13 (Snapdragon 8 Elite) is **arm64-only** — its cores have no 32-bit
ARM execution state at all. FLOW 1.2.3 ships only 32-bit native libraries
(`lib/armeabi/`, `lib/armeabi-v7a/`, no `arm64-v8a`), so Android won't run it.

But the game logic is almost entirely **Java**. The only native code is a tiny
obfuscated **loader stub**.

## How the stub works

Launcher activity: `com.android.libso.AndroidLoadLibActivity`. Its class loads
`libAndroidLoadLib.so` and the native methods are:

```
loadAndroidLib(AssetManager) : String     // returns an XOR key
getAndroidLoadLibMRQS()      : int[]       // unused for our purposes
```

The stub then:
1. Gets a key string from the native lib.
2. XOR-decrypts `assets/libAndroidclass.so` (misleadingly named — it's data, not an
   ELF) with that key to obtain a `"package#activity"` string.
3. XOR-decrypts `assets/libAndroidmrqs.so` into the splash **image**.
4. Unzips `assets/libAndroidcopy.so` / `libAndroidexternal.so` payloads.
5. Launches the real activity named in step 2.

The decryption is a simple repeating-key **XOR** (`decryptFile` XORs each byte
against `key[i % keylen]`). So the native lib's *only* indispensable job is handing
over that key string. Recover it, and the native lib becomes unnecessary.

## Recovering the key

`strings` wasn't available, so a small Python regex pulled printable runs from
`libAndroidLoadLib.so`. Two strings with identical odd punctuation and a trailing
`099823` stood out:

```
www.android.com/!(**!@&<>:{c*?}:-=/.,';v]@~%^adeaaf099823
www.d.cn/!(**!@&<>:{c*?}:-=/.,';[v]/@~$%^dadweadafp099823
```

Brute-forcing each string **and all of its substrings** as the XOR key against
`assets/libAndroidclass.so`, and keeping any result that was printable and
contained `#`, produced exactly one clean hit:

```python
cands = [...]                      # the two strings above
data = open("assets/libAndroidclass.so","rb").read()
def dec(d,k): return bytes(b ^ k[i%len(k)] for i,b in enumerate(d))
for c in cands:
    for i in range(len(c)):
        for j in range(i+4, len(c)+1):
            k = c[i:j].encode()
            out = dec(data,k)
            if b"#" in out and all(32<=x<127 or x in (9,10,13) for x in out):
                print(repr(c[i:j]), out)
```

Winning key (the full second string):
```
www.d.cn/!(**!@&<>:{c*?}:-=/.,';[v]/@~$%^dadweadafp099823
```
Decrypts `libAndroidclass.so` to:
```
spaceware.monkey.flow.deluxe#spaceware.monkey.flow.deluxe.FlowActivity
```

### Cross-check without the lib
The splash `assets/libAndroidmrqs.so` is an XOR-encrypted PNG. XOR its first 16
bytes against the known PNG magic header
(`89 50 4E 47 0D 0A 1A 0A 00 00 00 0D 49 48 44 52`) and you recover the first 16
bytes of the key — matching the string above. Handy confirmation that the key is a
fixed constant, not computed at runtime.

## The fix

With the key known, the native lib is dead weight:

1. Hardcode the key in `AndroidLoadLibActivity.onCreate` in place of the native call.
2. Strip `System.loadLibrary("AndroidLoadLib")` from `AndroidLoadLib.<clinit>`.
3. `rm -rf lib/`.

Exact smali in [../patches/SMALI_PATCHES.md §A](../patches/SMALI_PATCHES.md#a-64-bit-loader-crack-v123-only).

Now there is no native code and no `.so`, so the APK is ABI-neutral and installs on
arm64-only hardware.

## Why v1.2.6 needs none of this

v1.2.6 was rebuilt by the original devs as **pure Java** — zero `.so` files, zero
`System.loadLibrary` calls. It already runs on 64-bit devices untouched. (The only
install speed-bump is the old `targetSdkVersion`, handled with
`--bypass-low-target-sdk-block`.)
