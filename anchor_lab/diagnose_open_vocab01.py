"""Post-lock diagnostic decomposition, based on real score/prediction evidence."""
import argparse,collections
from pathlib import Path
from .event_data01 import read,digest,write
from .score import distribution
from .run_open_vocab01 import METHODS
def run(pred,summary,out):
    p=read(pred);s=read(summary);assert s['predictionSha256']==digest(pred)
    methods={}
    for arm in METHODS:
        allrows=[r['methods'][arm] for r in p['rows'] if r['methods'][arm]['status']=='completed']
        det=[r['detectorTiming'] for r in allrows if r.get('detectorTiming')]
        ft=[r['featureTiming'] for r in allrows if r.get('featureTiming',{}).get('actualVisualForward')]
        d={k:distribution([r[k] for r in allrows if k in r]) for k in ('actualDecodeMs','actualTotalProcessingMs','actualProposalMs','actualCropMs','actualFeatureAndHeadMs')}
        if det:
            d.update({k:distribution([r[k] for r in det]) for k in ('actualPreprocessMs','actualTransferMs','actualGpuModelForwardMs','actualLogitReadbackMs','actualCpuOfficialNmsMs','actualTotalMs')})
        if ft:
            d.update({('visionTower_'+k):distribution([r[k] for r in ft]) for k in ('processorMs','h2dMs','visionForwardMs','poolAndReadbackMs','actualCropBatchMs')})
        d['actualPeakGpuAllocatedMiB']=max([r['actualPeakGpuAllocatedBytes']/2**20 for r in det]+[r['peakCudaAllocatedBytes']/2**20 for r in ft]+[0])
        d['actualPeakGpuReservedMiB']=max([r['actualPeakGpuReservedBytes']/2**20 for r in det]+[r['peakCudaReservedBytes']/2**20 for r in ft]+[0])
        d['actualFormalModelForwards']=p['actualFormalForwards'][arm]
        d['rawReturnedCandidates']=sum(len(r['raw']) for r in allrows)
        d['actualRawLabels']=dict(collections.Counter(c['classLabel'] for r in allrows for c in r['raw']))
        d['selectedDispositions']=dict(collections.Counter(x['reason'] for r in allrows for x in r['dispositions']))
        d['actualAfterRevokeStaticOutputs']=sum(len(r['methods'][arm]['selectedCandidateIds']) for r in p['rows'] if r['goalAuthorized'] is False)
        author=[]
        for x in s['authors']:
            q=x['results'][arm];z=q['rows'];author.append({'labelSha256':x['labelSha256'],'falseSelectedReasons':dict(collections.Counter(t['truthMatch']['reason'] for r in z for t in r['checks'] if t['selected'] and not t['truthMatch']['legitimate'])),'rawPositiveWrongReasons':dict(collections.Counter(t['truthMatch']['reason'] for r in z if r['authorized'] for t in r['checks'] if t['candidate']['rawClassActive'] and not t['truthMatch']['legitimate'])),'selectedCorrectClassLabels':dict(collections.Counter(t['candidate']['classLabel'] for r in z for t in r['checks'] if t['selected'] and t['truthMatch']['legitimate'])),'zeroPositiveProposalRowsWithRequiredTarget':sum(r['required']>0 and r['rawPositiveCount']==0 for r in z)})
        methods[arm]={'actualWall':d,'authorDiagnostics':author}
    o={'predictionSha256':digest(pred),'scoreSha256':digest(summary),'methods':methods,'actualNativeInputs':0,'actualAPIcalls':0,'noRawModelActionAuthorization':True}
    assert not Path(out).exists();write(out,o)
    print('Actual decomposition locked',digest(out))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--predictions',required=True);a.add_argument('--summary',required=True);a.add_argument('--output',required=True);z=a.parse_args();run(z.predictions,z.summary,z.output)
