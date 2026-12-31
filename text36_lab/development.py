"""Separate disclosed native development fixture and independent guard faults."""
import copy, json
from pathlib import Path
from PIL import Image
from diagram30_lab.host import BoardHost, ROOT
from diagram30_lab.executor import now,ms
from diagram31_lab.vision import GraphObserver
from foveafinch_sdk.ledger import TicketLedger
from foveafinch_sdk.contracts import ContractError
from .guard import authorized,current_ticket,same_confirmed,validate_block
from .run import AssistedExecutor,anchors_from,queue,act_next,write
P=ROOT/'proof/text36-dev';P.mkdir(exist_ok=False,parents=True)
OLD='First rename River Input to Data Source and finish that edit. Make the Data Source label bold. Set the Forest Branch fill to #F8CECC. Add a directed arrow from Data Source to Ocean Output. Rename Ocean Output to Ocean Queue.'
NEW='Make the Data Source label bold. Set the Forest Branch fill to #F8CECC. Add a directed arrow from Data Source to Ocean Output. Add one directed arrow from Ocean Output to Forest Branch. Do not rename Ocean Output to Ocean Queue.'
A={'op':'rename','sourceLabel':'River Input','newLabel':'Data Source'}
B={'op':'bold','sourceLabel':'Data Source','bold':True}
C={'op':'fill','sourceLabel':'Forest Branch','color':'#F8CECC'}
D={'op':'addEdge','sourceLabel':'Data Source','targetLabel':'Ocean Output'}
E={'op':'rename','sourceLabel':'Ocean Output','newLabel':'Ocean Queue'}
F={'op':'addEdge','sourceLabel':'Ocean Output','targetLabel':'Forest Branch'}
h=BoardHost();o=GraphObserver();rows=[]
def expect_reject(name,f):
    try:f();rows.append({'case':name,'blocked':False})
    except (ValueError,AssertionError,ContractError):rows.append({'case':name,'blocked':True})
def check(b):
    if b:raise ContractError('Fault property rejects')
def led(q=A):
    l=TicketLedger(OLD,lease_seconds=240);p=l.propose([q],1);l.authorize(p['id'],1);l.start();return l,l.dispatch()
