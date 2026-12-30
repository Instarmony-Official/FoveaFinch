"""Independent connector developer probe, not a holdout or controller oracle."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
import json
import numpy as np
from PIL import Image
from diagram30_lab.host import BoardHost
from diagram30_lab.build_fixtures import emit
from diagram30_lab.executor import safe_blank
from diagram31_lab.vision import GraphObserver,green_anchor,outline_blue

ROOT=Path(__file__).resolve().parent
P=ROOT/'capture'
def write(name,rgb):Image.fromarray(rgb).save(P/(name+'.png'))
def node_set():
    colors=['#DBEAFE','#FEF3C7','#DCFCE7','#F8CECC']
    return [dict(label=l,x=x,y=y,w=130,h=60,kind='card',fill=c) for (l,x,y),c in zip([('Aster',80,240),('Cedar',690,240),('Birch',385,60),('Dahlia',385,430)],colors)]
def connect(h,v,a,b,name):
    brgb=h.frame();scene=v.observe(brgb);d={q['label']:q for q in scene['visibleObjects']};q,r=d[a],d[b]
    write(name+'-before',brgb)
    c=q['screenCenter'];s=q['box'];dx,dy=np.asarray(r['screenCenter'])-c
    if abs(dx)/(s[2]-s[0])>=abs(dy)/(s[3]-s[1]):
        direction=(1 if dx>0 else -1,0);base=[s[2]+1 if dx>0 else s[0]-1,c[1]]
    else:
        direction=(0,1 if dy>0 else -1);base=[c[0],s[3]+1 if dy>0 else s[1]-1]
    h.page.mouse.move(*c);h.wait(210)
    for j in (0,-1,1,-2,2):
        p=[base[0]+direction[0]*j,base[1]+direction[1]*j];h.page.mouse.move(*p);h.wait(90);im=h.frame();g=green_anchor(im,p)
        if g>=24:break
    else:raise RuntimeError('no anchor')
    write(name+'-anchor',im)
    h.page.mouse.down();h.page.mouse.move(*r['screenCenter'],steps=16);h.wait(150);im=h.frame();bl=outline_blue(im,r['box']);write(name+'-attach',im);h.page.mouse.up()
    h.wait(180);write(name+'-selected-hover',h.frame())
    h.page.mouse.move(*safe_blank(scene));h.wait(180);s_rgb=h.frame();write(name+'-selected',s_rgb)
    h.click(*safe_blank(scene));h.wait(130);rgb=h.frame();write(name+'-after',rgb);aft=v.observe(rgb)
    row={'source':a,'target':b,'sourceGreen':g,'targetBlue':bl,'beforeScene':scene,'afterScene':aft}
    print(name,g,bl,[(x['sourceLabel'],x['targetLabel']) for x in aft['visibleEdges']],aft['ambiguousVisibleInk'],flush=True)
    return row
def main():
    P.mkdir(exist_ok=True)
    f=P/'fixture.drawio';emit({'id':'connector-dev-crossing','nodes':node_set()},f);h=BoardHost();v=GraphObserver()
    try:
        h.launch(f)
        rows=[connect(h,v,'Birch','Dahlia','first'),connect(h,v,'Aster','Cedar','cross')]
        (P/'capture.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
        out=P/'posthoc.drawio'
        if not out.exists():h.save_native(out,v)
    finally:h.close()
    from diagram30_lab.score import geom
    print('Independent posthoc native score:',geom(P/'posthoc.drawio')[1],flush=True)
if __name__=='__main__':main()
