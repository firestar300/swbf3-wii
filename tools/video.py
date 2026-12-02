# Video mode selection fix (480i / composite).
# The game picks its render mode in 0x803F240C (switch on VIGetTvFormat 0x8049758C):
#   NTSC  : SCGetProgressiveMode() (0x804BB5B8, SYSCONF IPL.PGS) == 1 -> GXNtsc480Prog, else GXNtsc480IntDf
#   PAL   : GXPal528IntDf     EURGB60: GXEurgb60Hz480IntDf     MPAL: GXMpal480IntDf
# Bug 1: the NTSC branch trusts the SYSCONF progressive flag alone. That flag stays set after the console
#   was used with a component cable, so on a composite cable the game sends 480p and the TV loses the signal.
#   Retail games also require VIGetDTVStatus() (0x804975EC, component cable detected). Fixed in place.
# Bug 2: PAL 50 Hz uses a 528-line mode (512 after the overscan adjust) but the game's render targets are
#   sized for at most 480 lines (see xfbfix), so 50 Hz overflows them. The PAL table is changed to a
#   480-line, 50 Hz mode centred in the PAL frame (viYOrigin 47 instead of 23, small black bars).
# Executed from build_ui.py (data/fo/put in scope) or imported standalone (words()).
import struct
from ppcasm import *
SC_PGS = 0x804BB5B8
VI_DTV = 0x804975EC
def video_words():
    A = 0x803F2450
    w = [
        b(A + 0x00, SC_PGS, 1),        # bl SCGetProgressiveMode      (returns 0/1)
        clrlwi(31, 3, 24),             # r31 = pgs (r31 is set again at 0x803F2488)
        b(A + 0x08, VI_DTV, 1),        # bl VIGetDTVStatus            (returns 0/1)
        and_(0, 3, 31),                # r0 = pgs & component cable
        cmplwi(0, 1),
        li(4, 0x170),                  # GXNtsc480IntDf (0x80720170)
        bne(A + 0x18, A + 0x24),
        li(4, 0x1AC),                  # GXNtsc480Prog  (0x807201AC)
        li(30, 1),                     # progressive flag (vfilter choice), as the original
        addis(4, 4, 0x8072),
        lis(3, 0x8097),
        stw(4, 0x1318, 3),             # current render mode pointer
        0x60000000, 0x60000000,        # nop up to 0x803F2488 (li r31,0)
    ]
    assert A + 4 * len(w) == 0x803F2488
    return w
PAL_TABLE = 0x80720224
def pal_bytes(orig):
    t = bytearray(orig)
    tv, fbw, efbh, xfbh, vix, viy, viw, vih = struct.unpack('>I7H', t[:0x12])
    assert (tv, fbw, efbh, xfbh, viy, vih) == (4, 640, 528, 528, 23, 528), (tv, fbw, efbh, xfbh, viy, vih)
    struct.pack_into('>HH', t, 6, 480, 480)      # efbHeight, xfbHeight
    struct.pack_into('>H', t, 0xC, 23 + 24)      # viYOrigin: centre 480 lines where 528 were
    struct.pack_into('>H', t, 0x10, 480)         # viHeight
    return bytes(t[:0x12])
if 'put' in globals():
    orig = struct.unpack('>14I', data[fo(0x803F2450):fo(0x803F2450) + 56])
    assert orig[0] == 0x480C9169 and orig[13] == 0x90831318, [hex(x) for x in orig[:2]]
    put(0x803F2450, video_words())
    p = fo(PAL_TABLE)
    data[p:p + 0x12] = pal_bytes(data[p:p + 0x12])
    print('video: NTSC 480p needs component cable; PAL50 = 480 lines')
elif __name__ == '__main__':
    print(''.join('%08x' % x for x in video_words()))
