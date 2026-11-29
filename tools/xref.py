import sys,struct; sys.path.insert(0, r'C:/Users/milan/AppData/Local/Temp/bf3')
from dol import Dol
d=Dol(sys.argv[1]); tgts=[int(x,16) for x in sys.argv[2:]]
for va,fo,sz,t in d.secs:
    if not t: continue
    for i in range(0,sz,4):
        w=struct.unpack('>I',d.d[fo+i:fo+i+4])[0]
        if (w>>26)==18:
            off=w&0x3fffffc
            if off&0x2000000: off-=0x4000000
            dst=off if (w&2) else va+i+off
            if dst in tgts: print(hex(va+i),'->',hex(dst),'bl' if w&1 else 'b')
