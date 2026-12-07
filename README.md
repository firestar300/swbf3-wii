# Star Wars Battlefront III (Wii prototype) on a retail Wii

Patches and tools that make the **Star Wars Battlefront III Wii prototype
(build r2.91120a, Nov 21 2008)** boot and play on a retail Wii, with
24 MB MEM1 and about 52 MB of usable MEM2. The prototype was built for a
128 MB development kit.

> This repository contains **no game data and no Nintendo/LucasArts files**.
> You need your own dump of the prototype disc.

Full documentation: [docs/](docs/README.md) (investigation log, patch details,
memory map, debugging with Dolphin, controls, open issues).

## Status

| | |
|---|---|
| Boot, menus | ✅ |
| Instant Action | ✅ (Tatooine; about 13 fps with the original 32 bots, smooth on a real Wii with the bot cap (23 bots + the player)) |
| Story mode | ❌ black 3D view, then a hang on real hardware (works in Dolphin NTSC) |
| Classic Controller | ✅ menus and infantry tested on a real Wii; heroes tested in Dolphin; vehicles not tested yet |
| Minimap, pause-menu map | 🧪 map pictures and icons fixed, tested in Dolphin (retail MEM2 size), not yet on hardware |

## What the patches fix

| Address | Group | Fix |
|---|---|---|
| apploader `0x1C230` | apploader | Skip the console check that shows *Error #001* when MEM2 is not 128 MB |
| apploader `0x00C80` | apploader | Skip the retail rule "no DOL section above 0x80900000" |
| ticket / TMD | signing | Issuer switched to the retail chain so `wit` can fakesign |
| `0x803E1464` | video | Full-screen image buffer 0x8C000 → 0xBC000. The game hardcodes 448 lines, but a PAL/480p Wii copies 480: the overflow zeroed a heap header (crash at boot) |
| `0x803EB208` | video | Render target pool 0xAF000 → 0xEF000 (same overflow, crash in menus) |
| `0x803F2450`, `0x80720224` | video | 480i / composite: 480p only when a component cable is detected (it used to follow the console's 480p setting alone: no picture on composite); PAL 50 Hz mode reduced to 480 lines |
| `0x803580F8`, `0x803A0ED0`, `0x803B1238` | memory | GUI, nav and menu sub-heaps cut to what they use (2 MB freed). "Restart Mission" needs ~3.6 MB more than a running match; without this the loading screen hangs |
| `0x803EB2A0` | memory | Texture block cache 8 MB → 3.75 MB. Retail MEM2 is ~52 MB; maps ran out of memory |
| `0x804862C4` | dolphin | `DCStoreRange` ignores a NULL address (render targets created without a buffer; only Dolphin's accurate cache mode complains) |
| `0x80005F70`, `0x800061FC` | memclear | Clear free MEM1/MEM2 at boot (as Dolphin does) |
| `0x80005FE0`, `0x803A37E0`, `0x803A38E8` | heapdiag | Heap diagnostic: on a broken heap link the crash screen shows `SRR0 = 0x80006014`, `DAR = block - 0x40000000`, `LR = block size`, `CR = block header` |
| `0x80AAE6D6`, `0x8046838C`, `0x803E5DB0` | ui | Debug overlay off by default; hold **2** (or **Y**) ~2 s to toggle it |
| `0x80468360`, `0x80005868` | ui | Classic Controller translated into Wiimote + Nunchuk |
| `0x800FFFA8`, `0x802BAC8C`, `0x800FFE60`, `0x800FFF44` | minimap | Minimap and pause-menu map: icons were untextured squares (atlas never bound) and the map picture was never drawn (the level's `minimapsets` list was read and dropped); map pictures shown with their red channel as transparency, loaded from smaller `*_wii.wit` copies to save MEM2 |
| `0x80307F30` | perf | Bot cap: the match-start spawner made 32 NPCs in Instant Action (plus their vehicles), about 13 fps on a real Wii; it now makes 24 at most (23 bots seen in game) |
| `ob_wii.pak.00` (data) | data | Munificent frigate hull no longer see-through (community fix by Surestsafe; one material flag, applied by `patch_data.py`); Mustafar water effect removed (fix by Surestsafe, `patch_data.py`) |
| `0x80153A50`, `0x800C2BAC`, `0x803C0E14`, `0x8009DD7C`, `0x800C2DA8`, `0x800C1F3C`, `0x800C231C` | menus | Faction cards without the stretched unit pictures; no white square on the spawn screen; spawn screen crosshair on the selected spawn point; class avatars keep their shape in 4:3; in 4:3, menu text cut at the screen edge is moved back inside (respawn stats, spawn hint) |
| `0x801B37F0`, `0x801B3964` | loading | Loading bar fits the frame in 4:3 and reaches the end (it stopped at 90 %) |
| `templates.war` (data) | data | Xbox 360-style loading bar (grey, thicker; `patch_data.py`) |
| `sound.war`, `templates.war` (data) | data | Voice lines: recorded takes instead of placeholder ones (clone troopers, heroes, command post officers) and the commanders' radio voice, as in the PC port (`tools/voice_lines.py`) |
| `sounds_wii.pak` (index) | data | Voice lines that were never recorded are silent instead of playing the placeholder recording, as in the PC port (`tools/silent_placeholders.py`) |
| `ob_wii.pak`, timelines, `abmmgr.war` (data) | data | Clonetrooper163's Cloth Fix: cloth of X1, Count Dooku and Lando, no overlapping starfields in story cutscenes (`tools/cloth_fix.py`, needs the mod's files) |
| `templates.war`, `hudmgr.war` (data) | data | Class-specific health silhouettes for 11 classes (community mod *ClassUniqueIcons* by stenci, `tools/class_icons.py`) |
| `<map>.war`, `radiochattermgr.war` (data) | data | Battle music sound pads in 15 maps and livelier battle chatter (community mod *Music_and_Clone_VO* by Clonetrooper163, `tools/music_vo.py`; music not yet confirmed by ear) |
| `0x8043E52C`–`0x8043E928` | memory | Template name table 18,500 → 20,000 entries (the community vehicle and melee mods together add more templates than the game held) |
| `templates.war`, `<map>.war`, `guninfomgr.war`, `vehicle_descriptions.war`, `hudmgr.war` (data) | data | Restored vehicles and new vehicle spawns on Cato Neimoidia, Desolation, Dantooine, Endor and Bespin (community mod by stenci, `tools/res_mod.py`, optional) |
| `templates.war`, `chrtemplatemgr.war` (data) | data | Melee classes for all eras (community mod *RestoredMeleeClasses* by stenci, `tools/res_mod.py`, optional) |
| `textures_wii.pak` (data) | data | Menu panel frame with thinner borders, new skyboxes for 7 planets (community skyboxes by amars464) and the Xbox 360 loading picture (`tools/hd_textures.py`, `tools/loading_screen.py`, optional) |

Classic Controller mapping: left stick = Nunchuk stick, right stick = aim
(pointer), ZR/R = B (fire), ZL/L = Z, A = A, B = C, X = 1, Y = 2,
D-pad, +, − and HOME as on the Wiimote.

## Build

Requirements: Python 3, [Wiimms ISO Tools](https://wit.wiimm.de/) (`wit`),
and the prototype disc. You also need `cert.bin` from **any retail Wii game
you own** (the prototype only has development certificates).

1. Extract the whole disc with Dolphin (right-click > Properties >
   Filesystem > Extract Entire Disc) into a folder, e.g. `BF3`.
2. Patch the files (keep the originals):
   ```
   python patch_dol.py       BF3/DATA/sys/main.orig.dol      BF3/DATA/sys/main.dol
   python patch_apploader.py BF3/DATA/sys/apploader.orig.img BF3/DATA/sys/apploader.img
   python patch_ticket_tmd.py BF3/DATA
   python patch_data.py      BF3/DATA
   python tools/voice_lines.py BF3/DATA
   python tools/silent_placeholders.py BF3/DATA
   python tools/class_icons.py BF3/DATA
   python tools/music_vo.py BF3/DATA
   ```
   (copy `main.dol` to `main.orig.dol` and `apploader.img` to
   `apploader.orig.img` first). Replace `BF3/DATA/cert.bin` with the
   `cert.bin` of a retail game.
   `patch_dol.py --only video,memory` applies a subset of the groups.
   `patch_data.py` fixes game assets (the see-through Munificent hull and the
   Mustafar water effect, community fixes by Surestsafe, inside `ob_wii.pak.00`; the loading bar size and colour in
   `templates.war`); `--revert` undoes it.
   `tools/voice_lines.py` swaps placeholder voice takes for recorded ones
   (see `docs/patches.md`); `--revert` undoes it.
   `tools/silent_placeholders.py` makes the remaining placeholder voice lines
   silent; `--revert` undoes it.
   Optional textures and mods (you need the files, they are not in this repository):
   ```
   python tools/hd_textures.py BF3/DATA <RABAZZ texture pack folder> --pick 7dff07ee --scale 1 <skyboxes folder> --scale 1
   python tools/loading_screen.py BF3/DATA <Xbox 360 loading picture, 1280x720>
   python tools/cloth_fix.py BF3/DATA <extracted Battlefront_III_Cloth_Fix folder>
   python tools/res_mod.py BF3/DATA <restored vehicles mod folder> --name vehicles --leave /cato_hammock/vehicleSlots/slotsPrequel/team0/vehicleSlot03/vehicle --leave /cato_hammock/vehicleSlots/slotsPrequel/team1/vehicleSlot03/vehicle
   python tools/res_mod.py BF3/DATA <RestoredMeleeClasses folder> --name melee --skip mgrsetup/hudmgr.res --no-delete rep_heavytrooper_trail --set gamemodecomponent.numAllowedPlayers=16 --set conquestGamemode.numAllowedPlayers=16 --set quickmatchGamemode_wii.aiPerTeam=5 --set galacticConquestGamemode.aiPerTeam=20
   ```
   `tools/res_mod.py` compiles a PC mod's `.res` sources into the Wii's
   `.war` files (no PC res compiler needed; `--revert --name <name>` undoes
   it; run it after `tools/class_icons.py`). Both stenci mods need the
   `memory` group of `patch_dol.py` (bigger template table). The options
   above leave out what the Wii build cannot take; see `docs/patches.md`.
   `tools/cloth_fix.py` applies Clonetrooper163's Cloth Fix (cloth of X1,
   Dooku and Lando, overlapping starfields in story cutscenes) without the
   PC res compiler; see `docs/patches.md`.
   Copy the extra disc files (Classic Controller button icons, smaller
   minimap pictures):
   ```
   cp -r files/* BF3/DATA/files/
   ```
3. Build the image:
   ```
   wit copy BF3/DATA RABAZZ.wbfs --wbfs --split
   ```
4. Copy `RABAZZ.wbfs` **and** `RABAZZ.wbf1` into
   `wbfs/Star Wars Battlefront III proto [RABAZZ]/` on the USB drive.

## USB Loader GX settings

- Game IOS: 222 (Hermes cIOS v5.1, base 38), the setup tested on a real Wii. A d2x cIOS 249 (base 56) setup was reported to give a black screen and a controller disconnect (under investigation). IOS 251 froze our test console.
- Block IOS Reload: On
- Video mode: Force NTSC (the default also works for menus and Instant Action)
- Ocarina, Debugger, Alternate DOL, NAND emulation: Off

## Testing in Dolphin like on a retail Wii

Dolphin hides these bugs by default. To reproduce the console:

```
Dolphin.exe -C Dolphin.Core.RAMOverrideEnable=True -C Dolphin.Core.MEM1Size=25165824 \
            -C Dolphin.Core.MEM2Size=54657024 -C Dolphin.Core.CPUThread=False \
            -C GFX.Hacks.EFBToTextureEnable=False -C GFX.Hacks.XFBToTextureEnable=False \
            -e RABAZZ.iso
```

- `MEM2Size=54657024` gives the same arena as a retail IOS (0x90000800–0x933E0000).
- EFB/XFB copies to RAM: the GPU really writes into game memory, like the console.
- The game picks 480-line copies only when the TV mode at `0x800000CC` is EuRGB60 (5);
  Dolphin reports NTSC for this disc. `tools/` shows how to force it through the GDB stub.

## Tools

- `tools/gdb.py`: minimal client for Dolphin's GDB stub
  (`-C Dolphin.General.GDBPort=2345`; `g` returns GPRs only, `p40` = PC, `p43` = LR).
- `tools/dol.py`, `tools/xref.py`: DOL parser / disassembler and call-site finder (capstone).
- `tools/ppcasm.py`: tiny PowerPC encoder used to write the code caves.
- `tools/inject_full.py`: injects a patched DOL into a running Dolphin through GDB.
- `tools/bigalloc.py`: lists large fixed-size heap allocations.
- `tools/watch_ios_mem2.py`, `tools/runtest.ps1`, `tools/capture.ps1`: test helpers.
  Some contain absolute Windows paths from the original setup; adjust them.

Note: with `AccurateCPUCache`, memory read through the GDB stub can be stale.
