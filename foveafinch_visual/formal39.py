"""Locked Stage39 direct-async / layered-async practical panel trials.

Visible task instructions only. Developer-agent drives user-facing panel.
Independent native scorer runs *after* lock; no rubric consumption here.
"""
from pathlib import Path
from getpass import getpass
from playwright.sync_api import sync_playwright
import json,sys,copy,time,re,hashlib
from foveafinch_visual.ui_rehearsal import UI,sha,dump
from foveafinch_visual.anchors import now,ms
from foveafinch_sdk.model_config import ModelConfig
from diagram30_lab.host import ROOT
D=ROOT/'docs/visual39';A=D/'author-tasks';M=D/'author-confirmed-targets.json'
PUB='deepseek-v4.1-flash-1214 max'
ORDER=[('tool-library-handoff','direct_async',True),('tool-library-handoff','layered_async',False),('donation-intake','layered_async',True),('donation-intake','direct_async',False)]
# Independent task visible utterances -> reviewer authorization checks only;
# these do not provide a plan to the planner or auto-repair its output.
def phrase(op,labels):
    l=labels[op['target']];k=op['op']
    if k=='rename':return f"rename {l} to {op['newLabel']}."
    if k=='bold':return f"make the {l} label bold."
    if k=='mark':return f"fill the white status square on {l} with pure {op['color']} (#{'FF0000' if op['color']=='red' else '00FF00'})"
    return 'unsupported explicit task effect'
def textperm(phrase,goal,first=False):
    x=phrase.casefold().rstrip('.');g=goal.casefold()
    # Only affirmative clauses at sentence boundaries, or explicitly "First"
    # and "Instead"; negative clauses cannot match by substring.
    if first:return bool(re.search(r'(?:^|[.!?]\s+)first '+re.escape(x)+r'(?=[\s.!?]|$)',g))
    return bool(re.search(r'(?:^|[.!?]\s+)(?:first |instead )?'+re.escape(x)+r'(?=[\s.!?]|$)',g))
def reviewer(spec,session,revised):
    labels={q['id']:q['label'] for q in session.snapshot()['anchors']};g=spec['revision'] if revised else spec['instruction']
    def check(ops):
        if not ops:return False
        current=dict(labels)
        if not revised and not textperm(phrase(ops[0],current),g,True):return False
        for op in ops:
            if not textperm(phrase(op,current),g):return False
            if op['op']=='rename':current[op['target']]=op['newLabel']
        return True
    return check
def is_retained(spec,session,op):
    labels={q['id']:q['label'] for q in session.snapshot()['anchors']};p=phrase(op,labels).casefold().rstrip('.')
    return any(x.casefold().rstrip('.')==p for x in spec['stableScope']['literalPhrasesInBothMessages'])
def normal_trace(out,task,initial_labels):
    p=out/'session/session-log.json';z=json.loads(p.read_bytes());labels=dict(initial_labels);rows=[]
    for r in z['edits']:
        o=copy.deepcopy(r);a=copy.deepcopy(o['operation']);a['sourceLabel']=o.get('actualBeforeLabel',labels[a['target']])
        if a['op']=='mark':a['color']={'red':'#FF0000','green':'#00FF00'}[a['color']]
        if a['op']=='rename' and o['ok']:labels[a['target']]=a['newLabel']
        o['actualRawOperation']=copy.deepcopy(o['operation']);o['operation']=a;o['command']=a
        rows.append(o)
    rev=[]
    for e in z['events']:
        if e['kind']=='user_revision':
            e=copy.deepcopy(e);e['actualReceivedNs']=e['receivedNs'];e['verifiedEditsAtRevision']=sum(bool(r['ok'] and r['actualCompletedNs']<=e['receivedNs']) for r in rows);rev.append(e)
    tr={'taskId':task,'actualLogSha256':sha(p),'edits':rows,'revisionEvents':rev,'modelCalls':z['modelCalls'],'actualModelCalls':z['actualModelCalls'],'actualPanelActions':json.loads((out/'actual-panel-actions.json').read_bytes()),'modelMode':z['modelMode'],'mode':z['mode']}
    dump(out/'trial.json',tr);native=out/'session'/('actual-output.drawio' if task=='tool-library-handoff' else 'actual-output.png')
    if native.is_file():
        dump(out/'lock.json',{'taskId':task,'rubricOpened':False,'authorManifestSha256':sha(A/'AUTHOR_FREEZE.sha256'),'nativePath':'session/'+native.name,'nativeSha256':sha(native),'trialPath':'trial.json','trialSha256':sha(out/'trial.json')})
    return tr
