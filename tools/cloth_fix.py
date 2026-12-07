#!/usr/bin/env python3
"""Cloth Fix by Clonetrooper163, applied to the Wii build.

usage: python tools/cloth_fix.py <DATA folder> <Battlefront_III_Cloth_Fix folder>
       python tools/cloth_fix.py <DATA folder> --revert

The mod ("Battlefront_III_Cloth_Fix.rar", by Clonetrooper163) fixes the cloth
of X1 (in game and in the story cutscenes), Count Dooku and Lando, and the
starfields that overlap in some story cutscenes. It is made for the PC port,
which reads loose files: the user copies its two folders into DATA/files and
runs the community "embedded res compiler" (compile_all_res.bat). This tool
does the same job for the Wii build, which needs it done differently:

1. Models (32 files: ob.war + rdata.war of x1_texbone_cloth and
   cutscene x1_texbone_cloth, lando and count_dooku, LOD 0 to 3).
   The Wii build reads every ob.war/rdata.war from assets/bf/ob_wii.pak.00
   and ignores loose copies. The mod's files (already Wii format) are appended
   to ob_wii.pak.00 and their entries in the ob_wii.pak index are repointed.
   The mod's files are read from the mod folder given on the command line
   (they are not redistributed here) and checked by MD5.

2. data/bf/*.res (the step compile_all_res.bat does). The Wii build reads
   the compiled .war of these loose, from assets/bf/embed_wi_v4/data/bf/.
   The mod's .res were decompiled from those .war and edited; comparing them
   field by field with the original .war gives only these changes, which are
   made here directly in the .war:
     timelines/cs00a, cs01, cs05, cs08, cs09a, cs09b, cs16: the
       timelineCreateProp entries that create the cutscene "starfield" props
       (templatename timelineRendererZSpecial) are removed from the root list
       of the timeline (they overlap the level's own sky).
     mgrsetup/abmmgr: maxPrograms 122 -> 188 and maxProgramsWii 64 -> 188.
   A .war's root list is: count in the high half of the word at 0x4C, then
   (name ref, record offset) pairs from 0x50. Removing an entry = moving its
   pair after the last counted pair and lowering the count; no offset moves.
   The changed .war are backed up as <name>.war.orig on first use.

--revert puts the pak index entries back (the appended data stays at the end
of ob_wii.pak.00, unused; it is reused by the next apply) and restores the
.war.orig backups.
"""
import hashlib, os, shutil, struct, sys

OB_PAK = "assets/bf/ob_wii.pak"
OB_PREFIX = "assets/bf/ob_wi_v194/characters/"
OB_PAK00_ORIG_SIZE = 218621760  # ob_wii.pak.00 of the original disc

