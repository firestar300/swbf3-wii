#!/usr/bin/env python3
"""Placeholder voice lines made silent, as in the SWBF3 PC port.

usage: python tools/silent_placeholders.py <DATA folder> [--revert]

Every voice line of the prototype that was never recorded points at a copy of
the same placeholder recording (3.4 s, 22050 Hz, 43264 bytes; 2994 files of
assets/bf/sound_wi_v6/ in sounds_wii.pak, MD5 17cb1d80...). The game plays it
for any such line, which is the "placeholder audio" heard in battle. The PC
port (github.com/xbenjames/SWBF3-PC) recognises that recording when it reads a
file and plays silence instead ("is a placeholder voice line: silent").

This tool does the same with data only: in the index assets/bf/sounds_wii.pak,
the 2994 placeholder entries are pointed at an existing silent file of the disc
(english/l11x_369_sitx1.dsp, 0.4 s of silence, 22050 Hz). sounds_wii.pak.00
is not changed, nothing is added to the disc. Lines with recorded takes are not
affected (tools/voice_lines.py already removes the placeholder takes from mixed
lists).

The index is kept as sounds_wii.pak.orig; --revert puts it back. The new index
is written as a new file (a hard link to the old one, if any, keeps the old
content).

Index format (big-endian): 'PCK2', u32 count, 8 bytes, then count entries of
16 bytes (u32 size, 0, u32 offset in .pak.00, 0), then count u32 name hashes,
sorted (Jenkins one-at-a-time of the lower-case path, seeded with the u16 at
0x0E), entry i belonging to hash i.
"""
import hashlib, os, shutil, struct, sys

PAK = "files/assets/bf/sounds_wii.pak"
PLACEHOLDER_SIZE = 0xA900
PLACEHOLDER_MD5 = "17cb1d8052757cfc1f70df0d2f7f50cd"
SILENT = "assets/bf/sound_wi_v6/english/l11x_369_sitx1.dsp"
INDEX_MD5_ORIG = "d825f980c67a73faa9a4d97a5c3acc74"
INDEX_MD5_FIXED = "d1bfd96cd59855217bfce1f28597c63e"


def oaat(s, seed):
    h = seed
    for c in s:
        if c >= 128:
            c -= 256
        h = (h + c) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + (h << 15)) & 0xFFFFFFFF


def build(index, data_path):
    d = bytearray(index)
    assert d[:4] == b"PCK2"
    n = struct.unpack(">I", d[4:8])[0]
    seed = struct.unpack(">H", d[14:16])[0]
    hashes = struct.unpack(">%dI" % n, d[0x10 + 16 * n:0x10 + 20 * n])
    h = oaat(SILENT.encode(), seed)
    si = hashes.index(h)
    s_size, _, s_off, _ = struct.unpack(">IIII", d[0x10 + 16 * si:0x20 + 16 * si])
    count = 0
    with open(data_path, "rb") as f:
        f.seek(s_off)
        silent = f.read(s_size)
        assert not any(silent[k + 1:k + 8].strip(b"\0") for k in range(0x60, len(silent), 8)), \
            "silent file is not silent"
        for i in range(n):
            o = 0x10 + 16 * i
            size, _, off, _ = struct.unpack(">IIII", d[o:o + 16])
            if size != PLACEHOLDER_SIZE:
                continue
            f.seek(off)
            if hashlib.md5(f.read(size)).hexdigest() != PLACEHOLDER_MD5:
                continue
            d[o:o + 16] = struct.pack(">IIII", s_size, 0, s_off, 0)
            count += 1
    return bytes(d), count


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    revert = "--revert" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    path = os.path.join(args[0], PAK)
    backup = path + ".orig"
    cur = open(path, "rb").read()
    md5 = hashlib.md5(cur).hexdigest()
    if revert:
        if md5 == INDEX_MD5_ORIG:
            print("sounds_wii.pak: already original")
        elif md5 == INDEX_MD5_FIXED and os.path.exists(backup):
            os.remove(path)
            shutil.copyfile(backup, path)
            print("sounds_wii.pak: original index restored")
        else:
            sys.exit(f"sounds_wii.pak: unexpected content (MD5 {md5}), nothing changed")
        return
    if md5 == INDEX_MD5_FIXED:
        print("sounds_wii.pak: placeholder voice lines already silent")
        return
    if md5 != INDEX_MD5_ORIG:
        sys.exit(f"sounds_wii.pak: unexpected content (MD5 {md5}), nothing changed")
    new, count = build(cur, path + ".00")
    assert hashlib.md5(new).hexdigest() == INDEX_MD5_FIXED
    if not os.path.exists(backup):
        shutil.copyfile(path, backup)
    os.remove(path)                       # new file: never write through a hard link
    open(path, "wb").write(new)
    print(f"sounds_wii.pak: {count} placeholder voice lines now silent (original index kept as sounds_wii.pak.orig)")


if __name__ == "__main__":
    main()
