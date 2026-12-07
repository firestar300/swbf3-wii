#!/usr/bin/env python3
"""Battle music and clone trooper chatter (community mod "Music_and_Clone_VO"), Wii build.

usage: python tools/music_vo.py <DATA folder> [--revert]

The prototype plays no music in Conquest, Hunt or Heroes vs Villains: the
music system of those modes was never finished. The community mod
"Music_and_Clone_VO 1.1" by Clonetrooper163 (made for the PC port: data/bf/setup/<map>/<map>.res,
mgrsetup/radiochattermgr.res and sound/database/sound.res, to compile with the
res compiler) works around it the way a map's ambient sounds work: a sound pad
at 0,0,0 with a range of 99999 plays the map's music, looped, everywhere on
the map. The music settings volume does not change it. Compared field by field
with the Wii files, the mod changes:

  <map>.res          25 new sound pads in 15 maps (Conquest music for every
                     map, Heroes vs Villains / Hunt music where the disc has
                     it). All the music is already on the disc (sounds_wii.pak).
  radiochattermgr    10 battle chatter events get the settings of the others
                     (high priority, heard within 10-20 m; non-combat and
                     space lines can play at all), so the soldiers talk more.
  sound.res          28 clone trooper voice lists use Temuera Morrison's
                     recorded lines. tools/voice_lines.py already makes these
                     changes (same lists, from the PC port); the mod's lists
                     differ only for two sounds and voice_lines.json keeps the
                     longer one of each (see docs/patches.md). This tool does
                     not touch sound.war.

The community mod "FixedHvVandHuntAudio" by The R9 K9 (HvV / Hunt music in 7 maps, sound
pads placed on the map with a 1000 m reach) is fully covered by the pads
above, which reach the whole map; it is not applied on top of them. Its
bespin.res also carries cloud car spawns from another mod, left out.

Also left out, because the Wii files differ from the PC files the mod was
made from (they are not part of the mod): the musicSoundMap of Coruscant and
Dathomir, the multiplayer modes of Invisible Hand props, and
radiochattermgr's talkingheadstrings (unknown to the Wii engine).

The Wii build reads these files loose from assets/bf/embed_wi_v4/data/bf/
(setup/<map>/<map>.war, mgrsetup/radiochattermgr.war). How the .war are
edited:

  <map>.war          A sound pad is a root entry. The root record is at the
                     start of the data section, so to give it more entries the
                     record right after it is moved to the end of the data
                     section (its one reference updated) and the root grows
                     into the room. The new pads are appended to the data
                     section; new names and strings to their sections (later
                     sections, header offsets and the relocation table are
                     shifted).
  radiochattermgr    The 10 event records are copied to the end of the data
                     section with their new fields; the event list points at
                     the copies.

Each file is kept as <file>.orig the first time; --revert puts the originals
back. No other tool of this repository edits these files.
"""
import hashlib, os, shutil, struct, sys

EMBED = "files/assets/bf/embed_wi_v4/data/bf/"
RADIO = "mgrsetup/radiochattermgr.war"

# original MD5 of each file (build r2.91120a)
ORIG_MD5 = {
    "setup/bespin/bespin.war": "a45866d67ff5c68bcabd5fb367390962",
    "setup/cato/cato.war": "6ad5ca44c68ceed38e4f5360095b9abf",
    "setup/coruscant/coruscant.war": "0af01472143d70168a172a80d60f68b2",
    "setup/dantooine/dantooine.war": "4e50d3d797676fa1b5cf334b85a04f08",
    "setup/dathomir/dathomir.war": "32d8309f932b6b74af546a83fc95e7be",
    "setup/deathstar/deathstar.war": "e8eb03ed093df45fe53e35dd8e1098cc",
    "setup/desolation/desolation.war": "c9d727d908acb8fda0b290c527e3ddae",
    "setup/endor/endor.war": "e6dba670e6c1953166fc0e4e31b94423",
    "setup/hoth/hoth.war": "192a0e68edce297c89414f95dc36b6d7",
    "setup/invisible_hand/invisible_hand.war": "3d0067bffa5d920a70d432104a88781d",
    "setup/kashyyyk/kashyyyk.war": "ebdf2ee16a5641d05c329e27106cdbfd",
    "setup/mustafar/mustafar.war": "f0cf673901ceda48565cb1c0fe7d632b",
    "setup/star_destroyer/star_destroyer.war": "d3636f00c2f17a8868ade8cef12815df",
    "setup/tatooine/tatooine.war": "9f04c4c3e574ef0d07dce76555c404e9",
    "setup/yavin/yavin.war": "af30f377b53af85467600cb94686aa85",
    RADIO: "58cce876e62b706da82e6cae0adb91ca",
}

