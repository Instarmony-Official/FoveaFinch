"""Development only, old explicitly disclosed diagram images. No new corpus."""
from pathlib import Path
import json,time,collections
from PIL import Image
import numpy as np
from .glyph import GlyphMatcher,current_ink,ms,ns
from diagram30_lab.vision import page_box,rectangle_regions
ROOT=Path(__file__).resolve().parents[1]
def main():
 d=json.load(open(ROOT/'docs/text35/dev-batch-profile.json',encoding='utf8'));a=GlyphMatcher();rows=[]
 for r in d['rows']:
  if r['arm']!='original_graph_observer':continue
  im=np.array(Image.open(ROOT/r['image']).convert('RGB'));t=ns();b=rectangle_regions(im,page_box(im));labels=[z[0] for z in r['labels']]
  assert len(labels)==len(b)
  # Declared query texts from disclosed earlier frame, plus confusable one-edit negatives.
  for j,text in enumerate(labels):
   tt=ns();ink=current_ink(im,b[j]);true=a.matches(ink,text)
   others=[(i,a.matches(current_ink(im,bb),text)) for i,bb in enumerate(b) if i!=j]
   neg=[(text+'s',a.matches(ink,text+'s')),(text.replace('a','o',1) if 'a' in text else 'X'+text,a.matches(ink,text.replace('a','o',1) if 'a' in text else 'X'+text))]
   bestwrong=max([x for _,x in others+neg if x is not None],key=lambda z:z['similarity'],default=None)
   print(text,'true',round(true['similarity'],3) if true else None,'corr',round(true['cosine'],3) if true else None,'worst',round(true['worstStripResidual'],3) if true else None,'wrong',round(bestwrong['similarity'],3) if bestwrong else None,'ms',round(ms(tt),2),flush=True)
   rows.append({'oldSource':r['image'],'queryText':text,'actualTrue':true,'actualOtherBoxes':others,'actualConfusableQueries':neg,'wallMs':ms(tt)})
 (ROOT/'docs/text35/dev-glyph-profile.json').write_text(json.dumps({'oldDisclosedOnly':True,'initializationMs':a.init_ms,'rows':rows},indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
