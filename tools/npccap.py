# NPC cap: the conquest/hunt spawner 0x80307F0C spawns min(pending, 36 - players) NPCs at match start
# (pending = 0x80754BC4, i.e. 2 x aiPerTeam, 32 in Instant Action). On a retail Wii that many bots,
# plus their vehicles, keep the game around 13 fps. Rewrite the clamp in place to also cap at NPC_CAP.
# Executed from build_ui.py (data/fo/put in scope) or imported standalone (words()).
import struct
from ppcasm import *
NPC_CAP = globals().get('NPC_CAP', 24)
def npccap_words(cap):
    a=Asm(0x80307f30)
    a.e(0x7c000774)            # extsb r0,r0           (original)
    a.e(0x20800024)            # subfic r4,r0,0x24     (original: 36 - players)
    a.e(0x7c052000)            # cmpw r5,r4
    a.br(ble,'c1'); a.e(mr(5,4)); a.L('c1')
    a.e(cmpwi(5,cap)); a.br(ble,'c2'); a.e(li(5,cap)); a.L('c2')
    a.e(cmpwi(5,0)); a.br(bge,'c3'); a.e(li(5,0)); a.L('c3')
    while a.pc<0x80307f64: a.e(0x60000000)
    w=a.done(); assert len(w)==13
    return w
if 'put' in globals():
    orig=struct.unpack('>13I',data[fo(0x80307f30):fo(0x80307f30)+52])
    assert orig[0]==0x7c000774 and orig[1]==0x20800024, [hex(x) for x in orig[:2]]
    put(0x80307f30, npccap_words(NPC_CAP))
    print('npc cap',NPC_CAP)
elif __name__=='__main__':
    import sys; print(''.join('%08x'%w for w in npccap_words(int(sys.argv[1]))))
