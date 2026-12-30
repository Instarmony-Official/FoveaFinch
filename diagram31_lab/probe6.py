from diagram30_lab.host import BoardHost,ROOT
from diagram31_lab.vision import GraphObserver
from diagram30_lab.executor import safe_blank
from diagram30_lab.score import geom
import numpy as np
p=ROOT/'proof/diagram31-probe';h=BoardHost();v=GraphObserver()
try:
 h.launch(p/'edgeX.drawio');a=v.observe(h.frame());q=a['visibleEdges'][0];print(q,flush=True);h.click(*q['safeScreenHit']);h.wait(160);h.capture(p/'edge_selected.png');rgb=h.frame();x,y,r,b=q['box'];im=rgb[y-12:b+12,x-12:r+12].astype('int16');print('selected-blue',int(((im[:,:,2]>160)&(im[:,:,1]>100)&(im[:,:,2]-im[:,:,0]>75)).sum()),flush=True);h.key('Delete');h.wait(130);h.click(*safe_blank(a));h.wait(100);print(v.observe(h.frame())['visibleEdges'],flush=True);h.capture(p/'edge_deleted.png');h.save_native(p/'edgeDelete.drawio',v)
finally:h.close()
print('posthoc',geom(p/'edgeDelete.drawio')[1])