try:
    h.launch(ROOT/'proof/diagram31-dev-v2/dev.drawio')
    rgb=h.frame();s=o.observe(rgb);Image.fromarray(rgb).save(P/'initial.png');anchors=anchors_from(s);same_confirmed(s,anchors)
    l,q=led()
    # Actual visible scene tests, altered copies simulate faults, not physical mutations.
    for i,what in enumerate(('wrong exact text','low confidence','header','left moved','right moved','missing','duplicate','new label','no unique','point outside')):
        v=copy.deepcopy(s);d=copy.deepcopy(anchors)
        if i==0:v['visibleObjects'][0]['label']='Bogus'
        elif i==1:v['visibleObjects'][0]['confidence']=.1
        elif i==2:v['visibleObjects'][0]['wideHeaderGeometry']=True
        elif i==3:v['visibleObjects'][0]['box'][0]+=10
        elif i==4:v['visibleObjects'][0]['box'][2]+=10
        elif i==5:v['visibleObjects'].pop()
        elif i==6:v['visibleObjects'].append(copy.deepcopy(v['visibleObjects'][0]))
        elif i==7:x=copy.deepcopy(v['visibleObjects'][0]);x['label']='Ghost';v['visibleObjects'].append(x)
        elif i==8:v['allVisibleLabelsUniqueReadable']=False
        else:next(iter(d.values()))['screenCenter']=[0,0]
        expect_reject('anchor_'+what,lambda v=v,d=d:same_confirmed(v,d))
    # Explicit scope guards. No proposal executed in these fault tests.
    bad=[{'op':'rename','sourceLabel':'Other','newLabel':'Ghost'},dict(A,newLabel='Bogus'),dict(C,color='#DBEAFE'),dict(B,bold=False),dict(D,targetLabel='Forest Branch'),dict(D,sourceLabel='Forest Branch'),dict(D,sourceLabel='Ocean Output'),dict(A,extra='x'),{'op':'deleteNode','sourceLabel':'River Input'},{'op':'move','sourceLabel':'River Input','targetDocumentCenter':[90,90]},dict(A,newLabel='x\ny')]
    for j,b in enumerate(bad):expect_reject('scope_'+str(j),lambda b=b:validate_block([b],OLD))
    expect_reject('explicit_revoked_rename',lambda:validate_block([E],NEW))
    expect_reject('negative_only',lambda:validate_block([E],'Do not rename Ocean Output to Ocean Queue.'))
    for c in ('stale','foreign','paused','cancel','expired','revised','not_owned','changed_op','disabled','wrong_goal'):
        z,q=led()
        checkq=copy.deepcopy(q);h_ok=True;text=OLD
        if c=='stale':checkq['version']=0
        elif c=='foreign':checkq['id']='foreign'
        elif c=='paused':z.pause()
        elif c=='cancel':z.cancel()
        elif c=='expired':z.tickets[q['id']]['expiresNs']=now()-1
        elif c=='revised':z.revise(NEW,[q['id']],True)
        elif c=='not_owned':h_ok=False
        elif c=='changed_op':checkq['operation']=dict(A,newLabel='Other')
        elif c=='disabled':z.enabled=False
        elif c=='wrong_goal':text=NEW
        expect_reject('ticket_'+c,lambda z=z,q=checkq,h_ok=h_ok,text=text:current_ticket(z,q,h_ok,text))
    assert all(x['blocked'] for x in rows) and len(rows)>=30,rows
    l=TicketLedger(OLD,lease_seconds=240,max_actions=8,max_tickets=32)
    e=AssistedExecutor(h,o,P,l,anchors)
    queue(l,[A,B,C,D,E],'disclosed_dev_fixture');l.start(step=True);r=act_next(e,l);print('dev rename',r['ok'],r.get('reason'),flush=True);assert r['ok']
    old=l.snapshot()['pending'];stable=[x for x in old if authorized(x['operation'],NEW)];ev=l.revise(NEW,[x['id'] for x in stable],True)
    assert len(stable)==3 and len(ev['invalidatedOldTicketIds'])==4
    for x in stable:
        r=act_next(e,l);print('dev retained',r['command'],r['ok'],r.get('reason'),flush=True);assert r['ok']
    queue(l,[F],'disclosed_dev_new_task');l.start();r=act_next(e,l);print('dev new',r['ok'],r.get('reason'),flush=True);assert r['ok']
    l.cancel();assert l.dispatch() is None
    e.observe(P/'final.png');native=h.save_native(P/'final.drawio',o)
    write(P/'results.json',{'faults':rows,'actualFaultInputs':0,'passed':len(rows),'actualDevelopmentEdits':e.logs,'actualRevision':ev,'nativeArtifact':native,'modelCalls':0,'outsideBrowserRequestsBlocked':h.blocked})
finally:h.close()
# Freeze first, then separate native development evaluator reads only this known dev artifact.
from diagram30_lab.score import geom
n,ed=geom(P/'final.drawio');assert 'Data Source' in n and 'Ocean Output' in n and 'Ocean Queue' not in n
assert n['Data Source']['style'].get('fontStyle')=='1' and n['Forest Branch']['style'].get('fillColor')=='#F8CECC'
assert sorted(ed)==[['Data Source','Ocean Output'],['Ocean Output','Forest Branch']],ed
write(P/'native-posthoc.json',{'knownDevelopmentFixture':True,'actualNativeLabels':list(n),'nativeAttachedEdges':ed,'fontStyle':n['Data Source']['style'].get('fontStyle'),'fill':n['Forest Branch']['style'].get('fillColor'),'passed':True})
print('Admission',len(rows),'faults blocked, 5 actual legal edits and attached native output verified',flush=True)
