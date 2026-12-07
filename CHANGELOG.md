# Changelog

All notable changes to this project are listed here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.3.0] - 2026-12-07

### Added

- **Voice lines:** soldiers, heroes and command post officers say their recorded lines instead of placeholder takes, and the commanders' radio voice is heard, as in the PC port 0.4.2 (Clonetrooper163's voice lists). Clone troopers now talk in battle with the clone lead's recordings (plus three non-combat takes from the community mod *Music_and_Clone_VO* by Clonetrooper163). Data only, no new audio: `tools/voice_lines.py`.
- **Silent placeholder voice lines:** the 2994 voice lines that were never recorded no longer play the placeholder recording; they are silent, as in the PC port 0.4.3. Only the `sounds_wii.pak` index changes: `tools/silent_placeholders.py`.
- **Battle music** (community mod *Music_and_Clone_VO 1.1* by Clonetrooper163, which also covers *FixedHvVandHuntAudio* by The R9 K9): a map-wide music sound pad in 15 maps for Conquest, and on the maps that have it Heroes vs Villains and Hunt music; soldiers' battle chatter plays more often (radio chatter settings from the mod). `tools/music_vo.py`. Not yet confirmed by ear on the Wii build.
- **Restored vehicles** (community mod by stenci): cut vehicles come back and new vehicle spawns are added on Cato Neimoidia, Desolation Station, Dantooine, Endor and Bespin (Snail Tank and MTT fully restored; T5B, HTT, B-wing, Sith speeder, Geonosian fighter and MSE droid partly; spawns for the IFT-X, cloud car, MTT, B-wing, T5B, N-1, Geonosian fighter and Snail Tank; the clone hover tank carries passengers again). The AT-TE spawn on Cato is left out: the Wii disc lacks the AT-TE's animations and the game crashes when it spawns. The MTT is also left out on Cato: its physics made the faction screen drop to a few fps at the start of a match. Applied by the new `tools/res_mod.py`, which compiles a PC mod's `.res` sources into the Wii's `.war` files; the mod's files are not included.
- **Melee classes** (community mod *RestoredMeleeClasses* by stenci): a melee class for every era (clone lancer, magnaguard, Wookiee warrior, royal guard), with their staffs and pikes; bots pick them too. Known bugs from the mod: the magnaguard walks offset, the clone lancer has no hands, some speeder animations. The mod's player and bot counts are not applied (the bot cap stays at 24). `tools/res_mod.py`; the mod's files are not included.
- **Skyboxes** (community skyboxes by amars464, Dolphin texture pack): new skies on Bespin, Cato Neimoidia, Coruscant, Dathomir, Endor, Hoth and Tatooine, baked into the disc's textures at their original size (no extra memory). `tools/hd_textures.py` now takes several packs in one run and handles sky cube maps.
- **First-person view:** press **D-pad left or right** on the Classic Controller, or hold **D-pad down** about 1 s on the Wiimote, to switch between third-person and first-person view; first-person arms and gun are on, as in the PC port.

### Changed

- **Classic Controller:** hold **a** to sprint (a tap still crouches / stands up); b no longer sprints, it only jumps. In vehicles and ships, **−** now shows the scores, as on foot (b switches seats / pilot and bomber view). D-pad left / right no longer change weapons on foot (up and down still do): they switch the view, except while a hero offer is shown (left accepts, right declines).

### Fixed

- **Classic Controller in vehicles and ships:** after the scores screen (or the pause menu), the controls no longer switch to a Wiimote-like mode (pointer steering, left stick acting as the D-pad, Wii button icons). The game's own "menu open" test is now used (`tools/gameplay_flag.py`).
- **Vehicle prompts:** "Bombing Camera", "Pilot Seat", "Switch Position", "Cycle Turret" and "Press … to switch seats" now show their button with the Classic Controller (b); they had no icon, even with the Wiimote. With the Wiimote they now show − although the button is 2 (`tools/switch_seats_prompt.py`).
- The game's template table now holds 20,000 entries instead of 18,500, so both stenci mods fit (past 18,500 the level load crashed).
- **Restart Mission** no longer hangs on the loading screen (it ran out of memory with the 52 MB of a retail Wii). Three mostly empty memory pools (navigation, menus, interface) were made smaller, and the texture cache is 3.75 MB instead of 4 MB.
- Walls you could see through and blurry or white models on Cato Neimoidia and Bespin: the model streaming buffer is back to its original 4 MB (an earlier fix had cut it to 2 MB).
- Crash after a few minutes on Cato Neimoidia with the restored vehicles: destroying an object that has no animations (DSI at `0x80061968`) no longer crashes.
- **Cloth Fix** by Clonetrooper163: X1 (in game and in the story cutscenes), Count Dooku and Lando have working cloth, and the story cutscenes no longer show overlapping starfields. `tools/cloth_fix.py` applies the mod to the Wii build (models inside `ob_wii.pak`, cutscene timelines and `abmmgr` edited in the compiled `.war`); you need the mod's archive, its files are not included.
- **Class health pictures** (community mod *ClassUniqueIcons* by stenci): the soldier silhouette next to the health bar now matches the class for 11 classes (sharpshooter, engineer and special trooper; assassin and engineer droids; heavy shock trooper, scout sniper, pilot and officer; Rebel vanguard and marksman) instead of the base soldier's. The pictures were already on the disc. `tools/class_icons.py` edits the compiled `templates.war` and `hudmgr.war`.
- Minimap: soldier, vehicle and ship icons were hidden by the round mask; only icons outside the disc are hidden now.
- Spawn selection screen: the crosshair now sits exactly on the selected spawn point in 4:3 and 16:9 (it was a little too far from the screen centre, so slightly off the ring), and the spawn name stays beside the crosshair box.

## [0.2.0] - 2026-12-05

### Added

- **Loading screen:** the Xbox 360 loading picture replaces the Wii one (`tools/loading_screen.py`; the picture is not included).
- **Loading bar:** Xbox 360 style (grey, thicker), aligned with the picture's frame in both 4:3 and 16:9.

### Fixed

- The Munificent frigate's hull is no longer transparent (*Munificent Hull Transparency Fix* by Surestsafe).
- Mustafar: the broken water effect of the level is removed (fix by Surestsafe; `patch_data.py`).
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

[Unreleased]: https://github.com/firestar300/swbf3-wii/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/firestar300/swbf3-wii/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/firestar300/swbf3-wii/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/firestar300/swbf3-wii/releases/tag/v0.1.0
