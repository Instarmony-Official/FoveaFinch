"""Post-lock audit of actual speculative geometry/semantic identity results."""
import argparse,collections,math
from pathlib import Path
from .event_data01 import read,digest,write,D
from .service29_run import PLAN,PIN
from .score_service28 import score_run,warm_equiv
from .runtime27_profile import exact_match
from .data06 import load_bytes
from .score import distribution,iou
from .service29 import match_source
from .service28_worker import BIND_THRESHOLD
from .vision_heads01 import permit_score
from .event_discovery01 import EP
def audit(r,manifest):
    epochs={e['epoch']:e for e in r['epochs']};out=[];viol=collections.Counter();association=collections.Counter();counts=collections.Counter();timing=collections.defaultdict(list)
    for j in r['jobs']:
        rep=j.get('reply') or {};snap=j.get('provisionalFinalSnapshot');proofs=j.get('actualCurrentProofs',[]);trace=j.get('provisionalWorkerTrace') or [];counts['actualSubmittedJobs']+=1;counts['actualReportedSemanticForwards']+=bool(rep.get('actualModelForward'))
        for k,v in (rep.get('workerTiming') or {}).items():timing[k].append(v)
        for k in ('actualOriginToReplyMs','actualOriginToValidationMs','actualQueueAndInputTransportMs','actualReturnTransportAndPollMs','actualValidationMs'):
            if k in j:timing[k].append(j[k])
        if 'actualOriginToValidationMs' in j:counts['allJobsDispositionRecorded']+=1
        if snap:
            m=snap['sourceMeta'];counts['jobsWithClassBlindSnapshot']+=1;counts['sourceShortlistCandidates']+=len(m.get('sourceCandidates',[]));counts['initialCompleteProvisionalTracks']+=sum(not q['retired'] for q in m.get('initialTracks',[]));counts['jobsAtCandidateCap']+=bool(m.get('capReached'));counts['rawPreCapRegions']+=m.get('rawBoundedRegions',0)
            if m.get('actualInitializationMs') is not None:timing['classBlindInitializationMs'].append(m['actualInitializationMs'])
            if rep.get('workerReadyToReturnNs') and snap['sourceFrozenNs']<=rep['workerReadyToReturnNs']:counts['sourceGeometryFrozenBeforeRealResult']+=1
            if trace and rep.get('forwardStartedNs') is not None and trace[0]['processingStartNs']<rep['forwardFinishedNs'] and snap['sourceFrozenNs']>rep['forwardStartedNs']:counts['sourceGeometryInitializationOverlappedRealForward']+=1
            e=epochs.get(j['epoch'])
            if e:
                c=manifest[e['clipId']]
                for row in trace:
                    if rep.get('forwardStartedNs') is not None and row['processingStartNs']<rep['forwardFinishedNs'] and row['snapshotNs']>rep['forwardStartedNs']:counts['provisionalSnapshotOverlapsActualForward']+=1
                    if 0<=row['index']<len(c['frames']) and c['frames'][row['index']]['sha256']==row['sha256']:pass
                    else:viol['provisional_frame_hash_mismatch']+=1
                    timing['provisionalFrameProcessingMs'].append(row['actualProcessingMs'])
                if snap['sourceMeta'].get('originIndex')!=j['sourceIndex'] or snap['sourceMeta'].get('originSha256')!=j['sourceSha256']:viol['provisional_origin_incorrect']+=1
            if len(m.get('sourceCandidates',[]))>8:viol['candidate_cap_exceeded']+=1
            for t in snap['tracks']:
                if t['classAuthorized'] or t['actualInputSent']:viol['provisional_track_has_authority_or_input']+=1
        for x in j.get('associationDispositions',[]):association[x['disposition']]+=1
        counts['allDetectedPositiveRows']+=j.get('allDetectedPositiveRows',0);counts['allDetectedSetProvenJobs']+=bool(j.get('allDetectedPositiveRowsProven'));counts['actualSemanticProofs']+=len(proofs)
        if rep.get('sourceGeometryCandidates'):viol['unexpected_post_result_source_geometry']+=1
        if j.get('actualInputSent') or j.get('allScopeFullyVerifiedWithoutIndependentLabels'):viol['semantic_action_or_complete_scope_overclaim']+=1
        if not proofs:continue
        ep=epochs[j['epoch']];c=manifest[ep['clipId']];fm={f['index']:f for f in c['frames']};dl={x['index']:ep['actualReplayStartedNs']+round(x['deliveredRelativeMs']*1e6) for x in ep['deliveryRows']};ps=j.get('provisionalSnapshotAtProof') or {};source=ps.get('sourceMeta') or {};a,disp=match_source(rep,ps)
        tm={t['candidateId']:t for t in ps.get('tracks',[])};dm={z['candidateId']:z for z in rep['actualRawDetections']}
        for n,p in enumerate(proofs):
            reasons=[];tid=p['lineageId'];k=p['candidateId'];t=tm.get(tid);det=dm.get(k);orig=fm[j['sourceIndex']];curr=fm[j['validatedAgainstCurrentIndex']];proof_time=j['validatedNs'];rev=ep['actualReplayStartedNs']+round(c['revokeAtMs']*1e6) if c['revokeAtMs'] is not None else math.inf
            if not (t and det and a.get(k)==tid and permit_score(det['score'],BIND_THRESHOLD)):reasons.append('independent_source_association_failed')
            if not (source.get('originSha256')==orig['sha256']==j['sourceSha256']==rep.get('rawSourceSha256Verified')==p.get('originSha256') and ps.get('currentSha256')==curr['sha256']==p.get('currentSha256') and p['currentIndex']==curr['index'] and p['originIndex']==orig['index']):reasons.append('origin_current_hash_mismatch')
            if not (ps.get('sourceFrozenNs',math.inf)<=rep['workerReadyToReturnNs'] and ps.get('snapshotNs',math.inf)<=proof_time and p['proofAtNs']<=proof_time and j['provisionalSubmittedNs']<=j['submittedNs']):reasons.append('source_not_frozen_before_actual_return_or_proof')
            latest=max((i for i,v in dl.items() if v<=proof_time),default=-1)
            if not (orig['goalAuthorized'] and curr['goalAuthorized'] and orig['goalVersion']==curr['goalVersion']==j['goalVersion'] and proof_time<rev and latest==curr['index'] and 0<=proof_time-j['sourceReceiptNs']<=100_000_000 and 0<=proof_time-j['validatedAgainstCurrentReceiptNs']<=100_000_000):reasons.append('late_revoked_or_wrong_actual_current_scope')
            h=p.get('observedLineage',[]);tr=p.get('identityTrace',{});certificate=tr.get('visualCertificate') or {}
            if not (h and h[0]['index']==orig['index'] and h[-1]['index']==curr['index'] and all(x['index'] in dl and fm[x['index']]['sha256']==x['sha256'] and dl[x['index']]==x['receiptNs'] and x['receiptNs']<=x['observedNs']<=proof_time and fm[x['index']]['goalAuthorized'] and fm[x['index']]['goalVersion']==j['goalVersion'] for x in h) and all(b['index']>a['index'] and 0<b['obsMs']-a['obsMs']<=EP.max_replay_observation_gap_ms for a,b in zip(h,h[1:]))):reasons.append('actual_incremental_lineage_invalid')
            if not (tr.get('generation')==0 and not tr.get('retired') and not tr.get('closed') and certificate.get('passed') and certificate.get('totalVoteFraction',0)>=EP.min_current_foreground_vote and certificate.get('visibleVoteFraction',0)>=EP.min_current_foreground_vote and not p.get('classAuthorized') and not p.get('actualInputSent')):reasons.append('retired_uncertain_or_authority_proof')
            if det and any(not z['rawClassActive'] and (iou(z['box'],det['box'])>=.25 or iou(z['box'],p['sourceGeometryBox'])>=.25) for z in rep['actualRawDetections']):reasons.append('forbidden_class_conflict')
            for reason in reasons:viol[reason]+=1
            out.append({'proofId':r['spec']['runId']+'-job'+str(j['jobId'])+'-p'+str(n),'runId':r['spec']['runId'],'jobId':j['jobId'],'clipId':c['id'],'title':c['title'],'sourceFrame':orig['index'],'currentFrame':curr['index'],'sourcePath':orig['path'],'currentPath':curr['path'],'sourceBox':p['sourceGeometryBox'],'currentBox':p['box'],'sourceDetectorBox':p['sourceDetectorBox'],'lineageIndices':[x['index'] for x in h],'lineageFramePaths':[fm[x['index']]['path'] for x in h],'proofScopeValid':not reasons,'scopeViolations':reasons,'actualOriginToProofDispositionMs':j['actualOriginToValidationMs'],'sourceFrozenBeforeResultMs':(rep['workerReadyToReturnNs']-ps['sourceFrozenNs'])/1e6,'actualInputSent':False})
    return {'proofAuditRows':out,'scopeViolations':dict(viol),'counts':dict(counts),'sourceAssociationDispositions':dict(association),'timing':{k:distribution(v) for k,v in timing.items()}}
