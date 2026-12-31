"""Disclosed old RGB development profile, no new corpus labels."""
import argparse,json,time,pathlib,hashlib,psutil
from PIL import Image
import numpy as np
from .runtime import NativeMirage
ROOT=pathlib.Path(__file__).resolve().parents[1]
SRC=['docs/diagram30/results/30-group-profile/layered_contract/initial.png','docs/anchor/event-vision01/fruit-slicer-ref01/025.jpg']
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--threads',type=int,required=True);p.add_argument('--output',required=True);a=p.parse_args()
 v=NativeMirage(a.threads);rows=[]
 for i in range(3):
  for path in SRC:
   rgb=np.asarray(Image.open(ROOT/path).convert('RGB'));r,t=v.infer(rgb)
   rows.append({'source':path,'repeat':i,'coldFirst':len(rows)==0,'shape':list(rgb.shape),'actual':t,'objects':len(r.get('objects',[])),'texts':len(r.get('text',[])),'rawNativeOutput':r})
   print('old disclosed',a.threads,path.split('/')[-1],i,round(t['actualNativeInferenceMs'],2),flush=True)
 out=pathlib.Path(a.output);out.parent.mkdir(exist_ok=True,parents=True);out.write_text(json.dumps({'metadata':v.meta,'rows':rows},indent=2,ensure_ascii=False)+'\n','utf8')