# (path under characters/, pak entry, original offset, original size,
#  md5 original, md5 Cloth Fix)
MODELS = [
    ("cutscene_models/x1_texbone_cloth/ob.war", 3520, 0x06BEF7C0, 0x07ADC, "700d2239bd78a688d0425d0989c3f4c2", "717adaf7332537991750b863bf58d0b8"),
    ("cutscene_models/x1_texbone_cloth/rdata.war", 1456, 0x06BF72A0, 0x149BC, "0a6ef0f4288fd8fb2ccffabde553c1a2", "0e500983803976d94d2972df715c0f8f"),
    ("cutscene_models/x1_texbone_cloth_lod1/ob.war", 3653, 0x06C0BC60, 0x035A0, "502dfba28dc5d2c82fcdb23fcd5506c9", "1fc79fde59c9a53123bf43a23867da4c"),
    ("cutscene_models/x1_texbone_cloth_lod1/rdata.war", 3959, 0x06C0F200, 0x0C59C, "6a624fe4fa7bd44e7b5be9b9a7510ef0", "43ec734d3346b3867c0d1bb53beb13a4"),
    ("cutscene_models/x1_texbone_cloth_lod2/ob.war", 3689, 0x06C1B7A0, 0x034B8, "e22c888bdc424be6e85d319c6028593a", "1d4367ed337dfb654529324764d46298"),
    ("cutscene_models/x1_texbone_cloth_lod2/rdata.war", 1633, 0x06C1EC60, 0x0829C, "b16dc8b03d3cbc8141b2e8cd3eed9db6", "af5b98a31d9ac4b61b22e1ee16d52264"),
    ("cutscene_models/x1_texbone_cloth_lod3/ob.war", 1263, 0x06C26F00, 0x03460, "50ea1799217e6de6697dc318a4fc92b0", "881f0e9d7ad17e207d8d68c43d92c350"),
    ("cutscene_models/x1_texbone_cloth_lod3/rdata.war", 3978, 0x06C2A360, 0x0537C, "be0025d4fd643c8a0ad331a4c3e8bf1b", "850307ab7230bd2db0bebfaba81b83e6"),
    ("ingame_models/lando/ob.war", 3619, 0x07778EC0, 0x04890, "a3a4727005e6582c4b4709b2e389fbc8", "6e31c1d015c4c1a48e03b667efaccfbc"),
    ("ingame_models/lando/rdata.war", 3916, 0x0777D760, 0x1677C, "8001048ded4f26f97fe3c8b91c4bf86a", "b2e49b15de2954e4e7acbed837682289"),
    ("ingame_models/lando_lod1/ob.war", 18, 0x07793EE0, 0x01E38, "7bb95a5ddfdade337aeee3b5e4bc5cf0", "3ba3c6a910223f079d19e7a69c0fe772"),
    ("ingame_models/lando_lod1/rdata.war", 474, 0x07795D20, 0x0DCBC, "aa81555be1f3bc0854cebc00e4e19f31", "a39bac64750bdcedabb73b8a8640dc52"),
    ("ingame_models/lando_lod2/ob.war", 2996, 0x077A39E0, 0x01E38, "3df3e61012104f940cdfbb623732f0ad", "a87a28366181f03b613e077cfa04fcaa"),
    ("ingame_models/lando_lod2/rdata.war", 1569, 0x077A5820, 0x0865C, "40f0b5e742830131547508794eb70de4", "8c13ae67965037bcfb5c9cb55561ada1"),
    ("ingame_models/lando_lod3/ob.war", 4347, 0x077ADE80, 0x01DF0, "00822e1de6ceadf83473e304e9cb588a", "7d7e291dcbe8cccbf6994ad9e6c445f6"),
    ("ingame_models/lando_lod3/rdata.war", 4053, 0x077AFC80, 0x050FC, "999c0104649bff58a0c988a72a74ab2c", "5ee9b2a2e522aed4e47b67900f08461f"),
    ("ingame_models/x1_texbone_cloth/ob.war", 3360, 0x078556E0, 0x04EDC, "db11321ea48460bb616024664b7fd5d1", "5af54877bd3a93978bf14e4b17365bef"),
    ("ingame_models/x1_texbone_cloth/rdata.war", 119, 0x0785A5C0, 0x31EFC, "2f2aab9ce5cb3b381729a4cdc5606aef", "655e37edaf0ea94ef5e33ed5766706d5"),
    ("ingame_models/x1_texbone_cloth_lod1/ob.war", 4101, 0x0788C4C0, 0x0316C, "07488f69c7003f5a46301b01d53356e0", "1b3af138824a2d2082ab028a31f02d44"),
    ("ingame_models/x1_texbone_cloth_lod1/rdata.war", 447, 0x0788F640, 0x1D79C, "bf5bee94064291546294e84673f3d365", "5fa2e9af0d89b17b92bd5f14fb8e9ab0"),
    ("ingame_models/x1_texbone_cloth_lod2/ob.war", 4861, 0x078ACDE0, 0x03124, "fc49a93f5e0175a70b7f34a6884934bc", "74539303ade32d183efa408d9b4d3acf"),
    ("ingame_models/x1_texbone_cloth_lod2/rdata.war", 2901, 0x078AFF20, 0x1193C, "f157114747bcde7e4dc5f111967f723d", "d37964b3c439e76b4ba1caf8e9bf6131"),
    ("ingame_models/x1_texbone_cloth_lod3/ob.war", 2540, 0x078C1860, 0x03124, "5772a6e2ce0a1efce7abfe83dae12f75", "8236c77709d45fc82a59c50779776d89"),
    ("ingame_models/x1_texbone_cloth_lod3/rdata.war", 2405, 0x078C49A0, 0x0A0FC, "179d16b6732aa075debc3c7ee3671be6", "c68af1deb515f36ebb12c44795d91212"),
    ("villains/count_dooku/count_dooku/ob.war", 2924, 0x083FB260, 0x03ABC, "7f68b6df2a4d9779aa7a8ae93a1e111d", "52ff58aed1ba20a6669f6c3f03d17b01"),
    ("villains/count_dooku/count_dooku/rdata.war", 4066, 0x083FED20, 0x116F0, "372f25885b8c833963ee705333375e77", "822d7031e9211744a1e4d4b465045d40"),
    ("villains/count_dooku/count_dooku_lod1/ob.war", 3498, 0x08410420, 0x01C2C, "2a96afed65c57d039632b63d07241df8", "2915baab6d1c0b0a3e06f91241e42125"),
    ("villains/count_dooku/count_dooku_lod1/rdata.war", 2361, 0x08412060, 0x0AB10, "5c25e1bc254b8a5a923a7b83f8a4aa2f", "fbb49b95df7909bf515b23a8c092ec40"),
    ("villains/count_dooku/count_dooku_lod2/ob.war", 1346, 0x0841CB80, 0x01C2C, "7b61995da7615bff6939897ef401acc1", "fcd1a112cfd52ab031c8b84231844547"),
    ("villains/count_dooku/count_dooku_lod2/rdata.war", 1528, 0x0841E7C0, 0x06410, "8bc8f4cb98532e8ca852f05a350e623b", "4d2fa87da51fc002702009d5ab458a66"),
    ("villains/count_dooku/count_dooku_lod3/ob.war", 739, 0x08424BE0, 0x01C2C, "0386b59598ead30cc83e7273cc082b9e", "fb9bf97cf65331d853315a53a615b13a"),
    ("villains/count_dooku/count_dooku_lod3/rdata.war", 2535, 0x08426820, 0x03730, "1bdf9b018447cbf7df0fa314829b665c", "87a04ae4d92fde451f0fbe70be5ca28a"),
]

