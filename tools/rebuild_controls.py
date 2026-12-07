#!/usr/bin/env python3
"""Rebuild only the Classic Controller control stubs (console_ctl.py, hero_offer.py, fps_view.py) on top of
an already patched main.dol: the bytes those scripts own are first put back to the original DOL's, then the
three scripts are run again (same environment as build_ui.py).

usage: python tools/rebuild_controls.py <original main.dol> <patched main.dol> <output main.dol>
"""
import os, sys, struct, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
from ppcasm import *
from patches_data import PATCHES

OWNED = {  # first address of every PATCHES entry written by the three scripts
    'console': (0x80004668, 0x80004768, 0x80004868, 0x80005568, 0x800056DC, 0x80005D68, 0x80005DA8, 0x8030923C, 0x80309544, 0x80005400, 0x800050E0, 0x80308B68),
    'hero': (0x80004968, 0x800049C0, 0x80004A00, 0x80005E68, 0x801410E8, 0x80141268),
    'fps': (0x800E1D5C, 0x800E1DD0, 0x8021EF50, 0x80539A50, 0x804F0600, 0x80416A8C, 0x804166F4, 0x80539C8C, 0x8016D498),
}

CAVES = [(0x80004668, 0x80004734), (0x80004768, 0x80004834), (0x80004868, 0x80004934), (0x80004968, 0x80004A34),
         (0x800050E0, 0x80005134), (0x80005400, 0x80005434), (0x80005568, 0x80005734), (0x80005D68, 0x80005E34),
         (0x80005E68, 0x80005EA4), (0x80539A50, 0x80539A7C), (0x804F0600, 0x804F065C), (0x80416A8C, 0x80416ADC),
         (0x804166F4, 0x80416744), (0x80539C8C, 0x80539C90)]

def main():
    orig_p, src_p, dst_p = sys.argv[1:4]
    orig = open(orig_p, 'rb').read(); data = bytearray(open(src_p, 'rb').read())
    off = struct.unpack('>18I', data[0:72]); addr = struct.unpack('>18I', data[72:144]); size = struct.unpack('>18I', data[144:216])
    secs = [(addr[i], off[i], size[i]) for i in range(18) if size[i]]
    def fo(va):
        for v, f, sz in secs:
            if v <= va < v + sz: return f + va - v
        raise ValueError(hex(va))
    def put(va, words):
        o = fo(va)
        for i, w in enumerate(words): struct.pack_into('>I', data, o + i * 4, w)
    owned = set(a for v in OWNED.values() for a in v)
    for va, grp, desc, hx in PATCHES:
        if va in owned:
            o = fo(va); n = len(bytes.fromhex(hx)); data[o:o + n] = orig[o:o + n]
    for a, e in CAVES:                                   # whole areas, whatever an older build put there
        data[fo(a):fo(a) + e - a] = orig[fo(a):fo(a) + e - a]
    def L16(x): return lo(x) - (0x10000 if lo(x) & 0x8000 else 0)
    g = dict(globals()); g.update(data=data, fo=fo, put=put, L16=L16, CLASSIC=0x80005D10, struct=struct)
    src = open(os.path.join(HERE, 'minimap_disc.py')).read()
    exec(src[src.index('class Multi'):src.index('\nN=32')], g)          # the Multi helper only
    for name in ('console_ctl.py', 'hero_offer.py', 'fps_view.py'):
        exec(open(os.path.join(HERE, name)).read(), g)
    open(dst_p, 'wb').write(data)
    print('written', dst_p, hashlib.md5(data).hexdigest())

if __name__ == '__main__':
    main()
