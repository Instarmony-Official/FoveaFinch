"""Actual isolated negative interactions, never with an existing user app."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from diagram30_lab.host import BoardHost
from diagram30_lab.executor import safe_blank
from diagram31_lab.vision import GraphObserver,green_anchor,outline_blue
from PIL import Image
import json
import probe

P=Path(__file__).parent/'negative'
def write(name,rgb):Image.fromarray(rgb).save(P/(name+'.png'))
def main():
    P.mkdir(exist_ok=True)
    h=BoardHost();v=GraphObserver()
    rows=[]
    try:
        h.launch(probe.P/'fixture.drawio')
        brgb=h.frame();s=v.observe(brgb);d={q['label']:q for q in s['visibleObjects']};q,r=d['Aster'],d['Cedar']
        write('detached-before',brgb)
        p=[q['box'][2]+1,q['screenCenter'][1]]
        h.page.mouse.move(*q['screenCenter']);h.wait(200);h.page.mouse.move(*p);h.wait(130)
        a=h.frame();g=green_anchor(a,p);write('detached-anchor',a)
        point=[920,470] # intentionally blank, solely a negative dev fixture
        h.page.mouse.down();h.page.mouse.move(*point,steps=16);h.wait(150);a=h.frame();blue=outline_blue(a,r['box']);write('detached-attach',a)
        h.page.mouse.up();h.wait(140);h.page.mouse.move(*safe_blank(s));h.wait(140);write('detached-selected',h.frame())
        h.click(*safe_blank(s));h.wait(130);a=h.frame();write('detached-after',a);aft=v.observe(a)
        rows.append(dict(beforeScene=s,afterScene=aft,sourceGreen=g,targetBlue=blue,source='Aster',target='Cedar'))
        out=P/'detached-posthoc.drawio'
        if not out.exists():h.save_native(out,v)
        # Real selection of existing wrong connector, no spoofed pixels.
        h.launch(probe.P/'posthoc.drawio');a=h.frame();s=v.observe(a);write('wrong-selected-base',a)
        d={q['label']:q for q in s['visibleObjects']};x=round(d['Birch']['screenCenter'][0]);y=d['Birch']['box'][3]+35
        h.click(x,y);h.wait(170);h.page.mouse.move(*safe_blank(s));h.wait(140);write('wrong-selected',h.frame())
        # Two actual selected connectors: Shift+click the horizontal route too.
        xx=d['Aster']['box'][2]+60;yy=round(d['Aster']['screenCenter'][1])
        h.page.keyboard.down('Shift');h.click(xx,yy);h.page.keyboard.up('Shift');h.wait(140);h.page.mouse.move(*safe_blank(s));h.wait(140);write('ambiguous-selected',h.frame())
        h.click(*safe_blank(s));h.wait(130)
        h.click(x,y);h.wait(130);h.key('Delete');h.wait(160)
        h.click(xx,yy);h.wait(130);h.page.mouse.move(*safe_blank(s));h.wait(140);write('prior-removed-selected',h.frame())
        h.click(*safe_blank(s));h.wait(130);after=h.frame();write('prior-removed-after',after)
        (P/'prior-removed-scene.json').write_text(json.dumps(v.observe(after),indent=2),encoding='utf8')
        (P/'cases.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
    finally:h.close()
    from diagram30_lab.score import geom
    print('posthoc detached edges',geom(P/'detached-posthoc.drawio')[1],flush=True)
    print('real detached live source green, intended card blue:',g,blue,flush=True)
if __name__=='__main__':main()

