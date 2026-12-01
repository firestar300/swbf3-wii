# Minimap icons: the prototype never binds the minimap icon atlas before drawing the icons
# (0x800FFF40 unbinds the texture, 0x800FFFAC..0x8010051C draws the icon quads from atlas r20=[r15+0xA54]),
# so every icon is an untextured square. As the PC port does, bind the atlas texture handle [r20+0x10]
# with 0x803C0120(handle, 0, 0, 0, 0) right after the GX setup call at 0x800FFFA8.
def stwu_(rs,off,ra): return (37<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
MM=0x800052c0
assert all(x==0 for x in data[fo(MM):fo(MM)+0x40])
mm=Asm(MM)
mm.e(mflr(0)); mm.e(stwu_(1,-0x10,1)); mm.e(stw(0,0x14,1))
mm.labels['setup']=0x803bf98c; mm.br(b,'setup',1)        # original call
mm.e(lwz(3,0x10,20)); mm.e(cmplwi(3,0x600)); mm.br(bge,'out')  # valid texture handle?
mm.e(li(4,0)); mm.e(li(5,0)); mm.e(li(6,0)); mm.e(li(7,0))
mm.labels['bind']=0x803c0120; mm.br(b,'bind',1)
mm.L('out'); mm.e(lwz(0,0x14,1)); mm.e(mtlr(0)); mm.e(addi(1,1,0x10)); mm.e(blr())
put(MM,mm.done()); assert mm.pc<=MM+0x40, hex(mm.pc)
assert struct.unpack('>I',data[fo(0x800fffa8):fo(0x800fffa8)+4])[0]==0x482bf9e5
put(0x800fffa8,[b(0x800fffa8,MM,1)])
print('minimap atlas bind',hex(mm.pc))
exec(open(r'D:/Dolphin-x64/debug_tools/minimap_sets.py').read())
exec(open(r'D:/Dolphin-x64/debug_tools/minimap_tev.py').read())
exec(open(r'D:/Dolphin-x64/debug_tools/minimap_disc.py').read())
