# Patches

`patch_dol.py` applies the groups below (`--only GROUP,...` for a subset).
`patches_data.py` holds the bytes.

## apploader.img (`patch_apploader.py`)

| File offset | Old | New | Effect |
|---|---|---|---|
| `0x1C230` | `bne +0xC` (`40 82 00 0C`) | `nop` | Skip the drive-revision check behind *Error #001* |
| `0x0C80` | conditional path | `b 0x81200CD8` (`48 00 00 78`) | Skip the "section above 0x80900000" error |

## ticket.bin / tmd.bin (`patch_ticket_tmd.py`)

Issuer string at offset `0x140`:
`Root-CA00000002-XS00000006 → Root-CA00000001-XS00000003` (ticket),
`Root-CA00000002-CP00000007 → Root-CA00000001-CP00000004` (TMD).
`wit` then fakesigns them. A retail `cert.bin` must be supplied.

## main.dol (`patch_dol.py`)

### video

| Address | Old | New | Why |
|---|---|---|---|
| `0x803E1464` | `lis r30, 9` | `lis r30, 0xC` | `obHW.c` full-screen buffer `0x8C000 → 0xBC000` (size is `r30 - 0x4000`, used for both the alloc and the memset) |
| `0x803EB208` | `lis r3, 0xB` | `lis r3, 0xF` | Render-target pool `0xAF000 → 0xEF000` (`r3 - 0x1000`) |
| `0x803F2450` | `bl SCGetProgressiveMode` … | see `tools/video.py` | Render-mode choice (function `0x803F240C`). The original picks `GXNtsc480Prog` whenever the console's 480p setting (SYSCONF `IPL.PGS`) is on, without checking the cable. That setting stays on after the console was used with a component cable, so on a composite cable the game sent 480p: no picture (sound only) or *TV disconnected*. Now 480p needs the setting **and** `VIGetDTVStatus() == 1` (component cable), like retail games; otherwise 480i (`GXNtsc480IntDf`) |
| `0x80720224` | `GXPal528IntDf` (528 lines, Y origin 23) | 480 lines, Y origin 47 | PAL 50 Hz mode. 528 lines (512 after the overscan adjust) overflow the render targets, which hold 480 lines; the picture is now 480 lines centred in the 50 Hz frame (thin black bars) |

Modes after the fix: NTSC 480p (setting on + component cable), NTSC 480i, EuRGB60 480i (PAL consoles at 60 Hz, also used in 480p setups), PAL 50 Hz 480i (480 lines), MPAL 480i.

### memory

| Address | Old | New | Why |
|---|---|---|---|
| `0x803EB2A0` | `li r6, 0x1000` | `li r6, 0x800` | `tmem` texture block cache: 4096 → 2048 blocks of 2 KB (8 → 4 MB). Arguments of the init call at `0x803EB2A4 → 0x803F98E0` |

### dolphin

| Address | Old | New | Why |
|---|---|---|---|
| `0x804862C4` | `cmplwi r4, 0` | `cmplwi r3, 0` | `DCStoreRange` returns early on a NULL address (avoids a Dolphin-only DSI with `AccurateCPUCache`) |

### memclear

Clears the free MEM1 and MEM2 arenas at boot (as Dolphin does), placed in
zero padding of text section 0 at `0x80005F70`, hooked at `0x800061FC`.
Kept from an early experiment; it did not change the crashes.

### heapdiag

Stub at `0x80005FE0`/`0x80005FE8`, hooks at `0x803A37E0` (`lwz r5, 4(r29)`) and
`0x803A38E8` (`lwz r5, 4(r5)`). Each `next` link is checked; if its top nibble is
not 8 or 9 the stub deliberately faults at `0x80006014`:

| Crash screen | Meaning |
|---|---|
| `SRR0 = 0x80006014` | the diagnostic fired |
| `DAR` | address of the block whose link is broken, minus `0x40000000` |
| `LR` | size field of that block |
| `CR` | first header word of that block |

### ui

| Address | Change |
|---|---|
| `0x80AAE6D6` | Debug overlay flag (read as `lbz r0, -0x7FAA(r13)`) set to 0 by default |
| `0x8046838C` | `lbz r0, -0x7E18(r13)` → `bl 0x80005B40`: after the per-frame input loop, holding button 2 (`0x0100`) for 60 frames flips the flag (counter at `0x80005D2C`) |
| `0x803E5DB0` | `lwz r0, 0x3A8(r31)` → `lbz r0, -0x7FAA(r13)`: the `[ART] …` lighting warnings are only drawn when the overlay is on |
| `0x80468360` | `stwx r3, r18, r16` → `bl 0x80005868`: after each `KPADRead`, Classic Controller samples are rewritten as Wiimote + Nunchuk (see [controls.md](controls.md)) |

