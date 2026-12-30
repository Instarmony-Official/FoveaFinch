"""Freeze old-disclosed reference samples and fixed label-free run orders."""
import random
from .event_data01 import D,read,digest,write
P=D/'event-vision01-reference-proposals.json'
PIN='ba26b6e6394e6f544b4a53df22efd9c365c8fcc57e5cf6f042c2b7350c405ed6'
OUT=D/'runtime27-dev-sources.json'
ARMS=('official','cached_cpu','cached_gpu','cached_cpu_tf32','cached_gpu_tf32')
def main():
    assert digest(P)==PIN and not OUT.exists();old=read(P)['referenceRows'];chosen=[];used=set()
    for title in sorted({r['title'] for r in old}):
        groups=set();q=[]
        for r in sorted(old,key=lambda z:z['id']):
            f=r.get('current')
            if not f or r['title']!=title or r['contextId'] in groups or f['rgbSha256'] in used:continue
            q.append({'id':r['id'],'title':r['title'],'contextId':r['contextId'],'current':f});used.add(f['rgbSha256']);groups.add(r['contextId'])
            if len(q)==4:break
        assert len(q)==4;chosen+=q
    rng=random.Random(27012601)
    def block(n,arms):
        out=[]
        for rep in range(n):
            order=list(range(len(chosen)));rng.shuffle(order)
            for i in order:
                a=list(arms);rng.shuffle(a);out.append({'repeat':rep,'sampleIndex':i,'armOrder':a})
        return out
    o={'schema':'foveafinch-runtime27-fixed-old-reference-source-v1','sourcePhase25FrozenReferenceProposalsSha256':PIN,'scope':'Previously disclosed reference sources only; no new heldout evaluation, no labels consulted. Distinct contexts and exact decoded RGB hashes, first four sorted per title.','samples':chosen,'seed':27012601,'baselineOrder':block(4,('official',)),'comparisonOrder':block(3,ARMS),'confirmationOrder':block(3,ARMS)}
    write(OUT,o);print('Frozen dev source',digest(OUT),len(chosen),'baseline',len(o['baselineOrder']),'paired reference blocks',len(o['comparisonOrder']),flush=True)
if __name__=='__main__':main()
