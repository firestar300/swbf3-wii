# ===== Gameplay / menu detection for the Classic Controller =====
# Executed from rebuild_controls.py (exec) with data/fo/put/L16 and ppcasm in scope, or run alone:
#   python tools/gameplay_flag.py <in.dol> <out.dol>
#
# The KPAD hook (build_ui.py) and the button icons (glyphs.py) decide "gameplay or menu" from the byte 0x8087E293.
# That byte is only a render-state shadow (an argument of the GX callback 0x803EADD8): it is 1 in gameplay and 0 in
# menus most of the time, but after the scores screen in a vehicle / ship it stays 0. The game then believed it was
# in a menu: the right stick moved a mouse pointer (Wiimote-like steering), the left stick sent D-pad presses and the
# icons were the Wii ones.
#
# The player update (0x803087F0) asks 0x8011D4E4 whether a menu is open for the player (pause menu ...) at 0x80308A94.
# A hook on the next instruction (0x80308A98, cmpwi r3,0) stores that answer (MENUOPEN) and re-arms a counter (ALIVE)
# that the KPAD hook counts down. Gameplay = old byte set, or (player update running, player in play ([r21+0x68] == 3,
# 2 on the spawn screen) and no menu open for the player).
# Menus outside a match (no player update) keep the old byte. The answer is stored in GPLAY for the icon code.
import struct as _st
MENUOPEN = 0x80004D20; ALIVE = 0x80004D24; GPLAY = 0x80004D25
GSTUB = 0x80004C80; MSTUB = 0x80004CD0
KHOOK = 0x80005B50          # KPAD hook: lis r11,0x8088 ; lbz r6,-0x1d6d(r11) ; cmpwi r6,0
THOOK = 0x800043CC          # glyph table code: lis r9,0x8088 ; lbz r9,-0x1d6d(r9)
PHOOK = 0x80308A98          # player update: cmpwi r3,0 after bl 0x8011D4E4

def _main(data, fo, put):
    def word(va): return _st.unpack('>I', data[fo(va):fo(va) + 4])[0]
    if word(KHOOK) == b(KHOOK, GSTUB):          # already applied: write the same code again
        for a_, n_ in ((GSTUB, 0x50), (MSTUB, 0x30), (MENUOPEN, 8)): data[fo(a_):fo(a_) + n_] = bytes(n_)
    else:
        assert word(KHOOK) == 0x3D608088 and word(KHOOK + 4) == 0x88CBE293, hex(word(KHOOK))
        assert word(THOOK) == 0x3D208088 and word(THOOK + 4) == 0x8929E293, hex(word(THOOK))
        assert word(PHOOK) == 0x2C030000 and word(PHOOK - 4) == 0x4BE14A51, hex(word(PHOOK - 4))
        for a_, n_ in ((GSTUB, 0x50), (MSTUB, 0x30), (MENUOPEN, 8)):
            assert all(v == 0 for v in data[fo(a_):fo(a_) + n_]), hex(a_)
    # KPAD hook (per Classic sample, r12 = 0x80000000, r4 = sample index; r6, r9-r11 free; r6 = gameplay on exit)
    g = Asm(GSTUB)
    g.e(lis(11, 0x8088)); g.e(lbz(6, -0x1d6d, 11))
    g.e(cmpwi(4, 0)); g.br(bne, 'nodec')
    g.e(lbz(9, L16(ALIVE), 12)); g.e(cmpwi(9, 0)); g.br(beq, 'nodec'); g.e(addi(9, 9, -1)); g.e(stb(9, L16(ALIVE), 12))
    g.L('nodec')
    g.e(cmpwi(6, 0)); g.br(bne, 'done')
    g.e(lbz(9, L16(ALIVE), 12)); g.e(cmpwi(9, 0)); g.br(beq, 'done')
    g.e(lwz(10, L16(MENUOPEN), 12)); g.e(cmpwi(10, 0)); g.br(bne, 'done')
    g.e(li(6, 1))
    g.L('done'); g.e(stb(6, L16(GPLAY), 12)); g.labels['back'] = KHOOK + 8; g.br(b, 'back')
    put(GSTUB, g.done()); assert g.pc <= GSTUB + 0x50, hex(g.pc)
    put(KHOOK, [b(KHOOK, GSTUB), 0x60000000])
    # glyph table code: r12 = 0x80000000 there
    put(THOOK, [lbz(9, L16(GPLAY), 12), 0x60000000])
    # player update
    m = Asm(MSTUB)
    # MENUOPEN = menu open, or player not in play ([r21+0x68] != 3, e.g. 2 on the spawn screen)
    m.e(lis(12, 0x8000)); m.e(lwz(11, 0x68, 21)); m.e(xori(11, 11, 3)); m.e(or_(11, 11, 3))
    m.e(stw(11, L16(MENUOPEN), 12)); m.e(li(11, 8)); m.e(stb(11, L16(ALIVE), 12))
    m.e(cmpwi(3, 0)); m.e(blr())
    put(MSTUB, m.done()); assert m.pc <= MSTUB + 0x30
    put(PHOOK, [b(PHOOK, MSTUB, 1)])

if __name__ == '__main__':
    import sys, hashlib
    sys.path.insert(0, r'D:/Dolphin-x64/debug_tools')
    from ppcasm import *
    src, dst = sys.argv[1], sys.argv[2]
    data = bytearray(open(src, 'rb').read())
    off = _st.unpack('>18I', data[0:72]); adr = _st.unpack('>18I', data[72:144]); siz = _st.unpack('>18I', data[144:216])
    def fo(va):
        for i in range(18):
            if siz[i] and adr[i] <= va < adr[i] + siz[i]: return off[i] + va - adr[i]
        raise ValueError(hex(va))
    def put(va, words):
        for k, w in enumerate(words): data[fo(va) + 4 * k:fo(va) + 4 * k + 4] = _st.pack('>I', w & 0xffffffff)
    def L16(x): return lo(x) - (0x10000 if lo(x) & 0x8000 else 0)
    _main(data, fo, put)
    open(dst, 'wb').write(data)
    print('written', dst, hashlib.md5(data).hexdigest())
else:
    _main(data, fo, put)
