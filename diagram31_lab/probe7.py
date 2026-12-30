from diagram30_lab.host import BoardHost,ROOT
from diagram31_lab.vision import GraphObserver
p=ROOT/'proof/diagram31-probe';h=BoardHost();v=GraphObserver()
try:
 h.launch(p/'dev.drawio');a=v.observe(h.frame());q=next(q for q in a['visibleObjects'] if q['label']=='River Input');h.click(*q['screenCenter']);h.wait(180);h.click(1495,120);h.wait(170);h.capture(p/'arrange.png')
finally:h.close()
