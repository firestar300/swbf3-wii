#!/usr/bin/env python3
"""Class-specific health icons (community mod "ClassUniqueIcons"), Wii build.

usage: python tools/class_icons.py <DATA folder> [--revert]

The HUD shows a silhouette of your soldier next to the health bar. In the
prototype most classes share the base soldier's picture (clone trooper,
battle droid, stormtrooper, rebel), although the disc has a picture for each
class (misctex/hud/playerinfo_*). The community mod "ClassUniqueIcons" by stenci (made
for the PC port: data/bf/templates/chrs.res + data/bf/mgrsetup/hudmgr.res, to
compile with the res compiler) gives 11 classes their own picture. Compared
field by field with the original sources (data_wii.pak), the mod changes:

  chrs.res    healthHudImage_standing / _crouching of 11 player templates:
              rep sharpshooter, engineer, special trooper; CIS assassin
              droid, engineer droid; Imperial heavy shock trooper, sniper
              scout, pilot, special heavy (officer); Rebel heavy vanguard,
              sniper marksman.
  hudmgr.res  dynamic_images: 20 new character pictures (CloneWarsEra_ /
              GalacticCivilWarEra_characters) and 5 vehicle icons used by the
              community "restored vehicles" mod (harmless otherwise).
  (chrs.res also un-comments imp_officerheavy_planningInventory, which no
  template uses: left out.)

The Wii build reads both compiled files loose from
assets/bf/embed_wi_v4/data/bf/ (templates.war, mgrsetup/hudmgr.war). This
tool makes the same changes in the .war:

  templates.war  The new names are appended to the strings section and the
                 22 fields point at them. Every later section, the header
                 offsets and the relocation table (trailer) are shifted.
  hudmgr.war     New image records are appended to the data section, the four
                 image dictionaries are copied after them with the new
                 entries added, and their parents point at the copies. New
                 names and paths are appended to the names and strings
                 sections.

Other tools edit fields of these files in place (patch_data.py,
tools/voice_lines.py, ui_fix): the data section never moves here, so they
keep working before or after this one. --revert undoes it exactly.

.war layout (big-endian): header words 0x10 data offset, 0x14 data size,
0x18 names, 0x1C size, 0x20 strings, 0x24 size; word 0 = offset of the
relocation trailer (count, then file positions of words holding file
offsets, header ones included). A record is 00000008, class,
count<<16|FFFF, then (key, value) pairs; key 0x20nnnnnn = sub-record named
names[n], value = its offset from the data start; key 0x12/0x10xxxxxx =
string field, value = offset in the strings section.
"""
import os, struct, sys

EMBED = "assets/bf/embed_wi_v4/data/bf/"
TEMPLATES = EMBED + "templates.war"
HUDMGR = EMBED + "mgrsetup/hudmgr.war"

HUD_ST, HUD_CR = 0x10029C82, 0x10029C9A  # healthHudImage_standing / _crouching

# player template record (file offset in templates.war), a string it must
# contain, old picture name, new picture name (+ "_st" / "_cr")
CLASSES = [
    (0x40FDC, "rep_sharpshooter_icon", "playerinfo_health_cltrooper", "playerinfo_health_cltroopersn"),
    (0x4149C, "rep_engineer_icon", "playerinfo_health_cltrooper", "playerinfo_health_cltrooperpi"),
    (0x419C8, "sndmap_clonemelee", "playerinfo_health_cltrooper", "playerinfo_health_cltrooperm"),
    (0x42AC4, "cis_assassindroid_icon", "playerinfo_health_droid_bl", "playerinfo_health_droid_sn"),
    (0x42F2C, "cis_engineerdroid_icon", "playerinfo_health_droid_bl", "playerinfo_health_droid_pi"),
    (0x4401C, "imp_heavytrooper_icon", "playerinfo_health_storm_bl", "playerinfo_health_storm_hv"),
    (0x44464, "imp_scouttrooper_icon", "playerinfo_health_storm_bl", "playerinfo_health_storm_sn"),
    (0x44828, "imp_engineer_icon", "playerinfo_health_storm_bl", "playerinfo_health_storm_pi"),
    (0x44CA0, "sndmap_bc_emp", "playerinfo_health_storm_bl", "playerinfo_health_imp_off"),
    (0x45888, "reb_heavysoldier_icon", "playerinfo_health_rebel_b", "playerinfo_health_rebel_v"),
    (0x45CD8, "reb_sniper_icon", "playerinfo_health_rebel_b", "playerinfo_health_rebel_sn"),
]

