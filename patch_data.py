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
  mun_hull  Munificent frigate: the hull was see-through. Community fix
            (loose ob.war "Fixes the transparency issue on the Mun hull"):
            one material of munificent_exterior/ob.war had its blend byte
            set to 3 (alpha blend); it is set to 0 (opaque) like the other
            hull materials. The LOD model (munificent_exterior_lod1) already
            has the opaque value.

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

# name: (pak, entry offset in .pak.00, entry size, md5 original, md5 fixed,
#        [(offset in entry, original bytes, fixed bytes)], loose path)
FIXES = {
    "mun_hull": (
        "assets/bf/ob_wii.pak", 0x04CAB0A0, 0x1C574,
        "efdbe81731d8ea7143ffae689bc734cf", "1db314c2a942eb2338556f1ee4b03887",
        [(0x70D, b"\x03", b"\x00")],
        "assets/bf/ob_wi_v194/capital_ships/banking_clan_frigate/munificent/"
        "munificent_exterior/ob.war",
    ),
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
    for name, (pak, off, size, md5_orig, md5_fixed, edits, loose) in FIXES.items():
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
        if md5 == want:
            print(f"{name}: already {'original' if revert else 'fixed'}")
        elif md5 == (md5_fixed if revert else md5_orig):
            for off, old, new in edits:
                data[off:off + len(old)] = old if revert else new
            assert hashlib.md5(data).hexdigest() == want
            open(full, "wb").write(data)
            print(f"{name}: {'reverted' if revert else 'fixed'} in {path}")
        else:
            sys.exit(f"{name}: unexpected content in {path} (MD5 {md5}), nothing changed")


if __name__ == "__main__":
    main()
