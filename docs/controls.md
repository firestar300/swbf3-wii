# Controls

The prototype only supports the Wiimote + Nunchuk (control schemes for Xbox 360
and PC exist in the data but not for the GameCube pad).

## Debug overlay

The build draws its statistics (props, NPCs, vehicles), "Gold Debug Build",
the frame rate and `[ART] …` warnings. They are driven by a byte at
`0x80AAE6D6` that the shipped build sets to 1.

- Off by default after patching.
- **Hold 2 (or Y on the Classic Controller) for about 2 seconds** to toggle it
  (60 frames; at 30 fps that is 2 s).

## Classic Controller

The game reads controllers with `KPADRead` (16 samples per call, 0x84 bytes
each, buffer at `0x80A43520 + chan × 0x840`). After each call, samples whose
`dev_type` (offset `0x5C`) is Classic (2) are rewritten as Nunchuk (1):

| Classic | Becomes |
|---|---|
| Left stick | Nunchuk stick; in menus and pause it also acts as the D-pad |
| Right stick | Camera, **in gameplay only** (flag at `0x8087E293`), see below |
| ZR, R | B (fire) |
| ZL | Z |
| L | C |
| A | A |
| B | B (fire), so on-screen prompts such as "A + B" match |
| X | 1 |
| Y | 2 |
| D-pad, +, −, HOME | same on the Wiimote |

In menus and pause the pointer is marked invalid and parked off-screen, and the
menu cursor is not drawn while channel 0 uses a Classic Controller: the GUI draw
code at `0x8028CDCC` (`cmpwi r29, 3`, skips the cursor sprite) calls a check at
`0x80004D68` that reads a flag at `0x80005D10` set by the KPAD hook. The cursor
comes back as soon as a Nunchuk is used again.

Motion data of the Wiimote and of the Nunchuk is replaced by the at-rest values
measured in Dolphin (gravity `(0, −1, 0)`, `acc_value = 1`, horizon `(1, 0)`),
so tilting the Wiimote does nothing and flying vehicles stay level
("Flying vehicle roll" relies on tilt).

### Right stick in game: fixed reticle, stick turns the camera

With a Classic Controller the reticle stays at the centre of the screen and the
right stick turns the camera, like a dual-stick console shooter.

The game turns the camera in `0x8016E99C` when the pointer leaves a dead zone
(the turn input is stored at `0(r29)`/`4(r29)`, globals
`k_pointerMin/MaxDeadzone` at `0x8075BF64/68`). A hook at `0x8016EB44` calls
`0x80004380`, which, while the Classic flag is set, replaces that turn input with
`K × v × |v|` from the right stick (`K = 1.0`, float at `0x80004F20`, Y
inverted so pushing up looks up) and sets a "used" byte (`0x80004F1C`).

The KPAD hook (`0x80004468`) then writes the pointer at `(0, 0)` (centre, valid)
when that function ran on the previous frame. For modes that do not go through it
(some vehicles), it falls back to the previous behaviour: smoothed pointer
`0.6 × v × |v|` (low-pass α = 0.35, factor at `0x80005D28`).

Status: tested in Dolphin (Tatooine, Instant Action): reticle centred, yaw and
pitch work, Wiimote pointer aiming unchanged once the Nunchuk is used again.

### Menus and the hidden pointer

The prototype's menus select the item under the pointer every frame. When the
pointer is lost (Wiimote not aimed at the screen), KPAD keeps the last valid
position, so the item under it keeps stealing the focus and the D-pad seems
stuck (this also happens with the original Wiimote + Nunchuk). With a Classic
Controller, the patch keeps the hidden pointer valid but parked in the
top-left corner (−0.95, −0.95), over no menu item, so D-pad/stick navigation works.

### Diagnostics

With the debug overlay on, the "Gold Debug Build" line shows four hex words
instead of the revision: raw channel-0 `dev_type<<24 | samples<<16 | classic hold`,
raw left-stick X and Y (float bits), and the Wiimote hold bits the game receives
after translation.

### Right stick as a mouse in menus

Some screens (planet grid, Options > Controls) only support up/down with the
pointer. With a Classic Controller, the right stick moves a virtual pointer in
menus (speed 0.03/frame, clamped to ±1). While it moves and for 2 s afterwards
the cursor is shown and hovering works (A selects); then the pointer is parked
again and the D-pad/left stick take over. Code at `0x80004238`, state at `0x80004F00`.

### Heroes (Jedi and other melee heroes)

The prototype gives melee heroes an automatic follow camera that ignores look
input: the pointer only moves the saber. The game asks `0x8006B460` whether a
prop uses that hero (melee) mode; eight call sites (player controls, on-foot
component, camera) act on the answer. The PC port
(`hero_soldier_camera` in its settings) makes it answer "no" for the human
player's hero, which gives the hero the soldier's camera and controls.

With a Classic Controller the same is done here: `0x8006B460` branches to
`0x80004568`, which remembers the prop passed by the player-controls call site
(`LR = 0x80151908`, stored at `0x80004F24`) and returns 0 for that prop. AI
heroes and the Wiimote + Nunchuk keep the original behaviour.

Status: tested in Dolphin (Heroes vs Villains, Tatooine, Mace Windu): the right
stick turns the camera.
