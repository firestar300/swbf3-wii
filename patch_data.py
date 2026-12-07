#!/usr/bin/env python3
"""Small fixes to the game's data files (not the DOL).

usage: python patch_data.py <DATA folder> [--revert]

Each fix changes a few bytes of one asset inside a .pak archive of the
extracted disc, or of a loose file the Wii build reads, after checking the
asset's MD5 (original or already fixed). The files are changed in place; run
with --revert to undo.

Why inside the .pak: the Wii build reads every ob.war/rdata.war from
assets/bf/ob_wii.pak(.00). A loose copy such as
assets/bf/ob_wi_v194/.../ob.war is ignored on the Wii (checked with Dolphin's
file monitor), unlike the PC port, which reads the loose files.

Fixes:
  mun_hull  Munificent frigate: the hull was see-through. Community fix by Surestsafe
            (loose ob.war "Fixes the transparency issue on the Mun hull"):
            one material of munificent_exterior/ob.war had its blend byte
            set to 3 (alpha blend); it is set to 0 (opaque) like the other
            hull materials. The LOD model (munificent_exterior_lod1) already
            has the opaque value.

  mus_water  Mustafar: the water surface effect of the level model
            (bg/mus/mus_bg) is removed, as in Surestsafe's community fix
            (loose mus_bg ob.war + rdata.war, "fixes the Mustafar water effect
            (by removing it)"). Compared with the disc, the fix changes two
            things, made here directly: in ob.war one draw chunk's word at
            0x25374 goes from 0x84 to 0, and in rdata.war that chunk's display
            list (1376 bytes at 0xC2920, triangle strips) is zeroed (GX NOPs),
            so the chunk draws nothing.

  loading_bar  Loading bar in the style of the Xbox 360 version (grey, thicker,
            lined up with the frame of the Xbox loading picture, see
            tools/loading_screen.py). Loose file embed_wi_v4/data/bf/templates.war
            (read loose by the Wii build), template "scene loading bf":
            loadingBarColour -> an existing grey array (0.8, 0.8, 0.8, 1),
            barHeight 0.002 -> 0.0068, barWidth 0.34 -> 0.345,
            barYOffset 0.365 -> 0.410 (half sizes, fractions of the screen).
            The 4:3 width and the 100 % end are main.dol patches (group
            "loading" in patches_data.py).
"""
import hashlib, struct, sys, os

