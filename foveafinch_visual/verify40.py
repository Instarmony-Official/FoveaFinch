"""Verify Stage40 exact tested compact developer alpha and locked native handoff.
This is a read-only offline evidence verifier, not a fresh dependency download or
a new trial. It uses original independent native and chronology scorers postlock.
"""
import hashlib,json,subprocess,sys,zipfile
from pathlib import Path
from diagram30_lab.host import ROOT
D=ROOT/'docs/visual40'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())
def verify():
    count=0
    for line in (D/'EVIDENCE.sha256').read_text('ascii').splitlines():
        h,n=line.split('  ',1);p=(D/n).resolve();assert p.is_relative_to(D.resolve()) and p.is_file() and sha(p)==h,n;count+=1
    a=D/'artifacts'
    def bundle(zipname,receipt):
        b=load(a/receipt);p=a/zipname
        assert sha(p)==b['zipSha256'] and p.stat().st_size==b['zipBytes']
        with zipfile.ZipFile(p) as z:
            assert z.read('SOURCE_REVISION.txt').decode().strip()==b['sourceCommit'];m=z.read('SOURCE_MANIFEST.sha256')
            assert hashlib.sha256(m).hexdigest()==b['sourceManifestSha256'];names=set(z.namelist())
            for line in m.decode().splitlines():
                h,n=line.split('  ',1);assert hashlib.sha256(z.read(n)).hexdigest()==h;names.remove(n)
            assert names=={'SOURCE_MANIFEST.sha256'}
        return b
    b=bundle('FoveaFinch-Visual-Studio-Developer-Alpha-source.zip','bundle-receipt.json')
    b0=bundle('original-candidate-source.zip','original-candidate-receipt.json')
    packs=load(D/'release-lock/pypi-packages.json')['wheels'];assets=load(D/'release-lock/editor-assets.json')['assets']
    expected={x['wheel']:(x['wheelBytes'],x['wheelSha256']) for x in packs}|{x['filename']:(x['bytes'],x['sha256']) for x in assets}
    def installation(path,bundle_receipt,offline):
        i=load(path);assert i['status']=='complete' and i['source']['sourceRevision']==bundle_receipt['sourceCommit'] and i['source']['sourceManifestSha256']==bundle_receipt['sourceManifestSha256'] and i['pristineStart'] and not i['globalInstall'] and i['modelCalls']==0
        actual={x['name']:(x['bytes'],x['sha256']) for x in i['downloads']}
        assert actual==expected and i['verification']['packagesVerified']==len(packs) and i['verification']['actualNetworkRequestsByVerifier']==0
        assert sum(a['verifiedFiles'] for a in i['extracted'])==i['verification']['appFilesVerified']
        if offline:assert i['offlinePackageMode'] and i['networkArtifacts']==i['networkBytes']==0 and all(x['source']=='explicit_verified_local_package' for x in i['downloads'])
        else:assert not i['offlinePackageMode'] and i['networkArtifacts']==len(expected)
        return i
    i0=installation(D/'evidence/install/installation-receipt.json',b0,False)
    i=installation(D/'evidence/final-install/installation-receipt.json',b,True)
    hs=D/'evidence/handoff';results=[]
    for side in ('diagram','raster'):
        q=hs/side;lock=load(q/'lock.json');t=load(q/'trial.json');sess=load(q/'session/session-log.json')
        assert sha(q/'session/session-log.json')==t['actualLogSha256'] and sess['actualModelCalls']==0 and sess['actualSharedDesktopInput']==0 and sess['actualCloseCompleted']
        scorer=D/'handoff'/('score_diagram_postlock.py' if side=='diagram' else 'score_raster_postlock.py')
        score=json.loads(subprocess.check_output([sys.executable,str(scorer),'--lock',str(q/'lock.json')],cwd=ROOT,timeout=30))
        assert score==load(q/'score.json') and score['native']['pass']
        if side=='diagram':assert score['pass'] and score['chronology']['pass']
        else:assert not score['pass'] and not score['chronology']['pass'] and 'Actual physical mark scope mismatch.' in score['chronology']['failureReasons']
        results.append(score['pass'])
    r=load(hs/'raster/lock.json');assert sha(hs/'diagram/handoff-source.png')==r['handoffScreenshotSha256']==sha(hs/'raster'/r['handoffScreenshotPath'])
    ac=D/'evidence/final-acceptance';r=load(ac/'final-acceptance-receipt.json')
    assert r['sourceZipSha256']==b['zipSha256'] and r['sourceRevision']==b['sourceCommit'] and r['bothSessionsClosed'] and not r['originalMeasuredHandoffModified'] and r['allTestsCount']==r['allTestsPassed']==103 and r['actualModelCalls']==0
    for x in r['sessions']:
        app=x['app'];q=ac/app;s=load(q/'session/session-log.json')
        native=q/'session'/x['actualNativeExportMetadata']['file']
        ext=native.suffix;h=x['actualNativeFile']['sha256']
        assert sha(native)==sha(q/('automatic-browser-download'+ext))==sha(q/('explicit-browser-download'+ext))==h and x['allNativeBytesMatch']
        assert sha(q/'session/session-log.json')==x['actualSessionLog']['sha256'] and s['latestNativeExport']==x['actualNativeExportMetadata']
        assert s['actualModelCalls']==0 and s['actualCloseCompleted'] and s['error'] is None and x['nativeExportRequestedViaUIOnce'] and len(s['edits'])==1 and s['edits'][0]['ok']
        assert sha(q/'actual-frame.png')==x['frameScreenshot']['sha256']
        if app=='drawio':
            assert s['latestNativeExport']['postSaveView']['state']=='last_verified_frame_only' and len(s['latestNativeExport']['postSaveView']['attempts'])==3 and not any(v['actualFrameObserved'] for v in s['latestNativeExport']['postSaveView']['attempts'])
            assert x['frameButtonLabel']=='Download last verified frame' and sha(q/'actual-frame.png')==sha(q/'session/edits/T001/after.png') and s['frameFreshness']=='last_verified'
        else:assert s['latestNativeExport']['postSaveView']['state']=='current_frame_reobserved' and x['visibleRgbCheck']['targetPureGreen'] and x['visibleRgbCheck']['unexpectedCanvasPixelsChanged']==0
    assert len(r['sessions'])==2
    peer=load(ac/'peer-acceptance.json');assert peer['candidateSourceRevision']==b['sourceCommit'] and peer['separateReleaseAcceptanceOnly'] and peer['notModelTrialOrOriginalHandoffRepair'] and peer['originalStrictPassCount']==1 and peer['originalStrictDenominator']==2
    return {'verifiedReleaseEvidenceFiles':count,'exactSourceBundleBytes':b['zipBytes'],'sourceBundleSha256':b['zipSha256'],'sourceCommit':b['sourceCommit'],'recordedCleanInstallPristine':True,'recordedVerifiedPackages':i['verification']['packagesVerified'],'recordedVerifiedAppFiles':i['verification']['appFilesVerified'],'originalStrictNativeChronologyPasses':sum(results),'originalExactNativePasses':2,'finalFreshOfflineInstalledAndVerified':True,'finalSeparateActualExportAcceptancePasses':2,'actualNaturalPostSaveUnavailableHandled':True,'actualModelRequestsByVerifier':0,'actualNetworkRequestsByVerifier':0,'note':'Verifies recorded pinned setup and immutable evidence, not re-downloading installed package archives or rerunning actual edits.'}

if __name__=='__main__':print(json.dumps(verify(),indent=2))
