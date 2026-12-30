"""Post-lock selected edge-retirement error montage from exact archived RGB."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageDraw
from .data import ROOT,digest

def main(pred_path,diag_path,out_path):
 pred=json.loads(Path(pred_path).read_text('utf8'));diag=json.loads(Path(diag_path).read_text('utf8'));assert diag['predictionsSha256']==digest(Path(pred_path))
 cl=diag['methods']['roi_incremental']['retirementWrongClusters'][0];id=cl['id']
 # Post-lock didactic sample: earliest retirement cluster and representative
 # raw frames along its actual observed exit, not another evaluation.
 assert id=='clip10' and cl['first']['index']==57
 manifest=json.loads((ROOT/'docs/anchor/corpus05-manifest.json').read_text('utf8'));c=next(x for x in manifest['clips'] if x['id']==id);pr=next(x for x in pred['clips'] if x['id']==id)
 rows={x['index']:x for x in pr['arms']['roi_incremental']['rows']};out=Image.new('RGB',(1120,560),'#121820');d=ImageDraw.Draw(out)
 for j,i in enumerate([0,20,40,57,60,80,120,159]):
  f=c['frames'][i];im=Image.open(ROOT/f['path']).convert('RGB').crop((0,190,145,300)).resize((280,212));dr=ImageDraw.Draw(im);rr=rows.get(i);b=rr['candidate']['bbox'] if rr and rr['candidate'] else None
  if b:dr.rectangle((b[0]*280/145,(b[1]-190)*212/110,b[2]*280/145,(b[3]-190)*212/110),outline='red',width=2)
  off=(j%4*280,j//4*280+30);out.paste(im,off);d.text((off[0]+4,off[1]-22),f'frame {i} · {f["relativeMs"]:.0f}ms'+(' · retired' if i>=57 else ''),fill='white');d.text((off[0]+4,off[1]+217),('candidate '+str(round(rr['estimate']['confidence'],3))) if rr and rr['candidate'] else 'hold',fill='orange')
 out.save(out_path)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('predictions');a.add_argument('diagnostic');a.add_argument('output');v=a.parse_args();main(v.predictions,v.diagnostic,v.output)
