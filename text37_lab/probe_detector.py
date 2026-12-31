import json
from pathlib import Path
from PIL import Image
import numpy as np
from .observer import Observer
P=Path('proof/text37-ui-probe3')
def rgb(p):return np.asarray(Image.open(p).convert('RGB'))
rows=[]
for name,x,y in [('VENT INTAKE',96,80),('PRESSURE',351,80),('RETURN',596,80),('CHECKPOINT',96,310),('FLOW RATE',351,310),('EXHAUST',596,310)]:
    rows.append({'label':name,'box':[x,y,x+166,y+176],'statusBox':[x+70,y+83,x+142,y+142]})
# Status interior actual outer at x+67..144 inclusive, border3:
for a in rows:a['statusBox']=[a['box'][0]+70,a['box'][1]+83,a['box'][0]+142,a['box'][1]+142]
o=Observer(rgb(P/'base.png'),rows)
for f in P.glob('*.png'):
    s=o.observe(rgb(f));print(f.name,'ms',s['observationMs'],'eligible',list(s['eligible']),'candidates',[(k,[(x['scale'],x['viewportTranslation']) for x in v]) for k,v in s['candidates'].items()],'hold',s['holds'])
