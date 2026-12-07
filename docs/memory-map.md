# Memory map

## Retail Wii vs development kit

| | Dev kit (target of the build) | Retail Wii (USB Loader GX, Hermes cIOS 222) | Dolphin, override "64 MB" |
|---|---|---|---|
| MEM1 | 24 MB | 24 MB | 24 MB |
| MEM2 physical | 128 MB | 64 MB | 64 MB |
| MEM2 arena (`0x80003124`–`0x80003128`) | ≈ 128 MB | `0x90000800`–`0x933E0000` (≈ 52 MB) | `0x90000800`–`0x93FC0000` (≈ 63.75 MB) |
| IOS area | top of MEM2 | `0x933E0000`–`0x94000000` | `0x93FC0000`–`0x94000000` |

To get the retail arena in Dolphin, use `MEM2Size=54657024` (`0x3420000`):
Dolphin then sets arena high to `0x933E0000`.

## DOL layout

| Section | Address | Size |
|---|---|---|
| text0 | `0x80004000` | `0x2460` (exception templates + padding used as code caves) |
| text1 | `0x80006520` | `0x613D00` |
| data | `0x80006460` … `0x80654600` | |
| .sdata | `0x80AAE680` | `0x820` (`r13 = 0x80AB6680`) |
| .sdata2 | `0x80AAF940` | `0x9A0` (`r2 = 0x80AB7940`) |
| BSS | `0x8073ED40` | `0x3715B0` (ends `0x80AB02F0`) |

Entry point `0x800060A4`.

## Heaps

- Main heap object at `0x8082CC98`, block list head at `0x8082CCD0`; handle in
  `[0x8082CC84]`. It covers the whole MEM2 arena.
- Allocator entry points: `0x803A27FC` (size, heap, file, line), `0x803A2888`,
  `0x803A1A64` (named sub-heaps), core walk in `0x803A3700`.
- Block header (8 bytes before the list node): byte 0 = in use, half 2 = tag,
  word 4 = size, then `prev`, `next`, file name pointer, line.
- Allocation is top-down for some tags and bottom-up for others; the free space
  in the middle is where overflows from the bottom-up region land.

## Largest fixed pools (gameplay dump, 128 MB config)

| Source | Size | Notes |
|---|---|---|
| `tmem.c:72` | 8 MB → 3.75 MB | texture block cache (patched) |
| `mem.c:2886` | 8.5 MB → 6.5 MB | 10 fixed sub-heaps (sound 4 MB, navmesh 1 MB, GUI, particles, nav, menu…); nav, menu and GUI cut to what they use (patched), created through `0x803A1A64` |
| `obHW.c:2554` | 4 MB | `/tmp/parts.dat` part streaming buffer (`0x803DCAD4`) |
| `sound.cpp:502` | 2.5 MB | sound pool |
| `texHW.c:460` | ~7.8 MB total | individual textures |
| `obHW.c:1917` | 0.73 MB | full-screen 640×448 buffer (patched to 0xBC000) |
| render-target pool | 0xAF000 → 0xEF000 | `0x803EFA50` (patched) |

These are the next candidates if a map still runs out of memory.

## Low-memory values of interest

| Address | Meaning |
|---|---|
| `0x800000CC` | VI TV format (0 NTSC, 1 PAL, 5 EuRGB60). Selects 448- vs 480-line paths |
| `0x80003118` / `0x8000311C` | MEM2 physical / simulated size |
| `0x80003120` | MEM2 end |
| `0x80003124` / `0x80003128` | MEM2 arena low / high |
| `0x80003130` / `0x80003134` | IPC heap low / high |
| `0x80003140` | IOS version |
