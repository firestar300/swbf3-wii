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
| `0x803580F8` | `lis r5, 0xE` | `lis r5, 0xC` | `CGuiMgr` sub-heap 0xDC000 → 0xBC000 bytes. Peak use measured 0x8F0A0 (menus and in game) |
| `0x803A0ED0` | `lis r4, 0x19` | `lis r4, 5` | `nav` sub-heap 1.6 MB → 320 KB. `CNavMgr` uses 100 KB (same in menus, on Cato Neimoidia and on Desolation Station) |
| `0x803B1238` | `lis r4, 8` | `lis r4, 2` | `menu.c` sub-heap 512 KB → 128 KB. Uses 5 KB in menus and in game |
| `0x803EB2A0` | `li r6, 0x1000` | `li r6, 0x780` | `tmem` texture block cache: 4096 → 1920 blocks of 2 KB (8 → 3.75 MB). Arguments of the init call at `0x803EB2A4 → 0x803F98E0`. The cache streams mip levels and stays ~95 % full whatever its size (4 MB and 6 MB measured the same) |
| `0x8043E52C` | `addi r3, r29, 0x2110` | `addi r3, r29, 0x3880` | Template name table (built at boot from `templates.war`'s path table): sorted hash array 18,500 → 20,000 × 4 bytes |
| `0x8043E540` / `0x8043E544` | `lis r3, 3` / `addi r3, r3, 0x6340` | `lis r3, 4` / `addi r3, r3, -0x5670` | Same table: entry array 18,500 → 20,000 × 12 bytes (+16) |
| `0x8043E56C` | `li r7, 0x4844` | `li r7, 0x4E20` | Same table: entry count for the array constructor |
| `0x8043E578` | `addi r3, r29, -0x6F78` | `addi r3, r29, -0x63C0` | Same table: index array (u16) 18,500 → 20,000 × 2 bytes |
| `0x8043E928` | `cmplwi r0, 0x4844` | `cmplwi r0, 0x4E20` | Same table: capacity check on insert |

The disc's `templates.war` has 18,170 paths. The restored vehicles mod adds 174 and the restored
melee classes 161: 18,505, more than the 18,500 the table holds. The extra names are dropped and
the first lookup of one of them reads a garbage parent (invalid read at `0x8043A78C`, start of the
level load). 20,000 entries cost 27 KB more.

"Restart Mission" (pause menu) reloads part of the level while the running match is still in memory.
In Dolphin (Tatooine, Clone Wars Conquest) the main heap peaks about 3.6 MB above its low point
during the restart; a running match leaves only ~2.1 MB free (largest block 1.6 MB) with 52 MB of
MEM2. The first failure is the 1.9 MB buffer for `sound/database/sound.war` (allocation returns
NULL, the read never completes, the loading screen stays up). With 64 MB MEM2 the restart works.
With the streaming buffer at 2 MB, a running match has ~4 MB free and two restarts in a row work
at 52 MB.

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

The model streaming buffer (`obHW.c`, `/tmp/parts.dat`, a disc read cache of 2 KB sectors at `0x803DCAD4` / `0x803DCB90`) keeps its original 4 MB. An earlier build cut it to 2 MB to make room for Restart Mission. On a real Wii, parts of the map and the models' textures then no longer loaded in time on Cato Neimoidia and Bespin: walls were see-through and models stayed on their blurriest mip level (Dolphin does not show it). The 2 MB that Restart Mission needs now come from the sub-heaps above, which were mostly empty (sizes measured by walking each sub-heap in MEM2 dumps of the main menu, Cato Neimoidia and Desolation Station). Dolphin, retail MEM2 (52 MB): Cato Neimoidia Conquest plays with 3.0 MB free (largest block 2.6 MB) and Restart Mission reloads; Desolation Station loads and plays.

### crashfix

| Address | Change |
|---|---|
| `0x8009BAEC` | `mr r27, r3` → `b 0x80004518`. `CInSpaceSpawnMgr` (AI spawning) picks a spawn object at random through `0x801E028C`, which can return NULL; this caller then calls methods on it (DSI at `0x8043ABE4`, `LR = 0x8009BBE4`, seen on a real Wii in Heroes vs Villains on Tatooine). The other caller (`0x800A0CE0`) already checks for NULL. The stub returns 0 ("no spawn"), as the function already does when no spawn type is found. |
| `0x80061948`, `0x80004608` | First instruction of the animation event call (`stwu r1, -0x20(r1)`) → `b 0x80004608`: a stub returns 0 when the animation component is NULL, otherwise runs the `stwu` and goes back. When an object with a health component but no animation component is destroyed, `CHealthMgr` (`0x802A29C0 → 0x802A0498`) asks it to play animation event `0x79` and the game read through NULL (DSI at `0x80061968`, `DAR = 0x88`, seen on a real Wii on Cato Neimoidia with the restored vehicles mod after several minutes). |

### minimap

The corner minimap of the prototype showed coloured squares and no map. Both are code bugs (all the
map pictures and the icon atlas are on the disc); the fixes follow the PC port of the same build.

| Address | Change |
|---|---|
| `0x800FFFA8` | `bl 0x803BF98C` → `bl 0x800052C0`. The minimap draw (`0x800FFA0C`) unbinds the texture at `0x800FFF40` after the map pictures, then draws the icon quads from the minimap atlas (`r20 = [r15 + 0xA54]`) without binding the atlas texture, so every icon is an untextured square. The stub makes the original call, then binds the atlas handle `[r20 + 0x10]` (if `< 0x600`) with `0x803C0120(handle, 0, 0, 0, 0)`. |
| `0x802BAC8C` | `addi r11, r1, 0x130` → `bl 0x80416914`. The level setup reads the level's `minimapsets` list (getter `0x8043A70C`, result in `[r1 + 0xC]`) and then drops it, so the minimap object (`r24`; the draw finds it with key `'dabc'`) keeps 0 layers and no picture is ever drawn. The parser (parts A `0x80416914`, B `0x80416CA4`, C `0x8053280C`) reads each entry `name;hmin,hmax;x0,z0,…,x3,z3;u0,v0,…,u3,v3` (count = list vtable `+0x28`, entry string = vtable `+0x40(list, i, &ptr, 0)`), loads the picture with `0x80392CC0(name, 0x6000)` and fills, per layer `L` (4 at most): `+0xF8+4L` texture, `+0x108+8L` height range, `+0x128+32L` corners, `+0x1A8+32L` picture coordinates, then the layer count byte `+0x228`. It first tries a loose `<name>_wii` (flag `0x16000`), see below. |
| `0x800FFE60`, `0x800FFF44`, `0x800FFDC8` | The map pictures keep the playable area in their **red** channel and the drawing in green/blue; drawn as they are, the map is a red square. After binding each layer, the stub at `0x80539D48` sets TEV swap table 3 to (G, G, B, R) and stage 0's texture swap to table 3 (`GXSetTevSwapModeTable` `0x804A0130`, `GXSetTevSwapMode` `0x804A00F4`): transparent outside the playable area. The layers' vertex colour (white in the prototype) becomes a tint, (0.10, 0.80, 0.90) at `0x80539C90`, which gives the dark teal map with cyan lines of the PC port. After the layers, `0x80539D90` restores the GX defaults (table 3 = B, B, B, A; stage 0 = 0, 0). The other users of table 3 set it before use. |
| `0x800FFE98`, `0x80100144` | Round corner map, as the PC port. In the corner view (map object byte `+0x42` = 0) each layer is drawn as a disc (triangle fan, 32 segments, `0x8053220C`…) centred on the map camera (`+0xAC`, `+0xB0`) with the camera's half extent (`+0xA0`) as radius; each vertex's picture coordinates come from the layer's quad by the affine map. The big map (spawn screen, pause menu) keeps the quad. The icon loop's position (`[r1 + 0x10]` after `0x80100140`, projected by the map camera through `0x80079A38`: 0..1 across the corner view) goes through `0x80539C24`, which moves icons farther than 0.5 from the centre (0.5, 0.5) out of the corner view (the vertex count is fixed by `GXBegin`, so they cannot be skipped). |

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
| `0x80307F30`–`0x80307F63` | The match-start spawner `0x80307F0C` spawns `min([0x80754BC4], 36 − players)` NPCs (`0x80754BC4` = pending NPC count: `2 × aiPerTeam` from the game-mode dictionary, or `-npcs N`; zeroed afterwards). The clamp is rewritten in place to also cap the count at 24 (`NPC_CAP` in `tools/npccap.py`). Dolphin: 14 NPCs and 20 vehicles instead of 31 and 29. Confirmed on a real Wii with 16; raised to 24: with 23 the Wii scoreboard showed only 22 bots, so one spawned NPC is lost; 24 aims for 23 bots + the player at Milan's request. |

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
| `0x800C1F3C`, `0x800054D8`, `0x800053A4` | Spawn screen crosshair and spawn name: the selected spawn point is projected with the 3D map camera (`0x80079A38`: `0.5 + 0.5·x/w`, a fraction of the screen) and that fraction was used as a menu layout position. The menus show the layout band `0.5 ± 0.375 × pixel aspect` across and `0.5 ± 0.525` down, so in 4:3 the crosshair sat up to 0.2 of the screen away from its spawn point (often off screen, the name then cut by the edge). The stub calls the projection and converts the point to layout units: x `0.5 + (x − 0.5) × 0.75 × pixel aspect`, y `0.5 + (y − 0.5) × 1.05` (`0x800053A4`). |
| `0x800C231C`, `0x80005300` | Spawn screen crosshair lines: they are drawn in a plane closer to the camera than the menus, where a layout position lands 1.148 times further from the screen centre (measured in Dolphin, same in 4:3 and 16:9: that plane shows `0.5 ± 0.305` across in 4:3 and `0.5 ± 0.457` down). `lfs f27, 0xE0(r1)` / `lfs f28, 0xE4(r1)` → `bl 0x80005300` / `nop`: the stub loads the point and scales it, and the box size (`f25`, `f26`, menu units), by `1 / 1.148` around 0.5. The crosshair now marks the spawn point itself, just below the hovering ring. |
| `0x800C2AF0`, `0x800C2B08`, `0x800053CC`, `0x800053EC` | Spawn name: placed 0.03 (layout units) left or right of the point, which only cleared the crosshair box because the box was drawn too far out. The offset is now `0.03 + box width / 2`. |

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

Credit: *Munificent Hull Transparency Fix* by Surestsafe (@surestsafe), shared as a loose `munificent_exterior/ob.war` ("Fixes the transparency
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

### mus_water: Mustafar water effect removed

Credit: Surestsafe (@surestsafe), shared as a loose `bg/mus/mus_bg` `ob.war` + `rdata.war`
("fixes the Mustafar water effect (by removing it)"; made for the PC port). Compared with the
disc, the mod changes two places, which the tool makes directly. Afterwards both entries are
byte-identical to the mod's files.

| Asset | Entry in `ob_wii.pak.00` | Change |
|---|---|---|
| `bg/mus/mus_bg/ob.war` | offset `0x033BCEE0`, size `0xF8A94` (MD5 `30f805f0…` → `31e61d86…`) | byte `0x25377`: `84` → `00` |
| `bg/mus/mus_bg/rdata.war` | offset `0x034B5980`, size `0x3EAA90` (MD5 `f206f625…` → `333aeae0…`) | `0xC2920`–`0xC2E7F` (1376 bytes) zeroed |

The `rdata.war` range is a GX display list (triangle strips, opcode `0x9B`); zeroed, it is all
NOPs, so that piece of the level model draws nothing. The `ob.war` word changed (`0x84` → `0`)
sits in the draw chunk records of the same model (vertex start, count, bounding sphere, then
two words). The tool keeps the original 1376 bytes so `--revert` restores them. The `.pak`
index is not changed (same offsets and sizes). Checked in Dolphin (retail MEM2): Mustafar
Conquest (planet only) loads and plays. The camera could not be aimed at the surface in the
test, so the visual result is the mod's.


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

## Voice lines (`tools/voice_lines.py`)

The prototype's sound database (`embed_wi_v4/data/bf/sound/database/sound.war`, read loose by the
Wii build) gives many battle chatter and hero lines a list of takes that were never recorded: the
clone troopers' own lines (`mpl_*_clntr`), the female Rebel trooper (`*_rebfm`), several hero lines
and the Rebel officer's command post lines (`m2d_*_serra`) are placeholder files. The game picks a
take at random, so those lines play a placeholder some of the time, or always for the clone
troopers. The SWBF3 PC port 0.4.2 fixes this when it loads the files; this tool writes the same
changes into the files, from the lists in `tools/voice_lines.json` (taken from the PC port). All the
recorded takes are already on the disc (`sounds_wii.pak`, DSP ADPCM), so no audio is added and the
files keep their size. The original is kept as `sound.war.orig`; `--revert` restores it.

| Change | File | Details |
|---|---|---|
| Voice lists (Clonetrooper163's lists) | `sound.war` | 56 sounds get their recorded takes only. Clone troopers speak with the clone lead's recorded lines (`*_clnld`). Three lists get longer than the Wii's; they are moved into the room of the two female Rebel trooper lists (placeholders only), which keep their first take. |
| Command post officers | `sound.war` | 73 file names `m2d_NNN_serra` (unrecorded Rebel officer) become recorded takes of the clone, droid and Imperial officers (`m2d_NNN_clnld`, `_drdld`, `_botha`; same length, renamed in place). |
| Commanders' radio voice | `templates.war` | The only `volume` field set to 0 (`inHeadSpeech`, offset `0x2FC34`) becomes 1.0, so the commanders' lines are heard. |

`sound.war` layout (big-endian `.war`): 0x44-byte header with three sections (data at `0x44`,
names at `0xE3070`, file names at `0x1423CC`). The root dictionary (from `0x50`) pairs a name
(`0x20xxxxxx`, offset in the names) with a record offset (relative to `0x44`). A sound record is
`00000008, class, 0001FFFF, 42091561, list offset`; the list is `00000010, 04FF00NN` followed by
`NN` offsets into the file names. MD5 `48c43093…` → `23f566ba…` (`58811c2b…` before the three
clone lead takes from *Music_and_Clone_VO* (by Clonetrooper163) were added; the tool updates it).

Memory: Dolphin with a retail MEM2 size (52 MB), Tatooine Instant Action, Republic: the main heap
had the same free space with and without the fix (it is nearly full in both cases; sounds use
their own pool).

## Silent placeholder voice lines (`tools/silent_placeholders.py`)

After `tools/voice_lines.py`, many lines still have no recorded take at all (most battle chatter
of the clone troopers outside the clone lead's lists, droids, several soldier classes). Each of
them is a copy of one placeholder recording: 2994 files of `assets/bf/sound_wi_v6/` in
`sounds_wii.pak` have the same content (43264 bytes, 3.4 s at 22050 Hz, MD5 `17cb1d80…`). That is
the "placeholder audio" heard in battle. The PC port 0.4.3 recognises it when it reads a file and
plays silence instead.

The tool does the same in the pak index only: the 2994 entries of `assets/bf/sounds_wii.pak` are
pointed at an existing silent file of the disc (`english/l11x_369_sitx1.dsp`, 5344 bytes, all-zero
ADPCM). `sounds_wii.pak.00` is not changed and nothing is added. The index is kept as
`sounds_wii.pak.orig`; `--revert` restores it. The new index is written as a new file, so a hard
link to it (a test copy of `DATA`) keeps the original. MD5 `d825f980…` → `d1bfd96c…`.

Index format (big-endian): `PCK2`, u32 count, then a u16 hash seed at `0x0E` (`0x9E37`), `count`
entries of 16 bytes (size, 0, offset in `.pak.00`, 0), then `count` sorted u32 name hashes, entry
`i` belonging to hash `i`. The hash is Jenkins one-at-a-time of the lower-case path (`/`
separators) started from the seed (lookup in `main.dol`: `0x803914B0`, binary search `0x803913FC`,
hash `0x803BC7D8`).

Not ported from the PC port (code, not data): the six battle chatter keys it redirects to recorded
general speech (`clone_voices`), the commanders' radio fallback and hero enter/defeat
announcements, its larger voice and stream counts, and the Xbox squad chatter (new audio, ~4 MB).

Tested in Dolphin with a retail MEM2 size (52 MB): Tatooine Instant Action, Clone Wars, Republic,
several minutes of battle, no crash.

## Cloth Fix (`tools/cloth_fix.py`)

Clonetrooper163's "Cloth Fix" mod (`Battlefront_III_Cloth_Fix.rar`, not in this repository)
fixes the cloth of X1 (in game and in the story cutscenes), Count Dooku and Lando, and the
starfields that overlap the sky in some story cutscenes. It is made for the PC port: copy its two
folders into `DATA/files` and run the community "embedded res compiler" (`compile_all_res.bat`).
The Wii build needs it done differently, which is what the tool does
(`python tools/cloth_fix.py BF3/DATA <Battlefront_III_Cloth_Fix folder>`, `--revert` to undo):

| Part of the mod | Wii build | What the tool does |
|---|---|---|
| 32 models: `ob.war` + `rdata.war` of `ingame_models/x1_texbone_cloth`, `cutscene_models/x1_texbone_cloth`, `ingame_models/lando`, `villains/count_dooku/count_dooku`, LOD 0 to 3 | Read from `ob_wii.pak.00` only (loose copies are ignored) | The mod's files (already Wii format, MD5-checked) are appended to `ob_wii.pak.00` (32-byte aligned) and their index entries in `ob_wii.pak` are repointed. The original data stays in place. |
| `data/bf/timelines/cs00a, cs01, cs05, cs08, cs09a, cs09b, cs16.res` | Compiled `.war` read loose from `embed_wi_v4/data/bf/timelines/` | The mod's `.res` are decompiled from these `.war` and edited. Compared field by field with the original `.war`, the only change is that the `timelineCreateProp` entries creating the cutscene starfield props (`templatename timelineRendererZSpecial`) are gone. The tool removes the same root entries from the `.war` (count in the high half of the word at `0x4C`, (name, record) pairs from `0x50`: the removed pairs are moved after the counted ones, no offset changes). |
| `data/bf/mgrsetup/abmmgr.res` | `embed_wi_v4/data/bf/mgrsetup/abmmgr.war` | `maxPrograms` 122 → 188 and `maxProgramsWii` 64 → 188 (words at `0x68` and `0x70`). |

The changed `.war` are saved as `.war.orig` on the first run; `--revert` restores them and puts
the 32 index entries back (the appended data stays at the end of `ob_wii.pak.00` and is reused
by the next run, so the archive grows only once, by 1.2 MB).

Memory: Dolphin with a retail MEM2 size (52 MB), story mode (Resume campaign, first
checkpoint): main heap free 0x89C20 with the fix against 0x9F1E0 without (about 86 KB more
used), largest free block the same (256 KB).

## Class health pictures (`tools/class_icons.py`)

Community mod *ClassUniqueIcons* by stenci (@stci) (PC port: `data/bf/templates/chrs.res` and
`data/bf/mgrsetup/hudmgr.res`, to compile with the res compiler). The HUD silhouette next to the
health bar comes from the player template's `healthHudImage_standing` / `_crouching`, a key into
`hudmgr`'s `dynamic_images`. In the prototype 11 classes use their faction's base soldier picture,
though a picture for each class is on the disc (`misctex/hud/playerinfo_*`). Compared field by
field with the original sources (plain text in `data_wii.pak`), the mod only changes:

| File | Change |
|---|---|
| `templates.war` (loose, `embed_wi_v4/data/bf/`) | `healthHudImage_*` of 11 player templates: `rep_sharpshooter`, `rep_engineer`, `rep_special_trooper`, `cis_assassindroid`, `cis_engineerdroid`, `imp_heavyshocktrooper`, `imp_sniperscouttrooper`, `imp_pilotsupport`, `imp_specheavy` (uses the existing officer picture), `reb_heavyvanguard`, `reb_snipermarksman`. The 22 new names are appended to the strings section; every later section, the header offsets and the relocation trailer are shifted (data section unchanged, so other tools' in-place edits are unaffected). |
| `hudmgr.war` (loose, `embed_wi_v4/data/bf/mgrsetup/`) | 20 new `dynamic_images` entries in `CloneWarsEra_characters` / `GalacticCivilWarEra_characters`, plus 5 vehicle icons (`CloneWarsEra_vehicles`, `GalacticCivilWarEra_vehicles`) used by the community restored-vehicles mod. New image records and copies of the four dictionaries (old entries + new) are appended to the data section; names and paths to their sections. |

The mod's `chrs.res` also un-comments `imp_officerheavy_planningInventory`, which no template
uses; it is left out. `--revert` gives back the files byte for byte. The restored melee classes mod
(`tools/res_mod.py`, see below) carries the same pictures and applies on top. Dolphin, retail MEM2 (52 MB), Death Star II Instant
Action, Empire scout trooper: the HUD shows the sniper silhouette; no load problem.

## Battle music and clone chatter (`tools/music_vo.py`)

Community mods *Music_and_Clone_VO 1.1* by Clonetrooper163 (@clonetrooper163) and
*FixedHvVandHuntAudio* by The R9 K9 (@somedude0088) (PC port, `.res` files to
compile with the res compiler; not in this repository and not needed by the tool, which carries
the few values it writes). The prototype plays no music in Conquest, Hunt or Heroes vs Villains.
The mod adds, per map, a sound pad at 0,0,0 with `range` 99999, `isMusic`, `loop` and
`playConstantly`, so a music cue plays everywhere on the map (the music volume setting does not
change it). Compared field by field with the Wii `.war` (`python tools/music_vo.py BF3/DATA`,
`--revert` to undo):

| Part of the mod | Wii file | What the tool does |
|---|---|---|
| `setup/<map>/<map>.res`: 25 new sound pads in 15 maps (Conquest music for every map; Heroes vs Villains on Bespin, Coruscant, Death Star, Mustafar, Tatooine, Yavin; Hunt on Bespin, Dantooine, Endor, Tatooine) | `embed_wi_v4/data/bf/setup/<map>/<map>.war` | New root entries. The record right after the root's entries is moved to the end of the data section (its one reference updated) and the root grows into the room; the pads, their `event` records and arrays are appended to the data section, names and strings to their sections (header offsets and relocation table shifted). All the music cues and their DSP files are already on the disc. |
| `mgrsetup/radiochattermgr.res`: 10 battle chatter events get the settings of the others (`priority` high, `rangeToSay` 10 or 20, full settings for `k_LandNcc`, `k_ShipCombat`, `k_ShipGeneral`, `k_ShipNcc`; `k_LandCombat` and `k_LandHeavyEnemy` lose their lower `probability` / longer `minRepTime`) | `mgrsetup/radiochattermgr.war` | The 10 event records are copied to the end of the data section with the new fields; the event list points at the copies. |
| `sound/database/sound.res`: 28 clone trooper voice lists with Temuera Morrison's recorded lines | `sound.war` | Already done by `tools/voice_lines.py` (same lists, from the PC port). The mod differs on two sounds: `bc_l_combat_repclonetrooper` (the mod has 16 of voice_lines' 30 takes; voice_lines kept) and `bc_s_ncc_rep_repclonetrooper` (the mod adds the clone lead's takes 001-003; added to `voice_lines.json` as `mps_00N_clnld`, the names the PC port uses). |

*FixedHvVandHuntAudio* adds Heroes vs Villains / Hunt pads (placed on the map, 1000 m reach) in 7
maps that the pads above already cover map-wide; it is not applied on top. Its `bespin.res` also
carries cloud car spawns from another mod (left out). Left out as well, because they are
differences between the PC files the mod was made from and the Wii files, not part of the mod:
`musicSoundMap` of Coruscant and Dathomir, multiplayer modes of Invisible Hand props, a sound pad
`bg` on the Death Star, `rcSpeech` on Cato and `radiochattermgr`'s `talkingheadstrings` (unknown
to the Wii engine).

Keys: field keys are `type << 24 | offset of the field name in templates.war's names section`
(e.g. `isMusic` = `0x12003CE2`); `0x02xxxxxx` string values are global constants (`true`
`0x02000009`, `BASE` `0x02039089`, `k_heroesVillainsGameMode` `0x02011AF6`, `k_huntGameMode`
`0x02011B2C`, `k_conquestGameMode` `0x0201199C`); a `|` list of modes is a plain string.

Dolphin, retail MEM2 (52 MB), Tatooine Heroes vs Villains: menus, load and play are fine; main
heap free 0x152BC0 with the mod, 0x14D4D0 without (same). **Not confirmed yet: whether the music
is heard on the Wii build.** In audio dumps of about 20 s of play, the menu music shows up
clearly but no music shows in game, with the pads in `tatooine.war` or in `tatooine_sounds.war`
(the Wii build also has a copy of each map's sound pads there). To be checked by ear.

## Community .res mods (`tools/res_mod.py`)

The PC releases of most community mods ship FRD resource sources (`.res` text) and a batch file
that runs the PC res compiler. The Wii build only reads the compiled `.war` files in
`assets/bf/embed_wi_v4/data/bf/`, so `tools/res_mod.py` does that compile:

- `templates/*.res` -> `templates.war`. All templates sources of the disc are plain text in
  `data_wii.pak`. The tool compiles the originals and the mod's files the same way (inheritance,
  `|=`, field definitions, arrays) and writes only the records that differ: a changed template
  gets new records and its path-table entry points at them; new templates and components get new
  entries (their names also go into the names section, which the game uses to intern path names).
  The compiler rebuilds all 3,822 records of the affected original sources exactly.
- `mgrsetup/X.res`, `setup/M/M.res` -> `X.war`, `M.war`: the mod file (FRD-decompiled text) is
  compared with the disc file field by field. New fields and records are added, changed values
  rewritten, and fields the mod removed are dropped (not root entries, nor `soundPad*` music pads).
  Each file is checked again after the merge.

Every file it changes is kept as `<file>.pre_<name>`; `--revert --name <name>` puts them back
(revert mods in the reverse order). Options for what the Wii build cannot take: `--skip FILE`,
`--keep RECORD` (template record stays as on the disc), `--set RECORD.FIELD=VALUE`,
`--leave PATH` (a field of a mgrsetup/setup file stays as on the disc), `--no-delete NAME`.
A block whose class name is unknown (a typo in the mod) gets the class of its siblings.
The game's template name table holds 18,500 paths (20,000 with the `memory` group of
`patch_dol.py`); the disc uses 18,170, both stenci mods together 18,505.

### Restored vehicles (stenci)

Community mod by stenci (@stci): restores cut vehicles and adds vehicle spawns. Fully restored:
Snail Tank, MTT. Partly: T5B, HTT, B-wing, Sith speeder, Geonosian fighter, MSE droid. New
spawns: IFT-X, cloud car, MTT, B-wing, T5B, N-1, Geonosian fighter, Snail Tank; clone hover tank
and AT-TE carry passengers again. Maps changed: Cato Neimoidia, Desolation Station, Dantooine,
Endor, Bespin.

```
python tools/res_mod.py BF3/DATA <mod folder> --name vehicles --leave /cato_hammock/vehicleSlots/slotsPrequel/team0/vehicleSlot03/vehicle --leave /cato_hammock/vehicleSlots/slotsPrequel/team1/vehicleSlot03/vehicle
```

| Mod file | Wii file | Change |
|---|---|---|
| `templates/flying_vehicles.res`, `ground_vehicles.res`, `remoteguns.res` | `templates.war` | 187 records (174 new) in 27 templates (vehicles, their guns and damage descriptions) |
| `mgrsetup/guninfomgr.res`, `vehicle_descriptions.res`, `hudmgr.res` | same names `.war` | 8 gun infos; physics setups of the Sith speeder, Snail Tank, T5B and HTT; T5B HUD icon |
| `setup/{bespin,cato,dantooine,desolation,endor}/*.res`, `testroom/testroom_animation.res` | `<map>.war` | vehicle slots and spawn points, two command posts' owning team on Cato, hero vehicles |

Left out: the AT-TE spawn on Cato (`--leave`). The Wii disc lacks AT-TE animations: with foot IK on,
the walker's IK nodes are not found (null at 0x801c2e34, crash at 0x801c2f3c); with foot IK off,
its gun channel `atteGuns` has no `idle` animation (invalid read 0x78 at 0x800e2294). The slot
keeps its original vehicle. Also left out: the MTT on Cato (CIS slot 3, second `--leave`; the slot keeps
the disc's `cis_stap`). The MTT made the physics (Havok collisions with the ground) so heavy at the
start of a match that the faction screen fell to 2-5 fps on a real Wii for several seconds; in Dolphin
the faction screen showed 8 fps with the MTT and 31 fps without it, then about 44 in both cases. The mod's `setup/mustafar/endor.res` is a copy of Endor (no
`mustafar/endor.war` on the disc) and `bespin - Copy.res` a backup: both skipped.
Dolphin, retail MEM2 (52 MB): Cato Conquest (free 3.4 MB, largest block 2.7 MB), Endor Full
Battlefront (2.5 MB / 2.0 MB) and Desolation Station (340 KB free; 260 KB without the mod) load
and play.

### Restored melee classes (stenci)

Community mod *RestoredMeleeClasses* by stenci (@stci): melee classes for all eras (Republic
lancer, CIS magnaguard, Rebel Wookiee warrior, Imperial royal guard), with their weapons (force
pike, electrostaff, combat staff) and animation maps. Known bugs (from the mod): the magnaguard
walks offset, the clone lancer has no hands, speeder animations.

```
python tools/res_mod.py BF3/DATA <mod folder> --name melee --skip mgrsetup/hudmgr.res --no-delete rep_heavytrooper_trail --set gamemodecomponent.numAllowedPlayers=16 --set conquestGamemode.numAllowedPlayers=16 --set quickmatchGamemode_wii.aiPerTeam=5 --set galacticConquestGamemode.aiPerTeam=20
```

| Mod file | Wii file | Change |
|---|---|---|
| `templates/chrs.res`, `chranimmaps.res`, `lightsaber.res`, `gamemode.res` | `templates.war` | 174 records (161 new) in 32 templates; NPC class mix gets 10 % melee |
| `mgrsetup/chrtemplatemgr.res` | `chrtemplatemgr.war` | 4 new character entries, melee classes in 8 character lists |

Its `hudmgr.res` is the one of *ClassUniqueIcons* (already applied by `tools/class_icons.py`; the
restored vehicles' T5B icon would be lost): skipped. Its `chrs.res` carries the same health pictures
as *ClassUniqueIcons*, so the 11 player templates keep them. Left as on the disc: the entry
`rep_heavytrooper_trail` (commented out in the mod, still listed in `cor_trail`), and the mod's
player and bot counts (`numAllowedPlayers` 64 / 25, `aiPerTeam` 25), which are not part of the
classes; the bot count is set by the NPC cap (24) in `main.dol`. The mod writes
`chrTempleEntry` for the Wookiee entry (typo): it gets `chrTemplateEntry` like its siblings.

## Textures (`tools/`)

Both tools write into `assets/bf/textures_wii.pak`: the new `.wit` is appended to
`textures_wii.pak.00` and the index entry is pointed at it (originals stay in place).
Run `hd_textures.py` first, with every pack in one run: it always starts again from the original
index (`textures_wii.pak.orig`, saved on its first run); `--revert` restores it and cuts the archive
back to its original size. Options after a pack folder apply to that pack; a later pack wins where
two replace the same texture.

| Tool | Entry | Change |
|---|---|---|
| `tools/hd_textures.py <DATA> <pack> --pick 7dff07ee --scale 1` | 1200, menu panel frame (64×64 CMPR) | The panel frame picture from the community Dolphin texture pack (folder `MM/` of the `RABAZZ` pack), at the original size: thinner borders, so the selected label no longer overlaps the left border. The tool can bake any texture of a Dolphin pack (`hd_textures_map.json` maps pack names to entries); MEM2 is tight on a retail Wii, so only this one is used. |
| `tools/hd_textures.py <DATA> <RABAZZ pack> --pick 7dff07ee --scale 1 <skyboxes pack> --scale 1` | 401, 3422, 4492, 6124, 8142, 9776 (sky cube maps of Coruscant, Bespin, Cato Neimoidia); 468, 1123, 1452, 3225, 5306, 5674, 6821, 8423 (sky textures of Hoth, Dathomir, Tatooine, Endor) | *Star Wars Battlefront III skyboxes* by amars464 (@amars464, Dolphin texture pack; [video](https://youtu.be/u5sdjKEDTis)), for Bespin, Cato Neimoidia, Coruscant, Dathomir, Endor, Hoth and Tatooine, at the original size (same memory). The pack's pictures were matched to the disc by their XXH64 (`hd_textures_skyboxes.json`): sky boxes are cube maps (`.wit` format `0x10201` CMPR / `0x10200` RGB565, 6 faces, no mip levels), one picture per face, faces the pack does not have stay; Tatooine's and Endor's pictures of the alpha plane replace the game's. Not baked: 5 smaller mip levels (rebuilt from the full-size picture) and `end/…8fad0c752cf249d3` (no texture of this build has that hash). |
| `tools/loading_screen.py <DATA> <picture>` | 6046, `misctex/gui/interface/loading_background` (512×256 RGB565) | The Xbox 360 loading picture (1280×720, upright; not in this repository), resized and stored bottom row first like the original. |

### fpsview

First-person view, as the PC port's first / third person toggle.

| Address | Change |
|---|---|
| `0x800E1D5C`, `0x800E1DD0`, `0x8021EF50` | `lwz r0, -0x62B4(rX)` → `li r0, 0`. The constant `k_wiiDisableFirstPersonAssets` (global `0x80749D4C`, from `data/common/constants`) is 1 on the Wii and leaves out the first-person arms and gun; the PC port sets it to 0. Measured in Dolphin with the retail MEM2 size: Coruscant 3.1 MB free in game (4.4 MB without). |
| `0x8016D498` | The player update asks the input mapper for `toggleFirstThirdPerson` (no Wii rule binds it) → `bl 0x80539A50`. On a new press of Classic **D-pad left or right** (classic hold `0x800057D2` bits `0x8002`, infantry context `0x800057E0` = 0, not while the hero offer is shown: byte `0x80005421`), or when Wiimote **D-pad down** is held about 1 s (30 game frames, KPAD hold `0x80A43520` bit `0x0004`), or when the byte `0x80539C8C` is set, it switches the view with SetViewMode `0x8012A5E4(r30, r31, mode, 0xC)`: view mode (`[prop + 0x24C] + 4`) 6 = first person ↔ 7 = third person. It answers 0, so the game's own mode cycle (`0x8012A6D8`) does not run. Code in unreferenced runs `0x80539A50`, `0x80416A8C`/`0x804166F4`, `0x804F0600`; long-press counter at `0x80539C8D`. |
