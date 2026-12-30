import cv2,numpy as np,json
from PIL import Image
from pathlib import Path
p=Path('docs/diagram32/connector-dev/capture')
q=json.loads((p/'capture.json').read_text())
for k,row in zip(['first','cross'],q):
 a=np.array(Image.open(p/(k+'-selected.png')).convert('RGB'));b=np.array(Image.open(p/(k+'-after.png')).convert('RGB'));x,y,r,d=row['beforeScene']['pageBox']
 print(k, row['beforeScene']['pageBox'],[(n['label'],n['box']) for n in row['beforeScene']['visibleObjects']])
 s=a.astype(np.int16); blue=(s[:,:,2]>180)&(s[:,:,1]>95)&(s[:,:,2]-s[:,:,0]>100)&(s[:,:,1]-s[:,:,0]>60)
 green=(s[:,:,1]>140)&(s[:,:,1]-s[:,:,0]>100)&(s[:,:,1]-s[:,:,2]>65)
 for name,m in [('blue',blue),('green',green)]:
  m0=np.zeros_like(m);m0[y:d,x:r]=m[y:d,x:r]&np.any(a[y:d,x:r]!=b[y:d,x:r],axis=2)
  n,l,st,c=cv2.connectedComponentsWithStats(m0.astype('uint8'))
  print(name, [(list(bb),list(c[i])) for i,bb in enumerate(st[1:],1) if bb[4]>2])
  pix=a[m0];c,n=np.unique(pix,return_counts=True,axis=0);z=np.argsort(-n)[:15]; print(list(zip(c[z].tolist(),n[z].tolist())))
