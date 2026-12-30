"""Build an offline actual timing+resource dashboard, no simulated data."""
import json
from pathlib import Path
from .event_data01 import ROOT,D,read,digest,write
def main():
    d=D/'runtime27-results';bp=d/'baseline.json';ep=d/'equivalence.json';cp=d/'comparison.json';sp=d/'summary.json'
    b,e,c,s=map(read,(bp,ep,cp,sp));assert s['baselineSha256']==digest(bp) and s['equivalenceSha256']==digest(ep) and s['comparisonSha256']==digest(cp)
    rows=[r|{'phase':'baseline'} for r in b['rows']]+[r|{'phase':'interleaved'} for r in c['rows']]
    o={'schema':'actual-runtime27-viewer','sourceSha256':s['sourceSha256'],'summarySha256':digest(sp),'base':b['summary'],'comparison':c['arms'],'pairs':s['paired'],'choice':s['qualifiedChoice'],'rows':[{'id':r['sampleId'],'title':r['title'],'runPhase':r['phase'],'arm':r['arm'],'startMs':r['relativeStartMs'],'endMs':r['relativeFinishMs'],'timing':r['timing'],'repeat':r['repeat'],'sampleIndex':r['sampleIndex'],'armPosition':r['armPosition']} for r in rows],'resources':s['resource']['actualAggregateSamples'],'equivalence':{k:{'pass':v['passedAll16'],'n':len(v['actualRows']),'actualPassed':sum(q['pass'] for q in v['actualRows']),'pixelsExact':sum(q['pixelBitwiseExact'] for q in v['actualRows']),'postMatches':sum(q['detectorOutputMatching']['pass'] for q in v['actualRows'])} for k,v in e['candidates'].items()},'actualNativeInputs':0}
    (d/'preview-data.js').write_text('window.RUNTIME27='+json.dumps(o,separators=(',',':'),ensure_ascii=False,allow_nan=False)+';\n',encoding='utf8');print('Viewer source timings',len(rows),'resources',len(o['resources']))
if __name__=='__main__':main()
