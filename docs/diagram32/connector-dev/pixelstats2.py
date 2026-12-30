import numpy as np,json
from PIL import Image
from pathlib import Path
p=Path('docs/diagram32/connector-dev/capture')
for k in ('cross','first'):
 a=np.array(Image.open(p/(k+'-selected.png')).convert('RGB'));b=np.array(Image.open(p/(k+'-after.png')).convert('RGB'));c=np.array(Image.open(p/(k+'-before.png')).convert('RGB'))
 if k=='cross':u=(a[372,540:630],b[372,540:630],c[372,540:630]); vv=(a[370:375,540:630],b[370:375,540:630],c[370:375,540:630])
 else:u=(a[265:355,764],b[265:355,764],c[265:355,764]);vv=(a[265:355,762:767],b[265:355,762:767],c[265:355,762:767])
 for f in vv:
  cc,nn=np.unique(f.reshape(-1,3),return_counts=True,axis=0);z=np.argsort(-nn)[:10]; print(k,list(zip(cc[z].tolist(),nn[z].tolist())))
 print('line pattern',u[0][:30].tolist())
