"""Developer-facing API integration through real native isolated UI (offline).
New crossing developer fixture plus atomic cancellation & heartbeat negatives.
"""
from pathlib import Path
import argparse,json,time
from .session import DiagramSession,ROOT
from diagram30_lab.score import geom
def until(s,p,limit=25):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        z=s.snapshot()
        if p(z):return z
        if z['status']=='error':raise RuntimeError(z['error'])
        time.sleep(.025)
    raise TimeoutError('SDK state did not reach test condition')
def export(s):
    s.export();z=until(s,lambda x:x['latestExport'] is not None)
    assert s.latest_export_file() is not None;return z['latestExport']
def main(out):
    out=Path(out);out.mkdir(exist_ok=False,parents=True);results={}
    # Actual crossing previously defeats the Lab31 whole-component parser.
    starter=ROOT/'docs/diagram32/connector-dev/capture/fixture.drawio';p=out/'crossing'
    with DiagramSession(p,starter=starter,goal='Attach Birch to Dahlia, then Aster to Cedar using existing cards.') as s:
        proposal=s.prepare([{'op':'addEdge','sourceLabel':'Birch','targetLabel':'Dahlia'},{'op':'addEdge','sourceLabel':'Aster','targetLabel':'Cedar'}],1)
        s.authorize(proposal['id'],1);s.run();z=until(s,lambda x:x['verified']==2 or x['lastError'] or x['halted']);assert z['verified']==2,z['lastError'];artifact=export(s)
    # Native graph is an INDEPENDENT posthoc check after browser/controller ends.
    nodes,edges=geom(p/artifact['file']);assert sorted(edges)==sorted([['Birch','Dahlia'],['Aster','Cedar']]);t=json.loads((p/'session-log.json').read_bytes())
    assert t['edits'][1]['graphVerification']=='selected_endpoint_and_additive_ink' and t['edits'][1]['selectedConnectorEvidence']['ok']
    results['actualCrossing']={'nativeEdges':edges,'actualExportSha256':artifact['sha256'],'verificationModes':[x['graphVerification'] for x in t['edits']],'actualModelCalls':t['actualModelCalls'],'selectedEvidence':t['edits'][1]['selectedConnectorEvidence']}
    # Real asynchronous user/API cancellation during an admitted, bounded
    # macro. The already admitted macro can finish; no next admission.
    p=out/'atomic-cancel'
    with DiagramSession(p) as s:
        q=s.snapshot()['proposal'];s.authorize(q['id'],q['version']);s.run()
        before=until(s,lambda x:x['inflight'] is not None,15);ev=s.cancel();assert ev['alreadyAdmittedTicketMayComplete']==before['inflight']['id']
        z=until(s,lambda x:not x['inflight'] and not x['checking']);artifact=export(s)
    t=json.loads((p/'session-log.json').read_bytes());admit=[x for x in t['events'] if x['kind']=='physical_macro_admitted'];assert len(admit)==1 and admit[0]['actualNs']<ev['receivedNs'];assert all(x['actualNs']<=ev['receivedNs'] for x in admit)
    n,edges=geom(p/artifact['file']);assert 'Rights Check' in n and sorted(edges)==sorted([['Public Library','Usage Log'],['Private Vault','Usage Log']])
    results['actualCancelInFlight']={'event':ev,'actualAdmissions':[x['ticketId'] for x in admit],'verifiedOperations':sum(x.get('ok',False) for x in t['edits']),'postCancelNewAdmissions':0,'actualNativeAttachedEdges':edges}
    # Real isolated app, deliberate short heartbeat test value (production 8s).
    p=out/'heartbeat'
    with DiagramSession(p,panel_heartbeat_seconds=1.0) as s:
        s.heartbeat();q=s.snapshot()['proposal'];s.authorize(q['id'],q['version'])
        z=until(s,lambda x:x['cancelled'],5);assert z['admissions']==0 and not z['pending']
    t=json.loads((p/'session-log.json').read_bytes());assert any(e['kind']=='panel_heartbeat_revoked' for e in t['modelEvents'])
    results['actualHeartbeatLoss']={'testHeartbeatSeconds':1,'defaultPanelHeartbeatSeconds':8,'actualAdmissions':0,'cancelled':True,'actualModelCalls':0}
    (out/'api-test.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n','utf8')
    print('Actual SDK native crossing + atomic cancellation + heartbeat loss all verified',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();main(a.output)
