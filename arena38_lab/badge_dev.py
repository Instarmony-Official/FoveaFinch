import json,time
from pathlib import Path
from .badge import Badge,Events,load
from arena34_lab.host import ROOT
b=Badge()
for nm in ('arena38-dev-l1-play','arena38-dev-l5-play'):
    p=ROOT/'proof'/nm;m=json.loads((p/'source-manifest.json').read_bytes());e=Events();birth=[]
    for r in m['rows']:
        if not r.get('file'):continue
        a=load(p/r['file']);z=b.observe(a)
        for x in e.update(z,r['receiptNs']):birth.append({'file':r['file'],'elapsedMs':r['elapsedMs'],**x})
    print(nm,'births',len(birth),'Ready confirmed',sum(x['confirmedReady'] for x in birth));print([(round(x['elapsedMs']),x['file'],x['barWidth'],x['center']) for x in birth])
    (p/'badge-dev-births.json').write_text(json.dumps(birth,indent=2)+'\n',encoding='utf8')