# field keys (type byte + offset of the field name in the global key pool)
K = {
    "pos": 0x42000A57, "bg": 0x12017BD7, "roomGroup": 0x10000000,
    "gamemodes": 0x12000A5F, "multiplayergamemodes": 0x12000A69,
    "gameeras": 0x12000A7E, "event": 0x22002449, "play": 0x220030D0,
    "stop": 0x22003C0B, "targets": 0x420019C9, "isMusic": 0x12003CE2,
    "soundid": 0x12002FFB, "volume": 0x0A003C66, "minDistance": 0x0A003C7F,
    "range": 0x0A003CDC, "loop": 0x12003C91, "playConstantly": 0x12003C96,
    # radiochattermgr
    "enumName": 0x12018259, "probability": 0x0A0182B6, "minRepTime": 0x0A018262,
    "timeToLive": 0x0A01826D, "canPlayAtHead": 0x1201829F,
    "priority": 0x12006B93, "rangeToHear": 0x0A018278, "rangeToSay": 0x0A018284,
}
# global string constants
G = {
    "true": 0x02000009, "BASE": 0x02039089, "k_conquestGameMode": 0x0201199C,
    "k_heroesVillainsGameMode": 0x02011AF6, "k_huntGameMode": 0x02011B2C,
    "k_CloneWarsEra": 0x02011928,
}

CONQ = ("k_multiplayer_MaxPlayersGameMode|k_multiplayer_32PlayersGameMode|"
        "k_multiplayer_SpaceMapGameMode|k_conquestGameMode")
HVV, HUNT = "k_heroesVillainsGameMode", "k_huntGameMode"


def pad(bg, modes, sound, volume, music=True):
    f = [("pos", (0.0, 0.0, 0.0)), ("bg", bg), ("roomGroup", "BASE"), ("gamemodes", modes), ("event", None)]
    if music:
        f.append(("isMusic", "true"))
    return f + [("soundid", sound), ("volume", volume), ("minDistance", 0.0), ("range", 99999.0),
                ("loop", "true"), ("playConstantly", "true")]


# map -> [(pad name, fields)], as in Music_and_Clone_VO 1.1
PADS = {
    "bespin": [
        ("soundPad139", pad("bg/bes/bes_bg", CONQ, "bespin_imp_exploration_45_16", 75.0)),
        ("soundPad140", pad("bg/bes/bes_bg", HVV, "bespin_heroes_music", 75.0)),
        ("soundPad141", pad("bg/bes/bes_bg", HUNT, "bespin_hunt_music", 75.0))],
    "cato": [
        ("soundPad145", pad("bg/cato_neimoidia", CONQ, "cato_rep_exploration_45_16", 100.0))],
    "coruscant": [
        ("soundPad165", pad("bg/cor/cor_bg", CONQ, "coruscant_imp_exploration_45_16", 100.0)),
        ("soundPad166", pad("bg/cor/cor_bg", HVV, "coru_heroes_music", 100.0))],
    "dantooine": [
        ("soundPad137", pad("dan_bg", CONQ, "dantooine_rep_exploration_45_16", 100.0)),
        ("soundPad138", pad("dan_bg", HUNT, "dant_hunt_music", 100.0))],
    "dathomir": [
        ("soundPad137", pad("bg/datho_bg", CONQ, "dathomir_rep_exploration_45_16", 100.0))],
    "deathstar": [
        ("soundPad21", pad("bg/deathstar_interior", CONQ, "endor_imp_exploration_45_16", 75.0)),
        ("soundPad22", pad("bg/deathstar_interior", HVV, "deathstar_heroes_music", 75.0))],
    "desolation": [
        ("soundPad93", pad("bg/des/des_bg", CONQ, "des_station_rep_exploration_45_16", 75.0))],
    "endor": [
        ("soundPad27", pad("bg/endor_terrain", CONQ, "space_reb_exploration_45_16", 75.0)),
        ("soundPad28", pad("bg/endor_terrain", HUNT, "endor_hunt_music", 75.0))],
    "hoth": [
        ("soundPad76", pad("bg/hoth_terrain", CONQ, "hoth_imp_exploration_45_16", 75.0))],
    "invisible_hand": [
        ("soundPad10", pad("bg/cor/cor_bg", "k_conquestGameMode", "music_00_05_battle", 100.0, music=False)[:4]
         + [("multiplayergamemodes", "k_multiplayer_MaxPlayersGameMode|k_multiplayer_32PlayersGameMode|"
                                     "k_multiplayer_16PlayersGameMode"),
            ("gameeras", "k_CloneWarsEra")]
         + pad("", "", "music_00_05_battle", 100.0, music=False)[4:])],
    "kashyyyk": [
        ("soundPad19", pad("bg/kas_bg", CONQ, "kashyyyk_rep_exploration_45_16", 75.0))],
    "mustafar": [
        ("soundPad48", pad("bg/mus/mus_bg", CONQ, "music_02_01_openingbattle", 75.0)),
        ("soundPad49", pad("bg/mus/mus_bg", HVV, "mustafar_heroes_music", 75.0))],
    "star_destroyer": [
        ("soundPad22", pad("bg/imp_stardestroyer_interior", CONQ, "music_07_06_stardestroyer", 75.0))],
    "tatooine": [
        ("soundPad183", pad("bg/tat_v2/tat_new_terrain", CONQ, "tatooine_rep_exploration_45_16", 75.0)),
        ("soundPad184", pad("bg/tat_v2/tat_new_terrain", HVV, "tat_heroes_music", 75.0)),
        ("soundPad185", pad("bg/tat_v2/tat_new_terrain", HUNT, "tat_hunt_music", 75.0))],
    "yavin": [
        ("soundPad44", pad("yav_bg", CONQ, "yavin_rep_exploration_45_16", 100.0)),
        ("soundPad45", pad("yav_bg", HVV, "yavin_imp_exploration_45_16", 75.0))],
}

