"""Secondary feasibility development on prior disclosed RGB only."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from .region_graph import RegionGraph,region_boxes
from .role_geometry import marker_role_candidates
from .geometry import marker_candidates
from .graph import ns,ms
ROOT=Path(__file__).resolve().parents[1]
DEV=[('docs/diagram30/results/30-change-approval/direct_coordinates/initial.png',[232,101,1296,968],['Ready to Pay','Hold Payment']),('docs/diagram31/development/direct_coordinates/initial.png',[232,101,1296,968],['River Input','Forest Branch']),('docs/mirage33/corpus/frames/draw-00.png',[250,180,1010,855],['Review']),('docs/mirage33/corpus/frames/draw-02.png',[250,180,1010,855],['Review'])]
def main():
 rows=[]
 for target in (False,True):
  a=RegionGraph(target)
  for path,scope,texts in DEV:
   rgb=np.array(Image.open(ROOT/path).convert('RGB'));t=ns();o=a.observe(rgb,scope,texts);w=ms(t)
   actual=[(q['label'],q['box']) for q in o['visibleObjects'] if q['label'] and q['label'] in texts]
   print('region',target,path,'verified',actual,'nGeometry',len(o['visibleObjects']),'wall',round(w,2),'nativeOCR',o['actualNewOCRInputs'],flush=True)
   rows.append({'disclosedSource':path,'targeted':target,'queryTexts':texts,'visibleVerified':actual,'geometryCount':len(o['visibleObjects']),'actualWallMs':w,'actualInitIncludingWarmMs':a.initMs,'stages':o['actualStageMs'],'newOCR':o['actualNewOCRInputs'],'cacheHits':o['exactGlyphCacheHits']})
 im=np.array(Image.open(ROOT/'docs/arena34/admission/A2-dev-1.png').convert('RGB'));sel={'region':[29,176,1251,685],'quantifier':'ALL','color':'cyan','minWidth':8,'maxWidth':36,'minHeight':8,'maxHeight':36}
 old=marker_candidates(im,sel)[0];new=marker_role_candidates(im,sel|{'shape':'circle','role':'chain_endpoints'})[0]
 (ROOT/'docs/text35/dev-region-role.json').write_text(json.dumps({'oldDisclosedOnly':True,'graphRows':rows,'oldCurrentMarkerCandidates':old,'newCurrentChainEndpointCandidates':new},indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
