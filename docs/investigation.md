# Investigation log

The prototype was built for a development kit (RVT-R / NDEV) with 128 MB of
MEM2. Each step below removed one obstacle; the next one only showed up once
the previous fix was in place.

## 1. "Error #001, unauthorized device has been detected"

With less than 128 MB of MEM2, the disc's **apploader** (not the game) reads
the physical MEM2 size. If it is not exactly 128 MB it assumes a retail console
and queries the drive revision; Dolphin's drive (and a USB loader) fails it.

Fix: branch over the check at apploader offset `0x1C230`.

## 2. The apploader refuses the DOL

Retail apploaders enforce "no DOL section above `0x80900000`". The prototype's
small-data sections (`.sdata` at `0x80AAE680`, `.sdata2` at `0x80AAF940`) and
its BSS go up to `0x80AB02F0`. On a dev kit this is only a warning.

Fix: branch over the boundary check at apploader offset `0x0C80`.
(The newer retail apploader from another game is the same SDK code and has the
same rule, so swapping apploaders does not help.)

## 3. Dev-signed partition

The ticket and TMD are signed by `Root-CA00000002` (development). `wit` re-encrypts
the partition with the retail common key but keeps the issuer, so Dolphin and the
console still treat it as a dev disc. Fix: switch the issuers to the retail chain
(`Root-CA00000001-XS00000003` / `-CP00000004`), use a retail `cert.bin`, and let
`wit` fakesign.

## 4. "CPU crashed" before any image (SRR0 `0x803A3800`, DAR `0xFFFFFFF8`)

The game's heap allocator (`0x803A3700`) walks a linked list of blocks and finds
a `next` pointer equal to 0. Dolphin did **not** reproduce it, even with:

- `AccurateCPUCache` + interpreter: only a *different*, Dolphin-only fault
  (`Invalid write to 0x20` in `DCStoreRange`): the game creates render targets
  with a NULL buffer (`0x803EFADC → 0x803EC738 → 0x803EBE94`) and flushes the
  cache at address 0. Harmless on hardware; patched anyway at `0x804862C4`.
- Retail-sized MEM2 (see [memory-map.md](memory-map.md)).

A **heap diagnostic** was then added to `main.dol` (see [patches.md](patches.md)).
On the Wii it reported a block at `0x91FE2168` whose whole header was zero.
In Dolphin that address lay right after a `640×448` buffer allocated by
`obHW.c` (fixed size `0x8C000`), and the console's heap was shifted by exactly
`0xA000` bytes = 32 lines × 640 × 2.

Cause: the game hardcodes **448-line** buffers, but on a PAL Wii in EuRGB60
or 480p the GPU copies **480 lines**. The extra 32 lines overflow into the next
heap header. Dolphin hid it for two reasons: it reports an NTSC TV mode for
this disc, and by default it keeps EFB/XFB copies in host textures instead of
writing them to emulated RAM. Forcing TV mode 5 (EuRGB60) at `0x800000CC` and
disabling `EFBToTextureEnable`/`XFBToTextureEnable` reproduced the exact same
block in Dolphin.

Fix: buffer `0x8C000 → 0xBC000` (room for 600 lines) at `0x803E1464`.

## 5. Crash in the menus (`0x803F96CC`, DAR `0xFFFFFFFF`, or an assert at `0x803F93D0` in 50 Hz)

Same family: the render-target pool allocated at `0x803EFA50` has a fixed
size of `0xAF000`; 480-line copies overflowed it into the texture manager
object stored at `[0x80987D60]` (field `+0x18` zeroed, no CPU write caught by
a watchpoint, so it was a GPU write).

Fix: pool `0xAF000 → 0xEF000` at `0x803EB208`.

## 6. ERROR 15 after loading a map (DAR `0x0386B260`)

Menus worked, Instant Action loaded for a long time, then a memory protection
error. The DAR was the same in 480p and in forced NTSC, so the video mode was
not the cause. In Dolphin with the retail MEM2 arena the game log showed a
corrupted file name (`Couldn't open: ､ｳKﾊｼ…`) and then a crash: a failed
allocation, i.e. the game simply ran out of MEM2.

Dolphin's "64 MB" setting actually gives the game 63.75 MB (arena high
`0x93FC0000`), while a retail IOS leaves about 52 MB (`0x933E0000`). Earlier
"it works with 64 MB" tests were therefore misleading.

A heap walk of a gameplay MEM2 dump ranked the fixed pools; the largest
cache was the texture block cache (`tmem.c`, 4096 × 2 KB = 8 MB).

Fix: 4096 → 2048 blocks at `0x803EB2A0`. Instant Action then ran on a real
Wii (Tatooine, ~30 fps).

## 7. Story mode

See [open-issues.md](open-issues.md).

## 8. Minimap: coloured squares, no map

In game, the corner minimap showed only coloured squares and no map, and the
pause menu showed no map at all. Nothing was missing from the disc: all the
pictures (`misctex/hud/*_minimap`) and the icon atlas are in `textures_wii.pak`.
The PC port of the same build (a static recompilation with its own fixes) showed
where to look. Its log has "the minimap atlas's texture bound (it never was:
squares)" and a "level setup" step that fills the map layers.

- Icons: the minimap draw (`0x800FFA0C`) unbinds the texture before the icon
  quads and never binds the atlas. Bound after `0x800FFFA8`.
- Map: a breakpoint in the layer loop (`0x800FFDA4`/`0x800FFDAC`) showed the
  minimap object present with a layer count of 0. The level setup reads the
  `minimapsets` list at `0x802BAC88` and does nothing with it. A parser was
  added at `0x802BAC8C`.
- The first picture drawn was a red square: the pictures store the playable
  area in the red channel. A TEV swap table turns red into alpha.
- Memory: the 1024×1024 Tatooine picture took 512 KB of the ~2 MB left in the
  main heap. The Death Star's two 2048×2048 pictures would need 4 MB. Smaller
  loose copies (`*_wii.wit`, 512 px maximum) are loaded first.

Details in [patches.md](patches.md#minimap).
