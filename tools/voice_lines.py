#!/usr/bin/env python3
"""Voice lines: recorded takes instead of placeholder ones (data only).

usage: python tools/voice_lines.py <DATA folder> [--revert]

The prototype's sound database lists, for many battle chatter and hero lines,
takes that were never recorded: the clone troopers' own lines (*_clntr),
the female Rebel trooper (*_rebfm), several hero lines and the Rebel
officer's command post lines (m2d_*_serra) are placeholder files. The game
picks one take at random, so those lines play a placeholder some of the time
(or always, for the clone troopers).

This tool makes the same data changes as the SWBF3 PC port 0.4.2
(github.com/xbenjames/SWBF3-PC) does when it loads the files; the audio itself
is already on the Wii disc, so nothing is added to the disc and the files
keep their size:

  voice lists  assets/bf/embed_wi_v4/data/bf/sound/database/sound.war
               56 sounds get Clonetrooper163's lists of recorded takes
               (clone troopers speak with the clone lead's recorded lines;
               hero and soldier lists lose their placeholder takes). Three
               lists get longer than the Wii's: they are moved into the room
               of the two female Rebel trooper lists, which hold placeholder
               takes only (those two keep their first take). The clone
               troopers' non-combat list also gets the clone lead's takes
               mps_001-003, as in the community mod "Music_and_Clone_VO"
               (see tools/music_vo.py).
  officers     same file: 73 file names of the Rebel officer's unrecorded
               command post lines (m2d_NNN_serra) become recorded takes of
               the clone, droid and Imperial officers (same length names).
  commanders   assets/bf/embed_wi_v4/data/bf/templates.war: the one "volume"
               field that is 0 (inHeadSpeech, the commanders' voice in your
               head) is set to 1.0, so their radio lines are heard.

The Wii build reads both files loose (not from a .pak). The original
sound.war is kept as sound.war.orig; templates.war is changed in place at
one field (it also holds the loading bar fix of patch_data.py), so the
order in which the two tools run does not matter.

The lists are in tools/voice_lines.json, taken from the PC port.
"""
import hashlib, json, os, re, shutil, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOUND = "files/assets/bf/embed_wi_v4/data/bf/sound/database/sound.war"
TEMPLATES = "files/assets/bf/embed_wi_v4/data/bf/templates.war"
SOUND_MD5_ORIG = "48c4309319bf181687425bcf066379f0"
SOUND_MD5_FIXED = "23f566ba531426293a7b3b118d1c6c95"
SOUND_MD5_PREVIOUS = {"58811c2b2cef39187218858a6e99c7e7"}  # earlier versions of the lists
VOLUME_ON = struct.pack(">f", 1.0)


def u32(b, o):
    return struct.unpack(">I", b[o:o + 4])[0]


def war_sections(b):
    h = struct.unpack(">17I", b[:0x44])
    assert h[4] == 0x44, "unexpected .war header"
    return h


def patch_sound(orig):
    """Return the fixed sound.war bytes, built from the original."""
    w = bytearray(orig)
    h = war_sections(w)
    d0 = h[4]                        # data section; refs are relative to it
    s2, s3 = h[6], h[8]              # name strings, file name strings
    data = json.load(open(os.path.join(HERE, "voice_lines.json")))

    # sound name -> record (root dictionary: name ref 0x2xxxxxxx, offset)
    names = {}
    o = 0x50
    while u32(w, o) >> 28 == 2:
        ref = u32(w, o) & 0xFFFFFF
        end = w.index(b"\0", s2 + ref)
        names[w[s2 + ref:end].decode("latin1")] = u32(w, o + 4) + d0
        o += 8

    # file name -> offset in the file name strings (first occurrence)
    fstr = {}
    for m in re.finditer(rb"[^\0]+", bytes(w[s3:])):
        fstr.setdefault(m.group().decode("latin1"), m.start())

    def take_list(sound):
        rec = names[sound]
        arr = u32(w, rec + 16) + d0
        assert u32(w, arr) == 0x10 and u32(w, arr + 4) >> 16 == 0x04FF
        n = u32(w, arr + 4) & 0xFFFF
        takes = []
        for i in range(n):
            ref = u32(w, arr + 8 + 4 * i)
            takes.append(w[s3 + ref:w.index(b"\0", s3 + ref)].decode("latin1"))
        return rec, arr, n, takes

    def write_array(at, takes):
        w[at:at + 8] = struct.pack(">II", 0x10, 0x04FF0000 | len(takes))
        for i, t in enumerate(takes):
            w[at + 8 + 4 * i:at + 12 + 4 * i] = struct.pack(">I", fstr[t])

    # room: the placeholder lists keep their first take
    rooms = []
    for p in data["placeholder_lists"]:
        rec, arr, n, takes = take_list(p["sound"])
        assert takes == p["wii"], p["sound"]
        write_array(arr, takes[:1])
        rooms.append([arr + 12, arr + 8 + 4 * n])     # free [start, end)

    longer = []
    for e in data["voice_lists"]:
        rec, arr, n, takes = take_list(e["sound"])
        assert takes == e["wii"], e["sound"]
        if len(e["fixed"]) <= n:
            write_array(arr, e["fixed"])
        else:
            longer.append((rec, e["fixed"]))
    # biggest lists first, each into the first room it fits in
    for rec, fixed in sorted(longer, key=lambda x: -len(x[1])):
        need = 8 + 4 * len(fixed)
        room = next(r for r in rooms if r[1] - r[0] >= need)
        write_array(room[0], fixed)
        w[rec + 16:rec + 20] = struct.pack(">I", room[0] - d0)
        room[0] += need

    # command post officers: rename unrecorded file names in place
    blob = bytes(w[s3:])
    for old, new in data["officer_renames"]:
        assert len(old) == len(new)
        hits = [m.start() for m in re.finditer(b"\0" + old.encode() + b"\0", blob)]
        assert len(hits) == 1, old
        w[s3 + hits[0] + 1:s3 + hits[0] + 1 + len(new)] = new.encode()
    return bytes(w)


