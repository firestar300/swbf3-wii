# Open issues

## Story mode: black 3D view, then a hang (real Wii)

First mission ("Accompany Master Ferroda"): the HUD and objective show, the
game keeps running (~19 fps) but the 3D view stays black, then the console hangs.

- Dolphin, retail MEM2 + EFB/XFB to RAM + EuRGB60: black 3D view as well.
- Dolphin, same but NTSC: black for a while, then the scene appears and the
  mission plays.
- Real Wii with USB Loader GX "Force NTSC": still black, then a hang/crash.
  USB Loader GX may not change what the game reads at `0x800000CC`.

Leads:
1. Another hardcoded 448-line render target used only in story mode
   (cutscenes, briefing effects). Search for more `0x1C0` heights and EFB copy
   destinations, as for patches `video`.
2. Memory: story maps may need more MEM2 than Instant Action. Candidates in
   [memory-map.md](memory-map.md) (`/tmp/parts.dat` 4 MB, sound 2.5 MB).
3. Force NTSC inside `main.dol` (write 0 to `0x800000CC` at the entry point)
   to rule out the video mode on hardware.

A photo of the crash screen (if any) is the next thing needed.

## Missing files on the disc

The game asks for files that are not on the disc (`american.txt`,
`loading_planet_*.wit`, several `dgeom.war`). The game handles it, but some
loading screens and detail geometry are missing.

## Memory headroom

Only one map was tested on hardware. Large maps with vehicles, space battles
and Galactic Conquest may still run out of MEM2.

## Minimap: differences with the PC port

The minimap and the pause-menu map now show the level's map and icons
(see [patches.md](patches.md#minimap); tested in Dolphin with the retail MEM2
size on Tatooine and Coruscant, not yet on a real Wii). Not ported from the
PC port, all look choices: the `map_box` ring around the round corner map,
smaller icons, a solid backing and fading edges on the big map. Two story levels
(`tatooine/tat_training`, `yavin/yavin_story`) have no `minimapsets` entry,
so they still have no map picture; the PC port adds one in code.
