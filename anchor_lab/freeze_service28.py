"""Freeze only earlier disclosed native source for sustained service experiment."""
import random
from .data06 import load_bytes,HASHES
from .event_data01 import D,read,digest,write
from .open_vocab_detector01 import PROMPTS
DEV=D/'runtime27-dev-sources.json'
DEV_SHA='c20f9f03869be18f485c745c511b4ee61eac95f147c5001fe8e07b6f7cb3f9eb'
OUT=D/'service28-dev-plan.json'
def main():
    assert not OUT.exists() and digest(DEV)==DEV_SHA
    m=load_bytes('manifest');a=load_bytes('initial')
    selected=[c['id'] for c,i in zip(m['clips'],a['clips']) if c['title'] in PROMPTS and c['status']=='captured' and i['valid']]
    assert len(selected)==13
    warm=[];seen=set()
    for s in read(DEV)['samples']:
        if s['title'] not in seen:seen.add(s['title']);warm.append(s)
    assert len(warm)==4
    combos=[{'transport':m,'offeredHz':hz,'torchThreads':t} for m in ('thread','process') for hz in (2,4,8) for t in (1,2)]
    rng=random.Random(28012601);runs=[];orders=[]
    for repeat in range(2):
        order=selected.copy();rng.shuffle(order);orders.append(order)
        q=[dict(z) for z in combos];rng.shuffle(q)
        for n,c in enumerate(q):
            runs.append(c|{'repeat':repeat,'runId':f"r{repeat}-{n:02d}-{c['transport']}-{c['offeredHz']}hz-t{c['torchThreads']}",'clipOrder':order})
    o={'schema':'foveafinch-service28-disclosed-source-randomized-plan-v1','priorCorpus06Hashes':HASHES,'oldReferenceManifestSha256':DEV_SHA,'clipSelectionRule':'all old disclosed captured valid-phase23 clips with one of four existing visible OmDet contract titles; exclude road (no fixed detector prompt), no selection based on tracker outcomes','clipIds':selected,'warmSamples':warm,'seed':28012601,'runs':runs,'clipOrders':orders,'sourceEpochDuration':'actual old native source relative timestamps; 13 distinct clips ~31 seconds each independent run','actualNativeInputs':0}
    write(OUT,o);print('Locked service plan',digest(OUT),len(runs),'runs',len(selected),'clips per run, each actual source ~31s')
if __name__=='__main__':main()
