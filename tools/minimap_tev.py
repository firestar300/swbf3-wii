# Minimap pictures: the map textures keep the map's shape in their red channel (the playable area is
# red, the rest fades out) and the drawing in green/blue; drawn as they are, the corner map is a red
# square. As the PC port ("the picture's red as its alpha"), give the TEV a swap table while the map
# layers are drawn: colour = (G, G, B), alpha = R, tinted dark teal with cyan lines by the vertex colour (below). Swap table 3 and stage 0's swap mode are restored to
# the GX defaults (B, B, B, A / 0, 0) after the layers (every other user of table 3 sets it first).
# Stubs in 0x80539D48..0x80539DF7 (an unreferenced Havok array copy function).
SWAPMODE=0x804a00f4; SWAPTABLE=0x804a0130; BIND=0x803c0120
TA=0x80539d48; TB_END=0x80539df8
assert struct.unpack('>I',data[fo(TA):fo(TA)+4])[0]==0x9421ffe0
def stwu_(rs,off,ra): return (37<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
def stub(t,body):
    t.e(stwu_(1,-0x10,1)); t.e(mflr(0)); t.e(stw(0,0x14,1))
    t.labels.update({'bind':BIND,'mode':SWAPMODE,'table':SWAPTABLE})
    for x in body:
        if isinstance(x,str): t.br(b,x,1)
        else: t.e(x)
    t.e(lwz(0,0x14,1)); t.e(mtlr(0)); t.e(addi(1,1,0x10)); t.e(blr())
ta=Asm(TA)
stub(ta,['bind',li(3,3),li(4,1),li(5,1),li(6,2),li(7,0),'table',li(3,0),li(4,0),li(5,3),'mode'])
put(TA,ta.done()); TB=ta.pc
tb=Asm(TB)
stub(tb,['bind',li(3,0),li(4,0),li(5,0),'mode',li(3,3),li(4,2),li(5,2),li(6,2),li(7,3),'table'])
put(TB,tb.done()); assert tb.pc<=TB_END, hex(tb.pc)
for site in (0x800ffe60,0x800fff44):
    w=struct.unpack('>I',data[fo(site):fo(site)+4])[0]; assert w==b(site,BIND,1), hex(w)
put(0x800ffe60,[b(0x800ffe60,TA,1)]); put(0x800fff44,[b(0x800fff44,TB,1)])
print('minimap tev swap',hex(TA),'..',hex(tb.pc))

# Blue tint (closer to the PC port / the game's HUD): the layers are drawn with vertex colour (1, 1, 1, alpha)
# set at 0x800FFDC8..0x800FFDD8 (0x803DC7D8); use (TINT_R, TINT_G, TINT_B) stored at 0x80539C90.
TINT=(0.10,0.80,0.90); TINTA=0x80539c90
assert struct.unpack('>I',data[fo(0x80539c8c):fo(0x80539c8c)+4])[0]>>16==0x9421   # unreferenced run 0x80539C8C..0x80539CAB
data[fo(TINTA):fo(TINTA)+12]=struct.pack('>fff',*TINT)
assert struct.unpack('>5I',data[fo(0x800ffdc8):fo(0x800ffdc8)+20])==(0x3c608062,0xc0990050,0xc023a4c4,0xfc400890,0xfc600890)
put(0x800ffdc8,[lis(3,0x8054),0xc0990050,lfs(1,TINTA-0x80540000,3),lfs(2,TINTA+4-0x80540000,3),lfs(3,TINTA+8-0x80540000,3)])
