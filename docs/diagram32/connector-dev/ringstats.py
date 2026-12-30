import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/"foveafinch_sdk"))
from connector_evidence import selected_connector_markers
from PIL import Image
import numpy as np,json
p=Path(__file__).parent
for base,n in [(p/'capture','cross'),(p/'capture','first'),(p/'negative','detached')]:
 s=np.array(Image.open(base/(n+'-selected.png')).convert('RGB'));d=np.array(Image.open(base/(n+'-after.png')).convert('RGB'))
 gs,cs=selected_connector_markers(s,d,[314,101,1215,653]);print(n,cs)
 for c in cs:
  x,y,r,b=c['box'];print('tile:')
  a=s[y:b,x:r].astype('int16');z=(a[:,:,2]>180)&(a[:,:,1]>95)&(a[:,:,2]-a[:,:,0]>100)&(a[:,:,1]-a[:,:,0]>60)
  for row in z:print(''.join('#' if v else '.' for v in row))
  print('colors row center',a[(b-y)//2].tolist())
