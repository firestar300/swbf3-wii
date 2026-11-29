#!/usr/bin/env python3
"""Point the dev-signed ticket.bin and tmd.bin of the prototype at the retail
certificate chain, so that wit can fakesign them for a retail Wii.

usage: python patch_ticket_tmd.py <DATA folder>
(writes ticket.bin / tmd.bin in place and keeps *.orig.bin backups)
"""
import os, shutil, sys

ISSUERS = {
    "ticket.bin": (b"Root-CA00000002-XS00000006", b"Root-CA00000001-XS00000003"),
    "tmd.bin":    (b"Root-CA00000002-CP00000007", b"Root-CA00000001-CP00000004"),
}
ISSUER_OFFSET = 0x140

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    for name, (old, new) in ISSUERS.items():
        path = os.path.join(sys.argv[1], name)
        data = bytearray(open(path, "rb").read())
        if data[ISSUER_OFFSET:ISSUER_OFFSET + len(new)] == new:
            print(f"{name}: already retail"); continue
        if data[ISSUER_OFFSET:ISSUER_OFFSET + len(old)] != old:
            sys.exit(f"{name}: unexpected issuer")
        backup = path[:-4] + ".orig.bin"
        if not os.path.exists(backup):
            shutil.copyfile(path, backup)
        data[ISSUER_OFFSET:ISSUER_OFFSET + len(new)] = new
        open(path, "wb").write(data); print(f"{name}: issuer set to {new.decode()}")

if __name__ == "__main__":
    main()