def volume_site(t):
    """Offset of the inHeadSpeech volume value in templates.war."""
    h = war_sections(t)
    ds, dz, ss, sz = h[4], h[5], h[6], h[7]
    key = t[ss:ss + sz].index(b"\0volume\0") + 1
    vals = []
    for o in range(ds, ds + dz, 4):
        tag = t[o]
        if tag & 0xFC == 8:
            v = ((tag & 1) << 24) | (t[o + 1] << 16) | struct.unpack(">H", t[o + 2:o + 4])[0]
            if v == key:
                vals.append(o + 4)
    return vals


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    revert = "--revert" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    root = args[0]

    # sound.war
    path = os.path.join(root, SOUND)
    backup = path + ".orig"
    cur = open(path, "rb").read()
    md5 = hashlib.md5(cur).hexdigest()
    if revert:
        if md5 == SOUND_MD5_ORIG:
            print("sound.war: already original")
        elif (md5 == SOUND_MD5_FIXED or md5 in SOUND_MD5_PREVIOUS) and os.path.exists(backup):
            shutil.copyfile(backup, path)
            print("sound.war: original restored")
        else:
            sys.exit(f"sound.war: unexpected content (MD5 {md5}), nothing changed")
    else:
        if md5 == SOUND_MD5_FIXED:
            print("sound.war: voice lists already fixed")
        elif md5 == SOUND_MD5_ORIG or (md5 in SOUND_MD5_PREVIOUS and os.path.exists(backup)):
            if md5 != SOUND_MD5_ORIG:
                cur = open(backup, "rb").read()
                assert hashlib.md5(cur).hexdigest() == SOUND_MD5_ORIG, "sound.war.orig is not the original"
            new = patch_sound(cur)
            assert hashlib.md5(new).hexdigest() == SOUND_MD5_FIXED
            if not os.path.exists(backup):
                shutil.copyfile(path, backup)
            open(path, "wb").write(new)
            print("sound.war: voice lists and officers' lines fixed (original kept as sound.war.orig)")
        else:
            sys.exit(f"sound.war: unexpected content (MD5 {md5}), nothing changed")

    # templates.war: one field
    path = os.path.join(root, TEMPLATES)
    t = bytearray(open(path, "rb").read())
    sites = volume_site(t)
    zero = [o for o in sites if t[o:o + 4] == b"\0\0\0\0"]
    on = [o for o in sites if t[o:o + 4] == VOLUME_ON]
    site = 0x2FC34
    if site not in sites or len(sites) < 10:
        sys.exit("templates.war: unexpected layout, nothing changed")
    want = b"\0\0\0\0" if revert else VOLUME_ON
    if t[site:site + 4] == want:
        print("templates.war: commanders' voice already " + ("off" if revert else "on"))
    elif (revert and site in on) or (not revert and zero == [site]):
        t[site:site + 4] = want
        open(path, "wb").write(t)
        print("templates.war: commanders' voice " + ("off (original)" if revert else "on (inHeadSpeech volume 1.0)"))
    else:
        sys.exit("templates.war: unexpected value, nothing changed")


if __name__ == "__main__":
    main()