_FULL = [("probability", 1.0), ("minRepTime", 1.0), ("timeToLive", 2.0), ("canPlayAtHead", "true"),
         ("priority", "k_rcPriorityHigh"), ("rangeToHear", 100.0), ("rangeToSay", 20.0)]
_NEAR = [("priority", "k_rcPriorityHigh"), ("rangeToSay", 10.0)]
# event -> (fields removed, fields added), as in the mod's radiochattermgr.res
RADIO_EDITS = {
    "k_LandCombat": (["minRepTime", "probability"], []),
    "k_LandHeavyEnemy": (["minRepTime", "probability"], _NEAR),
    "k_LandCombatSupportFriendly": ([], _NEAR),
    "k_LandCombatThermalDetonator": ([], _NEAR),
    "k_LandCongrats": ([], _NEAR),
    "k_LandHeavyFriendly": ([], _NEAR),
    "k_LandNcc": ([], _FULL),
    "k_ShipCombat": ([], _FULL),
    "k_ShipGeneral": ([], _FULL),
    "k_ShipNcc": ([], _FULL),
}


class War:
    """A .war file without its relocation trailer (see tools/class_icons.py)."""

    def __init__(self, data, name):
        self.name = name
        self.d = bytearray(data)
        t = self.u(0)
        n = self.u(t)
        self.fix = [self.u(t + 4 + 4 * i) for i in range(n)]
        if len(self.d) != t + 4 + 4 * n:
            sys.exit(f"{name}: unexpected trailer, nothing changed")
        del self.d[t:]

    def u(self, o):
        return struct.unpack(">I", self.d[o:o + 4])[0]

    def w(self, o, v):
        struct.pack_into(">I", self.d, o, v)

    def sec(self, i):  # 0 data, 1 names, 2 strings: (offset, size)
        return self.u(0x10 + 8 * i), self.u(0x14 + 8 * i)

    def cstr(self, o):
        return self.d[o:self.d.index(b"\0", o)].decode("latin1")

    def grow(self, i, data):
        """Append data at the end of section i; return its offset in the section."""
        off, size = self.sec(i)
        pos = off + size
        self.d[pos:pos] = data
        fix = []
        for p in self.fix:
            q = p + len(data) if p >= pos else p
            v = self.u(q)
            if v >= pos:
                self.w(q, v + len(data))
            fix.append(q)
        self.fix = fix
        self.w(0x14 + 8 * i, size + len(data))
        self.w(0, len(self.d))  # the relocation trailer follows the sections
        return size

    def find_str(self, i, s):
        off, size = self.sec(i)
        b = s.encode() + b"\0"
        p = off - 1
        while True:
            p = self.d.find(b, p + 1, off + size)
            if p < 0:
                return None
            if p == off or self.d[p - 1] == 0:
                return p - off

    def add_strs(self, i, strs):
        new = [s for s in dict.fromkeys(strs) if self.find_str(i, s) is None]
        if new:
            b = b"".join(s.encode() + b"\0" for s in new)
            self.grow(i, b + b"\0" * (-len(b) % 8))

    def fields(self, rec):
        n = self.u(rec + 8) >> 16
        return [(self.u(rec + 12 + 8 * k), self.u(rec + 16 + 8 * k)) for k in range(n)]

    def bytes(self):
        n = len(self.d)
        if self.u(0) != n or any(not 0 <= p <= n - 4 or not 0 <= self.u(p) <= n for p in self.fix):
            sys.exit(f"{self.name}: bad relocation table after the edit, nothing changed")
        return bytes(self.d) + struct.pack(">I", len(self.fix)) + b"".join(struct.pack(">I", p) for p in self.fix)


