from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'proof/anchor-lab/corpus01'
S=RAW/'sheets'; S.mkdir(exist_ok=True)
def grid(crop, box, step=50):
 x1,y1,x2,y2=box
 out=crop.copy(); d=ImageDraw.Draw(out)
 for x in range((x1+step-1)//step*step,x2+1,step):
  px=x-x1;d.line((px,0,px,min(7,y2-y1)),fill='white',width=1);d.text((px+2,0),str(x),fill='white',stroke_width=1,stroke_fill='black')
 for y in range((y1+step-1)//step*step,y2+1,step):
  py=y-y1;d.line((0,py,min(8,x2-x1),py),fill='white',width=1);d.text((0,py+2),str(y),fill='white',stroke_width=1,stroke_fill='black')
 return out
def sheet(n,box,cols=1,scale=1):
 raw=RAW/f'clip{n:02}'; files=sorted(raw.glob('*.png'))
 if len(files)!=7:return
 x1,y1,x2,y2=box;w=int((x2-x1)*scale);h=int((y2-y1)*scale)
 out=Image.new('RGB',(cols*(w+6),((len(files)+cols-1)//cols)*(h+26)),(30,30,30));d=ImageDraw.Draw(out)
 for i,f in enumerate(files):
  im=Image.open(f).crop(box);im=grid(im,box).resize((w,h),Image.Resampling.LANCZOS)
  x=i%cols*(w+6);y=i//cols*(h+26)
  d.text((x+4,y+3),f'clip{n:02} frame {i}',fill='white')
  out.paste(im,(x,y+22))
 out.save(S/f'clip{n:02}.jpg',quality=94)
for n in range(1,25):
 if n<=6:box=(340,159,940,842);cols=4;scale=.5
 elif n<=12:box=(0,220,1280,305);cols=1;scale=1
 elif n<=15:box=(590,160,700,842);cols=7;scale=.8
 elif n<=18:box=(0,448,1280,575);cols=1;scale=1
 elif n<=21:box=(0,185,1280,535);cols=2;scale=.5
 else:box=(0,620,1280,700);cols=1;scale=1
 sheet(n,box,cols,scale)
