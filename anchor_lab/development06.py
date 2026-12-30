"""Re-run the already disclosed stage22 edge error as a development diagnostic.
No future corpus06 data. Unpaced raw estimates, not guarded formal score.
"""
import argparse,json,time,cv2
from pathlib import Path
from .data05 import ROOT,HASHES,digest
from .roi05 import RoiAnchorTracker
from .roi06 import ForegroundRoiTracker
from .run04 import decode
from .geometry05 import propose

def run(output):
    cv2.setNumThreads(1);mp=ROOT/'docs/anchor/corpus05-manifest.json';ip=ROOT/'docs/anchor/initial-points05.json';assert digest(mp)==HASHES['manifest'] and digest(ip)==HASHES['initial'];m=json.loads(mp.read_text('utf8'));a=json.loads(ip.read_text('utf8'));clip=next(c for c in m['clips'] if c['id']=='clip10');init=next(c for c in a['clips'] if c['id']=='clip10');first=decode((ROOT/clip['frames'][0]['path']).read_bytes());g,_=propose(first,init['initialPoint']);assert g is not None
    rows=[]
    for cl in (RoiAnchorTracker,ForegroundRoiTracker):
        tracker=cl(first,g,0.);early=[];past=[];timings=[]
        for f in clip['frames'][1:]:
            if not f['goalAuthorized']:break
            rgb=decode((ROOT/f['path']).read_bytes());start=time.perf_counter_ns();e,_=tracker.update(rgb,f['relativeMs']);timings.append((time.perf_counter_ns()-start)/1e6)
            if e:(past if f['index']>=57 else early).append(f['index'])
        rows.append({'method':cl.__name__,'visibleSourceCandidatesBeforeKnownRetirement':len(early),'postRetirementCandidates':len(past),'firstLastBefore':[early[0],early[-1]] if early else None,'p95RgbDecisionMs':sorted(timings)[int(.95*len(timings))-1]})
    o={'devOnly':'Disclosed stage22 clip10, unpaced original RGB. Not new evaluation or independent evidence. Before/after known retired frame57.','rows':rows};p=Path(output);assert not p.exists();p.write_text(json.dumps(o,indent=2)+'\n',encoding='utf8');print(json.dumps(o,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('output');run(p.parse_args().output)