def record(cls, pairs):
    return struct.pack(">III", 8, cls, (len(pairs) << 16) | 0xFFFF) + b"".join(struct.pack(">II", k, v) for k, v in pairs)


def value(war, key, v):
    if isinstance(v, float):
        return struct.unpack(">I", struct.pack(">f", v))[0]
    if v in G:
        return G[v]
    return war.find_str(2, v)


def patch_map(data, name, pads):
    war = War(data, name)
    d_off, d_size = war.sec(0)
    n_off, _ = war.sec(1)
    s_off, _ = war.sec(2)
    root = d_off
    rf = war.fields(root)
    names = {war.cstr(n_off + (h & 0xFFFFFF)) for h, v in rf if h >> 24 == 0x20}
    if any(p in names for p, _ in pads):
        sys.exit(f"{name}: a sound pad name is already used, nothing changed")

    # class ids of a sound pad and its event records, from an existing pad
    cls = None
    for h, v in rf:
        rec = d_off + v
        if h >> 24 != 0x20 or war.u(rec) != 8:
            continue
        f = dict(war.fields(rec))
        if K["soundid"] in f and K["event"] in f:
            ev = d_off + f[K["event"]]
            ef = dict(war.fields(ev))
            cls = (war.u(rec + 4), war.u(ev + 4), war.u(d_off + ef[K["play"]] + 4), war.u(d_off + ef[K["stop"]] + 4))
            break
    if cls is None:
        sys.exit(f"{name}: no sound pad to copy, nothing changed")

    war.add_strs(1, [p for p, _ in pads])
    war.add_strs(2, [v for _, f in pads for k, v in f if isinstance(v, str) and v not in G])
    d_off, d_size = war.sec(0)
    n_off, _ = war.sec(1)

    # make room after the root's entries: move the record that follows them
    n = len(rf)
    first = 12 + 8 * n
    if war.u(d_off + first) != 8:
        sys.exit(f"{name}: unexpected layout after the root record, nothing changed")
    m = war.u(d_off + first + 8) >> 16
    size = 12 + 8 * m
    need = 8 * len(pads)
    refs = [o for o in range(d_off, d_off + d_size, 4) if war.u(o) == first]
    owner = [k for k, (h, v) in enumerate(rf) if v == first and h >> 24 in (0x20, 0x22)]
    if size < need or len(refs) != 1 or len(owner) != 1:
        sys.exit(f"{name}: no room for the root entries, nothing changed")

    blob = bytearray(war.d[d_off + first:d_off + first + size])
    moved = d_size
    new_pairs = [(h, moved if k == owner[0] else v) for k, (h, v) in enumerate(rf)]
    for pname, f in pads:
        base = d_size + len(blob)
        # targets arrays, play, stop, event, then the pad
        arr = base
        blob += struct.pack(">II", 0x10, 0x08FF0000) * 2
        play = d_size + len(blob)
        blob += record(cls[2], [(K["targets"], arr)])
        stop = d_size + len(blob)
        blob += record(cls[3], [(K["targets"], arr + 8)])
        event = d_size + len(blob)
        blob += record(cls[1], [(K["play"], play), (K["stop"], stop)])
        posa = d_size + len(blob)
        p = dict(f)["pos"]
        blob += struct.pack(">II3f", 0x10, 0x02FF0003, *p) + b"\0" * 4
        pairs = []
        for k, v in f:
            if k == "pos":
                pairs.append((K[k], posa))
            elif k == "event":
                pairs.append((K[k], event))
            else:
                pairs.append((K[k], value(war, k, v)))
        rec = d_size + len(blob)
        blob += record(cls[0], pairs)
        new_pairs.append((0x20000000 | war.find_str(1, pname), rec))

    root_b = record(war.u(root + 4), new_pairs)
    hole = b"\0" * (12 + 8 * n + size - len(root_b))
    war.d[root:root + 12 + 8 * n + size] = root_b + hole
    war.grow(0, bytes(blob))
    return war.bytes()