The code caves use zero padding between exception-vector templates in text
section 0 (`0x80005868`–`0x80005D33`, `0x80005F70`–`0x8000601F`).
They were written with `tools/ppcasm.py`.

### crashfix

| Address | Change |
|---|---|
| `0x8009BAEC` | `mr r27, r3` → `b 0x80004518`. `CInSpaceSpawnMgr` (AI spawning) picks a spawn object at random through `0x801E028C`, which can return NULL; this caller then calls methods on it (DSI at `0x8043ABE4`, `LR = 0x8009BBE4`, seen on a real Wii in Heroes vs Villains on Tatooine). The other caller (`0x800A0CE0`) already checks for NULL. The stub returns 0 ("no spawn"), as the function already does when no spawn type is found. |

### minimap

The corner minimap of the prototype showed coloured squares and no map. Both are code bugs (all the
map pictures and the icon atlas are on the disc); the fixes follow the PC port of the same build.

| Address | Change |
|---|---|
| `0x800FFFA8` | `bl 0x803BF98C` → `bl 0x800052C0`. The minimap draw (`0x800FFA0C`) unbinds the texture at `0x800FFF40` after the map pictures, then draws the icon quads from the minimap atlas (`r20 = [r15 + 0xA54]`) without binding the atlas texture, so every icon is an untextured square. The stub makes the original call, then binds the atlas handle `[r20 + 0x10]` (if `< 0x600`) with `0x803C0120(handle, 0, 0, 0, 0)`. |
| `0x802BAC8C` | `addi r11, r1, 0x130` → `bl 0x80416914`. The level setup reads the level's `minimapsets` list (getter `0x8043A70C`, result in `[r1 + 0xC]`) and then drops it, so the minimap object (`r24`; the draw finds it with key `'dabc'`) keeps 0 layers and no picture is ever drawn. The parser (parts A `0x80416914`, B `0x80416CA4`, C `0x8053280C`) reads each entry `name;hmin,hmax;x0,z0,…,x3,z3;u0,v0,…,u3,v3` (count = list vtable `+0x28`, entry string = vtable `+0x40(list, i, &ptr, 0)`), loads the picture with `0x80392CC0(name, 0x6000)` and fills, per layer `L` (4 at most): `+0xF8+4L` texture, `+0x108+8L` height range, `+0x128+32L` corners, `+0x1A8+32L` picture coordinates, then the layer count byte `+0x228`. It first tries a loose `<name>_wii` (flag `0x16000`), see below. |
| `0x800FFE60`, `0x800FFF44`, `0x800FFDC8` | The map pictures keep the playable area in their **red** channel and the drawing in green/blue; drawn as they are, the map is a red square. After binding each layer, the stub at `0x80539D48` sets TEV swap table 3 to (G, G, B, R) and stage 0's texture swap to table 3 (`GXSetTevSwapModeTable` `0x804A0130`, `GXSetTevSwapMode` `0x804A00F4`): transparent outside the playable area. The layers' vertex colour (white in the prototype) becomes a tint, (0.10, 0.80, 0.90) at `0x80539C90`, which gives the dark teal map with cyan lines of the PC port. After the layers, `0x80539D90` restores the GX defaults (table 3 = B, B, B, A; stage 0 = 0, 0). The other users of table 3 set it before use. |
| `0x800FFE98`, `0x80100144` | Round corner map, as the PC port. In the corner view (map object byte `+0x42` = 0) each layer is drawn as a disc (triangle fan, 32 segments, `0x8053220C`…) centred on the map camera (`+0xAC`, `+0xB0`) with the camera's half extent (`+0xA0`) as radius; each vertex's picture coordinates come from the layer's quad by the affine map. The big map (spawn screen, pause menu) keeps the quad. The icon loop's position (`[r1 + 0x10]` after `0x80100140`) goes through `0x80539C24`, which moves icons outside the disc out of the corner view (the vertex count is fixed by `GXBegin`, so they cannot be skipped). |

The parser and the TEV stubs live in code runs that nothing references (no branch, pointer word or
`lis`/`addi` pair anywhere in the DOL points into them; checked over text0 and text1).

