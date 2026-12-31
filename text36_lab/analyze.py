"""Post-lock receipt analysis only. Recompute descriptive (not causal) timings."""
import json, hashlib, subprocess, statistics, math
from pathlib import Path
from diagram30_lab.host import ROOT
D=ROOT/'docs/text36';MODES=['direct_blocking','direct_async','layered_async']
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ms(n):return round(n/1e6,3)
def pct(x):return round(x,3)
def quant(xs,q):return round(sorted(xs)[max(0,math.ceil(q*len(xs))-1)],3) if xs else None
def usage(z):
    r=z['response'];u=r['usage'];return {'input':u.get('prompt_tokens'),'output':u.get('completion_tokens'),'total':u.get('total_tokens'),'reasoning':u.get('completion_tokens_details',{}).get('reasoning_tokens')}
def alloc(a,b):return {k:a[k]+b[k] if a[k] is not None and b[k] is not None else None for k in a}
def calc(name,taskdir,conf,root):
    run=read(root/'run-lock.json');m=read(conf/'manifest.json');author=sha(taskdir/'AUTHOR_FREEZE.sha256');assert sha(conf/'manifest.json')==run['confirmedManifestSha256'];assert sha(conf/'initial-screen.png')==m['initialScreenshotSha256']
    shared=run['sharedCompile'];su=usage(shared) if shared else None
    human=ms(m['timing']['decisionRecordedNs']-m['timing']['setupStartedNs'])
    shared_stage=shared['recording']['actualContextWallMs'] if shared else None
    rows=[];all_actual=[]
    if shared:all_actual.append(su)
    for mode in MODES:
        q=next(a for a in run['arms'] if a['mode']==mode)
        if q['status']=='not_run':rows.append(q|{'fullPass':None});continue
        p=root/mode;r=read(p/'trial.json');lock=read(p/'trial-lock.json')
        assert sha(p/'trial.json')==q['trialSha256']==lock['trialSha256'] and sha(p/'trial-lock.json')==q['lockSha256']
        assert lock['authorManifestSha256']==author
        if r.get('nativeArtifact'):assert sha(p/'final.drawio')==lock['nativeSha256']==r['nativeArtifact']['sha256']
        if r.get('recording'):assert sha(p/'actual-browser.webm')==r['recording']['sha256']
        score=read(p/'native-score.json') if (p/'native-score.json').exists() else None
        if score:assert score['runLockSha256']==sha(p/'trial-lock.json')
        if score and r.get('nativeArtifact'):assert score['actualNativeSha256']==sha(p/'final.drawio')
        edits=[x for x in r['edits'] if x.get('actualFirstInputNs') is not None];verified=[x for x in edits if x.get('ok')]
        ev=r['actualEventReceiptAndRevocations'][0] if r['actualEventReceiptAndRevocations'] else None
        call=r['modelCalls'][0] if r['modelCalls'] else None
        u=usage(call) if call else None
        if u:all_actual.append(u)
        rwall=r.get('actualControllerWallMs');exports=ms(r['recording']['contextClosedNs']-r['actualStartedNs']) if r.get('recording') else None
        rbegin=call['actualStartedNs'] if call else None;rend=call['actualCompletedNs'] if call else None
        stable=[x for x in verified if x.get('authorizedStableAfterRevision')]
        postrev=[x for x in edits if x['version']>1]
        overlap=sum(max(0,min(x['actualCompletedNs'],rend)-max(x['actualFirstInputNs'],rbegin)) for x in stable) if call else None
        macro_overlap=sum(max(0,min(x['actualCompletedNs'],rend)-max(x['actualStartedNs'],rbegin)) for x in stable) if call else None
        during=sum(rbegin<=x['actualFirstInputNs']<rend for x in stable) if call else None
        cells=[ms(x['guardReadyNs']-x['actualStartedNs']) for x in verified if x.get('guardReadyNs') is not None]
        captures=[x['before']['actualCaptureMs'] for x in verified if x.get('before')]
        rows.append({'mode':mode,'status':r['status'],'fullPass':score['pass'] if score else None,'nativePass':score['native']['pass'] if score else None,'chronologyPass':score['chronology']['pass'] if score else None,
            'actualCalls':len(r['modelCalls']),'logicalCallsIncludingSharedCompile':1+len(r['modelCalls']) if shared else len(r['modelCalls']),'actualReplanUsage':u,'logicalUsageIncludingSharedCompile':alloc(su,u) if su and u else None,
            'controllerWallMs':rwall,'throughNativeExportAndVideoCloseMs':exports,'startupMs':r.get('setupMs'),'sharedCompileAndContextWallMs':shared_stage,'allocatedIndependentSetupConfirmationMs':human,
            'logicalEndToEndWithConfirmationAndExportsMs':round(human+shared_stage+exports,3) if shared_stage is not None and exports is not None else None,
            'actualReplanWallMs':ms(rend-rbegin) if call else None,'actualReplanProviderReportedElapsedMs':call['response']['elapsedMs'] if call else None,
            'revisionToFirstMutationMs':ms(postrev[0]['actualFirstInputNs']-ev['actualReceivedNs']) if ev and postrev else None,
            'revisionToFirstVerifiedMutationFinishMs':ms(next(x for x in postrev if x['ok'])['actualCompletedNs']-ev['actualReceivedNs']) if ev and any(x['ok'] for x in postrev) else None,
            'revisionReticketMs':ev['actualReactionMs'] if ev else None,'retiredPriorTickets':len(ev['invalidatedOldTicketIds']) if ev else None,'retainedExactPriorTickets':len(ev['reticketedIds']) if ev else None,'physicallyStartedMutations':len(edits),'verifiedMutations':len(verified),
            'retainedFirstMutationDuringActualModel':during,'actualRetainedMutationAndVerificationOverlapMs':ms(overlap) if overlap is not None else None,'actualRetainedMacroOverlapIncludingPrecheckMs':ms(macro_overlap) if macro_overlap is not None else None,
            'freshScreenshotCaptureP50Ms':quant(captures,.5),'freshScreenshotCaptureP95Ms':quant(captures,.95),'fullCurrentGuardReadyP50Ms':quant(cells,.5),'fullCurrentGuardReadyP95Ms':quant(cells,.95),
            'nativeSharedDesktopInputs':r['actualNativeSharedDesktopInput'],'outsideBrowserRequestsBlocked':r['outsideBrowserRequestsBlocked'],'rollbackCount':sum(bool(x.get('undoSent')) for x in r['edits']),
            'nativeScore':f'results/{name}/{mode}/native-score.json','recording':f'results/{name}/{mode}/actual-browser.webm','editable':f'results/{name}/{mode}/final.drawio','finalScreenshot':f'results/{name}/{mode}/final.png'})
    block=rows[0]
    for row in rows:
        if block.get('fullPass') and row.get('fullPass'):
            row['observedRawControllerWallReductionVsBlockingPct']=pct(100*(1-row['controllerWallMs']/block['controllerWallMs']))
            row['observedInclusiveWallReductionVsBlockingPct']=pct(100*(1-row['logicalEndToEndWithConfirmationAndExportsMs']/block['logicalEndToEndWithConfirmationAndExportsMs']))
    return {'condition':name,'actualRunLockSha256':sha(root/'run-lock.json'),'authorManifestSha256':author,'confirmationManifestSha256':sha(conf/'manifest.json'),
            'plannedArms':3,'actualRequests':run['actualCalls'],'sharedCompileWallMs':shared['response']['elapsedMs'] if shared else None,'sharedCompileUsage':su,'developerConfirmation':m['timing'],'authorIndependentTotalMs':human,'actualObservedModelUsageAcrossAllRequests':{k:sum(z[k] for z in all_actual) if all(z[k] is not None for z in all_actual) else None for k in ('input','output','total','reasoning')} if all_actual else None,'rows':rows}