EMBED = "assets/bf/embed_wi_v4/data/bf/"
# timeline .war -> root entries to remove (the starfield props)
TIMELINES = {
    "timelines/cs00a.war": ["sf"],
    "timelines/cs01.war": ["sf", "sf2"],
    "timelines/cs05.war": ["starfield"],
    "timelines/cs08.war": ["a1"],
    "timelines/cs09a.war": ["a0", "a1", "a2"],
    "timelines/cs09b.war": ["a0", "a1"],
    "timelines/cs16.war": ["a0", "a1"],
}
ABM = "mgrsetup/abmmgr.war"
ABM_EDITS = [(0x68, 122, 188), (0x70, 64, 188)]  # maxPrograms, maxProgramsWii


def md5(b):
    return hashlib.md5(b).hexdigest()


def u32(d, o):
    return struct.unpack(">I", d[o:o + 4])[0]


def cstr(d, o):
    return d[o:d.index(b"\0", o)].decode("latin1")


def read_index(path):
    data = bytearray(open(path, "rb").read())
    if data[:4] != b"PCK2":
        sys.exit(f"{path}: not a PCK2 index")
    return data


def entry(data, i):
    size, _, off, _ = struct.unpack(">IIII", data[0x10 + i * 16:0x20 + i * 16])
    return off, size


def set_entry(data, i, off, size):
    struct.pack_into(">I", data, 0x10 + i * 16, size)
    struct.pack_into(">I", data, 0x10 + i * 16 + 8, off)


