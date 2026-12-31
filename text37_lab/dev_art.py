"""Publicly disclosed synthetic development art, not author formal task."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
P=Path('proof/editor-calibration/text37-dev.png');assert not P.exists()
im=Image.new('RGB',(720,520),'#FAF8F0');d=ImageDraw.Draw(im)
font=ImageFont.load_default(size=19);sm=ImageFont.load_default(size=14)
d.text((20,12),'FIELD INSPECTION — DEVELOPMENT ONLY',font=font,fill='#152940')
cards=[((35,55),'VENT INTAKE','#DCEEFF','circle'),((290,55),'PRESSURE','#FFEACC','triangle'),((535,55),'RETURN','#E0F4D8','square'),((35,285),'CHECKPOINT','#F1DEF8','cross'),((290,285),'FLOW RATE','#FFDCE4','diamond'),((535,285),'EXHAUST','#FCEBC8','star')]
for (x,y),name,color,symbol in cards:
    w=165;h=175;d.rectangle((x,y,x+w,y+h),fill=color,outline='#172B3E',width=3)
    d.text((x+8,y+9),name,font=sm,fill='#172B3E')
    cx,cy=x+32,y+63
    if symbol=='circle':d.ellipse((cx-14,cy-14,cx+14,cy+14),fill='#172B3E')
    elif symbol=='triangle':d.polygon([(cx,cy-15),(cx-15,cy+14),(cx+15,cy+14)],fill='#172B3E')
    elif symbol=='square':d.rectangle((cx-12,cy-12,cx+12,cy+12),fill='#172B3E')
    elif symbol=='cross':d.rectangle((cx-5,cy-15,cx+5,cy+15),fill='#172B3E');d.rectangle((cx-15,cy-5,cx+15,cy+5),fill='#172B3E')
    elif symbol=='diamond':d.polygon([(cx,cy-15),(cx-15,cy),(cx,cy+15),(cx+15,cy)],fill='#172B3E')
    elif symbol=='star':d.line((cx-14,cy-14,cx+14,cy+14),fill='#172B3E',width=5);d.line((cx+14,cy-14,cx-14,cy+14),fill='#172B3E',width=5);d.line((cx-16,cy,cx+16,cy),fill='#172B3E',width=4)
    d.text((x+61,y+50),'STATUS',font=sm,fill='#172B3E')
    d.rectangle((x+67,y+80,x+144,y+144),fill='#FFFFFF',outline='#172B3E',width=3)
    d.text((x+8,y+151),'INSPECT',font=sm,fill='#172B3E')
im.save(P)
print('Generated disclosed dev art',P)
