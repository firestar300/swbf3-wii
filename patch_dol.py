#!/usr/bin/env python3
"""Apply the retail-Wii patches to the original main.dol of the
Star Wars Battlefront III Wii prototype (r2.91120a, Nov 21 2008).

usage: python patch_dol.py <original main.dol> <output main.dol> [--only GROUP,GROUP]
groups: memclear, dolphin, heapdiag, video, memory, ui, diag, crashfix, minimap, fpsview, perf, menus, loading
"""
import argparse, hashlib, struct, sys
from patches_data import PATCHES

ORIG_MD5 = "7f0876c52b241493c512f0f25221c652"

def sections(d):
    off = struct.unpack(">18I", d[0:72]); addr = struct.unpack(">18I", d[72:144]); size = struct.unpack(">18I", d[144:216])
    return [(addr[i], off[i], size[i]) for i in range(18) if size[i]]

def file_offset(secs, va):
    for a, o, s in secs:
        if a <= va < a + s:
            return o + va - a
    raise ValueError(f"address {va:#x} is not in any DOL section")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--only", help="comma-separated list of patch groups to apply")
    ap.add_argument("--force", action="store_true", help="skip the MD5 check of the input")
    a = ap.parse_args()
    data = bytearray(open(a.src, "rb").read())
    md5 = hashlib.md5(data).hexdigest()
    if md5 != ORIG_MD5 and not a.force:
        sys.exit(f"unexpected main.dol (MD5 {md5}); expected the original r2.91120a DOL ({ORIG_MD5})")
    groups = set(a.only.split(",")) if a.only else None
    secs = sections(data)
    for va, grp, desc, hexbytes in PATCHES:
        if groups and grp not in groups:
            continue
        nb = bytes.fromhex(hexbytes); o = file_offset(secs, va)
        data[o:o + len(nb)] = nb
        print(f"  [{grp:8}] {va:08X}  {desc}")
    open(a.dst, "wb").write(data)
    print(f"written {a.dst} (MD5 {hashlib.md5(data).hexdigest()})")

if __name__ == "__main__":
    main()