**Memory.** The map pictures are 128 KB to 2 MB each (Death Star: two 2048×2048 layers, 4 MB) and go
into the main MEM2 heap, which has only a few MB left on a retail Wii. `tools/make_minimap_wit.py`
scales every picture larger than 512 px down to fit 512×512 (CMPR, 128 KB at most) and writes it as
`<name>_wii.wit`; the 21 files are in `files/assets/bf/tex_wi_v2/misctex/hud/` and are copied to the
disc with the other loose files. The parser loads `<name>_wii` first and falls back to the original
picture when there is no such file (texture load returns `-1`, no error). Measured in Dolphin with
the retail MEM2 size: Tatooine 1.9 MB free in game, Coruscant 4.4 MB.

Not ported from the PC port (look only): the ring (`map_box`), the smaller icons, the big map's solid
backing and fading edges, and the map pictures it adds to two story levels that
have no `minimapsets` (`tatooine/tat_training`, `yavin/yavin_story`).

### perf

In Instant Action the prototype fills the match with 32 bots (`2 × aiPerTeam`; the overlay shows 31
NPCs plus the player, and about 27 vehicles, 21 of them flying). On a retail Wii that runs at about
13 fps in game (30 in the pause menu, where the simulation stops). A CPU profile in Dolphin (GDB stub
PC sampling, retail MEM2 size) puts the minimap at ~1 %; the time goes to the render traversal
(`0x8037E370` / `0x80380A28` / `0x803B4D24`, ~40–55 %), the AI and Havok.

| Address | Change |
|---|---|
| `0x80307F30`–`0x80307F63` | The match-start spawner `0x80307F0C` spawns `min([0x80754BC4], 36 − players)` NPCs (`0x80754BC4` = pending NPC count: `2 × aiPerTeam` from the game-mode dictionary, or `-npcs N`; zeroed afterwards). The clamp is rewritten in place to also cap the count at 16 (`NPC_CAP` in `tools/npccap.py`). Dolphin: 14 NPCs and 20 vehicles instead of 31 and 29. Confirmed on a real Wii. |

### menus

Menu fixes (faction, spawn and class screens, 4:3 layout). The menus are laid out in normalised
0..1 units; the UI camera (`0x8028C984`, `MTXPerspective` `0x803837B8`, fovY 60°, aspect =
screen aspect) shows 0.033..0.967 of that width in 16:9 but only 0.15..0.85 in 4:3 (visible
half-width = 0.375 × the viewport's pixel aspect `+0x28`, 0.9333 in 4:3 and 1.2444 in 16:9; the
viewport is `*(0x807F0400) + 0x105C`). Most menus stay inside 0.15..0.85; the in-game ones
(respawn stats, spawn hint) were placed for 16:9 only. Widening the camera in 4:3 shows everything
but shrinks every menu by a quarter, so the fix moves only what is cut.

| Address | Change |
|---|---|
| `0x80153A50`, `0x80153A70`, `0x80153B28`, `0x80153B48` | Select Faction: `0x80153920` fills each team card with a logo (`+0x174`, hudmgr `factionicon_*`) and a unit picture (`+0x178`, `factionimage_rep/cis/reb/emp`, mapped to 32×32 class icons stretched into a ~2:1 box). The four stores of the picture handle (Clone Wars, Galactic Civil War) take `-1` (no texture): `lwz r0,0xBC(rX)` → `li r0,-1`. Hero / hunt modes untouched. |
| `0x800C2BAC` | Spawn screen: the big white square at the bottom right is the "video feed" box, whose camera render target the Wii build never fills. `beq` → `b 0x800C2D14` skips it. |
| `0x803C0E14`, `0x800053E0` | Keep-aspect pictures (class avatars): the helper `0x803C0D24` (height from width; caller `0x800ABD40` for the unit list) uses the viewport pixel aspect, so in 4:3 the avatars were too wide and cut by their row. `lfs f3,0x28(r31)` → `bl 0x800053E0`, which loads the 16:9 value (`0x80641D64`): same box as in 16:9. |
| `0x8009DD7C`, `0x80004164`–`0x8000420F` | 4:3 safe area: after the menu layout `0x8009D9FC` computes an element's final rect (`r1+0x28..0x34`), the stub slides an element that overlaps the visible band, fits in it and sticks out on one side back inside (children follow their parent). Fully off-screen elements and elements wider than the screen are left alone. Returns at once when the pixel aspect is ≥ 1 (16:9). Constants at `0x80004164`. |
| `0x800C2DA8`, `0x800045B4` | 4:3 safe area: the spawn-screen hint is drawn by hand (`x = 0.05 + box x`); in 4:3 its x is at least band start + 0.09 (hint units, measured in Dolphin). |

### loading

The loading bar (draw code `0x801B3754`; its size and colour are data, see `loading_bar` below).

