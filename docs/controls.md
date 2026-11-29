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
| Left stick | Nunchuk stick |
| Right stick | Pointer position (aim) when pushed past 15 %; otherwise the Wiimote pointer is used |
| ZR, R | B (fire) |
| ZL, L | Z |
| A | A |
| B | C |
| X | 1 |
| Y | 2 |
| D-pad, +, −, HOME | same on the Wiimote |

The Wiimote's own buttons still work at the same time. Nunchuk accelerometer
values are set to zero, so motion gestures are not available with the Classic
Controller.

Status: implemented, not yet tested on hardware. The pointer emulation may need
tuning (sensitivity, Y direction).