def run_one(b,base,task,mode,first,shared,config,offline=False):
    out=base/(task+'-'+mode);spec=json.loads((A/task/'task.json').read_bytes());targets=next(q['targets'] for q in json.loads(M.read_bytes())['tasks'] if q['taskId']==task)
    u=UI(b,out,spec['app'],A/task/spec['starter'],spec['instruction'],config,mode,video=True);error=None;initial=shared;provided=bool(offline)
    started=now()
    try:
        for q in targets:u.choose(q['id'],q['label'],q['box'],q['allowed'])
        if first and not offline:
            t=now();z=u.ask();u.actions.append({'kind':'actual_panel_wait_initial_max','actualStartedNs':t,'actualCompletedNs':now(),'elapsedMs':ms(now()-t),'state':z['modelState']})
            if not z['proposal']:raise RuntimeError('Initial real model proposal absent: '+z['modelState'])
            initial=copy.deepcopy(z['proposal']['operations'])
        else:
            if not shared:raise RuntimeError('Shared initial real proposal unavailable')
            u.prepare(shared,'manual_supplied' if offline else 'shared_actual_initial_compile')
        u.approve(reviewer(spec,u.s,False))
        r=u.edit(True)
        if len(r)!=1 or not r[0]['ok']:raise RuntimeError('Required first verified native edit failed')
        z=u.revise(spec['revision'],lambda op:is_retained(spec,u.s,op),not offline)
        if offline:
            z=u.wait(lambda x:not x['running'] and not x['checking'] and not x['inflight'],'Retained native work not settled',45)
            if z['halted']:raise RuntimeError('Retained native work unverified')
            # Offline mode only: explicit developer supplied replacement from visible user instruction.
            repl=[{'op':'rename','target':'return-log','newLabel':'Returns Ledger'}] if task=='tool-library-handoff' else [{'op':'mark','target':'elm-cabinet','color':'red'}]
            u.prepare(repl)
        else:
            z=u.wait(lambda x:(bool(x['proposal']) or x['modelState'] in ('failed_no_retry','empty_no_action','invalid_or_superseded_proposal','stale_response_discarded')) and not x['running'] and not x['checking'] and not x['inflight'],'Actual replan/retained work not settled',145)
            if not z['proposal']:raise RuntimeError('Actual replan produced no usable proposal: '+z['modelState'])
        u.approve(reviewer(spec,u.s,True))
        r=u.edit()
        if not r or not all(q['ok'] for q in r):raise RuntimeError('New version native operation failed')
        u.export();u.screen('verified-native-result')
    except Exception as e:
        error=str(e)[:200] if isinstance(e,RuntimeError) else type(e).__name__;print(task,mode,'recorded failure',error,flush=True)
        try:
            u.s.pause();u.wait(lambda x:not x['inflight'] and not x['checking'],'native still applying',8)
            if not u.s.snapshot()['latestExport'] and u.s.snapshot()['status']=='ready':u.export()
        except Exception:pass
    finally:u.close()
    tr=normal_trace(out,task,{q['id']:q['label'] for q in targets})
    result={'taskId':task,'mode':mode,'modelMode':tr['modelMode'],'actualRequestCount':tr['actualModelCalls'],'actualEdits':len(tr['edits']),'verifiedEdits':sum(r['ok'] for r in tr['edits']),'runnerError':error,'actualWallMs':ms(now()-started),'setupIncludedFromSessionCreateMs':ms(now()-u.started),'locked':(out/'lock.json').is_file(),'modelFailure':any(r['finish']!='stop' for r in tr['modelCalls']),'initialSharedSource':'manual supplied offline' if offline else ('actual initial compile' if first else 'identical shared actual compile'),'externalDeveloperProxyNotHuman':True}
    dump(out/'result.json',result);print(task,mode,'actual calls',result['actualRequestCount'],'verified',result['verifiedEdits'],'lock',result['locked'],flush=True)
    return result,initial
def main():
    base=Path(sys.argv[1]);offline='--offline' in sys.argv;assert not base.exists();base.mkdir(parents=True)
    if not offline:
        # No credentials in arguments, files or stdout. Actual model uses
        # explicitly authorized process-only configuration.
        b0=getpass('Local configured API base (hidden): ');m0=getpass('Authorized model ID (hidden): ');k0=getpass('Local API credential (hidden): ')
    rows=[];shared={};stop=False;total=0
    with sync_playwright() as sp:
        b=sp.chromium.launch(channel='msedge',headless=True,args=['--mute-audio','--disable-gpu','--disable-extensions','--disable-background-networking'])
        try:
            for task,mode,first in ORDER:
                if offline and not first:continue
                if stop or (not first and not shared.get(task)):
                    rows.append({'taskId':task,'mode':mode,'status':'unrun_after_prior_failure_or_no_shared_compile','actualRequestCount':0,'locked':False});continue
                if offline:
                    initial=([{'op':'rename','target':'stock-check','newLabel':'Safety Review'},{'op':'bold','target':'stock-check','bold':True},{'op':'rename','target':'loan-desk','newLabel':'Checkout Desk'},{'op':'rename','target':'support-queue','newLabel':'Remote Help'}] if task=='tool-library-handoff' else [{'op':'mark','target':'pine-chair','color':'green'},{'op':'mark','target':'maple-desk','color':'red'},{'op':'mark','target':'cedar-shelf','color':'red'},{'op':'mark','target':'birch-table','color':'green'}])
                else:initial=shared.get(task)
                cfg=None if offline else ModelConfig(b0,m0,k0,PUB,2 if first else 1,110)
                try:
                    v,p=run_one(b,base,task,mode,first,initial,cfg,offline);rows.append(v);total+=v['actualRequestCount']
                    if not offline and first and p:shared[task]=p
                    if v['modelFailure']:stop=True
                except Exception as e:rows.append({'taskId':task,'mode':mode,'status':'runner_initialization_failed','error':type(e).__name__,'actualRequestCount':0,'locked':False});stop=True
                dump(base/'index.json',{'actualModelRequestCount':total,'mode':'explicit_user_supplied_offline' if offline else 'actual_text_max','rows':rows,'providerStop':stop})
        finally:b.close()
    assert total<=6
    dump(base/'index.json',{'actualModelRequestCount':total,'mode':'explicit_user_supplied_offline' if offline else 'actual_text_max','rows':rows,'providerStop':stop})
if __name__=='__main__':main()