def main():
    sets=[('cold-chain',ROOT/'docs/text35/dynamic-task',D/'author-confirmation'),('archive',D/'dynamic-task-2',D/'author-confirmation-2')]
    out=[]
    for name,taskdir,conf in sets:
        root=D/'results'/name
        if (root/'run-lock.json').is_file():out.append(calc(name,taskdir,conf,root))
    data={'schema':'text36-postlock-analysis-v1','disclaimer':'Two independently authored instances of the same literal supervised diagram revision pattern. Uncontrolled provider latency, no repeated trials within conditions. Async arms share the same eligible block and scheduler. Actual charges unknown.','conditions':out}
    (D/'summary.json').write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')
    for x in out:
        print(x['condition'],'actual requests',x['actualRequests'],'developer assist',x['authorIndependentTotalMs'],'ms','shared compile',x['sharedCompileWallMs'],'ms')
        for r in x['rows']:print(r['mode'],r.get('fullPass'),r.get('controllerWallMs'),r.get('logicalEndToEndWithConfirmationAndExportsMs'),r.get('actualReplanWallMs'),r.get('revisionToFirstMutationMs'),r.get('actualRetainedMutationAndVerificationOverlapMs'),r.get('logicalUsageIncludingSharedCompile'))
if __name__=='__main__':main()
