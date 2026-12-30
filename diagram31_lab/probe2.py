from diagram30_lab.host import BoardHost,ROOT
from diagram30_lab.vision import Observer
from diagram30_lab.executor import safe_blank
from diagram30_lab.score import geom
from pathlib import Path
from PIL import Image
import numpy as np,cv2,json
p=ROOT/'proof/diagram31-probe';f=p/'dev.drawio';h=BoardHost();v=Observer()
try:
 h.launch(f);a=v.observe(h.frame());d={q['label']:q for q in a['visibleObjects']};q=d['River Input'];target=d['Ocean Output']['screenCenter']
 h.click(*q['screenCenter']);h.wait(230);im=h.frame();h.capture(p/'selection2.png')
 # inspect right arrow pixels: selected pale-blue arrow near right edge.
 box=q['box'];x,y=box[2],int(q['screenCenter'][1]);rgb=im[y-18:y+18,x+4:x+45];print('selected arrow cropped colors',cv2.connectedComponentsWithStats(((rgb[:,:,2].astype(int)-rgb[:,:,0]>8)&(rgb[:,:,2]>230)&(rgb[:,:,1]>210)).astype('uint8'))[2].tolist())
 h.page.mouse.move(x+29,y);h.wait(250);h.capture(p/'arrow_hover.png')
 h.page.mouse.down();h.page.mouse.move(*target,steps=16);h.wait(270);h.capture(p/'drag_target.png');h.page.mouse.up();h.wait(160);h.click(*safe_blank(a));h.wait(150);h.capture(p/'edge_done.png')
 a=v.observe(h.frame());q=next(q for q in a['visibleObjects'] if q['label']=='Forest Branch');h.click(*q['screenCenter']);h.wait(180);h.capture(p/'bold_before.png');h.key('Control+b');h.wait(180);h.click(*safe_blank(a));h.wait(100);h.capture(p/'bold_after.png');h.save_native(p/'edge-bold.drawio',v)
finally:h.close()
n,e=geom(p/'edge-bold.drawio');print('posthoc edges',e,'forest fontStyle',n['Forest Branch']['style'].get('fontStyle'),flush=True)