def models(files, mod, revert):
    index_path = os.path.join(files, OB_PAK)
    index = read_index(index_path)
    pak = open(index_path + ".00", "r+b")
    pak.seek(0, 2)
    end = pak.tell()
    if end < OB_PAK00_ORIG_SIZE:
        sys.exit("ob_wii.pak.00 is smaller than the original (different disc build?)")
    # data appended by an earlier run, reused when found
    pak.seek(OB_PAK00_ORIG_SIZE)
    tail = pak.read()
    changed = 0
    for rel, i, o_off, o_size, md5_orig, md5_mod in MODELS:
        off, size = entry(index, i)
        pak.seek(off)
        cur = md5(pak.read(size))
        if revert:
            if (off, size) == (o_off, o_size):
                continue
            if cur != md5_mod:
                sys.exit(f"{rel}: entry {i} has unexpected content, nothing changed")
            set_entry(index, i, o_off, o_size)
            changed += 1
            continue
        if cur == md5_mod:
            continue
        if (off, size) != (o_off, o_size) or cur != md5_orig:
            sys.exit(f"{rel}: entry {i} is not the original (MD5 {cur}), nothing changed")
        src = os.path.join(mod, "assets/bf/ob_wi_v194/characters", rel)
        blob = open(src, "rb").read()
        if md5(blob) != md5_mod:
            sys.exit(f"{src}: not the Cloth Fix file (MD5 {md5(blob)})")
        pos = tail.find(blob)
        if pos >= 0 and (OB_PAK00_ORIG_SIZE + pos) % 0x20 == 0:
            new_off = OB_PAK00_ORIG_SIZE + pos
        else:
            pak.seek(0, 2)
            end = pak.tell()
            pad = (-end) % 0x20
            pak.write(b"\0" * pad + blob)
            new_off = end + pad
            tail += b"\0" * pad + blob
        set_entry(index, i, new_off, len(blob))
        changed += 1
    pak.close()
    if changed:
        open(index_path, "wb").write(index)
    state = "original" if revert else "Cloth Fix"
    print(f"models: {changed} of {len(MODELS)} entries set to {state} in {OB_PAK}")
    for rel, *_ in MODELS:
        loose = os.path.join(files, OB_PREFIX, rel)
        if os.path.exists(loose) and not revert:
            print(f"models: note, loose {OB_PREFIX}{rel} is ignored by the Wii build")
            break


def remove_roots(d, names):
    d = bytearray(d)
    ds, nm = u32(d, 0x10), u32(d, 0x18)
    root = ds + 4
    word = u32(d, root + 4)
    count = word >> 16
    pairs = [d[root + 8 + 8 * i:root + 16 + 8 * i] for i in range(count)]
    keep, drop = [], []
    for p in pairs:
        nref = u32(p, 0)
        name = cstr(d, nm + (nref & 0xFFFFFF)) if nref >> 24 == 0x20 else None
        (drop if name in names else keep).append(p)
    if len(drop) != len(names):
        return None
    for i, p in enumerate(keep + drop):
        d[root + 8 + 8 * i:root + 16 + 8 * i] = p
    struct.pack_into(">I", d, root + 4, (len(keep) << 16) | (word & 0xFFFF))
    return bytes(d)


def loose(files, revert):
    base = os.path.join(files, EMBED)
    for rel in list(TIMELINES) + [ABM]:
        path = os.path.join(base, rel)
        orig = path + ".orig"
        if revert:
            if os.path.exists(orig):
                shutil.copyfile(orig, path)
                print(f"{rel}: restored from .orig")
            continue
        data = open(path, "rb").read()
        if not os.path.exists(orig):
            shutil.copyfile(path, orig)
        src = open(orig, "rb").read()
        if rel == ABM:
            new = bytearray(src)
            for off, old, val in ABM_EDITS:
                if u32(src, off) != old:
                    sys.exit(f"{rel}: unexpected value at 0x{off:X}, nothing changed")
                struct.pack_into(">I", new, off, val)
            new = bytes(new)
        else:
            new = remove_roots(src, TIMELINES[rel])
            if new is None:
                sys.exit(f"{rel}: starfield entries not found in .orig, nothing changed")
        if data == new:
            print(f"{rel}: already fixed")
        else:
            open(path, "wb").write(new)
            print(f"{rel}: fixed")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    revert = "--revert" in sys.argv
    if len(args) != (1 if revert else 2):
        sys.exit(__doc__)
    files = os.path.join(args[0], "files")
    mod = args[1] if not revert else None
    if mod and os.path.isdir(os.path.join(mod, "Battlefront_III_Cloth_Fix")):
        mod = os.path.join(mod, "Battlefront_III_Cloth_Fix")
    models(files, mod, revert)
    loose(files, revert)


if __name__ == "__main__":
    main()
