"""Exact independent native raster score; run only after artifact/run lock."""
from pathlib import Path
import argparse,json
import numpy as np
from PIL import Image
from score_common import *
def rgb(p):
 with Image.open(p) as i:
  if i.format!="PNG":raise ValueError("native PNG required")
  a=np.array(i.convert("RGBA"))
  if not (a[:,:,3]==255).all():raise ValueError("nonopaque native pixels")
  return a[:,:,:3].copy()
def native(starter,final,r):
 try:
  want=rgb(starter);got=rgb(final)
 except Exception as e:return {"pass":False,"failureReasons":["Invalid native PNG: "+str(e)]}
 if got.shape!=want.shape or list(want.shape[:2][::-1])!=r["imageSize"]:
  return {"pass":False,"failureReasons":["Original image dimensions changed."]}
 status=np.zeros(want.shape[:2],bool);rows=[]
 for q in r["records"]:
  x,y,e,b=q["statusInteriorBox"]
  assert (want[y:b,x:e]==255).all()
  col=r["finalStatusRgbByTitle"].get(q["title"],[255,255,255])
  status[y:b,x:e]=True;want[y:b,x:e]=col
  rows.append({"title":q["title"],"exactExpectedInterior":bool((got[y:b,x:e]==col).all())})
 bad=np.any(want!=got,axis=2)
 return {"pass":not bad.any(),"differentPixels":int(bad.sum()),"differentNonStatusPixels":int((bad&~status).sum()),"exactImageSize":list(got.shape[:2][::-1]),"regions":rows}
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--lock",type=Path,required=True);a=ap.parse_args()
 final,tr,starter,r=lock_inputs(a.lock,"donation-intake")
 n=native(starter,final,r);c=chronological(tr,r)
 print(json.dumps({"pass":n["pass"] and c["pass"],"native":n,"chronology":c,"artifactSha256":sha(final),"runLockSha256":sha(a.lock)},indent=2))
if __name__=="__main__":main()
