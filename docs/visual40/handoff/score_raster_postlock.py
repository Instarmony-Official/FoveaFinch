"""Independent exact PNG and visible handoff receipt evaluator; post-lock only."""
import argparse,json
from pathlib import Path
from PIL import Image
import numpy as np
from score_common import *
def rgb(p):
 with Image.open(p) as im:
  if im.format!="PNG":raise ValueError("actual native PNG required")
  a=np.array(im.convert("RGBA"))
  if not (a[:,:,3]==255).all():raise ValueError("nonopaque PNG")
  return a[:,:,:3].copy()
def native(starter,final,r):
 try:want=rgb(starter);got=rgb(final)
 except Exception as e:return {"pass":False,"failureReasons":[str(e)]}
 if want.shape!=got.shape or list(want.shape[:2][::-1])!=r["imageSize"]:return {"pass":False,"failureReasons":["Native PNG dimensions differ."]}
 m=np.zeros(want.shape[:2],bool);rows=[]
 for q in r["records"]:
  x,y,e,b=q["statusInteriorBox"];assert (want[y:b,x:e]==255).all()
  col=r["finalStatusRgbByTitle"].get(q["title"],[255,255,255])
  m[y:b,x:e]=True;want[y:b,x:e]=col
  rows.append({"title":q["title"],"exactExpectedInterior":bool((got[y:b,x:e]==col).all())})
 bad=np.any(want!=got,axis=2)
 return {"pass":not bad.any(),"differentPixels":int(bad.sum()),"differentNonStatusPixels":int((bad&~m).sum()),"regions":rows}
def main():
 p=argparse.ArgumentParser();p.add_argument("--lock",type=Path,required=True);a=p.parse_args()
 n,tr,starter,r,screen=lock_inputs(a.lock,"raster");x=native(starter,n,r);c=raster_chronology(tr,r,screen)
 print(json.dumps({"pass":x["pass"] and c["pass"],"native":x,"chronology":c,"artifactSha256":sha(n),"handoffScreenshotSha256":sha(screen),"runLockSha256":sha(a.lock)},indent=2))
if __name__=="__main__":main()
