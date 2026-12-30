from diagram30_lab.host import BoardHost,ROOT
from diagram30_lab.vision import Observer
from diagram30_lab.executor import safe_blank
from diagram30_lab.score import geom
from pathlib import Path
import numpy as np
p=ROOT/'proof/diagram31-probe';h=BoardHost();v=Observer()
try:
 h.launch(p/'dev.drawio');a=v.observe(h.frame());d={q['label']:q for q in a['visibleObjects']};q=d['River Input'];r=d['Ocean Output'];h.page.mouse.move(*q['screenCenter']);h.wait(300);h.capture(p/'X_hover1.png')
 pt=[q['box'][2]+1,q['screenCenter'][1]]
 h.page.mouse.move(*pt);h.wait(200);h.capture(p/'X_hover2.png')
 h.page.mouse.down();h.page.mouse.move(*r['screenCenter'],steps=14);h.wait(220);h.capture(p/'X_drag.png');h.page.mouse.up();h.wait(120);h.click(*safe_blank(a));h.wait(160);h.capture(p/'X_done.png');h.save_native(p/'edgeX.drawio',v)
finally:h.close()
print('posthoc edges',geom(p/'edgeX.drawio')[1])
