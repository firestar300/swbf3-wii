# Debugging

## Making Dolphin behave like the console

Dolphin's defaults hide every bug this port had to fix. Use:

| Option | Why |
|---|---|
| `Dolphin.Core.RAMOverrideEnable=True`, `MEM1Size=25165824`, `MEM2Size=54657024` | Retail-sized MEM2 arena (52 MB) |
| `GFX.Hacks.EFBToTextureEnable=False`, `GFX.Hacks.XFBToTextureEnable=False` | GPU copies really written to RAM, so buffer overflows corrupt memory as on hardware |
| TV mode 5 at `0x800000CC` (write it through GDB at the entry point) | The game uses 480-line copies only in EuRGB60; Dolphin reports NTSC for this disc |
| `Dolphin.Core.CPUThread=False` | Avoids GPU FIFO errors with this build |
| `Logger.Logs.OSREPORT=True`, `Logger.Options.WriteToFile=True` | The game's own log (`OSReport`) goes to `dolphin.log`, very verbose and useful |

`AccurateCPUCache=True` is not needed and triggers a Dolphin-only fault in
`DCStoreRange` (patched anyway).

The custom Dolphin build from PR 13227 (recommended by Hidden Palace) is needed
for a graphics bug.

## GDB stub

Start Dolphin with `-d -C Dolphin.General.GDBPort=2345 -e <iso>`. It waits at the
entry point (`0x800060A4`) for a client. `tools/gdb.py` is a minimal client:

- `g` returns the 32 GPRs only; read others with `p`: `p40` PC, `p41` MSR,
  `p42` CR, `p43` LR, `p44` CTR, `p45` XER.
- `Z0` breakpoints and `Z2`/`Z3` memory watchpoints work, also with the JIT.
- When the client disconnects, the stub closes: restart Dolphin.
- With `AccurateCPUCache`, memory reads through the stub may be stale.
- A large watchpoint range makes the UI unresponsive.
- `M` writes let you patch code at the entry point: `tools/inject_full.py`
  writes every difference between a patched DOL and the original into a running
  Dolphin, which avoids rebuilding the ISO for each test.

Without keyboard/mouse control of Dolphin, someone has to play while the script
waits on a breakpoint; panic dialogs ("Invalid read…") can be read through
UI Automation (see `tools/runtest.ps1`).

## Reading the console's crash screen

The prototype's crash handler shows `ERROR n` (2 = DSI, 3 = ISI, 15 = memory
protection), `SRR0`, `LR`, `DAR`, `DSISR` and a stack trace (back chain and
saved LR per frame). The saved LRs give the call chain even when `SRR0` is
inside a library. Error 15 is asynchronous: `SRR0` is meaningless, `DAR` is a
physical address truncated to 26 bits.

## Static analysis

- `tools/dol.py <dol> [addr count]`: list sections or disassemble (capstone).
- `tools/xref.py <dol> <addr...>`: find `bl`/`b` callers.
- `tools/bigalloc.py`: find allocator calls with a large constant size.
- File/line pairs passed to the allocator (e.g. `obHW.c`, line `0x77D`) are the
  fastest way to name a buffer: search for `li rX, <line>`.

## Driving the game without a controller

`tools/ctl2.py` attaches to Dolphin's GDB stub, injects a patched DOL and a small
input-forcing stub, then lets `tools/drive.py` press buttons and move the
pointer (`press_<mask>_<seconds>`, `aim_<x>_<y>`, `aim_off`, `snap_<name>`,
`shot <name>`). It stops the CPU with a GDB break (`0x03`; Dolphin answers `OK`
and the stop packet may come late, so drain stray packets). Memory snapshots of
the BSS taken in gameplay, pause and menus were diffed to find the in-game flag.

Memory watchpoints (`Z2`/`Z3`) never fire with the JIT, even with fastmem off;
use the interpreter if you need them.
