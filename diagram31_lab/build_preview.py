"""Prepare static paired viewer from immutable actual trial native score and videos."""
import argparse,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs/diagram31'
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rel(p):return p.resolve().relative_to(ROOT).as_posix()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args();root=Path(a.root);m=read(root/'metrics.json');score=read(root/'score.json');lock=read(root/'run-lock.json');assert m['runLockSha256']==sha(root/'run-lock.json') and m['scoreSha256']==sha(root/'score.json');tasks={x['id']:x for x in read(D/'tasks.json')['tasks']};rows=[];locked={(x['taskId'],x['mode']):x for x in lock['trials']}
 for pair in m['pairs']:
    id=pair['taskId'];z={'title':tasks[id]['title'],'id':id,'instruction':tasks[id]['instruction'],'revision':tasks[id]['revision']['message'] if tasks[id]['revision'] else None,'modes':[]}
    for r in (pair['direct'],pair['layered']):
        mode=r['mode'];d=root/id/mode;q=d/'trial.json';t=read(q) if q.exists() else None
        if t:assert sha(q)==locked[(id,mode)]['trialSha256']
        def available(fn):return rel(d/fn) if (d/fn).is_file() else None
        v=t.get('actualUncutVideo') if t else None
        if v and (d/'actual-browser.webm').exists():assert sha(d/'actual-browser.webm')==v['sha256']
        z['modes'].append(r|{'nativeFile':available('final.drawio'),'video':available('actual-browser.webm'),'finalImage':available('final.png') or available('incomplete.png'),'initialImage':available('initial.png'),'trialLog':available('trial.json'),'events':t['actualEventReceiptAndRevocations'] if t else [],'operations':[{'operation':e.get('operation'), 'ok':e['ok'],'reason':e.get('reason'),'actualElapsedMs':e['actualElapsedMs'],'actualFirstInputNs':e.get('actualFirstInputNs'),'stable':e.get('authorizedStableAfterRevision'),'beforeImage':available(f'edit{e["seq"]:02}-before.png'),'afterImage':available(f'edit{e["seq"]:02}-after.png'),'attachImage':available(f'edit{e["seq"]:02}-attach.png')} for e in t['edits']] if t else [],'actualConcurrentWork':t['concurrentWork'] if t else []})
    rows.append(z)
 out={'schema':'diagram31-actual-evidence-viewer','actualRunLockSha256':sha(root/'run-lock.json'),'actualScoreSha256':sha(root/'score.json'),'modes':m['modes'],'jointlySuccessfulSubset':m['bothStrictPassSubset'],'tasks':rows}
 (root/'preview-data.js').write_text('window.DIAGRAM31='+json.dumps(out,ensure_ascii=False,separators=(',',':'),allow_nan=False)+';\n','utf8');print('Loaded four frozen actual pairs for viewer')
