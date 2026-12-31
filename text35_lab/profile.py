"""Development-only disclosed screenshots; no new corpus reads or scoring."""
import argparse,json,statistics,time
from pathlib import Path
from PIL import Image
import numpy as np
from .graph import BatchGraph,ms,ns
from diagram31_lab.vision import GraphObserver
ROOT=Path(__file__).resolve().parents[1]
OLD=('docs/diagram30/results/30-change-approval/direct_coordinates/initial.png','docs/diagram30/results/30-group-launch/direct_coordinates/initial.png','docs/diagram31/development/direct_coordinates/initial.png')
def main():
 rows=[]
 # Define raw original baseline against real observed development frames.
 a=GraphObserver()
 for src in OLD:
  im=np.array(Image.open(ROOT/src).convert('RGB'));t=ns();r=a.observe(im);print('old individual',src,round(ms(t),2),[(z['label'],round(z['confidence'],3)) for z in r['visibleObjects']],flush=True)
  rows.append({'arm':'original_graph_observer','image':src,'actualWallMs':ms(t),'labels':[(z['label'],z['confidence'],z['box']) for z in r['visibleObjects']]})
 for threads,batch in ((2,8),(4,8),(8,8)):
  a=BatchGraph(threads,batch)
  for rep in range(2):
   for src in OLD:
    im=np.array(Image.open(ROOT/src).convert('RGB'));t=ns();r=a.observe(im);w=ms(t)
    print('batch',threads,rep,src,round(w,2),'recognize',round(r['actualStagesMs']['recognizerMs'],2),'cache',r['exactFreshGlyphCacheHits'],[z['label'] for z in r['visibleObjects']],flush=True)
    rows.append({'arm':'batch_graph','threads':threads,'batch':batch,'rep':rep,'image':src,'actualWallMs':w,'initialWrapperMs':a.init_ms,'stages':r['actualStagesMs'],'cacheHits':r['exactFreshGlyphCacheHits'],'newCrops':r['newGlyphCrops'],'labels':[(z['label'],z['confidence'],z['box']) for z in r['visibleObjects']]})
 (ROOT/'docs/text35/dev-batch-profile.json').write_text(json.dumps({'disclosedOnly':True,'rows':rows},indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