IMAGES = {
    "CloneWarsEra_characters": [
        ("playerinfo_health_cltroopersn_st", "misctex/hud/playerinfo_republic_s_stand"),
        ("playerinfo_health_cltroopersn_cr", "misctex/hud/playerinfo_republic_s_crouch"),
        ("playerinfo_health_cltrooperpi_st", "misctex/hud/playerinfo_republic_p_stand"),
        ("playerinfo_health_cltrooperpi_cr", "misctex/hud/playerinfo_republic_p_crouch"),
        ("playerinfo_health_cltrooperm_st", "misctex/hud/playerinfo_republic_m_stand"),
        ("playerinfo_health_cltrooperm_cr", "misctex/hud/playerinfo_republic_m_crouch"),
        ("playerinfo_health_droid_sn_st", "misctex/hud/playerinfo_droid_a_stand"),
        ("playerinfo_health_droid_sn_cr", "misctex/hud/playerinfo_droid_a_crouch"),
        ("playerinfo_health_droid_pi_st", "misctex/hud/playerinfo_droid_p_stand"),
        ("playerinfo_health_droid_pi_cr", "misctex/hud/playerinfo_droid_p_crouch"),
    ],
    "CloneWarsEra_vehicles": [
        ("cis_mtt_icon", "misctex/hud/cis_mtt_icon"),
        ("cis_snail_tank_icon", "misctex/hud/cis_snail_tank_icon"),
        ("cis_sithspeeder_icon", "misctex/hud/cis_sithspeeder_icon"),
    ],
    "GalacticCivilWarEra_characters": [
        ("playerinfo_health_rebel_sn_st", "misctex/hud/playerinfo_rebel_s_stand"),
        ("playerinfo_health_rebel_sn_cr", "misctex/hud/playerinfo_rebel_s_crouch"),
        ("playerinfo_health_rebel_v_st", "misctex/hud/playerinfo_rebel_v_stand"),
        ("playerinfo_health_rebel_v_cr", "misctex/hud/playerinfo_rebel_v_crouch"),
        ("playerinfo_health_storm_pi_st", "misctex/hud/playerinfo_imp_p_stand"),
        ("playerinfo_health_storm_pi_cr", "misctex/hud/playerinfo_imp_p_crouch"),
        ("playerinfo_health_storm_sn_st", "misctex/hud/playerinfo_imp_a_stand"),
        ("playerinfo_health_storm_sn_cr", "misctex/hud/playerinfo_imp_a_crouch"),
        ("playerinfo_health_storm_hv_st", "misctex/hud/playerinfo_imp_s_stand"),
        ("playerinfo_health_storm_hv_cr", "misctex/hud/playerinfo_imp_s_crouch"),
    ],
    "GalacticCivilWarEra_vehicles": [
        ("reb_htt_icon", "misctex/hud/reb_htt_icon"),
        ("reb_t5b_icon", "misctex/hud/reb_t4b_icon"),
    ],
}
IMAGE_FIELD = 0x12091561  # "file"


