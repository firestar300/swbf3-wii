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
| Right stick | Camera, **in gameplay only** (see "Gameplay or menu" below) |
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

### Gameplay or menu

The KPAD hook and the button icons need to know whether the player is in a menu.
The first version read the byte `0x8087E293`, found by a memory diff (1 in gameplay,
0 in menus). It is in fact an argument of a render-state callback (`0x803EADD8`), and
after the scores screen in a vehicle or ship it stayed 0: the game then behaved as in a
menu (right stick = mouse pointer, so the ship steered like with a Wiimote; left stick
= D-pad; Wii icons).

`tools/gameplay_flag.py` adds a second source. The player update asks `0x8011D4E4`
whether a menu is open for the player (`0x80308A94`); the next instruction
(`0x80308A98`) now calls `0x80004CD0`, which stores "menu open, or player not in play"
(`[player + 0x68] != 3`, it is 2 on the spawn screen) at `0x80004D20` and re-arms a
counter at `0x80004D24`. The KPAD hook (`0x80005B50` → `0x80004C80`) counts it down:
gameplay = old byte set, or (counter running and no menu open). The result is kept at
`0x80004D25` for the icon code (`0x800043CC`). Menus outside a match (no player
update) still use the old byte.

Status: tested in Dolphin (2026-12-07): ship, scores open / closed, pause with the
right-stick pointer, spawn screen, on foot.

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

## Console-style layout (Classic Controller)

Like the PC port, the Classic Controller gets a console (PS3 / Xbox 360) layout,
including the actions that are motions on the Wii. The prototype's own
`playerInputMapper_console360` / `consolePS3` schemes are empty, so the layout is
written into the game's input mapper (`CPlayerInputMapper`, entries at
mapper `+0x3C08`, 0x38 bytes each, value at `+0x30`):

- after the raw-input loop (`0x8030923C`), `tools/console_ctl.py` rewrites the raw
  Wii inputs (`A`, `B`, `C`, `Z`, `one`, `two`, `plus`, `minus`, `digital*`,
  `l/r/u/dRoll`) from the Classic buttons, with one table per context
  (infantry, hero, vehicle / turret / passenger);
- after the rules (`0x80309544`), actions that share a Wii input are kept on
  their own Classic button (activate = x, reload = y, block = L).

| Classic | PS equivalent | Infantry | Hero (Jedi / Sith) | Vehicle |
|---|---|---|---|---|
| ZR | R2 | Fire | Saber swing | Fire |
| R | R1 | Grenade / secondary | Force power | Secondary fire |
| ZL | L2 | Zoom / lock target | Lock-on | Lock on |
| L | L1 | Melee | Block | Turret secondary / detonate |
| b | ✕ | Jump | Force jump (hold: force sprint) | Switch seats / pilot ↔ bomber view |
| a | ○ | Tap: crouch / stand up. Hold (~0.5 s): sprint | Roll (+ left stick direction) | Evasive roll (+ left stick) |
| y | □ | Reload | Ignite saber | Exit / land |
| x | △ | Use / enter vehicle | Use | Exit vehicle |
| D-pad up | | Next primary weapon (hold: weapon screen) | | |
| D-pad down | | Next secondary weapon | | |
| D-pad left / right | | First / third person view (during a hero offer: left accepts, right declines) | | |
| − | Select | Scores | Scores | Scores |
| + | Start | Pause | Pause | Pause |
| HOME | | Holocron / awareness | | |

How the changes of 2026-12-06 work (`tools/console_ctl.py`, `tools/fps_view.py`,
`tools/hero_offer.py`; rebuild them alone with `tools/rebuild_controls.py`):

- **Sprint on a.** The Wii rules bind both jump (tap) and sprint (hold 0.5 s) to the
  Wii A button, and crouch to `minus` (new press). The rewrite counts how long `a`
  is held (`0x80005420`): released before 12 mapper updates, it sends a one-frame
  `minus` pulse (crouch / stand up); after the rules, `playerSprint` is set from that
  counter (≥ 12) in the infantry context, so b no longer sprints there (b still
  jumps on release, as the original Wii A). Jedi keep the original rules.
- **Scores in vehicles.** The Wii input `two` is taken by the `switchSeats` rules in
  vehicles, so `miscMenu` (scores) never fired. `−` is no longer mapped to `two` in
  vehicles (b still is). The player update asks the mapper for `miscMenu` at
  `0x80308B68`; that call now goes to `0x800050E0`, which also answers "yes" on a new
  press of `−` in the vehicle context (previous Classic hold kept at `0x80005424`).
  The scores cannot open while a hero offer is on screen (the game's own rule).
- **First-person view on D-pad left / right** (see below). Infantry D-pad left and
  right no longer duplicate down / up for the weapons.
- One more mapper entry is looked up by name (`playerSprint`): name at `0x80005400`,
  pointer at `0x80005418`.

Status: infantry and hero tested in Dolphin (every action above reaches the
mapper); vehicles tested for the scores (2026-12-06).

## Button icons with a Classic Controller

On-screen prompts replace tags such as `[weaponFire]` with icons from the texture
`misctex/buttons/padbuttons` (384×240, 6×4 cells of 64×60, CMPR colour + CMPR
alpha). Each icon char is looked up in a 28-entry table at `0x806FB330`
(char, cell x, cell y).

With a Classic Controller, the glyph draw code (`0x80344A4C` → `0x80005468`)
binds `padbuttons_classic.wit` instead. This is a loose file on the disc, at
`files/assets/bf/tex_wi_v2/misctex/buttons/padbuttons_classic.wit` (it ships in
this repository under `files/`). It is loaded once with the loose-file flag
`0x10000` of the texture loader `0x80392CC0`. The cell table is rewritten
(`0x800043B0`) for the controller and context, so each Wii icon shows the Classic
button that now drives that action: menus (a, b, L, ZL, x, y by name),
infantry, hero, vehicle.

The Classic sheet is built from the game's own sheet by
`tools/make_classic_wit.py` with the Classic Controller icons of
[SmashWiki](https://www.ssbwiki.com/Category:Button_icons_(Wii)) (a, b, x, y, L,
R, ZL, ZR replace A, C, B, Z, 1, 2).

Switch seats prompts ("Bombing Camera", "Pilot Seat", "Switch Position", "Cycle Turret",
"Press … to switch seats"): their tag `[switchSeats]` never got an icon, even with the Wiimote
(the Wii rules bind it to `two`, and the tag resolver finds no icon for `two`; `[miscMenu]`, also on
`two`, gets none either). `tools/switch_seats_prompt.py` rewrites the tag as `[minus]` in
`strings_global.bs` (in place, NUL padded, `--revert` restores it), and the vehicle icon table draws
b for minus and two. Known limit: with the Wiimote these prompts show − (the button is 2).

Hero offer: D-pad left accepts, D-pad right declines; the prompt shows the D-pad icons (`0x80141268` → `0x800049C0`) (`0x801410E8` →
`0x80004968`).

## First-person view

Switch between third-person and first-person view:

- **Classic Controller:** press **D-pad left or right** (on foot, as a soldier). While a hero
  offer is on screen, left / right accept / decline it instead (the hero-offer hook sets a
  byte at `0x80005421` every frame; the view toggle waits until it runs out).
- **Wiimote + Nunchuk:** hold **D-pad down** about 1 second (a short press still reloads or
  activates as before).

See [patches.md](patches.md#fpsview).
