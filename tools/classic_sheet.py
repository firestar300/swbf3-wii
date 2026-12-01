# Build the Classic Controller version of misctex/buttons/padbuttons (384x240, 6x4 cells of 64x60)
from PIL import Image
SRC=r'C:/Users/milan/AppData/Local/Temp/ssbicons'
wii=Image.open(r'D:/Dolphin-x64/bf3-wii-port/docs/ref/padbuttons_wii.png').convert('RGBA')
alpha=Image.open(r'D:/Dolphin-x64/bf3-wii-port/docs/ref/padbuttons_wii_alpha.png').convert('L')
CELLS={(0,2):'WCC-A',(1,2):'WCC-B',(2,2):'WCC-X',(3,2):'WCC-Y',(4,1):'WCC-L',(5,1):'WCC-R',(4,2):'WCC-ZL',(5,2):'WCC-ZR'}
col=wii.copy(); al=alpha.copy()
for (cx,cy),n in CELLS.items():
    x0,y0=cx*64,cy*60
    col.paste((0,0,0,255),(x0,y0,x0+64,y0+60)); al.paste(0,(x0,y0,x0+64,y0+60))
    ic=Image.open(f'{SRC}/ButtonIcon-{n}.png').convert('RGBA')
    bb=ic.getbbox(); ic=ic.crop(bb)
    s=min(50/ic.width,44/ic.height); ic=ic.resize((max(1,round(ic.width*s)),max(1,round(ic.height*s))),Image.LANCZOS)
    ox=x0+(64-ic.width)//2; oy=y0+(60-ic.height)//2
    rgb=Image.new('RGBA',ic.size,(0,0,0,255)); rgb.alpha_composite(ic)
    col.paste(rgb.convert('RGBA'),(ox,oy),ic.split()[3])
    al.paste(ic.split()[3],(ox,oy))
col.save(r'D:/Dolphin-x64/bf3-wii-port/docs/ref/padbuttons_classic.png'); al.save(r'D:/Dolphin-x64/bf3-wii-port/docs/ref/padbuttons_classic_alpha.png')
view=Image.new('RGBA',col.size,(40,40,60,255)); c2=col.copy(); c2.putalpha(al); view.alpha_composite(c2)
view.resize((768,480),Image.NEAREST).save(r'D:/Dolphin-x64/bf3-wii-port/docs/ref/padbuttons_classic_view.png')