MUS_DL = bytes.fromhex(  # mus_bg/rdata.war 0xC2920..0xC2E7F on the disc
    "9b001b014d0b6a5901db014d0b6a5901db01460b6a5901d4014e0b6a5901dc01470b6a5901d5014f0b6a5901dd01480b"
    "6a5901d601500b6a5901de01490b6a5901d701510b6a5901df014a0b6a5901d801520b6a5901e0014b0b6a5901d90153"
    "0b6a5901e1014b0b6a5901d9014c0b6a5901da01440b6a5901d201450b6a5901d3013d0b6a5901cb013e0b6a5901cc01"
    "360b6a5901c401370b6a5901c501270b6a5901b501280b6a5901b601270b6a5901b501290b6a5901b7012c0b6a5901ba"
    "9b002e01230b6a5901b101310b6a5901bf01320b6a5901c001390b6a5901c7013a0b6a5a01c801410b6a5a01cf01420b"
    "6a5a01d001490b6a5901d701420b6a5a01d0014a0b6a5901d801430b6a5a01d1014b0b6a5901d901430b6a5a01d10144"
    "0b6a5901d2013c0b6a5a01ca013d0b6a5901cb01350b6a5a01c301360b6a5901c4012b0b6a5901b901270b6a5901b501"
    "2b0b6a5901b9012c0b6a5901ba012b0b6a5901b9012e0b6a5901bc012d0b6a5901bb01300b6a5901be012f0b6a5901bd"
    "01260b6a5901b401240b6a5901b201250b6a5901b301240b6a5901b201230b6a5901b101240b6a5901b201320b6a5901"
    "c001330b6a5a01c1013a0b6a5a01c8013b0b6a5a01c901420b6a5a01d0013b0b6a5a01c901430b6a5a01d1013b0b6a5a"
    "01c9013c0b6a5a01ca01340b6a5a01c201350b6a5a01c3012d0b6a5901bb012b0b6a5901b99b0023011b0b6a5701a701"
    "1b0b6a5701a701160b6a5701a2011c0b6a5701a801160b6a5701a201170b6a5701a301110b6a57019d01120b6a57019e"
    "010a0b6a570196010b0b6a57019701000b6a57018c01010b6a57018d00f60b6a57018200f70b6a57018300f60b6a5701"
    "8200f80b6a57018400f60b6a57018200fb0b6a57018700fa0b6a57018600fd0b6a57018900fa0b6a57018600fc0b6a57"
    "018800ff0b6a57018b00fe0b6a57018a01090b6a57019501080b6a57019401100b6a57019c010f0b6a57019b01150b6a"
    "5701a101140b6a5701a0011a0b6a5701a601140b6a5701a001190b6a5701a501130b6a57019f01180b6a5701a49b000c"
    "011a0b6a5701a6011b0b6a5701a701150b6a5701a101160b6a5701a201100b6a57019c01110b6a57019d01090b6a5701"
    "95010a0b6a57019600ff0b6a57018b01000b6a57018c00fa0b6a57018600f60b6a5701829b000c00fe0b6a57018a0107"
    "0b6a57019301080b6a57019401060b6a570192010f0b6a57019b01060b6a570192010e0b6a57019a01030b6a57018f01"
    "0d0b6a57019901030b6a57018f01020cc657018e01040cc65701909b000b01310b6a5901bf01380b6a5901c601390b6a"
    "5901c701400b6a5901ce01410b6a5a01cf01400b6a5901ce01480b6a5901d601400b6a5901ce01470b6a5901d5013f0b"
    "6a5901cd01460b6a5901d49b0006010c0cc658019801020cc658018e011f0e8b5801ab011d0e8b5801ac01220a0e5801"
    "af01200a0e5801b09b000701070b6a57019301070b6a57019301060b6a57019201050b6a57019101030b6a57018f0105"
    "0b6a57019101040cc65701909b000401130b6a57019f01140b6a5701a0010e0b6a57019a010f0b6a57019b9b00040102"
    "0cc658018e01040cc6580190011d0ddc5801a9011e0ddc5801aa9b0004011d0a0e5801a9011e0a0e5801aa01200a0e58"
    "01ad01210a0e5801ae9b0005013b0b6a5a01c901340b6a5a01c201330b6a5a01c1012f0b6a5901bd01240b6a5901b293"
    "001201340b6a5a01c2012d0b6a5901bb012f0b6a5901bd010c0cc6570198010d0b6a57019901020cc657018e01280b6a"
    "5901b6012a0b6a5901b801290b6a5901b7013f0b6a5901cd01400b6a5901ce01380b6a5901c601480b6a5901d601490b"
    "6a5901d701410b6a5a01cf00f70b6a57018300f90b6a57018500f80b6a570184"
)

# name: [(pak, entry offset in .pak.00, entry size, md5 original, md5 fixed,
#         [(offset in entry, original bytes, fixed bytes)], loose path)]
FIXES = {
    "mun_hull": [(
        "assets/bf/ob_wii.pak", 0x04CAB0A0, 0x1C574,
        "efdbe81731d8ea7143ffae689bc734cf", "1db314c2a942eb2338556f1ee4b03887",
        [(0x70D, b"\x03", b"\x00")],
        "assets/bf/ob_wi_v194/capital_ships/banking_clan_frigate/munificent/"
        "munificent_exterior/ob.war",
    )],
    "mus_water": [(
        "assets/bf/ob_wii.pak", 0x033BCEE0, 0xF8A94,
        "30f805f0801d497209d1b3ae0445b69a", "31e61d86289dcbdad241044a75f05183",
        [(0x25377, b"\x84", b"\x00")],
        "assets/bf/ob_wi_v194/bg/mus/mus_bg/ob.war",
    ), (
        "assets/bf/ob_wii.pak", 0x034B5980, 0x3EAA90,
        "f206f62530fdfb373882c7b1de601c9e", "333aeae0f6adc8e1effaf21be519d90f",
        [(0xC2920, MUS_DL, bytes(len(MUS_DL)))],
        "assets/bf/ob_wi_v194/bg/mus/mus_bg/rdata.war",
    )],
}

