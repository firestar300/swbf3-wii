#!/usr/bin/env python3
"""Bake a Dolphin HD texture pack into the game's texture archive.

usage:
  python hd_textures.py <DATA folder> <pack folder> [--scale N] [--only GROUP,...] [--pick HASH,...]
  python hd_textures.py <DATA folder> --revert

<pack folder> is the unzipped pack (e.g. RABAZZ, with MM/, health_icons/ ...).
The textures it replaces are listed in hd_textures_map.json (next to this
script), made with scan_pak.py: Dolphin names a dumped texture after the XXH64
of its data, and that hash was matched against every entry of
assets/bf/textures_wii.pak.00.

Every replaced texture is written again as a .wit entry (same header, bigger
width/height, re-encoded data) appended at the end of textures_wii.pak.00, and
its index entry in textures_wii.pak points to the new copy. The original
entries stay in place, so --revert only restores the index and cuts the
archive back to its original length. A run always starts again from the
original index (textures_wii.pak.orig, saved on the first run).

MEM2 is tight on a retail Wii (a few MB free in game), so the size is capped:
--scale N (default 2) multiplies the original size by at most N, and never
more than the pack's own picture. See docs/patches.md (Textures).
"""
import json, os, shutil, struct, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PAK = 'assets/bf/textures_wii.pak'
ALIGN = 0x20


# ---------------------------------------------------------------- GX encoders