class War:
    def __init__(self, path):
        self.path = path
        self.d = bytearray(open(path, "rb").read())
        t = self.u(0)
        n = self.u(t)
        self.fix = [self.u(t + 4 + 4 * i) for i in range(n)]
        if len(self.d) != t + 4 + 4 * n:
            sys.exit(f"{path}: unexpected trailer")
        del self.d[t:]

    def u(self, o):
        return struct.unpack(">I", self.d[o:o + 4])[0]

    def w(self, o, v):
        struct.pack_into(">I", self.d, o, v)

    def sec(self, i):  # 0 data, 1 names, 2 strings: (offset, size)
        return self.u(0x10 + 8 * i), self.u(0x14 + 8 * i)

    def cstr(self, o):
        return self.d[o:self.d.index(b"\0", o)].decode("latin1")

    def shift(self, pos, delta, data=b""):
        """Insert data (delta > 0) or delete -delta bytes at file position pos."""
        if delta > 0:
            self.d[pos:pos] = data
        else:
            del self.d[pos:pos - delta]
        fix = []
        for p in self.fix:
            q = p + delta if p >= pos else p
            v = self.u(q)
            if v >= pos:
                self.w(q, v + delta)
            fix.append(q)
        self.fix = fix
        self.w(0, len(self.d))

    def grow(self, i, data):
        """Append data at the end of section i; return its offset in the section."""
        off, size = self.sec(i)
        self.shift(off + size, len(data), data)
        self.w(0x14 + 8 * i, size + len(data))
        return size

    def shrink(self, i, n):
        off, size = self.sec(i)
        self.shift(off + size - n, -n)
        self.w(0x14 + 8 * i, size - n)

    def find_str(self, i, s):
        off, size = self.sec(i)
        b = s.encode() + b"\0"
        p = -1
        while True:
            p = self.d.find(b, p + 1, off + size)
            if p < 0:
                return None
            if p == off or self.d[p - 1] == 0:
                return p - off

    def save(self):
        out = self.d + struct.pack(">I", len(self.fix)) + b"".join(struct.pack(">I", p) for p in self.fix)
        open(self.path, "wb").write(out)


def block(names):
    """NUL-terminated strings, padded to 8 bytes so later sections stay aligned."""
    b = b"".join(n.encode() + b"\0" for n in names)
    return b + b"\0" * (-len(b) % 8)


def fields(war, rec):
    n = war.u(rec + 8) >> 16
    return [(rec + 12 + 8 * i, war.u(rec + 12 + 8 * i), war.u(rec + 16 + 8 * i)) for i in range(n)]


# ---------------------------------------------------------------- templates
def templates(path, revert):
    war = War(path)
    s_off, s_size = war.sec(2)
    new_names = [n + sfx for _, _, _, n in CLASSES for sfx in ("_st", "_cr")]
    applied = None
    for rec, ident, old, new in CLASSES:
        if war.u(rec) != 8:
            sys.exit(f"templates.war: no record at 0x{rec:X} (different build?), nothing changed")
        f = {h: (p, v) for p, h, v in fields(war, rec)}
        strs = [war.cstr(s_off + v) for p, h, v in fields(war, rec) if h >> 24 in (0x10, 0x12)]
        if ident not in strs or HUD_ST not in f or HUD_CR not in f:
            sys.exit(f"templates.war: record 0x{rec:X} is not the expected class, nothing changed")
        cur = war.cstr(s_off + f[HUD_ST][1])
        state = "new" if cur == new + "_st" else "old" if cur == old + "_st" else None
        if state is None or applied not in (None, state == "new"):
            sys.exit(f"templates.war: unexpected value {cur!r} at 0x{rec:X}, nothing changed")
        applied = state == "new"
    if applied != revert:
        print(f"templates.war: already {'original' if revert else 'fixed'}")
        return
    if revert:
        # our names were appended last to the strings section: drop them if
        # they are still there and nothing else uses them
        for rec, ident, old, new in CLASSES:
            f = {h: p for p, h, v in fields(war, rec)}
            for h, sfx in ((HUD_ST, "_st"), (HUD_CR, "_cr")):
                o = war.find_str(2, old + sfx)
                war.w(f[h] + 4, o)
        uniq = list(dict.fromkeys(new_names))
        off, size = war.sec(2)
        start = size - len(block(uniq))
        ours = block([n for n in uniq if war.find_str(2, n) >= start])
        if war.d[off + size - len(ours):off + size] == ours:
            war.shrink(2, len(ours))
        war.save()
        print("templates.war: reverted")
        return
    ours = [n for n in dict.fromkeys(new_names) if war.find_str(2, n) is None]
    if ours:
        war.grow(2, block(ours))
    s_off, _ = war.sec(2)
    for rec, ident, old, new in CLASSES:
        f = {h: p for p, h, v in fields(war, rec)}
        for h, sfx in ((HUD_ST, "_st"), (HUD_CR, "_cr")):
            war.w(f[h] + 4, war.find_str(2, new + sfx))
    war.save()
    print(f"templates.war: fixed ({len(CLASSES)} classes, {len(ours)} new strings)")


