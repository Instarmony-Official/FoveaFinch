"""Post-lock nonstationary service diagnostics, no model/inference."""
from .event_data01 import D,read,digest,write
from .score import distribution
def main():
    d=D/'runtime27-results';p=d/'summary.json';c=d/'comparison.json';b=d/'baseline.json';s=read(p);q=read(c);bb=read(b)
    assert s['comparisonSha256']==digest(c) and s['baselineSha256']==digest(b)
    tele=s['resource']['actualAggregateSamples'];out={}
    for a in q['arms']:
        rows=[r for r in q['rows'] if r['arm']==a]
        out[a]={'orderedRepeats':{},'nearestResourceSampleStrata':{}}
        for repeat in sorted({r['repeat'] for r in rows}):
            rr=[r for r in rows if r['repeat']==repeat]
            out[a]['orderedRepeats'][str(repeat)]={k:distribution([r['timing'][k] for r in rr]) for k in ('totalActualCurrentMs','cpuPreprocessMs','forwardSynchronizedWallMs','forwardCudaEventMs')}
        for label,isfast in [('within100ms',True),('over100ms',False)]:
            rr=[r for r in rows if (r['timing']['totalActualCurrentMs']<=100)==isfast];nearest=[min(tele,key=lambda x:abs(x['relativeMs']-r['relativeStartMs'])) for r in rr] if tele and rr else []
            out[a]['nearestResourceSampleStrata'][label]={'rows':len(rr), 'resourceDistributions':{k:distribution([r[k] for r in nearest]) for k in ('gpuTemperatureC','gpuSmClockMHz','gpuPowerMw','gpuUtilizationPercent','aggregateCpuPercent','ownProcessCpuPercent','availableHostRamBytes')},'absoluteTimeSampleDistanceMs':distribution([abs(x['relativeMs']-r['relativeStartMs']) for x,r in zip(nearest,rr)])}
    o={'summarySha256':digest(p),'actualComparisonSha256':digest(c),'actualBaselineSha256':digest(b),'methods':out,'interpretationLimit':'Nearest 0.5s aggregate samples are correlated observations, not per-inference device event telemetry or evidence of a particular process/cause. GPU stream elapsed includes host dispatch gaps.','actualNativeInputs':0}
    target=d/'diagnostic.json';assert not target.exists();write(target,o);print('Locked resource/time-order diagnostic',digest(target))
if __name__=='__main__':main()
