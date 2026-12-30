"""Separately labelled single-arm startup recovery, same immutable formal controller.
The original full 8-trial denominator is never changed. No previous model call
or edit in this arm; total across original and supplement capped at 16.
"""
import argparse,getpass,os
from pathlib import Path
from diagram30_lab.executor import now
from sheet_lab.api_runtime import ApiRuntime
from .run import read,write,digest,REG,D,ROOT,PUBLIC,run_trial,RecordedBoardHost,GraphObserver
TASK='31-access-replan';MODE='layered_contract'
def main(original,out):
    original=Path(original);out=Path(out);lock=read(original/'run-lock.json');score=read(original/'score.json');reg=read(REG)
    assert score['lockSha256']==digest(original/'run-lock.json');assert lock['registrationSha256']==digest(REG)
    row=next(x for x in lock['trials'] if x['taskId']==TASK and x['mode']==MODE);p=original/TASK/MODE/'trial.json';z=read(p)
    assert digest(p)==row['trialSha256'] and row['status']=='incomplete_trial' and z['actualApiCalls']==0 and not z['modelCalls'] and not z.get('edits')
    assert z['failureReason']=='visible document page not uniquely bounded'
    original_count=lock['actualCalls'];assert original_count<=14;reg=reg|{'maxActualModelCalls':2,'maxCallsPerTrial':2};out.mkdir(exist_ok=False,parents=True)
    rec={'schema':'diagram31-separate-authorized-startup-recovery','sourceFullRunLockSha256':digest(original/'run-lock.json'),'sourceFullNativeScoreSha256':digest(original/'score.json'),'sourceFailedArmTrialSha256':digest(p),'originalActualCalls':original_count,'supplementMaxCalls':2,'totalMax16':True,'usesExactFrozenController':True,'notIncludedInOriginalScore':True,'actualSupplementPlannedTrials':1}
    base=os.environ.get('FOVEA_API_BASE') or getpass.getpass('Authorized loopback base (hidden): ');model=os.environ.get('FOVEA_API_MODEL') or getpass.getpass('Exact requested model ID (hidden): ');key=os.environ.get('FOVEA_API_KEY') or getpass.getpass('Credential (hidden): ');rt=ApiRuntime(base,model,key,PUBLIC,effort='max');ident=rt.identify();rec['actualExactModelIdentification']=ident;print('Exact authorized model available',ident.get('listedExactRequestedModel'),flush=True)
    h=None;abort={'transportErrors':0,'stop':False};sr={'taskId':TASK,'mode':MODE,'status':'not_run','reason':'development_warmup_or_exact_model_not_ready'}
    try:
        if ident.get('listedExactRequestedModel') is True:
            h=RecordedBoardHost();v=GraphObserver()
            # Real unrelated native development file, not the heldout starter.
            dev=out/'unrelated-development-warmup';dev.mkdir();h.launch_trial(D/'development/direct_coordinates/final.drawio',dev)
            warm=[]
            for i in range(3):
                try:
                    s=v.observe(h.frame());warm.append({'attempt':i+1,'pageBox':s['pageBox'],'visibleLabelsReadable':s['allVisibleLabelsUniqueReadable'],'sha256':s['actualRgbSha256']})
                    if s['allVisibleLabelsUniqueReadable']:break
                except (RuntimeError,AssertionError) as ex:warm.append({'attempt':i+1,'failureType':type(ex).__name__})
                h.wait(500)
            h.capture(dev/'actual-development-warmup.png');rec['actualUnrelatedWarmup']=warm;rec['actualWarmupVideo']=h.finish_trial();assert any(x.get('visibleLabelsReadable') is True for x in warm),'Unrelated real development startup failed'
            t=next(x for x in read(D/'tasks.json')['tasks'] if x['id']==TASK);d=out/TASK/MODE
            r=run_trial(h,v,rt,reg,t,MODE,d,now()+300*10**9,abort)
            sr={'taskId':TASK,'mode':MODE,'status':r['status'],'trialSha256':digest(d/'trial.json'),'actualApiCalls':r['actualApiCalls']}
    except Exception as e:rec['supplementFailureType']=type(e).__name__
    finally:
        if h:h.close()
        rec['actualSupplementCalls']=rt.calls;rec['actualCombinedOriginalPlusSupplementCalls']=original_count+rt.calls;assert rt.calls<=2 and original_count+rt.calls<=16
        # Independent evaluator's existing 8-row envelope: seven entries are
        # explicitly OUTSIDE this single-attempt supplement, never new outcomes.
        rows=[]
        for x in lock['trials']:
            if (x['taskId'],x['mode'])==(TASK,MODE):rows.append(sr)
            else:rows.append({'taskId':x['taskId'],'mode':x['mode'],'status':'not_run','reason':'outside_single_arm_supplement_not_a_retest'})
        write(out/'run-lock.json',rec|{'registrationSha256':digest(REG),'rubricOpened':False,'plannedTrials':8,'trials':rows,'actualCalls':rt.calls,'actualNativeSharedDesktopInput':0,'actualThirdPartyUIOnly':True,'supplementScoringEnvelopeNotAFormalDenominator':True});print('SUPPLEMENT LOCK',digest(out/'run-lock.json'),'actual supplement calls',rt.calls,'status',sr['status'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--original',required=True);p.add_argument('--output',required=True);a=p.parse_args();main(a.original,a.output)
