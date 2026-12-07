#!/usr/bin/env python3
"""Bake a Dolphin HD texture pack into the game's texture archive.

usage:
  python hd_textures.py <DATA folder> <pack folder> [--scale N] [--only GROUP,...] [--pick HASH,...]
                                      [<pack folder> [options] ...]
  python hd_textures.py <DATA folder> --revert

<pack folder> is an unzipped pack; options after a pack folder apply to that
pack. Several packs go in one run (it always starts again from the original
index); a later pack wins where two replace the same texture. Known packs, one
map each next to this script (found by their pictures):
  hd_textures_map.json       RABAZZ community texture pack (MM/, health_icons/ ...)
  hd_textures_skyboxes.json  skyboxes by amars464 (bes/, cato/, cor/, datho/,
                             end/, hoth/, tat/); cube maps, one picture per face
Dolphin names a dumped texture after the XXH64 of its data, and that hash was
matched against every entry of assets/bf/textures_wii.pak.00 (for a cube map,
against each of its 6 faces; for a texture with an alpha plane, also against
that plane). Cube maps keep their original size whatever --scale says.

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

def build_entry(orig, png, scale, alpha_png=None):
    """orig: original .wit bytes; png: the pack's picture (alpha_png: the pack's picture of the
    alpha plane, alpha in its colour, if it has one); returns new .wit bytes."""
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
            if alpha_png is not None:  # the pack has its own picture of the alpha plane
                a = alpha_png.convert('RGB').getchannel('G').resize((nw, nh), Image.LANCZOS)
            else:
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

def build_cube(orig, faces):
    """cube map (6 faces, no mip levels): faces = {index: picture}; the other faces stay.
    Cube maps keep their original size (each face is a full texture in memory)."""
    w, h, flags, mips, fmt = struct.unpack('>IIIII', orig[:20])
    fs = cmpr_size(w, h) if fmt == 0x10201 else w * h * 2
    if fmt not in (0x10200, 0x10201) or mips or len(orig) != 0x20 + 6 * fs:
        raise ValueError('unsupported cube map: format %x mips %d size %d' % (fmt, mips, len(orig)))
    out = bytearray(orig)
    for k, png in faces.items():
        img = png.convert('RGB').resize((w, h), Image.LANCZOS) if png.size != (w, h) else png.convert('RGB')
        out[0x20 + k * fs:0x20 + (k + 1) * fs] = enc_cmpr(pad8(img)) if fmt == 0x10201 else enc_rgb565(img)
    return bytes(out), (w, h)

def _min(a, b):
    from PIL import ImageChops
    return ImageChops.darker(a, b)

def pad8(img):
    w, h = img.size
    W, H = (w + 7) // 8 * 8, (h + 7) // 8 * 8
    if (W, H) == (w, h): return img
    out = Image.new(img.mode, (W, H)); out.paste(img, (0, 0)); return out


# ---------------------------------------------------------------- main

def load_maps():
    """every hd_textures*.json next to this script: one map per supported pack"""
    out = []
    for f in sorted(os.listdir(HERE)):
        if f.startswith('hd_textures') and f.endswith('.json'):
            out.append((f, json.load(open(os.path.join(HERE, f)))))
    return out


def which_map(maps, folder):
    """the map whose pictures are in this pack folder"""
    best = max(maps, key=lambda m: sum(os.path.exists(os.path.join(folder, e['png'])) for e in m[1]['entries']))
    if not any(os.path.exists(os.path.join(folder, e['png'])) for e in best[1]['entries']):
        sys.exit('%s: no picture of a known pack (maps: %s)' % (folder, ', '.join(m[0] for m in maps)))
    return best


def parse_args(argv):
    """DATA, then pack folders; --scale/--only/--pick after a pack folder apply to that pack"""
    data = None; packs = []; revert = False; i = 0
    while i < len(argv):
        a = argv[i]
        if a == '--revert': revert = True
        elif a in ('--scale', '--only', '--pick'):
            if not packs or i + 1 >= len(argv): sys.exit(__doc__)
            v = argv[i + 1]; i += 1
            if a == '--scale': packs[-1]['scale'] = int(v)
            elif a == '--only': packs[-1]['only'] = set(v.split(','))
            else: packs[-1]['pick'] = v.split(',')
        elif a.startswith('--'): sys.exit(__doc__)
        elif data is None: data = a
        else: packs.append(dict(folder=a, scale=2, only=None, pick=None))
        i += 1
    if data is None or (not revert and not packs) or (revert and packs): sys.exit(__doc__)
    return data, packs, revert


def main():
    data, packs, revert = parse_args(sys.argv[1:])
    maps = load_maps()
    index = os.path.join(data, 'files', PAK)
    backup = index + '.orig'
    if not os.path.exists(backup):
        if revert:
            sys.exit('nothing to revert (no %s)' % backup)
        shutil.copyfile(index, backup)
    idx = bytearray(open(backup, 'rb').read())
    assert idx[:4] == b'PCK2'
    data_file = index + '.00'
    size0 = maps[0][1]['pak00_size']
    if os.path.getsize(data_file) < size0:
        sys.exit('%s is smaller than the original (%d bytes): different disc build?' % (data_file, size0))

    # what each entry gets: later packs win (e.g. a skybox pack installed after a texture pack)
    jobs = {}  # entry -> dict(e=map entry, scale, color=path, alpha=path, faces={k: path})
    for pk in packs:
        mname, mp = which_map(maps, pk['folder'])
        print('%s: %s' % (pk['folder'], mp['source']))
        for e in mp['entries']:
            if pk['only'] and e['group'] not in pk['only']: continue
            if pk['pick'] and not any(e['hash'].startswith(k) for k in pk['pick']): continue
            png = os.path.join(pk['folder'], e['png'])
            if not os.path.exists(png):
                print('  missing in pack:', e['png']); continue
            j = jobs.setdefault(e['entry'], dict(e=e, faces={}))
            j['scale'] = min(pk['scale'], e.get('max_scale', pk['scale']))
            if 'face' in e: j['faces'][e['face']] = png
            elif e.get('plane') == 'alpha': j['alpha'] = png
            else: j['color'] = png

    with open(data_file, 'r+b') as f:
        f.truncate(size0)
        if revert:
            open(index, 'wb').write(idx); os.remove(backup)
            print('reverted: original index restored, archive cut back to %d bytes' % size0)
            return
        pos = size0; added = 0; done = 0; mem0 = mem1 = 0
        for i in sorted(jobs):
            j = jobs[i]; e = j['e']
            size, _, off, _ = struct.unpack_from('>IIII', idx, 0x10 + 16 * i)
            if (size, off) != (e['size'], e['off']):
                sys.exit('entry %d: index does not match the map (different disc build?)' % i)
            f.seek(off); orig = f.read(size)
            if j['faces']:
                new, dims = build_cube(orig, {k: Image.open(p) for k, p in j['faces'].items()})
                what = 'cube faces %s' % ','.join(str(k) for k in sorted(j['faces']))
            elif 'color' in j:
                new, dims = build_entry(orig, Image.open(j['color']), j['scale'],
                                        Image.open(j['alpha']) if 'alpha' in j else None)
                what = os.path.relpath(j['color'], os.path.dirname(os.path.dirname(j['color']))) + (' + alpha' if 'alpha' in j else '')
            else:
                print('  entry %d: only an alpha plane in the pack, skipped' % i); continue
            f.seek(pos); f.write(new); f.write(b'\0' * (-len(new) % ALIGN))
            struct.pack_into('>IIII', idx, 0x10 + 16 * i, len(new), 0, pos, 0)
            pos += len(new) + (-len(new) % ALIGN); added += len(new)
            mem0 += size; mem1 += len(new); done += 1
            print('  entry %-5d %-50s %dx%d -> %dx%d  %d -> %d bytes' % (i, what, e['w'], e['h'], dims[0], dims[1], size, len(new)))
    open(index, 'wb').write(idx)
    print('%d textures replaced; %d bytes appended to %s.00' % (done, added, PAK))
    print('memory if all were loaded at once: %.0f KB -> %.0f KB' % (mem0 / 1024, mem1 / 1024))


if __name__ == '__main__':
    main()
