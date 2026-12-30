"""One actual opt-in two-request operational smoke of the product panel.
Not a new benchmark, no substitution/retry, no hidden answer to planner.
Synthetic demo only. No model credentials persisted.
"""
import argparse,getpass,json,os,time,urllib.request,subprocess,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from .test_panel import ROOT,DEMO,launch,stop,wait_text,sha
def state(origin,token):
    with urllib.request.urlopen(urllib.request.Request(origin+'/api/state',headers={'X-FF-Session':token}),timeout=8) as r:return json.load(r)
def wait_state(origin,token,predicate,limit=120):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        x=state(origin,token)
        if predicate(x):return x
        if x['status']=='error':raise RuntimeError('Local editor error')
        time.sleep(.2)
    raise TimeoutError('Actual model or UI state did not arrive')
def main(out):
    out=Path(out).resolve();keys=['FOVEA_API_BASE','FOVEA_API_MODEL','FOVEA_API_KEY']
    for k,title in zip(keys,['Authorized loopback base (hidden): ','Exact model ID (hidden): ','Credential (hidden): ']):
        if not os.environ.get(k):os.environ[k]=getpass.getpass(title)
    os.environ['FOVEA_PUBLIC_MODEL']='deepseek-v4.1-flash-1214 max'
    summary={'schema':'diagram32-opt-in-real-model-operation-smoke','notBenchmark':True,'maximumActualRequests':2,'sourceModelName':'deepseek-v4.1-flash-1214 max','noModelTransportRetry':True,'actualDollarCostKnown':False};proc=None;page=None
    try:
        proc,url=launch(out,['--model','--max-model-calls','2']);origin=url.split('/#')[0];token=url.split('/#')[1]
        with sync_playwright() as p:
            b=p.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--disable-background-networking','--mute-audio']);c=b.new_context(viewport={'width':1440,'height':1060},service_workers='block',accept_downloads=True);c.route('**/*',lambda r:r.continue_() if r.request.url.startswith(origin+'/') or r.request.url.startswith('blob:') else r.abort());page=c.new_page();errs=[];page.on('pageerror',lambda ex:errs.append(str(ex)))
            try:
                page.goto(url,wait_until='domcontentloaded');wait_text(page,'#connection','connected',35000);page.locator('#frame[data-loaded=yes]').wait_for(state='visible',timeout=12000)
                page.locator('#ask-model').click()
                x=wait_state(origin,token,lambda s:s['actualModelCalls']>=1 and not s['modelPending'] or s['modelState'] in ('model_unavailable','model_disabled_until_restart','model_worker_failure_no_retry'),125)
                summary['firstActualProposalState']=x['modelState'];assert x['admissions']==0,'No model reply may authorize an action'
                prop=x['proposal'];require=prop and prop['origin']=='configured_model_proposal'
                if not require:raise RuntimeError('Initial real model did not provide a reviewable typed plan; no retry')
                summary['initialActualProposal']=prop
                # Simulated human test operator reviews the displayed actual
                # proposal for the permitted synthetic goal before approving it.
                want=[z['operation'] for z in x['demo']['initial']['operations']]
                if prop['operations']!=want:raise RuntimeError('Actual initial proposal differs from explicit requested operations; not approved')
                page.screenshot(path=str(out/'actual-model-proposal.png'),full_page=True)
                page.locator('#authorize').click();wait_text(page,'#pending','3');page.locator('#step').click();wait_text(page,'#verified','1 / 1')
                page.locator('#load-revision').click();assert page.locator('#retention input:checked').count()==1;page.locator('#ask-after').check();page.screenshot(path=str(out/'actual-model-revision-review.png'),full_page=True);page.locator('#revise').click()
                x=wait_state(origin,token,lambda s:s['actualModelCalls']>=2 and not s['modelPending'] and s['verified']>=2 or s['halted'],125);summary['secondActualProposalState']=x['modelState'];assert x['version']==2
                prop=x['proposal'];assert x['verified']==2,'Only explicit retained stable action may finish before new human authorization'
                if not prop or prop['origin']!='configured_model_proposal':raise RuntimeError('Actual revised model did not return a reviewable typed plan; no retry')
                summary['actualRevisedProposal']=prop;desired=[z['operation'] for z in x['demo']['revision']['operations'] if z['id'] not in x['demo']['revision']['retainedStableOperationIds']]
                if sorted(json.dumps(x,sort_keys=True) for x in prop['operations'])!=sorted(json.dumps(x,sort_keys=True) for x in desired):raise RuntimeError('Actual revised proposal differs from explicit permitted remaining operations; not approved')
                page.screenshot(path=str(out/'actual-model-replanned-awaiting-review.png'),full_page=True);page.locator('#authorize').click();wait_text(page,'#pending','2');page.locator('#run').click();wait_text(page,'#verified','4 / 4')
                page.locator('#export').click();wait_text(page,'#export-status','Saved actual editable native artifact',15000);page.screenshot(path=str(out/'actual-model-final-panel.png'),full_page=True)
                with page.expect_download(timeout=10000) as d:page.locator('#download').click()
                d.value.save_as(str(out/'native-downloaded.drawio'));assert sha(out/'native-downloaded.drawio')==sha(out/'export-01.drawio')
                summary['nativeDownloadSha256']=sha(out/'native-downloaded.drawio');summary['actualUiErrors']=errs;assert not errs;summary['operationalUiCompleted']=True
            except Exception as ex:
                summary['operationalUiCompleted']=False;summary['failureType']=type(ex).__name__;summary['failureReason']=str(ex)[:150] if isinstance(ex,(RuntimeError,AssertionError)) else type(ex).__name__
            finally:
                try:stop(proc,page)
                finally:c.close();b.close()
    finally:
        for k in keys+['FOVEA_PUBLIC_MODEL']:os.environ.pop(k,None)
        if (out/'session-log.json').is_file():
            log=json.loads((out/'session-log.json').read_bytes());summary['actualModelCalls']=log['actualModelCalls'];assert log['actualModelCalls']<=2;summary['actualModelHistory']=[{k:x[k] for k in ('version','actualStartedNs','actualCompletedNs','elapsedMs','finish','usage','requestedEffort','requestedMaxCompletion','reasoningReturned','disposition','verifiedActionRequestOverlap') if k in x} for x in log['modelCalls']]
            summary['actualPhysicalAdmissions']=sum(x['kind']=='physical_macro_admitted' for x in log['events']);summary['verifiedOperations']=sum(z.get('ok',False) for z in log['edits']);summary['actualNativeSharedDesktopInput']=log['actualNativeSharedDesktopInput'];summary['closed']=log['actualCloseCompleted']
            if (out/'native-downloaded.drawio').is_file():
                subprocess.run([sys.executable,str(DEMO/'check_demo.py'),'--native',str(out/'native-downloaded.drawio'),'--scenario','revised','--output',str(out/'independent-native-score.json')],check=True,stdout=subprocess.DEVNULL);summary['independentNativeScore']=json.loads((out/'independent-native-score.json').read_bytes())
            (out/'model-ui-smoke.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n','utf8')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('initialActualProposal','actualRevisedProposal','actualModelHistory','independentNativeScore')},ensure_ascii=False),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();main(a.output)
