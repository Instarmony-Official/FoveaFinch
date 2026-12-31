"""Compare fast targeted graph digest on disclosed old screenshots, no heldout."""
import json
from pathlib import Path
from PIL import Image
import numpy as np
from .target_graph import TargetGraph,fast_page,fast_boxes,ms,ns
from diagram30_lab.vision import page_box,rectangle_regions
ROOT=Path(__file__).resolve().parents[1]
def main():
 a=TargetGraph();d=json.load(open(ROOT/'docs/text35/dev-batch-profile.json'));rows=[]
 for r in d['rows']:
  if r['arm']!='original_graph_observer':continue
  im=np.array(Image.open(ROOT/r['image']).convert('RGB'));assert fast_page(im)==page_box(im);assert fast_boxes(im,fast_page(im))==rectangle_regions(im,page_box(im))
  labels=[z[0] for z in r['labels']]
  for q in ((labels[0],),(labels[1],labels[-1]),(labels[-1]+'s',)):
   t=ns();o=a.observe(im,q);wall=ms(t);found=[x['label'] for x in o['visibleObjects'] if x['label']]
   print('target graph',q,'=>',found,'wall',round(wall,2),'stages',o['actualStageMs'],'new',o['actualNewOCRInputs'],flush=True)
   rows.append({'oldDisclosedSource':r['image'],'queryTexts':q,'found':found,'actualWallMs':wall,'actualStageMs':o['actualStageMs'],'newOCR':o['actualNewOCRInputs'],'cacheHits':o['exactGlyphCacheHits']})
 (ROOT/'docs/text35/dev-target-graph-profile.json').write_text(json.dumps({'disclosedOnly':True,'actualInitMsIncludingWarmSynthetic':a.initMs,'actualWarmup':a.warmMeta,'rows':rows},indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
