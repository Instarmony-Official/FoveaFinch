from diagram30_lab.host import BoardHost,ROOT
from diagram31_lab.vision import GraphObserver
from diagram30_lab.executor import safe_blank
from diagram30_lab.score import geom
p=ROOT/'proof/diagram31-probe';h=BoardHost();v=GraphObserver()
try:
 h.launch(p/'dev.drawio');a=v.observe(h.frame());q=next(q for q in a['visibleObjects'] if q['label']=='Forest Branch');h.click(*q['screenCenter']);h.wait(200);h.click(1490,298);h.wait(180);im=h.frame();print('dialog',v.label(im,[1330,100,1430,132]),flush=True);h.key('Control+a');h.page.keyboard.type('F8CECC');h.key('Enter');h.wait(150);h.capture(p/'fill_enter.png');h.click(*safe_blank(a));h.wait(130);h.capture(p/'fill_done.png');print([(n['label'],n['visibleFillMedian']) for n in v.observe(h.frame())['visibleObjects']],flush=True);h.save_native(p/'fill.drawio',v)
finally:h.close()
print('posthoc fill',geom(p/'fill.drawio')[0]['Forest Branch']['style'],flush=True)
