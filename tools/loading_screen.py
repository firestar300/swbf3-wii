#!/usr/bin/env python3
"""Use the Xbox 360 loading picture on the Wii loading screen.

usage: python tools/loading_screen.py <DATA folder> <picture>

<picture> is the Xbox 360 version's 1280x720 loading background (any format
Pillow reads, upright), e.g. dumped from the Xbox 360 game. It is not in this
repository.

The picture is resized to the Wii texture's 512x256, encoded as RGB565 GX
tiles under the original 32-byte .wit header of textures_wii.pak entry 6046
(misctex/gui/interface/loading_background), stored bottom row first like the
original, appended (32-byte aligned) to textures_wii.pak.00, and entry 6046 of
the current index is pointed at it. Other entries already moved (e.g. by
tools/hd_textures.py) are kept. Running it again rewrites its own copy in
place. tools/hd_textures.py --revert also removes it (it restores the original
index and cuts the archive back to its original size).

Run tools/hd_textures.py first if you use both: it always starts again from the
original index.
"""
import os, struct, sys
from PIL import Image

ENTRY = 6046
ALIGN = 0x20
ORIG_PAK00_SIZE = 1945119392  # textures_wii.pak.00 as on the disc


def to565(c):
    return ((c[0] * 31 + 127) // 255) << 11 | ((c[1] * 63 + 127) // 255) << 5 | ((c[2] * 31 + 127) // 255)


def enc565(img):
    w, h = img.size; px = img.load(); out = bytearray()
    for ty in range(0, h, 4):
        for tx in range(0, w, 4):
            for y in range(4):
                for x in range(4):
                    out += struct.pack('>H', to565(px[tx + x, ty + y]))
    return bytes(out)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    data, picture = sys.argv[1:]
    index = os.path.join(data, 'files', 'assets', 'bf', 'textures_wii.pak')
    idx = bytearray(open(index, 'rb').read())
    orig_idx = open(index + '.orig', 'rb').read() if os.path.exists(index + '.orig') else bytes(idx)
    assert idx[:4] == b'PCK2' and struct.unpack_from('>I', idx, 4)[0] > ENTRY
    size, _, off, _ = struct.unpack_from('>IIII', orig_idx, 0x10 + 16 * ENTRY)
    with open(index + '.00', 'rb') as f:
        f.seek(off); hdr = f.read(32)
    w, h, flags, mips, fmt = struct.unpack('>IIIII', hdr[:20])
    if (w, h, fmt) != (512, 256, 0x200) or size != 32 + w * h * 2:
        sys.exit('entry %d is not the 512x256 RGB565 loading picture: different disc build?' % ENTRY)
    img = Image.open(picture).convert('RGB').resize((w, h), Image.LANCZOS)
    new = hdr + enc565(img.transpose(Image.FLIP_TOP_BOTTOM))   # stored bottom row first
    assert len(new) == size
    cur_size, _, cur_off, _ = struct.unpack_from('>IIII', idx, 0x10 + 16 * ENTRY)
    with open(index + '.00', 'r+b') as f:
        f.seek(cur_off)
        if cur_size == size and f.read(size) == new:
            print('already applied (entry %d at %#x)' % (ENTRY, cur_off)); return
        f.seek(0, 2); end = f.tell()
        if cur_off >= ORIG_PAK00_SIZE and cur_off + size + (-size % ALIGN) == end:
            end = cur_off   # our own earlier copy is the last blob: overwrite it
        pos = end + (-end % ALIGN)
        f.seek(end); f.write(b'\0' * (pos - end)); f.write(new); f.write(b'\0' * (-len(new) % ALIGN))
    struct.pack_into('>IIII', idx, 0x10 + 16 * ENTRY, len(new), 0, pos, 0)
    open(index, 'wb').write(idx)
    print('entry %d -> %#x (%d bytes appended to textures_wii.pak.00)' % (ENTRY, pos, len(new)))


if __name__ == '__main__':
    main()
