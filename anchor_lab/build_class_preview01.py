"""Build exact offline class failure viewer. No actual actuator/API."""
import json
from .class_gate01 import ROOT,DATA,digest,read

def main():
 b=ROOT/'docs/anchor/class-results01';p=b/'predictions.json';s=json.loads((b/'summary.json').read_text('utf8'));assert s['predictionSha256']==digest(p);a=json.loads(p.read_text('utf8'));ci=read('calibration-inputs.json');vi=read('validation-inputs.json');refs={r['referenceId']:r for t in ci['sets'] for r in t['references']};frames={r['id']:r for r in vi['frames']};data=[];examples={}
 audit_path=b/'audit-summary.json';audit=json.loads(audit_path.read_text('utf8')) if audit_path.exists() else None
 if audit:assert audit['canonicalPredictionSha256']==digest(p) and audit['canonicalScoreSha256']==digest(b/'summary.json') and audit['originalClassGateStillFails']
 for j,(u,v) in enumerate(zip(a['sets'],s['sets'])):
  rs=[]
  for r in v['references']:
   q=refs[r['actualSelectedReference']];rr=r|{'path':'docs/anchor/class-instance01/'+q['image']['file']}
   if audit:ar=next(z for z in audit['sets'][j]['modelPointAudit'] if z['role']==r['role']);rr['auditInstances']=ar['auditInstances'];rr['auditCorrect']=ar['auditCorrect']
   rs.append(rr)
  rows=[]
  for i,(r,q) in enumerate(zip(u['frames'],v['rows'])):
   x=q|{'path':'docs/anchor/class-instance01/'+frames[q['id']]['image']['file'],'checked':r['locateCandidates'],'actualCheckedCandidates':len(r['locateCandidates'])}
   if audit:av=audit['sets'][j]['rows'][i];assert av['id']==q['id'];x['qualityAudit']=av
   for k,ok in {'false':bool(q['falseCandidates']),'miss':q['clearNormalCount']>0 and not q['frameHasCorrect'],'correct':q['frameHasCorrect']}.items():
    if ok and k not in examples:examples[k]=[j,i]
   rows.append(x)
  data.append({k:v[k] for k in ('setId','setup','aggregate','nonReferencePixelAggregate','gates','passed')}|{'references':rs,'rows':rows,'actualReply':u['actualReply'],'auditAggregate':audit['sets'][j]['postLockIndependentAuditScore'] if audit else None})
 (b/'preview-data.js').write_bytes(('window.CLASS23_DATA='+json.dumps({'sets':data,'examples':examples,'passed':s['classGatePassedBothReferences'],'actualCalls':s['actualModelCalls'],'actualInputs':s['actualInputs'],'hasAudit':bool(audit),'auditDisagreementCount':len(audit['originalLabelClassOrVisibilityDisagreements']) if audit else None},ensure_ascii=False,separators=(',',':'))+';\n').encode('utf8'));print('Verified class viewer data: 2 actual reference sets x 48 frames; examples',examples)
if __name__=='__main__':main()
