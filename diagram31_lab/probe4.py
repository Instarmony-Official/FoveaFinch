from diagram30_lab.host import BoardHost,ROOT
from diagram30_lab.vision import Observer
from PIL import Image
p=ROOT/'proof/diagram31-probe'
h=BoardHost();v=Observer()
try:
 h.launch(p/'dev.drawio');a=v.observe(h.frame());q=next(q for q in a['visibleObjects'] if q['label']=='Forest Branch');h.click(*q['screenCenter']);h.wait(250);h.click(1490,298);h.wait(220);h.capture(p/'fill_dialog.png')
finally:h.close()
