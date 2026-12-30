from freeze_event_vision01_secondary import *
from PIL import ImageDraw
def band(name,ctx,a,b,box):
    x1,y1,x2,y2=box
    w,h=x2-x1,y2-y1; n=8
    out=Image.new("RGB",(w*n,(h+20)*((b-a+1+n-1)//n)),"black");d=ImageDraw.Draw(out)
    for k,i in enumerate(range(a,b+1)):
        frames=C[ctx]["frames"]
        if i>=len(frames):break
        f=frames[i];im=Image.open(ROOT/f["path"]).crop(box);x=k%n*w;y=k//n*(h+20);out.paste(im,(x,y));d.text((x,y+h),str(i),fill="white")
    out.save(QC/(name+".jpg"),quality=93)
band("fruit1-on","fruit-slicer-formal01",40,60,(275,550,410,633))
band("fruit2-orange-out","fruit-slicer-formal02",29,50,(460,550,590,633))
band("fruit2-w-on","fruit-slicer-formal02",54,76,(390,540,475,633))
band("fruit2-overlap","fruit-slicer-formal02",94,116,(380,290,540,445))
band("fruit2-last","fruit-slicer-formal02",140,160,(440,520,880,633))
band("fruit3-w-on","fruit-slicer-formal03",50,70,(400,530,490,633))
band("fruit3-overlap","fruit-slicer-formal03",95,120,(400,240,540,450))
band("fruit3-last","fruit-slicer-formal03",137,164,(420,525,700,633))
band("fruit4-oranges","fruit-slicer-formal04",0,42,(580,360,740,633))
band("fruit4-orange-out","fruit-slicer-formal04",52,78,(580,560,700,633))
band("fruit4-lemon","fruit-slicer-formal04",95,125,(570,510,700,633))
band("tennis1-end","table-tennis-formal01",90,109,(900,440,960,500))
band("tennis2-end","table-tennis-formal02",130,150,(900,520,960,590))
band("tennis3-end","table-tennis-formal03",118,143,(900,190,960,275))
band("mole1-end","mole-patrol-formal01",80,105,(530,360,620,453))
band("mole2-end","mole-patrol-formal02",96,120,(715,360,820,453))
band("mole4-end-a","mole-patrol-formal04",13,33,(340,360,430,453))
band("mole4-end-b","mole-patrol-formal04",89,110,(145,510,240,606))
band("mole4-end-c","mole-patrol-formal04",148,165,(720,205,820,300))
