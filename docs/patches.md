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