def to565(c):
    return ((c[0] * 31 + 127) // 255) << 11 | ((c[1] * 63 + 127) // 255) << 5 | ((c[2] * 31 + 127) // 255)

def from565(v):
    return ((v >> 11 & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63, (v & 31) * 255 // 31)

def _cmpr_block(px):
    """px: 16 RGB tuples -> 8 bytes (opaque 4-colour mode)."""
    # end points: extremes along the main axis (max-variance channel mix)
    n = 16
    mean = [sum(p[i] for p in px) / n for i in range(3)]
    cov = [[sum((p[i] - mean[i]) * (p[j] - mean[j]) for p in px) for j in range(3)] for i in range(3)]
    axis = [1.0, 1.0, 1.0]
    for _ in range(4):  # power iteration
        v = [sum(cov[i][j] * axis[j] for j in range(3)) for i in range(3)]
        m = max(abs(x) for x in v)
        if m < 1e-9: break
        axis = [x / m for x in v]
    proj = [sum((p[i] - mean[i]) * axis[i] for i in range(3)) for p in px]
    hi, lo = px[proj.index(max(proj))], px[proj.index(min(proj))]
    best = None
    for c0, c1 in ((to565(hi), to565(lo)),):
        if c0 == c1:
            if c0 < 0xFFFF: c0 += 1
            else: c1 -= 1
        if c0 < c1: c0, c1 = c1, c0
        a, b = from565(c0), from565(c1)
        pal = [a, b, tuple((2 * a[i] + b[i]) // 3 for i in range(3)), tuple((a[i] + 2 * b[i]) // 3 for i in range(3))]
        idx = 0; err = 0
        for p in px:
            d = [(p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 for q in pal]
            k = d.index(min(d)); err += d[k]
            idx = (idx << 2) | k
        if best is None or err < best[0]:
            best = (err, c0, c1, idx)
    return struct.pack('>HHI', best[1], best[2], best[3])

def enc_cmpr(img):
    """RGB image (width, height multiples of 8) -> GX CMPR."""
    w, h = img.size; px = img.load(); out = bytearray(); cache = {}
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            for sy in (0, 4):
                for sx in (0, 4):
                    blk = tuple(px[tx + sx + x, ty + sy + y][:3] for y in range(4) for x in range(4))
                    b = cache.get(blk)
                    if b is None:
                        b = cache[blk] = _cmpr_block(list(blk))
                    out += b
    return bytes(out)

def dec_cmpr(b, w, h):
    im = Image.new('RGB', (w, h)); px = im.load(); o = 0
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            for sy in (0, 4):
                for sx in (0, 4):
                    c0, c1, idx = struct.unpack('>HHI', b[o:o + 8]); o += 8
                    a, bb = from565(c0), from565(c1)
                    if c0 > c1:
                        pal = [a, bb, tuple((2 * a[i] + bb[i]) // 3 for i in range(3)), tuple((a[i] + 2 * bb[i]) // 3 for i in range(3))]
                    else:
                        pal = [a, bb, tuple((a[i] + bb[i]) // 2 for i in range(3)), (0, 0, 0)]
                    for y in range(4):
                        for x in range(4):
                            X, Y = tx + sx + x, ty + sy + y
                            if X < w and Y < h:
                                px[X, Y] = pal[(idx >> (30 - 2 * (y * 4 + x))) & 3]
    return im

def enc_rgb565(img):
    w, h = img.size; px = img.load(); out = bytearray()
    for ty in range(0, h, 4):
        for tx in range(0, w, 4):
            for y in range(4):
                for x in range(4):
                    out += struct.pack('>H', to565(px[tx + x, ty + y]))
    return bytes(out)

def enc_rgba8(img):
    w, h = img.size; px = img.load(); out = bytearray()
    for ty in range(0, h, 4):
        for tx in range(0, w, 4):
            blk = [px[tx + x, ty + y] for y in range(4) for x in range(4)]
            out += bytes(v for p in blk for v in (p[3], p[0]))
            out += bytes(v for p in blk for v in (p[1], p[2]))
    return bytes(out)


# ---------------------------------------------------------------- .wit entries

def cmpr_size(w, h):
    return ((w + 7) // 8 * 8) * ((h + 7) // 8 * 8) // 2

def build_entry(orig, png, scale):
    """orig: original .wit bytes; png: the pack's picture; returns new .wit bytes."""
    w, h, flags, mips, fmt = struct.unpack('>IIIII', orig[:20])
    alpha = flags == 0x20
    pw, ph = png.size
    s = max(1, min(scale, pw // w, ph // h))
    nw, nh = w * s, h * s
    src = png.convert('RGBA').resize((nw, nh), Image.LANCZOS) if (pw, ph) != (nw, nh) else png.convert('RGBA')
    hdr = bytearray(orig[:0x20]); struct.pack_into('>II', hdr, 0, nw, nh)
    if fmt == 0x201:  # CMPR, optional alpha plane (a second CMPR picture, alpha in its colour)
        # the pack's pictures keep transparent texels black, like the game's colour plane
        rgb = Image.new('RGB', (nw, nh)); rgb.paste(src.convert('RGB'), mask=src.getchannel('A'))
        levels = [rgb]
        for _ in range(mips):
            levels.append(levels[-1].resize((max(8, levels[-1].width // 2), max(8, levels[-1].height // 2)), Image.LANCZOS))
        data = b''.join(enc_cmpr(pad8(l)) for l in levels)
        if alpha:
            # alpha: the game's own alpha plane, scaled up (the pack has no alpha for it)
            a0 = dec_cmpr(orig[0x20 + sum(cmpr_size(w >> i, h >> i) for i in range(mips + 1)):], w, h).getchannel('G')
            a = a0.resize((nw, nh), Image.LANCZOS)
            pa = src.getchannel('A')
            if pa.getextrema()[0] < 255:  # the pack drew its own transparency: keep the smaller
                a = _min(a, pa)
            al = [Image.merge('RGB', (a, a, a))]
            for _ in range(mips):
                al.append(al[-1].resize((max(8, al[-1].width // 2), max(8, al[-1].height // 2)), Image.LANCZOS))
            data += b''.join(enc_cmpr(pad8(l)) for l in al)
    elif fmt == 0x200 and not alpha and mips == 0:  # RGB565
        data = enc_rgb565(src.convert('RGB'))
    elif fmt == 0x200 and alpha and mips == 0:  # RGBA8
        data = enc_rgba8(src)
    else:
        raise ValueError('unsupported .wit format %x flags %x mips %d' % (fmt, flags, mips))
    return bytes(hdr) + data, (nw, nh)

def _min(a, b):
    from PIL import ImageChops
    return ImageChops.darker(a, b)

def pad8(img):
    w, h = img.size
    W, H = (w + 7) // 8 * 8, (h + 7) // 8 * 8
    if (W, H) == (w, h): return img
    out = Image.new(img.mode, (W, H)); out.paste(img, (0, 0)); return out


# ---------------------------------------------------------------- main

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opts = sys.argv[1:]
    scale = int(opts[opts.index('--scale') + 1]) if '--scale' in opts else 2
    only = set(opts[opts.index('--only') + 1].split(',')) if '--only' in opts else None
    pick = opts[opts.index('--pick') + 1].split(',') if '--pick' in opts else None
    if pick: args.remove(','.join(pick))
    if '--scale' in opts: args.remove(str(scale))
    if '--only' in opts: args.remove(opts[opts.index('--only') + 1])
    revert = '--revert' in opts
    if len(args) != (1 if revert else 2):
        sys.exit(__doc__)
    mp = json.load(open(os.path.join(HERE, 'hd_textures_map.json')))
    index = os.path.join(args[0], 'files', PAK)
    backup = index + '.orig'
    if not os.path.exists(backup):
        if revert:
            sys.exit('nothing to revert (no %s)' % backup)
        shutil.copyfile(index, backup)
    idx = bytearray(open(backup, 'rb').read())
    assert idx[:4] == b'PCK2'
    data_file = index + '.00'
    size0 = mp['pak00_size']
    if os.path.getsize(data_file) < size0:
        sys.exit('%s is smaller than the original (%d bytes): different disc build?' % (data_file, size0))
    with open(data_file, 'r+b') as f:
        f.truncate(size0)
        if revert:
            open(index, 'wb').write(idx); os.remove(backup)
            print('reverted: original index restored, archive cut back to %d bytes' % size0)
            return
        pos = size0; added = 0; done = 0; mem0 = mem1 = 0
        for e in mp['entries']:
            if only and e['group'] not in only: continue
            if pick and not any(e['hash'].startswith(k) for k in pick): continue
            i = e['entry']
            size, _, off, _ = struct.unpack_from('>IIII', idx, 0x10 + 16 * i)
            if (size, off) != (e['size'], e['off']):
                sys.exit('entry %d: index does not match the map (different disc build?)' % i)
            f.seek(off); orig = f.read(size)
            png = os.path.join(args[1], e['png'])
            if not os.path.exists(png):
                print('  missing in pack:', e['png']); continue
            new, dims = build_entry(orig, Image.open(png), min(scale, e.get('max_scale', scale)))
            f.seek(pos); f.write(new); f.write(b'\0' * (-len(new) % ALIGN))
            struct.pack_into('>IIII', idx, 0x10 + 16 * i, len(new), 0, pos, 0)
            pos += len(new) + (-len(new) % ALIGN); added += len(new)
            mem0 += size; mem1 += len(new); done += 1
            print('  %-50s %dx%d -> %dx%d  %d -> %d bytes' % (e['png'], e['w'], e['h'], dims[0], dims[1], size, len(new)))
    open(index, 'wb').write(idx)
    print('%d textures replaced; %d bytes appended to %s.00' % (done, added, PAK))
    print('memory if all were loaded at once: %.0f KB -> %.0f KB' % (mem0 / 1024, mem1 / 1024))


if __name__ == '__main__':
    main()