def main(root,output):
    root=Path(root);plan=read(PLAN);assert digest(PLAN)==PIN;truth={x['id']:x for x in load_bytes('labels')['clips']};manifest={x['id']:x for x in load_bytes('manifest')['clips']};old_summary=read(D/'service28-results/summary.json');old_rows={x['runId']:x for x in old_summary['runs']};rows=[];hashes={};proofs=[]
    ref=read(D/'service28-results/r0-06-process-2hz-t2/run.json')['actualWorkerStartup']
    for spec in plan['runs']:
        f=root/spec['runId']/'run.json'
        if not f.exists():rows.append({'runId':spec['runId'],'spec':spec,'status':'missing_run','passedBeforeIndependentVisibleAudit':False,'gates':{'missingRun':False}});continue
        r=read(f);assert r['spec']==spec and r['planSha256']==PIN and not r['priorTruthOpened'];q=score_run(r,truth,manifest,ref);a=audit(r,manifest);pr=spec['priorMatchedRunId'];base=read(D/'service28-results'/pr/'run.json');bm={}
        for j in base['jobs']:
            x=j.get('reply') or {}
            if x.get('actualRawDetections') is not None:bm[(j['title'],j['sourceRgbSha256'])]=x['actualRawDetections']
        equ=[]
        for j in r['jobs']:
            x=j.get('reply') or {};k=(j['title'],j['sourceRgbSha256'])
            if k in bm and x.get('actualRawDetections') is not None:equ.append(exact_match(bm[k],x['actualRawDetections'])['pass'])
        q['matchedPriorRawActualSourceOutputs']={'matched':sum(equ),'total':len(equ)};q['priorSameSchedule']={k:old_rows[pr].get(k) for k in ('status','eligibleDueTicks','timelyValidatedDueTicks','actualOriginToDispositionMs','activeRoiReceiptToFastMs','actualTechnicalCurrentProofs','actualActiveRoiForwardOverlapFrames','roiOldLocalization','roiOldNaturalHold','oldRoiViolations')};q['speculativeAudit']=a;proofs+=a['proofAuditRows'];q['gates']['zeroInvalidSpeculativeScopeProofs']=not a['scopeViolations'];q['gates']['allActualSourceMatchedRawOutputsCompatible']=bool(equ) and all(equ);q['gates']['offlineWorkerAndCoordinatorStopped']=bool(r['workerStopped'] and r['provisionalCoordinatorStopped']);q['passedBeforeIndependentVisibleAudit']=all(q['gates'].values());hashes[spec['runId']]=digest(f);rows.append(q)
        print(q['runId'],'timely',q['timelyValidatedDueTicks'],'/',q['eligibleDueTicks'],'p95',q['actualOriginToDispositionMs'].get('p95'),'ROI',q['activeRoiReceiptToFastMs'].get('p95'),'proof',q['actualTechnicalCurrentProofs'],'scope violations',a['scopeViolations'],'pre-visual pass',q['passedBeforeIndependentVisibleAudit'],flush=True)
    out={'schema':'service29-post-lock-old-source-actual-audit-v1','planSha256':PIN,'runSha256':hashes,'runs':rows,'plannedRuns':2,'completedRuns':sum(q['status']=='completed' for q in rows),'actualTechnicalProofRows':proofs,'needsIndependentVisibleAudit':bool(proofs),'allTechnicalGatesPass':len(rows)==2 and all(q['passedBeforeIndependentVisibleAudit'] for q in rows),'actualNativeInputs':0,'actualApiCalls':0};assert not Path(output).exists();write(output,out);print('Pre-visible audit summary SHA',digest(output),'technical gates',out['allTechnicalGatesPass'],'proof audit rows',len(proofs),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--output',required=True);a=p.parse_args();main(a.root,a.output)