# name: (loose path, md5 original, md5 fixed, [(offset, original bytes, fixed bytes)])
LOOSE = {
    "loading_bar": (
        "assets/bf/embed_wi_v4/data/bf/templates.war",
        "f1a515a9e08cc3823f81f3cd6c0cdd32", "ad68f6b158e406a095225923fa2715d1",
        [(0x1DEC4, bytes.fromhex("00018b74"), bytes.fromhex("00059160")),
         (0x1DECC, bytes.fromhex("3b03126f"), bytes.fromhex("3bded289")),
         (0x1DED4, bytes.fromhex("3eae147b"), bytes.fromhex("3eb0a3d7")),
         (0x1DEDC, bytes.fromhex("3ebae148"), bytes.fromhex("3ed1eb85"))],
    ),
}


def pak_has_entry(pak_index, off, size):
    data = open(pak_index, "rb").read()
    if data[:4] != b"PCK2":
        return False
    count = struct.unpack(">I", data[4:8])[0]
    for i in range(count):
        e_size, _, e_off, _ = struct.unpack(">IIII", data[0x10 + i * 16:0x20 + i * 16])
        if e_off == off and e_size == size:
            return True
    return False


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    revert = "--revert" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    files = os.path.join(args[0], "files")
    for name, (pak, off, size, md5_orig, md5_fixed, edits, loose) in (
            (n if len(parts) == 1 else f"{n} ({os.path.basename(e[-1])})", e)
            for n, parts in FIXES.items() for e in parts):
        index = os.path.join(files, pak)
        if not pak_has_entry(index, off, size):
            sys.exit(f"{name}: entry not found in {pak} (different disc build?)")
        with open(index + ".00", "r+b") as f:
            f.seek(off)
            entry = bytearray(f.read(size))
            md5 = hashlib.md5(entry).hexdigest()
            want = md5_orig if revert else md5_fixed
            if md5 == want:
                print(f"{name}: already {'original' if revert else 'fixed'}")
            elif md5 == (md5_fixed if revert else md5_orig):
                for rel, old, new in edits:
                    entry[rel:rel + len(old)] = old if revert else new
                assert hashlib.md5(entry).hexdigest() == want
                f.seek(off)
                f.write(entry)
                print(f"{name}: {'reverted' if revert else 'fixed'} in {pak}.00")
            else:
                sys.exit(f"{name}: unexpected content (MD5 {md5}), nothing changed")
        if os.path.exists(os.path.join(files, loose)):
            print(f"{name}: note, loose {loose} is ignored by the Wii build; "
                  "it can be deleted")
    for name, (path, md5_orig, md5_fixed, edits) in LOOSE.items():
        full = os.path.join(files, path)
        data = bytearray(open(full, "rb").read())
        md5 = hashlib.md5(data).hexdigest()
        want = md5_orig if revert else md5_fixed
        # The MD5 is the whole file with only this fix; other tools may change
        # other fields of the same file (tools/voice_lines.py changes one field
        # of templates.war), so the edited bytes themselves are checked too.
        is_old = all(data[o:o + len(a)] == a for o, a, b in edits)
        is_new = all(data[o:o + len(b)] == b for o, a, b in edits)
        if md5 == want or (is_old if revert else is_new):
            print(f"{name}: already {'original' if revert else 'fixed'}")
        elif md5 == (md5_fixed if revert else md5_orig) or (is_new if revert else is_old):
            for off, old, new in edits:
                data[off:off + len(old)] = old if revert else new
            open(full, "wb").write(data)
            print(f"{name}: {'reverted' if revert else 'fixed'} in {path}")
        else:
            sys.exit(f"{name}: unexpected content in {path} (MD5 {md5}), nothing changed")


if __name__ == "__main__":
    main()
