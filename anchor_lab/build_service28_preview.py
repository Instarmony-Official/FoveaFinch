"""Offline actual source/worker-overlap viewer; full raw run artifacts remain."""
import argparse,json
from pathlib import Path
from .event_data01 import ROOT,D,read,digest,write
from .data06 import load_bytes
def build(root,summary):
    root=Path(root);s=read(summary);m={c['id']:c for c in load_bytes('manifest')['clips']};runs=[]
    for q in s['runs']:
        id=q['runId'];f=root/id/'run.json'
        if not f.exists():runs.append({'id':id,'score':q,'rows':[],'jobs':[],'events':[],'example':None});continue
        assert digest(f)==s['runSha256'][id];r=read(f);epochs=r['epochs'];base=epochs[0]['actualReplayStartedNs'] if epochs else 0
        active=[];jobrows=[];events=[];example=None
        for j in r['jobs']:
            reply=j.get('reply') or {};a=reply.get('forwardStartedNs');b=reply.get('forwardFinishedNs')
            jobrows.append({'jobId':j['jobId'],'clipId':j['clipId'],'epoch':j['epoch'],'sourceIndex':j['sourceIndex'],'sourceMs':(j['sourceReceiptNs']-base)/1e6,'submittedMs':(j['submittedNs']-base)/1e6,'forwardStartMs':(a-base)/1e6 if a else None,'forwardEndMs':(b-base)/1e6 if b else None,'validatedMs':(j['validatedNs']-base)/1e6 if j.get('validatedNs') else None,'actualOriginToValidationMs':j.get('actualOriginToValidationMs'),'actualQueueMs':j.get('actualQueueAndInputTransportMs'),'actualReturnMs':j.get('actualReturnTransportAndPollMs'),'actualValidationMs':j.get('actualValidationMs'),'workerTiming':reply.get('workerTiming'),'disposition':j.get('disposition'),'proofs':len(j.get('actualCurrentProofs',[]))})
        for e in epochs:
            for z in e['rows']:
                if not z['activeTrackingAttempt']:continue
                t=(z['actualSourceReceiptNs']-base)/1e6;active.append([round(t,3),round(z['actualReceiptToFastMs'],3),bool(z['actualActiveRoiForwardOverlap'])])
                if not example and z['actualActiveRoiForwardOverlap'] and z['candidate']:
                    jj=next((j for j in r['jobs'] if (j.get('reply') or {}).get('forwardStartedNs') and j['reply']['forwardStartedNs']<z['roiEndNs'] and j['reply']['forwardFinishedNs']>z['roiStartNs']),None)
                    if jj:
                        ep=next(v for v in epochs if v['epoch']==jj['epoch'])
                        example={'roiClipId':e['clipId'],'roiFrameIndex':z['index'],'roiPath':m[e['clipId']]['frames'][z['index']]['path'],'roiCandidate':z['candidate'],'roiActualReceiptToFastMs':z['actualReceiptToFastMs'],'roiStartMs':(z['roiStartNs']-base)/1e6,'roiEndMs':(z['roiEndNs']-base)/1e6,'jobId':jj['jobId'],'semanticClipId':jj['clipId'],'semanticFrameIndex':jj['sourceIndex'],'semanticPath':m[jj['clipId']]['frames'][jj['sourceIndex']]['path'],'semanticRawDetections':jj['reply']['actualRawDetections'],'semanticSelectedIds':jj['reply']['selectedCandidateIds'],'semanticWorkerTiming':jj['reply']['workerTiming'],'actualForwardStartMs':(jj['reply']['forwardStartedNs']-base)/1e6,'actualForwardEndMs':(jj['reply']['forwardFinishedNs']-base)/1e6,'actualOverlapMs':(min(z['roiEndNs'],jj['reply']['forwardFinishedNs'])-max(z['roiStartNs'],jj['reply']['forwardStartedNs']))/1e6,'jobActualFinalDisposition':jj['disposition'],'jobOriginToDispositionMs':jj.get('actualOriginToValidationMs'),'noSemanticAuthorization':True}
        for d in r['events']:
            events.append({'dueMs':(d['dueNs']-base)/1e6,'eligible':d['eligible'],'disposition':d['disposition'],'jobId':d.get('jobId')})
        runs.append({'id':id,'score':{k:v for k,v in q.items() if k!='warmupEquivalence'},'rows':active,'jobs':jobrows,'events':events,'example':example,'runSha256':digest(f),'actualWallSpanMs':(epochs[-1]['actualSourceEndNs']-base)/1e6 if epochs else 0})
    o={'schema':'service28-actual-local-worker-roi-viewer','summarySha256':digest(summary),'cells':s['cells'],'qualifiedCells':s['qualifiedCells'],'runs':runs,'matchedSourceOutputs':s['actualMatchedSourceOutputs'],'actualNativeInputs':0}
    dest=root/'preview-data.js';dest.write_text('window.SERVICE28='+json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False)+';\n',encoding='utf8');print('Actual service viewer',len(runs),'runs',sum(bool(x['example']) for x in runs),'actual overlap examples')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--summary',required=True);a=p.parse_args();build(a.root,a.summary)
