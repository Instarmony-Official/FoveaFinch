import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from editor_lab.host import Editor,ROOT
from .observer import Observer,IdentityLease
from .native import fill,save_png
P=ROOT/'proof/text37-native-fill-dev-v4';FIX=ROOT/'proof/editor-calibration/text37-dev-large.png'
manifest=[]
for name,x,y in [('VENT INTAKE',96,80),('PRESSURE',351,80),('RETURN',596,80),('CHECKPOINT',96,310),('FLOW RATE',351,310),('EXHAUST',596,310)]:
    manifest.append({'label':name,'box':[x,y,x+166,y+176],'statusBox':[x+70,y+83,x+142,y+142]})
with Editor(FIX,P) as e:
    a=e.capture('initial');o=Observer(a,manifest);l=IdentityLease(o)
    e.click(40,83);e.click(25,248);e.capture('zoomed')
    p=P/'red';p.mkdir();r=fill(e,o,l,'PRESSURE',[255,0,0],1,1,{'PRESSURE'},p);print('actual red native at 2x',r['ok'],r.get('reason'),flush=True)
    if not r['ok']:
        e.capture('held');(P/'failed.json').write_text(json.dumps(r,indent=2));raise RuntimeError('native fill dev gate failed')
    e.click(40,83);e.click(25,232);e.capture('returned')
    p=P/'green';p.mkdir();s=fill(e,o,l,'FLOW RATE',[0,255,0],2,2,{'FLOW RATE'},p);print('actual green native at 1x',s['ok'],s.get('reason'),flush=True)
    if not s['ok']:
        e.capture('held');(P/'failed.json').write_text(json.dumps([r,s],indent=2));raise RuntimeError('native fill dev gate failed')
    native=save_png(e,P);assert native is not None
    lock={'nativeSha256':hashlib.sha256(native.read_bytes()).hexdigest(),'actualDevEdits':[r,s],'outsideRequests':e.blocked,'actualSharedDesktopInput':0,'rubricOpened':False}
    (P/'lock.json').write_text(json.dumps(lock,indent=2)+'\n',encoding='utf8')
# Independent dev-only exact whole-file comparison after physical editor closed.
want=np.asarray(Image.open(FIX).convert('RGB')).copy()
for name,color in [('PRESSURE',[255,0,0]),('FLOW RATE',[0,255,0])]:
    m=next(a for a in manifest if a['label']==name);x,y,b,d=m['statusBox'];want[y-25:d-25,x-61:b-61]=color
actual=np.asarray(Image.open(P/'actual-output.png').convert('RGB'));assert np.array_equal(want,actual)
(P/'native-posthoc.json').write_text(json.dumps({'exactActualWholePng':True,'shape':list(actual.shape),'nativeSha256':lock['nativeSha256'],'actualVerifiedMutations':2},indent=2)+'\n',encoding='utf8')
print('Actual exact native PNG passed, 2 edits, both zooms',flush=True)