def patch_radio(data, name):
    war = War(data, name)
    d_off, _ = war.sec(0)
    n_off, _ = war.sec(1)
    s_off, _ = war.sec(2)
    top = war.fields(d_off)
    mgr = d_off + top[0][1]
    lst = [v for h, v in war.fields(mgr) if h >> 24 == 0x40 and war.cstr(n_off + (h & 0xFFFFFF)) == "generalRadioEvents"]
    if len(lst) != 1:
        sys.exit(f"{name}: generalRadioEvents not found, nothing changed")
    arr = d_off + lst[0]
    count = war.u(arr + 4) & 0xFFFF
    war.add_strs(2, ["k_rcPriorityHigh"])
    d_off, d_size = war.sec(0)
    s_off, _ = war.sec(2)
    arr = d_off + lst[0]
    blob = bytearray()
    done = set()
    for i in range(count):
        el = arr + 8 + 4 * i
        rec = d_off + war.u(el)
        f = war.fields(rec)
        ev = dict(f).get(K["enumName"])
        ev = ev is not None and war.cstr(s_off + ev)
        if ev not in RADIO_EDITS:
            continue
        drop, add = RADIO_EDITS[ev]
        keys = {h for h, v in f}
        if any(K[k] not in keys for k in drop) or any(K[k] in keys for k, _ in add):
            sys.exit(f"{name}: {ev} is not as expected, nothing changed")
        pairs = [(h, v) for h, v in f if h not in {K[k] for k in drop}]
        pairs += [(K[k], value(war, k, v)) for k, v in add]
        war.w(el, d_size + len(blob))
        blob += record(war.u(rec + 4), pairs)
        done.add(ev)
    if done != set(RADIO_EDITS):
        sys.exit(f"{name}: events not found: {sorted(set(RADIO_EDITS) - done)}, nothing changed")
    war.grow(0, bytes(blob))
    return war.bytes()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    revert = "--revert" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    base = os.path.join(args[0], EMBED)

    jobs = [(f"setup/{m}/{m}.war", (lambda d, n, p=p: patch_map(d, n, p))) for m, p in PADS.items()]
    jobs.append((RADIO, patch_radio))

    # check everything first, then write
    out = []
    for rel, fn in jobs:
        path = os.path.join(base, rel)
        backup = path + ".orig"
        cur = open(path, "rb").read()
        md5 = hashlib.md5(cur).hexdigest()
        orig_ok = md5 == ORIG_MD5[rel]
        if revert:
            if orig_ok:
                out.append((rel, None, "already original"))
            elif os.path.exists(backup) and hashlib.md5(open(backup, "rb").read()).hexdigest() == ORIG_MD5[rel]:
                out.append((rel, open(backup, "rb").read(), "original restored"))
            else:
                sys.exit(f"{rel}: unexpected content and no original backup, nothing changed")
            continue
        if orig_ok:
            out.append((rel, fn(cur, rel), "patched"))
        elif os.path.exists(backup) and hashlib.md5(open(backup, "rb").read()).hexdigest() == ORIG_MD5[rel] \
                and fn(open(backup, "rb").read(), rel) == cur:
            out.append((rel, None, "already patched"))
        else:
            sys.exit(f"{rel}: unexpected content (MD5 {md5}), nothing changed")

    for rel, new, msg in out:
        path = os.path.join(base, rel)
        if new is not None:
            if not revert and not os.path.exists(path + ".orig"):
                shutil.copyfile(path, path + ".orig")
            open(path, "wb").write(new)
        print(f"{rel}: {msg}")
    if not revert:
        pads = sum(len(p) for p in PADS.values())
        print(f"music: {pads} sound pads in {len(PADS)} maps; radio chatter: {len(RADIO_EDITS)} events")


if __name__ == "__main__":
    main()
