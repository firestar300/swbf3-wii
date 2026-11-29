#!/usr/bin/env python3
"""Patch the prototype's development apploader so it boots on a retail Wii.

usage: python patch_apploader.py <original apploader.img> <output apploader.img>
"""
import hashlib, sys

ORIG_MD5 = "33166538c2c00516e0abd215d98c9aa6"
PATCHES = [
    (0x00C80, "48000078", "skip the 'DOL section above 0x80900000' check (retail boundary rule)"),
    (0x1C230, "60000000", "skip the console check that shows 'Error #001' when MEM2 is not 128 MB"),
]

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    data = bytearray(open(sys.argv[1], "rb").read())
    if hashlib.md5(data).hexdigest() != ORIG_MD5:
        sys.exit("unexpected apploader.img (expected the original r2.91120a one)")
    for off, new, desc in PATCHES:
        data[off:off + 4] = bytes.fromhex(new); print(f"  {off:#07x}  {desc}")
    open(sys.argv[2], "wb").write(data)

if __name__ == "__main__":
    main()