# ---------------------------------------------------------------- hudmgr
def find_child(war, rec, name):
    n_off, _ = war.sec(1)
    for p, h, v in fields(war, rec):
        if h >> 24 == 0x20 and war.cstr(n_off + (h & 0xFFFFFF)) == name:
            return p, v
    return None


def hudmgr(path, revert):
    war = War(path)
    d_off, d_size = war.sec(0)
    root = d_off
    hm = find_child(war, root, "hudmanager")
    di = hm and find_child(war, d_off + hm[1], "dynamic_images")
    if not di:
        sys.exit("hudmgr.war: dynamic_images not found, nothing changed")
    di_rec = d_off + di[1]
    n_off, _ = war.sec(1)
    state = []
    for dict_name, entries in IMAGES.items():
        c = find_child(war, di_rec, dict_name)
        if not c:
            sys.exit(f"hudmgr.war: {dict_name} not found, nothing changed")
        keys = [war.cstr(n_off + (h & 0xFFFFFF)) for p, h, v in fields(war, d_off + c[1])]
        state.append(all(k in keys for k, _ in entries))
        if any(k in keys for k, _ in entries) and not state[-1]:
            sys.exit(f"hudmgr.war: {dict_name} partly changed, nothing changed")
    if len(set(state)) != 1:
        sys.exit("hudmgr.war: partly changed, nothing changed")
    if state[0] != revert:
        print(f"hudmgr.war: already {'original' if revert else 'fixed'}")
        return
    if revert:
        added = 0
        for dict_name, entries in IMAGES.items():
            p, v = find_child(war, di_rec, dict_name)
            rec = d_off + v
            keep = [(h, val) for _, h, val in fields(war, rec)
                    if war.cstr(n_off + (h & 0xFFFFFF)) not in dict(entries)]
            body = struct.pack(">III", 8, 0xFFFFFFFF, (len(keep) << 16) | 0xFFFF) + \
                b"".join(struct.pack(">II", h, val) for h, val in keep)
            old = war.d.find(body, d_off, rec)
            if old < 0:
                sys.exit(f"hudmgr.war: original {dict_name} not found, nothing changed")
            war.w(p + 4, old - d_off)
            added += 20 * len(entries) + 12 + 8 * (len(keep) + len(entries))
        d_off, d_size = war.sec(0)
        war.shrink(0, added)
        for i, strings in ((1, [k for e in IMAGES.values() for k, _ in e]),
                           (2, [f for e in IMAGES.values() for _, f in e])):
            ours = block(dict.fromkeys(strings))
            off, size = war.sec(i)
            if war.d[off + size - len(ours):off + size] == ours:
                war.shrink(i, len(ours))
        war.save()
        print("hudmgr.war: reverted")
        return
    keys = [k for e in IMAGES.values() for k, _ in e]
    files = [f for e in IMAGES.values() for _, f in e]
    new_keys = [k for k in dict.fromkeys(keys) if war.find_str(1, k) is None]
    if new_keys:
        war.grow(1, block(new_keys))
    new_files = [f for f in dict.fromkeys(files) if war.find_str(2, f) is None]
    if new_files:
        war.grow(2, block(new_files))
    d_off, d_size = war.sec(0)
    blob = bytearray()
    for dict_name, entries in IMAGES.items():
        p, v = find_child(war, di_rec, dict_name)
        pairs = [(h, val) for _, h, val in fields(war, d_off + v)]
        for k, f in entries:
            rec_off = d_size + len(blob)
            blob += struct.pack(">IIIII", 8, 0xFFFFFFFF, 0x0001FFFF, IMAGE_FIELD, war.find_str(2, f))
            pairs.append((0x20000000 | war.find_str(1, k), rec_off))
        dict_off = d_size + len(blob)
        blob += struct.pack(">III", 8, 0xFFFFFFFF, (len(pairs) << 16) | 0xFFFF)
        blob += b"".join(struct.pack(">II", h, val) for h, val in pairs)
        war.w(p + 4, dict_off)
    war.grow(0, bytes(blob))
    war.save()
    print(f"hudmgr.war: fixed ({len(keys)} images, {len(new_keys)} new names)")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    revert = "--revert" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    files = os.path.join(args[0], "files")
    templates(os.path.join(files, TEMPLATES), revert)
    hudmgr(os.path.join(files, HUDMGR), revert)


if __name__ == "__main__":
    main()