| Address | Change |
|---|---|
| `0x801B37F0`, `0x80005EC0` | 4:3: the game draws the 16:9 loading picture cropped in 4:3 (4/3 wider in frame-buffer units) but the bar in plain screen fractions, so the bar ended short of both frame ends. `bl 0x803BFEF8` → `bl 0x80005EC0`: the stub calls `SCGetAspectRatio` (`0x804BB478`) and, when it is not 16:9, multiplies the bar half-width (`f30`) by 4/3 before the original call. |
| `0x801B3964`, `0x80005EF8` | Full bar at the end: the bar shows the smoothed progress (`+0x19E4`); the last loading stage the Wii build reaches ends at 0.90, so the bar stopped at 90 % during the long last part of the load. `lfs f3,0x19E4(r31)` → `bl 0x80005EF8`, which returns `min(1, progress / 0.9)`. |

## Game data (`patch_data.py`)

Fixes to assets, not to code. `patch_data.py <DATA folder>` changes the bytes inside the `.pak`
archive of the extracted disc after checking the asset's MD5 (original or already fixed);
`--revert` undoes it.

The Wii build reads every `ob.war` / `rdata.war` from `assets/bf/ob_wii.pak.00`. A loose copy at
`assets/bf/ob_wi_v194/<model>/ob.war` is never opened on the Wii: Dolphin's file monitor, while
loading Coruscant (space only, Republic vs CIS), logs 168 reads of `ob_wii.pak.00` and none of
the loose `ob.war`. The PC port reads the loose files, which is why fixes made for it come as
loose files.

### mun_hull: Munificent frigate hull see-through

Credit: community fix shared as a loose `munificent_exterior/ob.war` ("Fixes the transparency
issue on the Mun hull"). Its `rdata.war` is identical to the original.

| Asset | Entry in `ob_wii.pak.00` | Change |
|---|---|---|
| `capital_ships/banking_clan_frigate/munificent/munificent_exterior/ob.war` | offset `0x04CAB0A0`, size `0x1C574` (MD5 `efdbe817…` → `1db314c2…`) | byte `0x70D`: `03` → `00` |

`ob.war` holds material records of `0xE0` bytes. The word at `+0x70C` is the flags word of the hull
material (textures `0x5DA3A183` / `0x66375A0B`): `0x0003003C` → `0x0000003C`. The second byte (`3`)
looks like the blend mode (alpha blend), so the hull was drawn using its texture's alpha. The
far LOD (`munificent_exterior_lod1/ob.war`, same textures) already has `0x0000043C`, so it needs no
fix. Checked in Dolphin: Coruscant space loads with the patched archive, and the hull material
loaded in MEM2 has `0x0000003C`.


### loading_bar: Xbox 360-style loading bar

`embed_wi_v4/data/bf/templates.war` is read loose by the Wii build. Template "scene loading bf"
(MD5 `f1a515a9…` → `ad68f6b1…`):

| Field | Offset | Original | Fixed |
|---|---|---|---|
| loadingBarColour | `0x1DEC4` | `0x00018B74` (cyan, shared) | `0x00059160` (existing grey array 0.8, 0.8, 0.8, 1) |
| barHeight | `0x1DECC` | 0.002 | 0.0068 |
| barWidth | `0x1DED4` | 0.34 | 0.345 |
| barYOffset | `0x1DEDC` | 0.365 | 0.410 |

Centre = (0.5 + barXOffset, 0.5 + barYOffset); width and height are half sizes, in fractions of
the 640×480 frame buffer. Values chosen to fill the frame of the Xbox 360 loading picture.

## Textures (`tools/`)

Both tools write into `assets/bf/textures_wii.pak`: the new `.wit` is appended to
`textures_wii.pak.00` and the index entry is pointed at it (originals stay in place).
Run `hd_textures.py` first: it always starts again from the original index (`textures_wii.pak.orig`,
saved on its first run); `--revert` restores it and cuts the archive back to its original size.

| Tool | Entry | Change |
|---|---|---|
| `tools/hd_textures.py <DATA> <pack> --pick 7dff07ee --scale 1` | 1200, menu panel frame (64×64 CMPR) | The panel frame picture from the community Dolphin texture pack (folder `MM/` of the `RABAZZ` pack), at the original size: thinner borders, so the selected label no longer overlaps the left border. The tool can bake any texture of a Dolphin pack (`hd_textures_map.json` maps pack names to entries); MEM2 is tight on a retail Wii, so only this one is used. |
| `tools/loading_screen.py <DATA> <picture>` | 6046, `misctex/gui/interface/loading_background` (512×256 RGB565) | The Xbox 360 loading picture (1280×720, upright; not in this repository), resized and stored bottom row first like the original. |
