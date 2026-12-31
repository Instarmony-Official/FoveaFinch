"""Offline verify immutable Stage39 evidence and independent native scores."""
from pathlib import Path
import hashlib,json,subprocess,sys
from foveafinch_visual.summarize39 import summarize
from diagram30_lab.host import ROOT
D=ROOT/'docs/visual39'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
def main():
    m=D/'EVIDENCE.sha256';count=0
    for line in m.read_text('ascii').splitlines():
        h,name=line.split('  ',1);p=(D/name).resolve();assert p.is_relative_to(D.resolve()) and p.is_file() and sha(p)==h, name;count+=1
    assert sha(D/'PROTOCOL.md')=='19c8625d3c49a70139f2cf8e1c019cf26836e9d458a254eb0495fd46ade55741'
    assert sha(D/'author-confirmed-targets.json')=='222ca236d2f3630f99f85fd2644e18ae36260947394934678dd83cbe35acb055'
    t=load(D/'author-confirmed-targets.json')['tasks']
    assert all(sha(D/'initial-evidence'/('drawio-native.png' if x['app']=='drawio' else 'jspaint-native.png'))==x['screenshotSha256'] for x in t)
    counts={}
    for mode,n in [('formal',4),('offline',2)]:
        root=D/'evidence'/mode;idx=load(root/'index.json');assert len(idx['rows'])==n and idx['actualModelRequestCount']==(6 if mode=='formal' else 0)
        count_pass=0
        for row in idx['rows']:
            p=root/(row['taskId']+'-'+row['mode']);lock=p/'lock.json';j=load(lock);s=load(p/'trial.json')
            assert sha(p/'session/session-log.json')==s['actualLogSha256']
            program=D/'author-tasks'/('score_drawio_postlock.py' if row['taskId']=='tool-library-handoff' else 'score_raster_postlock.py')
            actual=json.loads(subprocess.check_output([sys.executable,str(program),'--lock',str(lock)],cwd=ROOT,timeout=30))
            assert actual==load(p/'score.json') and actual['pass'] and actual['native']['pass'] and actual['chronology']['pass']
            assert s['actualModelCalls']==(row['actualRequestCount'] if mode=='formal' else 0)
            assert sha(p/j['nativePath'])==j['nativeSha256'];count_pass+=1
        counts[mode]=count_pass
    q=summarize(D/'evidence/formal');assert q==load(D/'evidence/formal/summary.json')
    assert q['actualRequests']==6 and q['actualReportedTokens']['total_tokens']==31206 and q['completedRetainedDuringPending']==8 and q['physicalMacros']==16
    print(json.dumps({'exactEvidenceFilesVerified':count,'formalNativeChronologyPass':counts['formal'],'separatelyLabeledOfflinePass':counts['offline'],'actualFormalModelRequests':q['actualRequests'],'actualRetainedCompletedWhilePending':q['completedRetainedDuringPending'],'actualPhysicalMacros':q['physicalMacros'],'modelRequestsMadeByVerifier':0},indent=2))
if __name__=='__main__':main()
