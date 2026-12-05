# Changelog

All notable changes to this project are listed here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-12-05

### Added

- **Loading screen:** the Xbox 360 loading picture replaces the Wii one (`tools/loading_screen.py`; the picture is not included).
- **Loading bar:** Xbox 360 style (grey, thicker), aligned with the picture's frame in both 4:3 and 16:9.

### Fixed

- The Munificent frigate's hull is no longer transparent.
- The loading bar now reaches the end of its frame (it used to stop at 90%).
- Spawn selection screen: the big white square at the bottom right is gone.

### Changed

- **Menus:** the panel frame has thinner borders, so the selected label no longer overlaps the left border (`tools/hd_textures.py`).
- **Faction selection:** the stretched unit pictures are no longer shown (clones, droids, Rebels, Empire). The logo, name and frame remain.
- **Class selection:** in 4:3, the class avatars keep their proportions and stay inside their row.
- **4:3 screens:** text that was cut off at the left edge is now shown in full (spawn screen hint, respawn stats). Nothing changes in 16:9.
- **Minimap:** new dark teal colour with cyan lines, closer to the PC version.

### Testing status

- Tested in Dolphin only, except the Munificent fix, which was checked on a real Wii.
- Known limit: in 4:3, the spawn point name that follows the cursor can still be cut off when the cursor is at the far left.

## [0.1.0] - 2026-12-02

First release: the prototype (build r2.91120a, Nov 21 2008) boots and plays Instant Action on a retail Wii.

### Added

- Patches for a retail Wii: apploader checks skipped (*Error #001*, DOL size), retail signatures for `wit`.
- Classic Controller support, translated into Wiimote + Nunchuk: console-style controls, right-stick camera and centred reticle (soldiers and heroes), right-stick mouse in menus, Classic button icons, hero offer on the D-pad.
- Minimap and pause-menu map: textured icons, map pictures loaded from the level's `minimapsets` (smaller `*_wii.wit` copies to save memory), round blue corner map as in the PC port.
- Debug overlay hidden by default (hold **2** or **Y** to toggle it).
- Heap diagnostic shown on the crash screen.

### Fixed

- Crash at boot and in the menus: the full-screen image buffer and the render target pool were too small for the 480 lines a retail Wii copies.
- Crash when loading a map: texture cache reduced from 8 MB to 4 MB to fit the ~52 MB of MEM2 of a retail Wii; free memory cleared at boot.
- Heroes vs Villains crash at spawn.
- Video: 480i on composite cables (480p only with a component cable); PAL 50 Hz mode reduced to 480 lines.
- Dolphin: `DCStoreRange` on a NULL address.

### Changed

- Instant Action bots capped at 16 (about 13 fps with the original 32 on a real Wii).

[0.2.0]: https://github.com/firestar300/swbf3-wii/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/firestar300/swbf3-wii/releases/tag/v0.1.0
