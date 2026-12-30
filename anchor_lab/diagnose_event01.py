"""Post-lock timing and exact source overlap diagnostics; no new inference."""
import json,hashlib
from pathlib import Path
from .event_data01 import ROOT,D,read,digest,write,load,PRIMARY,PINS
from .event_runtime01 import METHODS
from .score import distribution
def main():
    b=D/'event-vision01-results';p=b/'predictions.json';s=b/'summary.json';P=read(p);S=read(s);assert S['predictionSha256']==digest(p)
    cs,_,_=load(PRIMARY,PINS);refs={f['rgbSha256'] for c in cs.values() if c['split']=='reference' for f in c['frames']};formal={f['rgbSha256'] for c in cs.values() if c['split']=='formal' for f in c['frames']}
    rows={}
    for arm in METHODS:
        episodes=[x['arms'][arm] for x in P['episodes']];q=S['authors'][0]['results'][arm]['all']
        # Test interval overlap, not just whether the fast loop ended inside
        # worker span. Worker embed/head wall times are actual, not estimates.
        ov=[]
        for n,ep in enumerate(episodes):
            for z in ep['rows']:
                if not (z['actualTrackingAttempts']>0 or z['activeTracksAtFast']>0):continue
                a=z['actualReceiptRelativeMs']+z['queueMs']+z['decodeMs'];b1=z['actualReceiptRelativeMs']+z['actualReceiptToFastDoneMs']
                for j in ep['jobs']:
                    lo=j.get('visionStartedRelativeMs');hi=j.get('visionFinishedRelativeMs')
                    if lo is not None and a<hi and b1>lo:ov.append({'episodeId':P['episodes'][n]['id'],'frameIndex':z['index'],'jobId':j['jobId'],'overlapMs':min(hi,b1)-max(lo,a)})
        feature=[j['featureTiming'] for ep in episodes for j in ep['jobs'] if j.get('featureTiming',{}).get('actualVisualForward')]
        ages=[x['firstCommitAfterActualOnsetMs'] for rr in S['authors'][0]['results'][arm]['rows'] for x in rr['eventRows'] if x['firstCommitAfterActualOnsetMs'] is not None]
        rows[arm]={'peakAllocatedMiB':max(x['peakCudaAllocatedBytes'] for x in feature)/2**20,'peakReservedMiB':max(x['peakCudaReservedBytes'] for x in feature)/2**20,'actualActiveFastAndVisionIntervalOverlap':ov,'actualActiveFastDeadlineOverruns':[{'id':P['episodes'][n]['id'],'frame':z['index'],'actualReceiptToFastDoneMs':z['actualReceiptToFastDoneMs']} for n,ep in enumerate(episodes) for z in ep['rows'] if (z['actualTrackingAttempts'] or z['activeTracksAtFast']) and z['actualReceiptToFastDoneMs']>100],'eventOnsetToFirstEventuallyValidCandidateMs':distribution(ages),'actualWallAllEpisodesMs':sum(ep['actualWallIncludingLateReplyMs'] for ep in episodes),'consumedPacketFraction':q['actualProcessedPackets']/q['sourcePackets'],'realVisionForwardCount':q['actualVisionForwards']}
    o={'predictionSha256':digest(p),'summarySha256':digest(s),'trueOriginalReferenceVsFullFormalDecodedHashOverlap':len(refs&formal),'intervalOverlapDiagnostic':rows,'actualNativeInputs':0,'actualModelApiCalls':0}
    dest=b/'diagnostic.json';assert not dest.exists();write(dest,o);print('Original reference/formal full-stream overlap',o['trueOriginalReferenceVsFullFormalDecodedHashOverlap']);print('Actual overlap intervals', {k:len(v['actualActiveFastAndVisionIntervalOverlap']) for k,v in rows.items()})
if __name__=='__main__':main()
