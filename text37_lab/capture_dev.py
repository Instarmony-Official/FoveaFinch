"""Frozen native development capture schedule; no detector/scorer read."""
import json,time,hashlib
from pathlib import Path
from PIL import Image
from editor_lab.host import Editor,ROOT
P=ROOT/'proof/text37-admission-native';FIX=ROOT/'proof/editor-calibration/text37-dev-large.png'
refs=[]
for label,x,y in [('VENT INTAKE',96,80),('PRESSURE',351,80),('RETURN',596,80),('CHECKPOINT',96,310),('FLOW RATE',351,310),('EXHAUST',596,310)]:
    refs.append({'label':label,'box':[x,y,x+166,y+176],'statusBox':[x+70,y+83,x+142,y+142]})
rows=[]
def capture(e,name,event,positive,hold):
    t=time.perf_counter_ns();a=e.frame();z=time.perf_counter_ns();p=P/(name+'.png');Image.fromarray(a).save(p)
    rows.append({'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'nativeCaptureMs':(z-t)/1e6,'actualReceiptNs':z,'externalVisibleEvent':event,'requestedVisibleTargets':positive,'requestedHoldTargets':hold})
def zoom(e,n):
    e.click(40,83);e.click(25,{1:232,2:248}[n]);e.page.wait_for_timeout(130)
def scroll(e,x,y):
    e.allow();e.page.mouse.move(750,370);e.page.mouse.wheel(x,y);e.page.wait_for_timeout(170)
with Editor(FIX,P) as e:
    capture(e,'00-initial','actual initial explicit visible seed',[],[])
    zoom(e,2);capture(e,'01-zoom','native ordinary zoom 2x',['VENT INTAKE'],['RETURN','CHECKPOINT'])
    scroll(e,500,0);capture(e,'02-right','native horizontal wheel right',['PRESSURE'],['VENT INTAKE'])
    scroll(e,0,460);capture(e,'03-down','native vertical wheel down',['FLOW RATE'],['VENT INTAKE'])
    scroll(e,-500,0);capture(e,'04-left','native horizontal wheel left',['CHECKPOINT'],['EXHAUST'])
    scroll(e,0,-460);capture(e,'05-up','native vertical wheel up',['PRESSURE'],['EXHAUST'])
    scroll(e,520,0);capture(e,'06-right','native horizontal wheel right',['RETURN'],['CHECKPOINT'])
    scroll(e,0,460);capture(e,'07-down','native vertical wheel down',['EXHAUST'],['VENT INTAKE'])
    zoom(e,1);capture(e,'08-base','native return 1x',['RETURN'],[])
    zoom(e,2);capture(e,'09-zoom','native another 2x zoom',['VENT INTAKE'],['EXHAUST'])
    zoom(e,1);capture(e,'10-base','native return 1x',['CHECKPOINT'],[])
    e.click(40,32);e.drag(94,308,264,488);e.drag(178,390,868,580);e.click(820,100);capture(e,'11-moved','ordinary rectangle selection native card move, no new user confirmation',['FLOW RATE'],['CHECKPOINT'])
    zoom(e,2);capture(e,'12-zoom','zoom 2x after moved target still retired',['PRESSURE'],['CHECKPOINT'])
    scroll(e,500,0);capture(e,'13-right','horizontal wheel after move',['RETURN'],['CHECKPOINT'])
    zoom(e,1);capture(e,'14-base','return 1x after move',['EXHAUST'],['CHECKPOINT'])
    # The operator copies an existing exact card, creating visually ambiguous
    # identity; actual UI only. Paste then move selected copy to the blank
    # vacated rectangle if it appears at the origin (document user action).
    e.click(40,32);e.drag(94,78,264,258);e.key('Control+c');e.key('Control+v')
    capture(e,'15-paste','ordinary copy/paste producing another selected card instance',['FLOW RATE'],['VENT INTAKE','CHECKPOINT'])
    # Exact position can differ between native implementations, so only
    # freeze the actual screenshot. No model or target policy acts at this point.
    stats={'actualInputs':len(e.trace),'outsideBlocked':e.blocked,'actualSharedDesktopInput':0}
(P/'capture-manifest.json').write_text(json.dumps({'schema':'text37-dev-native-captures-v1','initialAnchorConfirmations':refs,'frames':rows,'operatorStats':stats},indent=2)+'\n',encoding='utf8')
print('Frozen actual native windows',len(rows),'manifest sha',hashlib.sha256((P/'capture-manifest.json').read_bytes()).hexdigest(),flush=True)
